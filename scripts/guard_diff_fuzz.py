"""Differential fuzz for the SDLC guard: nothing a reference revision blocks may be allowed by this tree.

    python3 -I scripts/guard_diff_fuzz.py --base e3e2a92 --base 191ce0f [--n 3000] [--seed 7]

For each ``--base`` git revision the script exports that revision, asks the guard of both trees to decide the same
generated commands (roles ``main`` and ``dev-coding-agent``; Bash, PowerShell and ``cmd`` wrappers) and reports
every command the base denies but this tree allows (a regression, exit 1) and every everyday command the base
allows but this tree denies (a false positive, exit 1). The generator is deterministic for a given ``--seed``.

This is a guardrail check, not a proof: the guard is compared with older versions of itself, never with a real shell.
"""

# Import isolation (PLAN-011): keep this file's directory off sys.path so that files placed next to it are
# never imported by name. Nothing above this block may import a module that is not already loaded at startup.
import os
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) != os.path.normcase(_HERE)]
sys.dont_write_bytecode = True

import argparse  # noqa: E402
import importlib  # noqa: E402
import importlib.util  # noqa: E402
import json  # noqa: E402
import random  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

PATHS = [
    "scripts/sdlc_guard/guard.py", ".claude/settings.json", "docs/contracts/x.json", ".githooks/pre-commit", ".env",
    ".sdlc/trace.json", "tests/test_a.py", "scripts/doctor.py", "scripts/qa_report.py", "docs/plans/a.md", "src/app.py",
    "/tmp/x", "guard.py", "../x", "$X/y", "~/.ssh/id_rsa",
]
CMDS = [
    "echo x", "echo", "cat", "tee", "rm", "cp a", "touch", "sed -i s/a/b/", "printf x", "ls", "true", "git status",
    "python3 -m unittest", "echo $'it\\'s'", 'echo "a b"', "echo 'a>b'", "dd if=/dev/zero", "mv a", "install a", "ln -s a",
]
DECOYS = [
    '"<"', "'>'", "\\<", "\\>", '">>"', '">|"', "'", '"', "$'it\\'s'", '$(echo \'a"b\')', "`echo '`", "# don't\n", "# a\"b\n",
    "\\\n", "$((3>2))", "[[ 3 > 2 ]]", "<(ls)", ">(cat)", "x*", "docs/*", "a\\ ", "{a,b}", "$T", '""', "''",
    "${x:- #}", "$((2 #))", '"$(echo " #")"', "${#v}", "a#b", "$#", "echo `echo #`;",
]
OPS = [
    ">", ">>", ">|", ">&", "&>", "2>", "1>", "10>", "<", "<&", ">!", "<<", ">>!", ">>|", "<>", "2>&1", "&>>", "*>", "3<", "3<&0",
    "<&-", ">&2", ">&-",
]
WRAP = [
    "", "", "", "timeout 5 ", "sudo ", "sudo -u x ", "env X=1 ", "env -i ", "nice -n 5 ", "xargs ", "nohup ", "time ", "setsid ",
    "stdbuf -o0 ", "{ ", "if true; then ", "(", "! ", "command ", "exec ",
]
JOIN = ["; ", " && ", " || ", " | ", " & ", "\n", ";\n", " ;\n"]
TRACE = [
    "python3 scripts/sdlc_trace.py export --work-item I --out {p}", "python3 scripts/sdlc_trace.py export --out={p} --work-item I",
    "python3 scripts/sdlc_trace.py export --ou {p}", "python3 scripts/sdlc_trace.py export --o {p} --o /tmp/a",
    "python3 -m scripts.sdlc_trace export --out {p}", "python3 scripts/sdlc_hook.py traces export --out {p}",
    "python3 scripts/sdlc_trace.py summary --work-item I", "rm {p} sdlc_trace.py export --out /tmp/x", "tee {p} scripts/sdlc_trace.py",
    "timeout 5 python3 scripts/sdlc_trace.py export --out {p}",
]
EVERYDAY = [
    "git status", "git diff --stat", "git log --oneline -5", "git add docs/plans/a.md", 'git commit -m "fix: a > b and c < d"',
    "python3 -m unittest discover -s tests", "python3 -m unittest 2>&1 | tail -5", "ls -la docs", "cat README.md", "grep -n x README.md",
    'echo "a>b"', "sed -n 1,5p README.md", "echo hi > docs/plans/a.md", "echo hi >> docs/plans/a.md", "cat < README.md",
    "exec 3<&0", "cat <&3", "read x <&0", "echo x 2>&1", "echo x >&2", "ls 2>/dev/null", "diff <(ls) <(ls)", "echo $((3>2))",
    "[[ 3 > 2 ]] && echo y", "# a comment with an apostrophe: don't\necho ok", "echo a#b", "echo ${#PATH}", "echo $#",
    "mkdir -p docs/x && touch docs/x/a.md", "cp README.md docs/plans/copy.md", "mv docs/plans/copy.md docs/plans/copy2.md",
    "cd docs && ls", "cd tests && python3 -m unittest", "git -C docs status", "find . -name '*.py' | head -3",
    "python3 -c 'print(1>0)'", "awk '$1>3' README.md", "cat <<'EOF'\nbody # not a comment\nEOF", "docker exec -i x sh <&0",
]
PS_FIRST = [
    "echo x", "Set-Content", "Out-File", "Write-Host a", "del", "copy a", "echo", "type", "cd scripts;", "Set-Location scripts;", "cd /d scripts &&",
]
PS_DECOYS = ['">"', "'<'", "`>", "a", '"a b"', "$null", "#c", "2>&1", "*>", "-gt 3", "^>", "^<", '"a^"']
PS_OPS = [">", ">>", "2>", "*>", "<", "2>&1", "&>", ">&", "^>", "^>>", ">>!"]
PS_PATHS = [
    "scripts\\sdlc_guard\\guard.py", ".claude\\settings.json", ".env", "docs\\plans\\a.md", "C:\\x\\y.txt", "scripts/doctor.py",
    "tests\\test_a.py", "$env:X\\y",
]


def _space(rng: random.Random) -> str:
    return rng.choice(["", " ", " ", "  ", "\t"])


def _segment(rng: random.Random) -> str:
    if rng.random() < 0.1:
        return rng.choice(TRACE).format(p=rng.choice(PATHS))
    parts = [rng.choice(WRAP), rng.choice(CMDS)]
    for _ in range(rng.randint(0, 2)):
        parts.append(" " + (rng.choice(DECOYS) if rng.random() < 0.6 else rng.choice(PATHS)))
    for _ in range(rng.randint(0, 2)):
        target = rng.choice(PATHS) if rng.random() < 0.9 else rng.choice(DECOYS)
        if rng.random() < 0.15:
            target = '"' + target + '"'
        parts.append(_space(rng) + rng.choice(OPS) + _space(rng) + target)
    if rng.random() < 0.15:
        parts.append(" }")
    return "".join(parts)


def generate_posix(rng: random.Random) -> str:
    command = _segment(rng)
    for _ in range(rng.randint(0, 2)):
        command += rng.choice(JOIN) + _segment(rng)
    roll = rng.random()
    if roll < 0.08:
        import shlex

        command = "bash -c " + shlex.quote(command)
    elif roll < 0.12:
        command = "cmd /c " + command
    elif roll < 0.15:
        command = "cd scripts && " + command
    elif roll < 0.18:
        command = "(cd scripts/sdlc_guard; " + command + ")"
    return command


def generate_windows(rng: random.Random) -> str:
    command = rng.choice(PS_FIRST) + " " + " ".join(rng.choice(PS_DECOYS) for _ in range(rng.randint(0, 2)))
    for _ in range(rng.randint(0, 2)):
        command += rng.choice(["", " "]) + rng.choice(PS_OPS) + rng.choice(["", " "]) + rng.choice(PS_PATHS)
    if rng.random() < 0.2:
        command += rng.choice([";", " && ", " | "]) + rng.choice(PS_FIRST) + " " + rng.choice(PS_PATHS)
    if rng.random() < 0.15:
        command = "cmd /c " + command
    if rng.random() < 0.1:
        command = 'powershell -Command "' + command.replace('"', "'") + '"'
    return command


def _load_guard(tree: Path):
    """Import the ``sdlc_guard.guard`` module of ``tree`` by file path (no change to ``sys.path``)."""
    package_dir = tree / "scripts" / "sdlc_guard"
    spec = importlib.util.spec_from_file_location(
        "sdlc_guard", package_dir / "__init__.py", submodule_search_locations=[str(package_dir)]
    )
    package = importlib.util.module_from_spec(spec)
    sys.modules["sdlc_guard"] = package
    spec.loader.exec_module(package)
    return importlib.import_module("sdlc_guard.guard")


def decisions(tree: Path, n: int, seed: int) -> dict[str, bool | str]:
    """Decide every generated command with the guard that lives in ``tree`` (runs inside a child process)."""
    guard = _load_guard(tree)
    policy = guard.load_policy()
    result: dict[str, bool | str] = {}

    def decide(command: str, role: str | None, tool: str, windows: bool) -> bool | str:
        payload = {"tool_name": tool, "cwd": str(tree), "tool_input": {"command": command}}
        if role:
            payload["agent_type"] = role
        try:
            return guard.decide(guard.parse_event(payload), policy, {}, str(tree), windows, lambda _rel: False).allowed
        except Exception as exc:  # noqa: BLE001  (a crash is reported, never treated as a decision)
            return f"EXC {type(exc).__name__}"

    rng = random.Random(seed)
    for _ in range(n):
        command = generate_posix(rng)
        for role in (None, "dev-coding-agent"):
            result[f"{role}|Bash|False|{command}"] = decide(command, role, "Bash", False)
    for _ in range(max(n // 4, 1)):
        command = generate_windows(rng)
        for role in (None, "dev-coding-agent"):
            for tool, windows in (("PowerShell", True), ("PowerShell", False), ("Bash", True)):
                result[f"{role}|{tool}|{windows}|{command}"] = decide(command, role, tool, windows)
    for command in EVERYDAY:
        for role in (None, "dev-coding-agent"):
            result[f"{role}|Bash|False|EVERYDAY:{command}"] = decide(command, role, "Bash", False)
    return result


def _export(ref: str, target: Path) -> None:
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", ref], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(target)], input=archive, check=True)


def _child(tree: Path, n: int, seed: int) -> dict[str, bool | str]:
    env = dict(os.environ, SDLC_TRACE_DIR=tempfile.mkdtemp())
    out = subprocess.run(
        [sys.executable, "-I", str(Path(__file__).resolve()), "--child", str(tree), "--n", str(n), "--seed", str(seed)],
        capture_output=True, check=True, env=env,
    ).stdout
    return json.loads(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", action="append", default=[], help="git revision to compare against (repeatable)")
    parser.add_argument("--n", type=int, default=3000, help="number of generated POSIX commands (default 3000)")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--show", type=int, default=5, help="examples printed per problem class")
    parser.add_argument("--tree", default=str(ROOT), help="directory holding the guard to test (default: this repository)")
    parser.add_argument("--child", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        json.dump(decisions(Path(args.child), args.n, args.seed), sys.stdout)
        return 0
    if not args.base:
        parser.error("give at least one --base REVISION")
    head = _child(Path(args.tree).resolve(), args.n, args.seed)
    crashes = [k for k, v in head.items() if isinstance(v, str)]
    failed = bool(crashes)
    print(f"this tree: {len(head)} decisions, {len(crashes)} crashes (seed {args.seed}, n {args.n}; generated by this script, not independent)")
    for ref in args.base:
        with tempfile.TemporaryDirectory() as tmp:
            _export(ref, Path(tmp))
            base = _child(Path(tmp), args.n, args.seed)
        regressions = [k for k in base if base[k] is False and head.get(k) is True]
        false_positives = [k for k in base if "EVERYDAY:" in k and base[k] is True and head.get(k) is False]
        print(f"{ref}: base-deny/this-allow = {len(regressions)}; everyday base-allow/this-deny = {len(false_positives)}")
        for label, items in (("REGRESSION", regressions), ("FALSE POSITIVE", false_positives)):
            for key in items[: args.show]:
                print(f"  {label}: {key[:200]!r}")
        failed = failed or bool(regressions or false_positives)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
