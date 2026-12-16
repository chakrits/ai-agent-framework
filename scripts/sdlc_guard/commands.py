"""Best-effort static analysis of shell commands for bash/sh/zsh (POSIX), PowerShell and cmd.exe.

This is a guardrail, not a sandbox: scripts, aliases or obfuscation can evade it. Git pre-commit, CI and
branch protection remain the final enforcement layer on every platform.
"""

from __future__ import annotations

import base64
import re
import string
import shlex
from dataclasses import dataclass, field
from typing import Mapping

from . import trace_config

# Environment variables that only a human may set (overrides for gates / guard).
HUMAN_ONLY_OVERRIDES = ("RELEASE_APPROVAL", "SDLC_ALLOW_PROTECTED", "SDLC_ALLOW_PROTECTED_TOOLS", "SDLC_GUARD_FAIL_OPEN")

_PREFIX_COMMANDS = {"sudo", "env", "command", "nohup", "time", "exec", "builtin", "nice"}
_POSIX_ALL_ARGS = {"rm", "rmdir", "unlink", "touch", "truncate", "tee", "shred", "mv", "chmod", "chown"}
_POSIX_LAST_ARG = {"cp", "install", "ln", "rsync", "scp"}
_POSIX_SKIP_FIRST = {"chmod", "chown"}
_PS_WRITE = {
    "set-content", "add-content", "clear-content", "out-file", "new-item", "remove-item", "move-item",
    "rename-item", "copy-item", "tee-object", "sc", "ac", "clc", "ni", "ri", "rm", "rmdir", "del", "erase",
    "rd", "mi", "move", "mv", "rni", "ren", "cpi", "copy", "cp", "tee",
}
_PS_COPY_LIKE = {"copy-item", "cpi", "copy", "cp", "move-item", "mi", "move", "mv"}
_PS_PATH_PARAMS = {"-path", "-literalpath", "-filepath", "-destination", "-pspath"}
_PS_SWITCHES = {
    "-force", "-recurse", "-whatif", "-confirm", "-nonewline", "-append", "-passthru", "-noclobber",
    "-verbose", "-container", "-asjob", "-erroraction",
}
_CMD_WRITE_ALL = {"del", "erase", "rd", "rmdir", "ren", "rename"}
_CMD_WRITE_LAST = {"copy", "move", "xcopy", "robocopy"}
_GIT_PATH_SUBCOMMANDS = {"checkout", "restore", "rm", "mv"}

_REDIRECT_RE = re.compile(r"^(?:\d|&|\*)?>>?(.*)$")
# Assignments are only counted where they take effect: at the start of a command segment, not inside
# quoted arguments or heredoc bodies.
_PS_ASSIGN_RE = re.compile(r"^\s*\$env:([A-Za-z_][A-Za-z0-9_]*)\s*=|SetEnvironmentVariable\(\s*['\"]([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE)
_PS_SET_ITEM_RE = re.compile(r"^\s*(?:set-item|si|new-item|ni)\s+(?:-path\s+)?env:([A-Za-z_][A-Za-z0-9_]*)", re.IGNORECASE)
_CMD_ASSIGN_RE = re.compile(r"^\s*(?:set|setx)\s+\"?([A-Za-z_][A-Za-z0-9_]*)[=\s]", re.IGNORECASE)
_POSIX_ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=")
_POSIX_EXPORTERS = {"export", "declare", "typeset", "readonly", "local"}
# A shell interpreter anywhere in command position on the heredoc line (start, or after | ; & ( xargs sudo env).
_SHELL_NAMES = ("sh", "bash", "zsh", "dash", "ksh")
_HEREDOC_OWNER_WORDS = ("xargs", "sudo", "env")
_NAME_START = frozenset(string.ascii_letters + "_")
_NAME_CHARS = _NAME_START | frozenset(string.digits)
_LOWERCASE = frozenset(string.ascii_lowercase)
_HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def _is_word(char: str) -> bool:
    return char == "_" or char.isalnum()


def _is_short_flag(token: str, letter: str) -> bool:
    """A bundle of lower-case short flags that includes ``letter``, such as '-lc'."""
    return token[:1] == "-" and letter in token[1:] and _LOWERCASE.issuperset(token[1:])


def _feeds_shell(line: str) -> bool:
    """True when a command position in ``line`` runs a shell, so a heredoc on that line is code.

    A command position is the start of the line, after ``| ; & (``, or after the word xargs, sudo or env. From there:
    optional blanks, any number of NAME=value assignments, an optional directory prefix, then the shell's name.
    One pass over the line: a pattern that retries from every position takes quadratic time.
    """
    size = len(line)
    ready = name = value = False  # what may start or continue at this character
    ready_in_word = False  # a command element may have started earlier in this word, so a path may follow
    for i, char in enumerate(line):
        anchored = i == 0 or line[i - 1] in "|;&(" or any(
            line.endswith(word, 0, i) and (i == len(word) or not _is_word(line[i - len(word) - 1]))
            for word in _HEREDOC_OWNER_WORDS
        )
        here = ready or anchored
        if here or (ready_in_word and line[i - 1] == "/"):
            for shell in _SHELL_NAMES:
                end = i + len(shell)
                if line.startswith(shell, i) and (end == size or not _is_word(line[end])):
                    return True
        space = char.isspace()
        ready_in_word = not space and (ready_in_word or here)
        ready = space and (here or value)
        value = (value and not space) or (name and char == "=")
        name = (here and char in _NAME_START) or (name and char in _NAME_CHARS)
    return False


def _strip_heredocs(command: str) -> str:
    """Drop heredoc bodies (data, not commands) so text inside them is never analysed as commands."""
    out: list[str] = []
    terminator: str | None = None
    strip_tabs = False
    keep_body = False
    for line in command.split("\n"):
        if terminator is not None:
            check = line.lstrip("\t") if strip_tabs else line
            if check.rstrip() == terminator:
                terminator = None
            elif keep_body:
                out.append(line)
            continue
        out.append(line)
        m = _HEREDOC_RE.search(line)
        if m:
            terminator = m.group(2)
            strip_tabs = "<<-" in line[m.start() : m.start() + 4]
            # A heredoc fed to a shell interpreter is executable code, so it must still be analysed.
            keep_body = _feeds_shell(line)
    return "\n".join(out)
_PROD_RE = re.compile(r"\bprod(?:uction)?\b", re.IGNORECASE)


# Budgets for one command (PLAN-016 A4). Equal to a limit is allowed; the first item over it is refused.
MAX_TRACKED_DIR_CHARS = 4_096
MAX_SEGMENTS = 65_536
MAX_TOKENS = 131_072
MAX_ENTRIES = 65_536
MAX_RETAINED_BYTES = 4_194_304


class _OverBudget(Exception):
    """Internal control flow only: ``analyze`` turns it into ``CommandFacts.over_budget``."""

    def __init__(self, what: str, limit: int) -> None:
        super().__init__(
            f"Command exceeds the guard's analysis limit for {what} ({limit}); split it into smaller commands."
        )


def _size(text: str) -> int:
    return len(text.encode("utf-8", "surrogatepass"))


@dataclass
class CommandFacts:
    family: str
    raw: str
    segments: list[list[str]] = field(default_factory=list)
    write_targets: set[str] = field(default_factory=set)
    path_tokens: set[str] = field(default_factory=set)
    assignments: set[str] = field(default_factory=set)
    # Relative write targets that follow a directory change the guard cannot resolve (variable, ~, -, popd, bare cd).
    unresolved_writes: set[str] = field(default_factory=set)
    # Redirect operators without a target the guard can read (fail closed).
    unreadable_redirects: list[str] = field(default_factory=list)
    # The command is longer than the guard analyses in time (fail closed).
    oversize: bool = False
    # Set when a budget ran out; the analysis is then incomplete and the command is denied.
    over_budget: str | None = None
    usage: dict[str, int] = field(default_factory=lambda: dict.fromkeys(("segments", "tokens", "entries", "bytes", "directory"), 0))
    _segment_keys: set = field(default_factory=set, init=False, repr=False, compare=False)


def _base(token: str) -> str:
    name = token.replace("\\", "/").rsplit("/", 1)[-1].casefold()
    for ext in (".exe", ".cmd", ".bat"):
        if name.endswith(ext):
            return name[: -len(ext)]
    return name


def _strip_comments(command: str) -> str:
    """Drop shell comments (``# ...`` at the start of a word, outside quotes) so an apostrophe in a comment is not
    mistaken for an open quote."""
    out: list[str] = []
    quote: str | None = None
    n = len(command)
    i = 0
    while i < n:
        ch = command[i]
        if quote:
            if ch == "\\" and quote in {'"', "$'"} and i + 1 < n:
                out.append(command[i : i + 2])
                i += 2
                continue
            if ch == quote[-1]:
                quote = None
            out.append(ch)
        elif ch == "\\" and i + 1 < n:
            out.append(command[i : i + 2])
            i += 2
            continue
        elif ch == "'" and command[i - 1 : i] == "$":
            quote = "$'"
            out.append(ch)
        elif ch in "'\"":
            quote = ch
            out.append(ch)
        elif ch == "#" and (i == 0 or command[i - 1] in " \t\n;&|("):
            while i < n and command[i] != "\n":
                i += 1
            continue
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def split_segments(command: str, family: str, *, redirect_aware: bool = True) -> list[str]:
    """Split on ; && || | & and newlines, outside quotes, honouring each shell's escape character.

    ``redirect_aware`` keeps ``>|`` and ``>&`` together; the legacy reading splits at the pipe or ampersand."""
    escape = {"posix": "\\", "powershell": "`", "cmd": "^"}[family]
    quotes = {"'", '"'} if family != "cmd" else {'"'}
    segs: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    i = 0
    while i < len(command):
        ch = command[i]
        if ch == escape and quote != "'" and i + 1 < len(command):
            buf.append(ch + command[i + 1])
            i += 2
            continue
        if quote:
            if ch == quote[-1]:
                quote = None
            buf.append(ch)
        elif redirect_aware and family == "posix" and ch == "'" and buf and buf[-1] == "$":
            quote = "$'"  # ANSI-C quoting: a backslash escapes the next character, even a quote
            buf.append(ch)
        elif ch in quotes:
            quote = ch
            buf.append(ch)
        elif redirect_aware and buf and ((ch == "|" and buf[-1] == ">") or (ch == "&" and buf[-1] in "<>")):
            buf.append(ch)  # '>|', '>&' and '<&' are redirects, not a pipeline or a background marker
        elif ch in ";|&\n":
            segs.append("".join(buf))
            buf = []
            if i + 1 < len(command) and command[i + 1] == ch and ch in "|&":
                i += 1
        else:
            buf.append(ch)
        i += 1
    segs.append("".join(buf))
    return [s.strip() for s in segs if s.strip()]


# A hook that takes too long may be cut off by the host, so a command longer than this is refused instead of analysed.
MAX_ANALYZED_CHARS = 262_144
OVERSIZE_REASON = (
    f"Command is longer than {MAX_ANALYZED_CHARS} characters and cannot be analysed in time; split it into smaller commands."
)
_OP_MARK = "\x01"
_OP_RE = re.compile(r"^(\d*|&|\*)\x01(>>[|!]?|>[|!]?|<>|<)(.*)$")
_TRAILING_DIGITS = re.compile(r"\d*")
_DUP_TARGET = re.compile(r"\d+|-")


def _mark_redirects(segment: str, family: str) -> str:
    """Mark and space out unquoted ``>``, ``>>``, ``>|``, ``>&`` and ``<`` so a glued redirect (``echo x>file``)
    tokenizes like a spaced one. Only operators outside quotes and escapes get the marker, so a quoted or escaped
    ``>`` stays an ordinary argument. ``2>``, ``&>``, ``>&1``, process substitution and ``<<`` here-documents are
    kept as written."""
    segment = segment.replace(_OP_MARK, "\ufffd")
    escape = {"posix": "\\", "powershell": "`", "cmd": "^"}[family]
    segment = segment.replace(escape + "\r\n", "").replace(escape + "\n", "")  # line continuation joins the words
    quotes = {"'", '"'} if family != "cmd" else {'"'}
    out: list[str] = []
    quote: str | None = None
    n = len(segment)
    i = 0
    while i < n:
        ch = segment[i]
        if ch == escape and quote != "'" and i + 1 < n:
            out.append(ch + segment[i + 1])
            i += 2
            continue
        if quote:
            if ch == quote[-1]:
                quote = None
            out.append(ch)
            i += 1
            continue
        if family == "posix" and ch == "'" and out and out[-1][-1:] == "$":
            quote = "$'"
            out.append(ch)
            i += 1
            continue
        if ch in quotes:
            quote = ch
            out.append(ch)
            i += 1
            continue
        nxt = segment[i + 1] if i + 1 < n else ""
        if ch == "<" and nxt in {"<", "("}:
            if out and not out[-1][-1:].isspace():
                out.append(" ")
            while i < n and segment[i] == "<":
                out.append("<")
                i += 1
            continue
        if ch == ">" and nxt == "(":
            out.append(">(")
            i += 2
            continue
        if ch in "<>":
            j = i + 1
            if ch == ">":
                while j < n and segment[j] == ">":
                    j += 1
                if j < n and segment[j] in "|!":
                    j += 1
            elif nxt == ">":
                j += 1  # '<>' opens the file for reading and writing
            tail = "".join(out[-24:])  # a descriptor number or '&' / '*' right before the operator is part of it
            run = _TRAILING_DIGITS.match(tail[::-1]).end()  # read from the end: linear, however long a number is
            numbered = run > 0 and (
                (run < len(tail) and tail[len(tail) - run - 1].isspace()) or (run == len(tail) and len(out) <= 24)
            )
            attached = numbered or tail[-1:] in {"&", "*"}
            if out and not attached and not tail[-1:].isspace():
                out.append(" ")
            out.append(_OP_MARK + segment[i:j])
            if j < n and segment[j] == "&":
                out.append("&")
                j += 1
                dup = _DUP_TARGET.match(segment, j)  # in place: slicing would copy the rest of the text each time
                if dup:  # '>&2' and '<&-' stay together so the number is not read as the next redirect's descriptor
                    out.append(dup.group(0))
                    j = dup.end()
            out.append(" ")
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _windows_tokens(segment: str, family: str) -> list[str]:
    """Quote-aware whitespace split that keeps backslashes (Windows paths) intact."""
    escape = "`" if family == "powershell" else "^"
    quotes = {"'", '"'} if family == "powershell" else {'"'}
    tokens: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    has_token = False
    i = 0
    while i < len(segment):
        ch = segment[i]
        if ch == escape and quote != "'" and i + 1 < len(segment):
            buf.append(segment[i + 1])
            has_token = True
            i += 2
            continue
        if quote:
            if ch == quote:
                quote = None
            else:
                buf.append(ch)
        elif ch in quotes:
            quote = ch
            has_token = True
        elif ch.isspace():
            if has_token:
                tokens.append("".join(buf))
                buf, has_token = [], False
        else:
            buf.append(ch)
            has_token = True
        i += 1
    if has_token:
        tokens.append("".join(buf))
    return tokens


def tokenize(segment: str, family: str) -> list[str]:
    if family == "posix":
        try:
            return shlex.split(segment, posix=True)
        except ValueError:
            return segment.split()
    return _windows_tokens(segment, family)


def _unwrap_once(tokens: list[str]) -> tuple[str, str] | None:
    """If the words start a wrapper that hands a string to another shell, return (family, that string)."""
    if not tokens:
        return None
    head = _base(tokens[0])
    rest = tokens[1:]
    if head in {"powershell", "pwsh"}:
        new = _unwrap_powershell(rest)
        return None if new is None else ("powershell", new)
    if head == "cmd":
        idx = next((i for i, t in enumerate(rest) if t.casefold() in {"/c", "/k"}), None)
        return None if idx is None else ("cmd", " ".join(rest[idx + 1 :]))
    if head in {"bash", "sh", "zsh", "dash"}:
        idx = next((i for i, t in enumerate(rest) if _is_short_flag(t, "c")), None)
        if idx is None or idx + 1 >= len(rest):
            return None
        return "posix", rest[idx + 1]
    return None


def detect_family(tool_name: str, command: str, *, windows_host: bool) -> tuple[str, str]:
    """Return (family, inner_command), unwrapping powershell -Command / cmd /c / bash -c wrappers.

    Only a wrapper that starts the whole command is unwrapped, and words after the wrapper's string are dropped. The
    guard therefore also analyses ``analyze_layers``; this function stays as it is for its other callers.
    """
    family = "powershell" if tool_name.casefold() in {"powershell", "pwsh"} else "posix"
    inner = command
    for _ in range(MAX_WRAPPER_DEPTH):
        tokens = tokenize(inner, family if family != "posix" or not windows_host else "posix")
        step = _unwrap_once(tokens)
        if step is None:
            break
        family, inner = step
    return family, inner


# A wrapper is a command that hands a string to another shell. The guard reads the command as written and the string of
# every wrapper in any segment, to this depth and number of texts; a deeper wrapper is a denial, not unread text.
MAX_WRAPPER_DEPTH = 3
MAX_LAYERS = 16
WRAPPER_DEPTH_REASON = (
    f"Command nests shell wrappers deeper than the guard inspects ({MAX_WRAPPER_DEPTH} levels, {MAX_LAYERS} texts); "
    "split it into smaller commands."
)


def analyze_layers(tool_name: str, command: str, *, windows_host: bool) -> tuple[list[CommandFacts], bool]:
    """Analyse every text a shell would read for ``command``; return the facts of each and whether any was left unread.

    The texts are: what ``detect_family`` returns (always, so nothing analysed before is dropped), the command as written,
    and the string of every wrapper found in any segment of a text already read. Reading stops at ``MAX_WRAPPER_DEPTH``
    levels and ``MAX_LAYERS`` texts; a wrapper beyond that sets the second value, which the guard turns into a denial.
    """
    root_family = "powershell" if tool_name.casefold() in {"powershell", "pwsh"} else "posix"
    done: dict[tuple[str, str], CommandFacts] = {}
    legacy = detect_family(tool_name, command, windows_host=windows_host)
    done[legacy] = analyze(legacy[1], legacy[0])
    unread = False
    queue: list[tuple[str, str, int]] = [(root_family, command, 0)]
    scanned: set[tuple[str, str]] = set()
    while queue:
        family, text, depth = queue.pop(0)
        key = (family, text)
        if key in scanned:
            continue
        scanned.add(key)
        if key not in done:
            if len(done) >= MAX_LAYERS:
                unread = True
                break
            done[key] = analyze(text, family)
        for segment in done[key].segments:
            step = _unwrap_once(segment)
            if step is None:
                continue
            if depth >= MAX_WRAPPER_DEPTH:
                unread = True
            else:
                queue.append((step[0], step[1], depth + 1))
    return list(done.values()), unread


def _unwrap_powershell(args: list[str]) -> str | None:
    for i, tok in enumerate(args):
        low = tok.casefold()
        if low in {"-encodedcommand", "-enc", "-e", "-ec"} and i + 1 < len(args):
            try:
                return base64.b64decode(args[i + 1]).decode("utf-16-le")
            except (ValueError, UnicodeDecodeError):
                return args[i + 1]
        if low in {"-command", "-c"} or (low.startswith("-com") and "-command".startswith(low)):
            return " ".join(args[i + 1 :])
    return None


def _positional(tokens: list[str], family: str) -> list[str]:
    out: list[str] = []
    skip_next = False
    for i, tok in enumerate(tokens):
        if skip_next:
            skip_next = False
            continue
        if family == "powershell" and tok.startswith("-") and len(tok) > 1:
            low = tok.split(":", 1)[0].casefold()
            if ":" not in tok and low not in _PS_SWITCHES and i + 1 < len(tokens):
                skip_next = True
            continue
        if family == "cmd" and re.fullmatch(r"/[A-Za-z?\-]+(:\S*)?", tok):
            continue
        if family == "posix" and tok.startswith("-") and len(tok) > 1:
            continue
        out.append(tok)
    return out


def _ps_param_values(tokens: list[str], names: set[str]) -> list[str]:
    vals: list[str] = []
    for i, tok in enumerate(tokens):
        name, _, inline = tok.partition(":")
        if name.casefold() in names:
            if inline:
                vals.append(inline)
            elif i + 1 < len(tokens):
                vals.append(tokens[i + 1])
    return vals


def _strip_prefixes(tokens: list[str], family: str) -> tuple[list[str], set[str]]:
    """Remove leading env assignments / wrapper commands; also return the variable names assigned."""
    assigned: set[str] = set()
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        m = _POSIX_ASSIGN_RE.match(tok) if family == "posix" else None
        if m:
            assigned.add(m.group(1).upper())
            i += 1
        elif family == "posix" and _base(tok) in _PREFIX_COMMANDS:
            i += 1
        elif family == "powershell" and tok == "&":
            i += 1
        else:
            break
    rest = tokens[i:]
    if family == "posix" and rest and _base(rest[0]) in _POSIX_EXPORTERS:
        for tok in rest[1:]:
            m = _POSIX_ASSIGN_RE.match(tok)
            if m:
                assigned.add(m.group(1).upper())
    return rest, assigned


_CD_COMMANDS = {
    "posix": {"cd", "pushd", "chdir"},
    "powershell": {"cd", "chdir", "pushd", "set-location", "sl", "push-location"},
    "cmd": {"cd", "chdir", "pushd"},
}
_UNKNOWN_DIR_MARKS = ("$", "`", "%", "*", "?", "~")
_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")


def _is_anchored(path: str) -> bool:
    """True for paths that do not depend on the current directory (or cannot be resolved statically)."""
    return path.startswith(("/", "\\", "~", "$")) or _DRIVE_RE.match(path) is not None


def _literal_dir(target: str | None) -> str | None:
    """The directory argument if it is a plain literal path, else None (unknown)."""
    if not target or target == "-" or any(mark in target for mark in _UNKNOWN_DIR_MARKS):
        return None
    return target


def _charge(facts: CommandFacts, key: str, amount: int, limit: int, what: str) -> None:
    """Count ``amount`` against a budget before the item is kept."""
    if facts.usage[key] + amount > limit:
        raise _OverBudget(what, limit)
    facts.usage[key] += amount


def _keep(facts: CommandFacts, size: int) -> None:
    _charge(facts, "entries", 1, MAX_ENTRIES, "retained entries")
    _charge(facts, "bytes", size, MAX_RETAINED_BYTES, "retained bytes")


def _keep_item(facts: CommandFacts, collection: set[str], item: str) -> None:
    if item not in collection:
        _keep(facts, _size(item))
        collection.add(item)


def _track(facts: CommandFacts, directory: str | None) -> str | None:
    """Accept a tracked directory, or stop: an over-long one is never treated as unknown or cut short."""
    if directory is not None:
        if len(directory) > MAX_TRACKED_DIR_CHARS:
            raise _OverBudget("tracked directory characters", MAX_TRACKED_DIR_CHARS)
        facts.usage["directory"] = max(facts.usage["directory"], len(directory))
    return directory


def _apply_cd(current: str | None, target: str | None) -> str | None:
    """New directory after a change from ``current`` (relative to the starting directory; None = unknown)."""
    literal = _literal_dir(target)
    if literal is None:
        return None
    if _is_anchored(literal):
        return literal
    if current is None:
        return None
    return literal if current == "" else current.rstrip("/\\") + "/" + literal


def _cd_target(tokens: list[str], family: str) -> str | None:
    args = tokens[1:]
    if family == "powershell":
        positional = _ps_param_values(args, {"-path", "-literalpath"}) or _positional(args, family)
    else:
        positional = _positional(args, family)
    return positional[0] if positional else None


def _git_dir(facts: CommandFacts, args: list[str], base: str | None) -> str | None:
    """Directory in effect for a git command after its ``-C <dir>`` options."""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-C" and i + 1 < len(args):
            base = _track(facts, _apply_cd(base, args[i + 1]))
            i += 2
        elif a in {"-c", "--git-dir", "--work-tree"}:
            i += 2
        elif a.startswith("-"):
            i += 1
        else:
            break
    return base


def _strip_subshell_parens(tokens: list[str]) -> list[str]:
    if tokens and tokens[0].startswith("(") and not tokens[0].startswith("(("):
        tokens = [tokens[0][1:], *tokens[1:]] if tokens[0][1:] else tokens[1:]
    if tokens and tokens[-1].endswith(")") and "(" not in tokens[-1] and "$" not in tokens[-1]:
        tokens = [*tokens[:-1], tokens[-1][:-1]] if tokens[-1][:-1] else tokens[:-1]
    return tokens


def analyze(command: str, family: str) -> CommandFacts:
    """Read the command twice and keep everything either reading finds.

    The legacy reading splits the text on whitespace and looks for redirect tokens (what every earlier version of the
    guard did). The marker-aware reading understands quotes, escapes and glued operators. Taking the union means
    the second reading can only add findings: whatever the legacy reading blocked stays blocked.
    """
    facts = CommandFacts(family=family, raw=command)
    if len(command) > MAX_ANALYZED_CHARS:
        facts.oversize = True
        return facts
    if family == "posix":
        command = _strip_heredocs(command)
    try:
        _analyze_all(facts, command, family)
    except _OverBudget as over:
        facts.over_budget = str(over)
    facts.path_tokens |= facts.write_targets
    return facts


def _analyze_all(facts: CommandFacts, command: str, family: str) -> None:
    _analyze_pass(facts, command, family, marked=False)
    # The comment-free text lets an apostrophe in a comment pass; the original text covers a '#' that the shell does
    # not treat as a comment (inside ${...}, $((...)) or quotes). Each can only add findings.
    texts = [command]
    if family == "posix":
        stripped = _strip_comments(command)
        if stripped != command:
            texts.insert(0, stripped)
    for index, text in enumerate(texts):
        _analyze_pass(facts, text, family, marked=True, report_unreadable=index == 0)


def _analyze_pass(facts: CommandFacts, command: str, family: str, *, marked: bool, report_unreadable: bool = True) -> None:
    # Directory the shell is in, relative to where the command started. Kept across segments, also out of a
    # subshell, which is the cautious reading. None means it can no longer be resolved.
    shell_dir: str | None = ""

    def add(token: str, base: str | None, write: bool) -> None:
        resolved = token
        if not _is_anchored(token) and base != "":
            if base is None:
                if write:
                    _keep_item(facts, facts.unresolved_writes, token)
            else:
                resolved = base.rstrip("/\\") + "/" + token
        # Judge the path both where the directory change leads and where it does not: the change can be a no-op
        # (the directory is missing, the command runs in a subshell, a pipeline or the background).
        for candidate in {token, resolved}:
            _keep_item(facts, facts.path_tokens, candidate)
            if write:
                _keep_item(facts, facts.write_targets, candidate)

    segments = split_segments(command, family, redirect_aware=marked)
    _charge(facts, "segments", len(segments), MAX_SEGMENTS, "command segments")
    for seg in segments:
        if family == "powershell":
            for rx in (_PS_ASSIGN_RE, _PS_SET_ITEM_RE):
                m = rx.search(seg)
                if m:
                    _keep_item(facts, facts.assignments, next(g for g in m.groups() if g).upper())
        elif family == "cmd":
            m = _CMD_ASSIGN_RE.match(seg)
            if m:
                _keep_item(facts, facts.assignments, m.group(1).upper())
        raw_tokens = tokenize(_mark_redirects(seg, family) if marked else seg, family)
        _charge(facts, "tokens", len(raw_tokens), MAX_TOKENS, "command tokens")
        if family == "posix":
            raw_tokens = _strip_subshell_parens(raw_tokens)
        tokens: list[str] = []
        redirects: list[str] = []
        i = 0
        while i < len(raw_tokens):
            tok = raw_tokens[i]
            if not marked:
                m = _REDIRECT_RE.match(tok)
                if m and tok[0] in "0123456789&*>":
                    target = m.group(1) or (raw_tokens[i + 1] if i + 1 < len(raw_tokens) else "")
                    if not m.group(1):
                        i += 1
                    if target and not target.startswith("&") and target.casefold() not in {"/dev/null", "nul", "$null"}:
                        redirects.append(target)
                    i += 1
                    continue
                tokens.append(tok)
                i += 1
                continue
            m = _OP_RE.match(tok)
            if m:
                _fd, op, glued = m.groups()
                following = raw_tokens[i + 1] if i + 1 < len(raw_tokens) else None
                has_next = following is not None and _OP_MARK not in following
                consumed = 1
                target = ""
                dup = False
                if glued.startswith("&"):
                    rest = glued[1:]
                    if op == "<":
                        dup = True  # '<&3' and '<&-' duplicate or close a descriptor
                        if not rest and has_next:
                            consumed = 2
                    else:
                        if rest:
                            target = rest
                        elif has_next:
                            target, consumed = following, 2
                        dup = bool(re.fullmatch(r"\d+|-", target))  # '>&2' and '>&-' duplicate or close a descriptor
                elif glued:
                    target = glued  # not produced by the marker; kept for safety
                elif has_next:
                    target, consumed = following, 2
                i += consumed
                if dup or (consumed == 2 and not target):
                    continue  # an empty word names no file
                if not target:
                    if report_unreadable:
                        operator = tok.replace(_OP_MARK, "")
                        _keep(facts, _size(operator))
                        facts.unreadable_redirects.append(operator)
                elif op == "<":
                    add(target, shell_dir, False)  # input redirection reads: a path, never a write target
                elif target.casefold() not in {"/dev/null", "nul", "$null"}:
                    redirects.append(target)  # '>', '>>', '>|', '>!' and '<>' write
                continue
            if _OP_MARK in tok:
                # A marker glued to another word (``docs/*>file``, an escaped space before ``>``): not readable.
                if report_unreadable:
                    operator = tok[tok.index(_OP_MARK) :].replace(_OP_MARK, "")
                    _keep(facts, _size(operator))
                    facts.unreadable_redirects.append(operator)
                tok = tok.replace(_OP_MARK, "")
            tokens.append(tok)
            i += 1

        for target in redirects:
            add(target, shell_dir, True)

        tokens, assigned = _strip_prefixes(tokens, family)
        for assignment in sorted(assigned):
            _keep_item(facts, facts.assignments, assignment)
        if not tokens:
            continue
        key = tuple(tokens)
        if key not in facts._segment_keys:
            _keep(facts, sum(map(_size, tokens)))
            facts._segment_keys.add(key)
            facts.segments.append(tokens)  # both readings usually agree; keep one copy
        cmd = _base(tokens[0])
        seg_dir = _git_dir(facts, tokens[1:], shell_dir) if cmd == "git" else shell_dir

        writes = set(_write_targets(tokens, family)) | set(_trace_out_targets(tokens))
        for tok in tokens[1:]:
            if "=" in tok and tok.startswith("-"):
                value = tok.split("=", 1)[1]
            elif family == "powershell" and tok.startswith("-") and ":" in tok:
                value = tok.split(":", 1)[1]
            elif "=" in tok and re.fullmatch(r"[A-Za-z_]+=.+", tok):
                value = tok.split("=", 1)[1]
            elif not tok.startswith("-"):
                value = tok
            else:
                continue
            add(value, seg_dir, value in writes)
        for tok in writes:
            add(tok, seg_dir, True)

        if cmd in _CD_COMMANDS[family]:
            shell_dir = _track(facts, _apply_cd(shell_dir, _cd_target(tokens, family)))
        elif cmd == "popd":
            shell_dir = None


def _trace_out_targets(tokens: list[str]) -> list[str]:
    """Output files of ``sdlc_trace.py export`` (also ``sdlc_hook.py traces export`` and ``-m`` forms): every ``--out``
    value, including the abbreviations argparse accepts (``--o``, ``--ou``) and repeated flags. The result is added to
    the command's own write targets, so any wrapper in front of the script is covered."""
    name = lambda t: t.replace("\\", "/").rsplit("/", 1)[-1].casefold()  # noqa: E731
    for i, tok in enumerate(tokens):
        script = name(tok)
        if script.endswith(("sdlc_trace.py", "sdlc_trace", "sdlc_hook.py", "sdlc_hook")):
            rest = tokens[i + 1 :]
            needed = ("traces", "export") if "sdlc_hook" in script else ("export",)
            break
    else:
        return []
    if not all(word in rest for word in needed):
        return []
    out: list[str] = []
    for j, tok in enumerate(rest):
        flag, eq, value = tok.partition("=")
        if flag.startswith("--o") and "--out".startswith(flag):
            if eq:
                out.append(value)
            elif j + 1 < len(rest):
                out.append(rest[j + 1])
    return [v for v in out if v]


def _write_targets(tokens: list[str], family: str) -> list[str]:
    cmd = _base(tokens[0])
    args = tokens[1:]
    pos = _positional(args, family)
    if family == "powershell":
        if cmd not in _PS_WRITE:
            return []
        params = _ps_param_values(args, _PS_PATH_PARAMS)
        if cmd in _PS_COPY_LIKE:
            dest = _ps_param_values(args, {"-destination"})
            return dest or pos[-1:]
        return params + pos
    if family == "cmd":
        if cmd in _CMD_WRITE_ALL:
            return pos
        if cmd in _CMD_WRITE_LAST:
            return pos[-1:]
        return []
    # POSIX
    if cmd in _POSIX_SKIP_FIRST:
        return pos[1:]
    if cmd in _POSIX_ALL_ARGS:
        return pos
    if cmd in _POSIX_LAST_ARG:
        return pos[-1:]
    if cmd in {"sed", "perl"} and any(a == "-i" or a.startswith("-i") or a == "--in-place" for a in args):
        return pos[1:]
    if cmd == "dd":
        return [a[3:] for a in args if a.startswith("of=")]
    if cmd == "git" and args:
        sub = _git_subcommand(args)
        if sub and sub[0] in _GIT_PATH_SUBCOMMANDS:
            return [a for a in sub[1] if not a.startswith("-") and a != "--"]
    return []


def _git_subcommand(args: list[str]) -> tuple[str, list[str]] | None:
    i = 0
    while i < len(args):
        a = args[i]
        if a in {"-C", "-c", "--git-dir", "--work-tree"}:
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return a.casefold(), args[i + 1 :]
    return None


_TRACE_CLI_MSG = (
    "Agents may only run 'config show', 'hooks list' and 'config set level debug --for <=120m' on the trace CLI; "
    "turning tracing off, persistent changes, unset, tz/retention and hooks enable/disable are human-only"
)


def _flag_value(args: list[str], flag: str) -> str | None:
    for i, tok in enumerate(args):
        if tok == flag and i + 1 < len(args):
            return args[i + 1]
        if tok.startswith(flag + "="):
            return tok.split("=", 1)[1]
    return None


def _trace_cli_reasons(tokens: list[str]) -> list[str]:
    """Limit what an agent may change through scripts/sdlc_trace.py (the CLI also demands a TTY for human-only changes)."""
    rest: list[str] | None = None
    for i, tok in enumerate(tokens):
        name = tok.replace("\\", "/").rsplit("/", 1)[-1].casefold()
        if name.endswith("sdlc_trace.py"):
            rest = tokens[i + 1 :]
            break
        if name.endswith("sdlc_hook.py") and i + 1 < len(tokens) and tokens[i + 1] == "traces":
            rest = tokens[i + 2 :]
            break
    if rest is None:
        return []
    while rest and rest[0].startswith("--dir"):
        rest = rest[1:] if "=" in rest[0] else rest[2:]
    if not rest:
        return []
    if rest[0] == "bind":
        return ["Trace checkout binding must be registered by a human in an interactive terminal."]
    if rest[0] == "config":
        action = rest[1] if len(rest) > 1 else ""
        if action in {"", "show"}:
            return []
        if action == "set":
            key, value = (rest[2] if len(rest) > 2 else ""), (rest[3] if len(rest) > 3 else "")
            ttl = _flag_value(rest[4:], "--for")
            if key == "level" and value.casefold() == "debug" and ttl:
                try:
                    if trace_config.parse_duration_minutes(ttl) <= trace_config.MAX_TTL_MINUTES:
                        return []
                except ValueError:
                    pass
        return [_TRACE_CLI_MSG]
    if rest[0] == "hooks" and len(rest) > 1 and rest[1] in {"enable", "disable"}:
        return [_TRACE_CLI_MSG]
    return []


_ROUTE_CLI_MSG = "Mutating active route via scripts/sdlc_route.py (init/approve/stage/clear) requires a human in an interactive terminal."


def _route_cli_reasons(tokens: list[str]) -> list[str]:
    """Block agents from mutating .sdlc/active-route.json via scripts/sdlc_route.py (only 'show' is allowed)."""
    rest: list[str] | None = None
    for i, tok in enumerate(tokens):
        name = tok.replace("\\", "/").rsplit("/", 1)[-1].casefold()
        if name.endswith("sdlc_route.py"):
            rest = tokens[i + 1 :]
            break
    if rest is None:
        return []
    for tok in rest:
        if tok in {"init", "approve", "stage", "clear"}:
            return [_ROUTE_CLI_MSG]
    return []


def dangerous_command_reasons(
    facts: CommandFacts, env: Mapping[str, str], *, allow_force_with_lease: bool
) -> list[str]:
    reasons: list[str] = []
    for name in sorted(facts.assignments & set(HUMAN_ONLY_OVERRIDES)):
        reasons.append(f"Agents may not set human-only override {name} inline - a human must export it in their own shell.")

    if facts.oversize:
        reasons.append(OVERSIZE_REASON)
    if facts.over_budget:
        reasons.append(facts.over_budget)
    for operator in facts.unreadable_redirects:
        reasons.append(f"Redirect '{operator}' has no target the guard can read; write it as '{operator} <file>'.")

    for tokens in facts.segments:
        head = _base(tokens[0])
        joined = " ".join(tokens)
        reasons.extend(_trace_cli_reasons(tokens))
        reasons.extend(_route_cli_reasons(tokens))
        if head == "git":
            sub = _git_subcommand(tokens[1:])
            if sub:
                name, rest = sub
                low = [t.casefold() for t in rest]
                if name == "push":
                    lease = any(t.startswith("--force-with-lease") or t.startswith("--force-if-includes") for t in low)
                    hard = any(
                        t == "--force" or _is_short_flag(t, "f") or (t.startswith("+") and len(t) > 1)
                        for t in low
                    )
                    if hard or (lease and not allow_force_with_lease):
                        reasons.append("Force push is prohibited by repository guardrails.")
                if "--no-verify" in low or (name == "commit" and any(_is_short_flag(t, "n") for t in low)):
                    reasons.append("Bypassing Git hooks (--no-verify) is prohibited.")
                if name == "config" and "core.hookspath" in low:
                    key_idx = low.index("core.hookspath")
                    if any(t.startswith("--unset") for t in low) or (
                        "--get" not in low and len(low) > key_idx + 1
                    ):
                        reasons.append("Changing core.hooksPath would disable repository hooks.")
        if "deploy" in joined.casefold() and _PROD_RE.search(joined) and not env.get("RELEASE_APPROVAL"):
            reasons.append("Production deploy requires RELEASE_APPROVAL authorization (Gate 3).")
    return list(dict.fromkeys(reasons))
