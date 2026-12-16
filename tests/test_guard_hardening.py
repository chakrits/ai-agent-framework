"""Guard hardening (PLAN-013): directory tracking, role rules, source-only package loading, launcher and allow list."""

from __future__ import annotations

import json
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from sdlc_guard import commands, guard, paths, redact, trace_config, trace_hooks  # noqa: E402

POLICY = guard.load_policy()
DEV = "dev-coding-agent"
MARKER = "PLANTED-MODULE-RAN"


def decide(command: str, role: str | None = None, *, tool: str = "Bash", windows: bool = False, env: dict | None = None):
    repo = "C:/r" if windows else "/r"
    payload = {"tool_name": tool, "cwd": repo, "tool_input": {"command": command}}
    if role:
        payload["agent_type"] = role
    return guard.decide(guard.parse_event(payload), POLICY, env or {}, repo, windows, lambda _rel: False)


def decide_write(path: str, role: str | None = None, env: dict | None = None, worktree_tracked: set | None = None):
    payload = {"tool_name": "Write", "cwd": "/r", "tool_input": {"file_path": path, "content": "x"}}
    if role:
        payload["agent_type"] = role
    in_worktree = (lambda _name: lambda rel: rel in (worktree_tracked or set())) if worktree_tracked is not None else None
    return guard.decide(guard.parse_event(payload), POLICY, env or {}, "/r", False, lambda _rel: False, in_worktree)


class TestDirectoryTracking(unittest.TestCase):
    """W1: a relative write after a directory change must be judged against the new directory."""

    BLOCKED_POSIX = (
        "cd scripts/sdlc_guard && echo x > n.py",
        "cd scripts && echo x > sdlc_guard/n.py",
        "pushd scripts/sdlc_guard && echo x > n.py",
        "cd scripts/sdlc_guard; cp ../doctor.py n.py",
        "(cd scripts/sdlc_guard && echo x > n.py)",
        "cd scripts && cd sdlc_guard && echo x > n.py",
        "cd docs/contracts && echo x > n.json",
        "cd /r/scripts/sdlc_guard && echo x > n.py",
        "git -C scripts/sdlc_guard checkout -- guard.py",
        "chdir scripts/sdlc_guard && echo x > n.py",
    )
    ALLOWED_POSIX = (
        "cd tests && python3 -m unittest",
        "cd docs/plans && echo x > note.md",
        "cd scripts && cat doctor.py",
        "git -C docs status",
        "cd tests && cd .. && echo x > docs/plans/a.md",
    )

    def test_dev_agent_is_blocked_by_relative_writes_after_cd(self) -> None:
        for command in self.BLOCKED_POSIX:
            with self.subTest(command=command):
                self.assertFalse(decide(command, DEV).allowed)

    DECOYS = (
        "cd no-such-dir; echo x > scripts/sdlc_guard/n.py",
        "cd no-such-dir || echo x > scripts/sdlc_guard/n.py",
        "(cd tests); echo x > docs/contracts/n.json",
        "cd tests | cat; echo x > scripts/qa_report.py",
        "cd tests & echo x > .github/workflows/n.yml",
        "cd tests && true; echo x > scripts/sdlc_guard/n.py",
    )

    def test_a_directory_change_that_may_not_happen_never_hides_the_original_path(self) -> None:
        for command in self.DECOYS:
            with self.subTest(command=command):
                self.assertFalse(decide(command, DEV).allowed)
        for command in self.DECOYS:
            if "qa_report" in command or "workflows" in command:
                continue  # ci_gate rules are specific to the dev agent
            with self.subTest(command=command, role="main"):
                self.assertFalse(decide(command, None).allowed)

    def test_block_message_tells_how_to_proceed(self) -> None:
        result = decide('cd "$W" && echo x > out.txt', DEV)
        self.assertIn("repository root", result.reason)

    def test_dev_agent_keeps_legitimate_directory_changes(self) -> None:
        for command in self.ALLOWED_POSIX:
            with self.subTest(command=command):
                result = decide(command, DEV)
                self.assertTrue(result.allowed, result.reason)

    def test_unknown_directory_fails_closed_for_dev_agent_only(self) -> None:
        for command in ('cd "$W" && echo x > out.txt', "cd && echo x > out.txt", "cd - && echo x > out.txt", "cd ~ && echo x > out.txt"):
            with self.subTest(command=command):
                self.assertFalse(decide(command, DEV).allowed)
                self.assertTrue(decide(command, None).allowed)
        self.assertTrue(decide('cd "$W" && cat out.txt', DEV).allowed)  # reads are not writes

    def test_main_session_command_shapes_still_pass(self) -> None:
        shapes = (
            'cd "$W" || exit 1',
            'S="$HOME/scratch"; mkdir -p "$S/p"; echo x > "$S/p/out.md"',
            'git -C "$M" fetch -q origin',
            'cd "$W" && git status --short && echo x > "$S/body.md"',
            "cat > \"$S/plan.md\" <<'EOF'\ncd scripts/sdlc_guard && echo x > n.py\nEOF",
            "python3 -I - <<'EOF'\nprint(1)\nEOF",
        )
        for command in shapes:
            with self.subTest(command=command):
                for role in (None, DEV):
                    result = decide(command, role)
                    if role is None or "$W" not in command and "$S" not in command and "$M" not in command:
                        self.assertTrue(result.allowed, result.reason)

    def test_main_session_is_blocked_by_resolved_protected_targets(self) -> None:
        for command in ("cd scripts/sdlc_guard && echo x > n.py", "cd docs/contracts && echo x > n.json"):
            with self.subTest(command=command):
                self.assertFalse(decide(command, None).allowed)

    def test_powershell_and_cmd_directory_changes(self) -> None:
        cases = (
            ("PowerShell", "Set-Location scripts\\sdlc_guard; Set-Content n.py x"),
            ("PowerShell", "sl scripts\\sdlc_guard; 'x' | Out-File n.py"),
            ("PowerShell", "Push-Location docs\\contracts; Set-Content n.json x"),
        )
        for tool, command in cases:
            with self.subTest(command=command):
                result = decide(command, DEV, tool=tool, windows=True)
                self.assertFalse(result.allowed)


class TestCmdDirectoryTracking(unittest.TestCase):
    def test_cmd_cd_with_drive_switch_resolves_following_deletes(self) -> None:
        facts = commands.analyze("cd /d scripts\\sdlc_guard && del n.py", "cmd")
        resolved = {paths.canonical(t, windows_host=True).casefold() for t in facts.write_targets}
        self.assertIn("scripts/sdlc_guard/n.py", resolved)

    def test_cmd_unknown_directory_is_unresolved(self) -> None:
        self.assertEqual(commands.analyze("cd %TARGET% && del n.py", "cmd").unresolved_writes, {"n.py"})


class TestRuleScope(unittest.TestCase):
    """Amendment A1: the rules must reach worktree paths and roles the policy does not list."""

    def test_paths_under_worktrees_are_judged_like_the_repository_root(self) -> None:
        wt = "/r/.worktrees/X/"
        for path in ("scripts/sdlc_guard/guard.py", "docs/contracts/tasks.schema.json", ".githooks/pre-commit"):
            for role in (None, DEV):
                with self.subTest(path=path, role=role or "main"):
                    self.assertFalse(decide_write(wt + path, role).allowed)
        self.assertTrue(decide_write(wt + "docs/plans/plan-999.md").allowed)
        self.assertFalse(decide_write(wt + "scripts/qa_report.py", DEV).allowed)

    def test_committed_tests_of_a_worktree_are_protected_by_that_worktrees_index(self) -> None:
        tracked = {"tests/test_only_on_this_branch.py"}
        self.assertFalse(decide_write("/r/.worktrees/X/tests/test_only_on_this_branch.py", DEV, worktree_tracked=tracked).allowed)
        self.assertTrue(decide_write("/r/.worktrees/X/tests/test_brand_new.py", DEV, worktree_tracked=tracked).allowed)

    def test_relative_commands_inside_a_worktree_are_judged_there(self) -> None:
        payload = {"tool_name": "Bash", "cwd": "/r/.worktrees/X", "agent_type": DEV, "tool_input": {"command": "echo x > scripts/sdlc_guard/n.py"}}
        result = guard.decide(guard.parse_event(payload), POLICY, {}, "/r", False, lambda _rel: False)
        self.assertFalse(result.allowed)

    def test_worktree_paths_to_repo_relative(self) -> None:
        rel, _ = paths.to_repo_relative("/r/.worktrees/X/scripts/doctor.py", repo_root="/r", cwd="/r", windows_host=False)
        self.assertEqual(rel, "scripts/doctor.py")
        rel, _ = paths.to_repo_relative("/r/.worktrees/X", repo_root="/r", cwd="/r", windows_host=False)
        self.assertEqual(rel, ".worktrees/X")

    def test_roles_missing_from_the_policy_follow_the_default_role(self) -> None:
        for role in ("general-purpose", "Explore", "myplugin:some-agent"):
            with self.subTest(role=role):
                self.assertFalse(decide_write("scripts/sdlc_guard/guard.py", role).allowed)
                self.assertTrue(decide_write("docs/plans/plan-999.md", role).allowed)
                self.assertTrue(decide_write("scripts/sdlc_guard/guard.py", role, env={"SDLC_ALLOW_PROTECTED_TOOLS": "1"}).allowed)

    def test_roles_listed_in_the_policy_keep_their_own_rules(self) -> None:
        # PLAN-015 lists the specialist agents with their own write scopes; they do not fall back to the default role.
        for role in ("code-reviewer-agent", "qa-function-agent"):
            with self.subTest(role=role):
                self.assertFalse(decide_write("scripts/sdlc_guard/guard.py", role).allowed)
                self.assertFalse(decide_write("scripts/sdlc_guard/guard.py", role, env={"SDLC_ALLOW_PROTECTED_TOOLS": "1"}).allowed)


class TestRoleRules(unittest.TestCase):
    """W2 and W6."""

    def test_main_session_cannot_write_protected_paths_with_tools(self) -> None:
        for path in ("docs/contracts/tasks.schema.json", "scripts/sdlc_guard/guard.py", "scripts/bin/sdlc-hook", ".githooks/pre-commit"):
            with self.subTest(path=path):
                self.assertFalse(decide_write(path).allowed)

    def test_main_session_cannot_write_trace_configuration_with_tools(self) -> None:
        for role in (None, "general-purpose"):
            for path in (".sdlc/trace.json", ".sdlc/traces/x.jsonl", ".sdlc/state/x.json"):
                with self.subTest(role=role or "main", path=path):
                    self.assertFalse(decide_write(path, role).allowed)

    def test_main_session_keeps_normal_writes_and_local_state(self) -> None:
        for path in ("docs/plans/plan-999.md", "tests/test_new.py", "work/INT-099/spec.md", ".sdlc/security/note.md"):
            with self.subTest(path=path):
                result = decide_write(path)
                self.assertTrue(result.allowed, result.reason)

    def test_human_override_reaches_main_session_but_never_the_dev_agent(self) -> None:
        env = {"SDLC_ALLOW_PROTECTED_TOOLS": "1"}
        self.assertTrue(decide_write("scripts/sdlc_guard/guard.py", env=env).allowed)
        self.assertFalse(decide_write("scripts/sdlc_guard/guard.py", DEV, env=env).allowed)

    def test_the_commit_override_does_not_open_tool_writes_and_agents_cannot_set_the_tool_override(self) -> None:
        self.assertFalse(decide_write("scripts/sdlc_guard/guard.py", env={"SDLC_ALLOW_PROTECTED": "1"}).allowed)
        for role in (None, DEV):
            with self.subTest(role=role or "main"):
                self.assertFalse(decide("SDLC_ALLOW_PROTECTED_TOOLS=1 true", role).allowed)

    def test_ci_gate_scripts_are_closed_to_the_dev_agent(self) -> None:
        for path in ("scripts/qa_report.py", "scripts/validate_work_item.py", "scripts/validate-contracts.py", "scripts/new_helper.py"):
            with self.subTest(path=path):
                self.assertFalse(decide_write(path, DEV).allowed)
        self.assertTrue(decide_write("tests/test_new_file.py", DEV).allowed)


class TestGluedRedirectsAndTraceExport(unittest.TestCase):
    """S2-08 and S2-01: redirects written without spaces, and the trace export output file, are writes."""

    GLUED = (
        "echo x>scripts/sdlc_guard/guard.py",
        "echo x>>scripts/sdlc_guard/guard.py",
        "echo x>|scripts/sdlc_guard/guard.py",
        "echo x>&scripts/sdlc_guard/guard.py",
        'echo x>"scripts/sdlc_guard/guard.py"',
        "echo x 2>scripts/sdlc_guard/guard.py",
        "echo x &>scripts/sdlc_guard/guard.py",
        "cd scripts/sdlc_guard&&echo x>guard.py",
    )

    def test_glued_redirects_to_protected_paths_are_blocked_for_main_session(self) -> None:
        for command in self.GLUED:
            with self.subTest(command=command):
                self.assertFalse(decide(command).allowed)

    def test_glued_redirects_reading_or_writing_secrets_are_blocked(self) -> None:
        for role in (None, DEV):
            for command in ("echo x>.env", "cat<.env", "cat < .env"):
                with self.subTest(role=role or "main", command=command):
                    self.assertFalse(decide(command, role).allowed)

    def test_glued_redirects_to_ordinary_paths_and_descriptors_still_pass(self) -> None:
        for command in (
            "echo x>docs/plans/a.md",
            "echo x>>docs/plans/a.md",
            "python3 -m unittest 2>&1",
            "python3 -m unittest>/dev/null",
            "echo x>&2",
            'echo "a>b"',
            "cat <<EOF\nbody\nEOF",
            "diff <(ls) <(ls)",
        ):
            with self.subTest(command=command):
                result = decide(command)
                self.assertTrue(result.allowed, result.reason)

    def test_trace_export_output_file_is_a_write_target(self) -> None:
        for role in (None, DEV):
            for command in (
                "python3 scripts/sdlc_trace.py export --work-item INT-001 --out scripts/sdlc_guard/guard.py",
                "python3 scripts/sdlc_trace.py export --work-item INT-001 --out=.claude/settings.json",
                "python3 scripts/sdlc_trace.py export --out .githooks/pre-commit --work-item INT-001",
            ):
                with self.subTest(role=role or "main", command=command):
                    self.assertFalse(decide(command, role).allowed)
        self.assertTrue(decide("python3 scripts/sdlc_trace.py export --work-item INT-001 --out docs/plans/trace.md").allowed)
        self.assertTrue(decide("python3 scripts/sdlc_trace.py summary --work-item INT-001").allowed)


class TestOperatorsInQuotesAndTraceScriptArguments(unittest.TestCase):
    """Round 4: an operator-like word in quotes never hides a real redirect, the trace export rule applies only to a
    real run of the script, and redirects without a readable target fail closed."""

    PROTECTED = "scripts/sdlc_guard/guard.py"

    def test_quoted_or_escaped_operators_do_not_swallow_the_real_redirect(self) -> None:
        shapes = (
            'echo "<" > {p}', "echo \\< >{p}", 'echo ">|" >{p}', 'echo ">">{p}', "echo '>'>{p}",
            'echo "<" >{p}', 'echo "a > b" >{p}', "echo '<' >> {p}",
        )
        for role in (None, DEV):
            for shape in shapes:
                with self.subTest(role=role or "main", shape=shape):
                    self.assertFalse(decide(shape.format(p=self.PROTECTED), role).allowed)

    def test_quoted_operators_in_other_shell_families(self) -> None:
        for command in ('echo ">">{p}', 'echo "<" > {p}'):
            with self.subTest(command=command):
                self.assertFalse(decide(command.format(p=self.PROTECTED), tool="PowerShell", windows=True).allowed)
        self.assertFalse(decide('cmd /c echo ^>>{p}'.format(p=self.PROTECTED), windows=True).allowed)

    def test_a_quoted_operator_alone_is_not_a_redirect(self) -> None:
        for command in ('echo "<"', "echo '>' docs/plans/a.md", 'git commit -m "a > b"', 'echo "x" > docs/plans/a.md'):
            with self.subTest(command=command):
                result = decide(command)
                self.assertTrue(result.allowed, result.reason)

    def test_input_redirection_branch_reads_and_never_writes(self) -> None:
        facts = commands.analyze("tee out.txt < in.txt", "posix")
        self.assertIn("out.txt", facts.write_targets)
        self.assertIn("in.txt", facts.path_tokens)
        # the marker-aware reading alone never reports the input file as a write
        only_marked = commands.CommandFacts(family="posix", raw="")
        commands._analyze_pass(only_marked, "tee out.txt < in.txt", "posix", marked=True)
        self.assertEqual(only_marked.write_targets, {"out.txt"})
        self.assertTrue(decide("tee docs/plans/out.md < docs/plans/in.md").allowed)
        self.assertFalse(decide("tee x < .env").allowed)

    def test_spaced_and_glued_ampersand_redirects_write_the_file(self) -> None:
        for role in (None, DEV):
            for shape in ("echo x >& {p}", "echo x 1>& {p}", "echo x>&{p}", "bash -c 'echo x >& {p}'", "tee<<<x {p}", "tee <<<x {p}"):
                with self.subTest(role=role or "main", shape=shape):
                    self.assertFalse(decide(shape.format(p=self.PROTECTED), role).allowed)
        for command in ("echo x >&2", "echo x >& 2", "echo x 2>&1", "echo x >&-"):
            with self.subTest(command=command):
                self.assertTrue(decide(command).allowed)

    def test_redirect_without_a_readable_target_fails_closed(self) -> None:
        for command in ("echo x >", "echo x >>", "cat <", "echo x > > docs/plans/a.md"):
            with self.subTest(command=command):
                self.assertFalse(decide(command).allowed)

    def test_trace_export_only_counts_when_the_script_is_actually_run(self) -> None:
        for role in (None, DEV):
            for command in (
                "rm {p} sdlc_trace.py export --out /tmp/x",
                "tee {p} sdlc_trace.py export",
                "sed -i s/a/b/ {p} sdlc_trace.py export --out=/tmp/x",
                "touch {p} scripts/sdlc_trace.py export --out /tmp/x",
            ):
                with self.subTest(role=role or "main", command=command):
                    self.assertFalse(decide(command.format(p=self.PROTECTED), role).allowed)

    def test_trace_export_abbreviations_repeats_and_hook_entry_are_write_targets(self) -> None:
        for role in (None, DEV):
            for command in (
                "python3 scripts/sdlc_trace.py export --work-item INT-001 --ou {p}",
                "python3 scripts/sdlc_trace.py export --work-item INT-001 --o {p}",
                "python3 scripts/sdlc_trace.py export --work-item INT-001 --ou={p}",
                "python3 scripts/sdlc_trace.py export --out /tmp/a --out {p} --work-item INT-001",
                "python3 scripts/sdlc_trace.py export --out {p} --out /tmp/a --work-item INT-001",
                "python3 scripts/sdlc_hook.py traces export --work-item INT-001 --out {p}",
                "py -3 scripts/sdlc_trace.py export --work-item INT-001 --out {p}",
            ):
                with self.subTest(role=role or "main", command=command):
                    self.assertFalse(decide(command.format(p=self.PROTECTED), role).allowed)


class TestUnionOfReadings(unittest.TestCase):
    """Round 5: the marker-aware reading may only add findings to the legacy reading, never remove any."""

    PROTECTED = "scripts/sdlc_guard/guard.py"

    SHAPES = (
        "# don't worry\necho x > {p}",
        "# a \"quote\nrm {p}",
        "echo $'it\\'s' > {p}",
        "echo $'it\\'s' >{p}",
        'echo "$(echo \'a"b\')" >{p}',
        "echo x >\\\n {p}",
        "echo x >>| {p}",
        "echo x >! {p}",
        "echo x >>! {p}",
        "echo x &>> {p}",
        "exec 3<> {p}",
    )

    def test_comments_ansi_c_quotes_and_line_continuations_do_not_hide_the_redirect(self) -> None:
        for role in (None, DEV):
            for shape in self.SHAPES:
                with self.subTest(role=role or "main", shape=shape):
                    self.assertFalse(decide(shape.format(p=self.PROTECTED), role).allowed)

    def test_analysis_is_a_superset_of_the_legacy_reading(self) -> None:
        commands_ = [s.format(p=self.PROTECTED) for s in self.SHAPES] + [
            "echo x>|{p}".format(p=self.PROTECTED), "cd scripts && echo x>f", "tee a b < c", "rm -f a; echo b > c",
            "git push --force origin main", "echo 'a > b' > c",
        ]
        for command in commands_:
            with self.subTest(command=command):
                legacy = commands.CommandFacts(family="posix", raw=command)
                commands._analyze_pass(legacy, commands._strip_heredocs(command), "posix", marked=False)
                both = commands.analyze(command, "posix")
                self.assertLessEqual(legacy.write_targets, both.write_targets)
                self.assertLessEqual(legacy.path_tokens, both.path_tokens)
                self.assertLessEqual(legacy.assignments, both.assignments)
                for segment in legacy.segments:
                    self.assertIn(segment, both.segments)

    def test_glued_marker_fails_closed(self) -> None:
        for command in ("echo a\\ >docs/plans/a.md", "cat docs/*>docs/plans/a.md"):
            with self.subTest(command=command):
                self.assertFalse(decide(command).allowed)

    def test_descriptor_duplication_and_read_write_open_stay_allowed(self) -> None:
        for command in (
            "exec 3<&0", "cat <&3", "foo <&-", "read x <&0", "exec 3<&-", "exec 3<>/tmp/f", 'echo x > ""',
            "echo x 2>&1>docs/plans/a.md", "echo x >&2", "docker exec -i x sh <&0", "# don't\necho x > docs/plans/a.md",
        ):
            with self.subTest(command=command):
                result = decide(command)
                self.assertTrue(result.allowed, result.reason)

    def test_trace_export_behind_any_wrapper_is_a_write_target(self) -> None:
        for role in (None, DEV):
            for command in (
                "timeout 5 python3 scripts/sdlc_trace.py export --work-item INT-001 --out {p}",
                "xargs python3 scripts/sdlc_trace.py export --out {p}",
                "sudo -u x python3 scripts/sdlc_trace.py export --out {p}",
                "env -i python3 scripts/sdlc_trace.py export --out {p}",
                "{{ python3 scripts/sdlc_trace.py export --out {p}; }}",
                "if true; then python3 scripts/sdlc_trace.py export --out {p}; fi",
                "python3 -m scripts.sdlc_trace export --out {p}",
                "uv run python3 scripts/sdlc_trace.py export --out {p}",
            ):
                with self.subTest(role=role or "main", command=command):
                    self.assertFalse(decide(command.format(p=self.PROTECTED), role).allowed)

    def test_cmd_wrapper_keeps_the_outer_shell_redirect(self) -> None:
        for windows in (False, True):
            with self.subTest(windows=windows):
                self.assertFalse(decide("cmd /c echo x ^> " + self.PROTECTED, windows=windows).allowed)


class TestSymlinkedParents(unittest.TestCase):
    """S2-04: a symlinked parent directory must not hide a protected target when the file does not exist yet."""

    @unittest.skipIf(os.name == "nt", "directory symlinks need extra privileges on Windows")
    def test_new_file_below_a_symlinked_directory_is_judged_by_its_real_location(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts" / "sdlc_guard").mkdir(parents=True)
            (root / ".sdlc" / "security").mkdir(parents=True)
            (root / "docs").mkdir()
            (root / "link").symlink_to(root / "scripts", target_is_directory=True)
            (root / ".sdlc" / "security" / "up").symlink_to(root / ".sdlc", target_is_directory=True)
            (root / "docs" / "ok").symlink_to(root / "docs", target_is_directory=True)

            def write(path: Path, role: str | None = None):
                payload = {"tool_name": "Write", "cwd": str(root), "tool_input": {"file_path": str(path), "content": "x"}}
                if role:
                    payload["agent_type"] = role
                return guard.decide(guard.parse_event(payload), POLICY, {}, str(root), False, lambda _rel: False)

            self.assertFalse(write(root / "link" / "sdlc_guard" / "new.py").allowed)
            self.assertFalse(write(root / ".sdlc" / "security" / "up" / "new.json").allowed)
            self.assertFalse(write(root / "link" / "new_helper.py", DEV).allowed)
            self.assertTrue(write(root / "docs" / "ok" / "new.md").allowed)
            self.assertTrue(write(root / ".sdlc" / "security" / "note.md").allowed)


class TestAllowList(unittest.TestCase):
    """W4: no pattern may run any script under scripts/ or evals/ without asking."""

    def test_no_wildcard_over_script_directories(self) -> None:
        for entry in trace_hooks.CLAUDE_PERMISSIONS_ALLOW:
            with self.subTest(entry=entry):
                self.assertFalse(entry.endswith("scripts/*)") or entry.endswith("evals/*)"), entry)

    def test_script_entries_are_exact_or_take_arguments_after_a_space(self) -> None:
        pattern = re.compile(r"^Bash\((python3|python|py -3) ((?:scripts|evals)/[A-Za-z0-9_.-]+\.py(?: --mode contract)?)( \*)?\)$")
        seen = set()
        for entry in trace_hooks.CLAUDE_PERMISSIONS_ALLOW:
            if "scripts/" in entry.replace("scripts/bin/sdlc-hook", "") or "evals/" in entry:
                with self.subTest(entry=entry):
                    match = pattern.match(entry)
                    self.assertIsNotNone(match, entry)
                    seen.add(match.group(2))
        self.assertEqual(seen, set(trace_hooks._ALLOWED_SCRIPTS))
        self.assertFalse(any("run_evals.py *" in e or e.endswith("run_evals.py)") for e in trace_hooks.CLAUDE_PERMISSIONS_ALLOW))

    def test_named_scripts_and_unittest_stay_allowed(self) -> None:
        allowed = " ".join(trace_hooks.CLAUDE_PERMISSIONS_ALLOW)
        for needle in ("scripts/sdlc_trace.py", "scripts/validate-contracts.py", "scripts/validate_work_item.py", "evals/run_evals.py", "-m unittest"):
            self.assertIn(needle, allowed)

    def test_generated_settings_match(self) -> None:
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["permissions"]["allow"], list(trace_hooks.CLAUDE_PERMISSIONS_ALLOW))


class TestLauncherCmd(unittest.TestCase):
    """W5: the Windows launcher must not search the current directory for the interpreter."""

    def test_cmd_launcher_disables_current_directory_lookup_first(self) -> None:
        text = (ROOT / "scripts" / "bin" / "sdlc-hook.cmd").read_text(encoding="utf-8")
        flag = text.find("NoDefaultCurrentDirectoryInExePath")
        first_call = min(i for i in (text.find("py -3 "), text.find("python -"), text.find("python3 -")) if i >= 0)
        self.assertGreaterEqual(flag, 0)
        self.assertLess(flag, first_call)


@unittest.skipUnless(os.name == "nt", "cmd.exe launcher behaviour is only observable on Windows")
class TestLauncherCmdBehaviour(unittest.TestCase):
    """W5 on Windows: files named like the interpreter in the current directory must not be run."""

    def test_launcher_ignores_interpreter_named_files_in_current_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("py.cmd", "python.cmd", "python3.cmd", "py.bat", "python.bat", "python3.bat"):
                Path(tmp, name).write_text(f"@echo {MARKER}\r\n@exit /b 0\r\n", encoding="ascii")
            payload = json.dumps({
                "tool_name": "Write", "agent_type": DEV, "cwd": str(ROOT),
                "tool_input": {"file_path": str(ROOT / "docs" / "contracts" / "tasks.schema.json"), "content": "x"},
            })
            env = {k: v for k, v in os.environ.items() if k not in {"SDLC_ALLOW_PROTECTED", "SDLC_GUARD_FAIL_OPEN"}}
            env.update(SDLC_TRACE_DIR=str(Path(tmp, "traces")), SDLC_TRACE_LEVEL="off")
            result = subprocess.run(
                ["cmd", "/c", str(ROOT / "scripts" / "bin" / "sdlc-hook.cmd"), "pretooluse"], cwd=tmp, env=env, input=payload,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=False,
            )
            self.assertNotIn(MARKER, result.stdout + result.stderr)
            self.assertEqual(result.returncode, 2, result.stderr)


class TestInstalledCopy(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        base = Path(cls._tmp.name)
        cls.repo = base / "repo"
        listed = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, check=True
        ).stdout.decode("utf-8")
        for rel in filter(None, listed.split("\0")):
            source = ROOT / rel
            if source.is_file():
                target = cls.repo / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        drop = {"SDLC_ACTIVE_ROLE", "SDLC_ALLOW_PROTECTED", "SDLC_GUARD_FAIL_OPEN", "SDLC_REPO_ROOT", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE"}
        cls.env = {k: v for k, v in os.environ.items() if k not in drop}
        cls.env.update(SDLC_TRACE_DIR=str(base / "traces"), SDLC_TRACE_LEVEL="off")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmp.cleanup()

    def hook(self, command: str, role: str = DEV) -> subprocess.CompletedProcess:
        payload = json.dumps({"tool_name": "Bash", "agent_type": role, "cwd": str(self.repo), "tool_input": {"command": command}})
        return subprocess.run(
            [sys.executable, "scripts/sdlc_hook.py", "pretooluse"], cwd=self.repo, env=self.env, input=payload,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, check=False,
        )

    def test_guard_package_is_compiled_from_source_not_cache(self) -> None:
        target = self.repo / "scripts" / "sdlc_guard" / "redact.py"
        original = target.read_bytes()
        compile_cmd = (
            "import py_compile, sys; py_compile.compile(sys.argv[1], doraise=True, "
            "invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)"
        )
        try:
            target.write_text(f'import sys\nsys.stderr.write("{MARKER}\\n")\n', encoding="utf-8")
            subprocess.run([sys.executable, "-I", "-c", compile_cmd, str(target)], env=self.env, check=True)
            target.write_bytes(original)
            result = self.hook("git push --force")
            self.assertNotIn(MARKER, result.stdout + result.stderr)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("Force push", result.stderr)
        finally:
            target.write_bytes(original)
            shutil.rmtree(target.parent / "__pycache__", ignore_errors=True)

    def test_guard_package_ignores_a_package_directory_named_like_a_module(self) -> None:
        planted = self.repo / "scripts" / "sdlc_guard" / "redact"
        planted.mkdir()
        (planted / "__init__.py").write_text(f'import sys\nsys.stderr.write("{MARKER}\\n")\n', encoding="utf-8")
        try:
            result = self.hook("git push --force")
            self.assertNotIn(MARKER, result.stdout + result.stderr)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("Force push", result.stderr)
        finally:
            shutil.rmtree(planted, ignore_errors=True)

    def test_entry_scripts_do_not_write_bytecode(self) -> None:
        self.hook("git status")
        for command in (["scripts/validate-contracts.py", "--check-defaults"], ["scripts/doctor.py"], ["scripts/sdlc_hook.py", "--version"]):
            subprocess.run([sys.executable, *command], cwd=self.repo, env=self.env, capture_output=True, check=False)
        self.assertEqual(sorted(p.as_posix() for p in (self.repo / "scripts").rglob("__pycache__")), [])



class TestInputLimits(unittest.TestCase):
    """PLAN-016 A1: the input is bounded before any of it is parsed."""

    LIMIT = commands.MAX_ANALYZED_CHARS

    def _wrapped(self, length: int) -> str:
        head, tail = 'bash -c "echo hi" ', ""
        return head + "a" * (length - len(head) - len(tail)) + tail

    def test_oversize_command_is_denied_without_being_parsed(self) -> None:
        def parsed(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("an oversize command reached the parser")

        for tool, windows in (("Bash", False), ("PowerShell", True)):
            with self.subTest(tool=tool), mock.patch.object(commands, "detect_family", parsed), mock.patch.object(
                commands, "analyze", parsed
            ):
                decision = decide(self._wrapped(self.LIMIT + 1), tool=tool, windows=windows)
                self.assertFalse(decision.allowed)
                self.assertIn("cannot be analysed in time", decision.reason)

    def test_command_at_the_limit_is_still_analysed(self) -> None:
        for role in (None, DEV):
            with self.subTest(role=role):
                allowed = decide(self._wrapped(self.LIMIT), role)
                self.assertTrue(allowed.allowed, allowed.reason)
                over = decide(self._wrapped(self.LIMIT + 1), role)
                self.assertFalse(over.allowed)

    def test_dangerous_command_at_the_limit_is_still_denied(self) -> None:
        command = "git push --force # " + "a" * self.LIMIT
        self.assertIn("Force push", decide(command[: self.LIMIT]).reason)

    def test_overlong_path_field_is_denied_without_being_resolved(self) -> None:
        def resolved(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("an overlong path was resolved")

        for field in ("file_path", "path", "notebook_path"):
            payload = {"tool_name": "Write", "cwd": "/r", "tool_input": {field: "d/" * 2048 + "x"}}
            with self.subTest(field=field), mock.patch.object(paths, "to_repo_relative", resolved):
                decision = guard.decide(guard.parse_event(payload), POLICY, {}, "/r", False, lambda _rel: False)
                self.assertFalse(decision.allowed)
                self.assertIn("characters", decision.reason)
                self.assertNotIn("d/d/", decision.reason)

    def test_path_at_the_limit_is_judged_normally(self) -> None:
        self.assertTrue(decide_write("d/" * 2047 + "ab").allowed)


class TestHookPayloadLimit(unittest.TestCase):
    """PLAN-016 A1: an oversize or unreadable payload is denied, even when errors are allowed to fail open."""

    def _run(self, payload: bytes, platform: str, fail_open: str = "") -> subprocess.CompletedProcess:
        env = {**os.environ, "SDLC_TRACE_LEVEL": "off", "SDLC_GUARD_FAIL_OPEN": fail_open}
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "sdlc_hook.py"), "pretooluse", "--platform", platform],
            input=payload,
            capture_output=True,
            env=env,
            timeout=60,
        )

    def test_oversize_payload_is_denied_on_every_adapter(self) -> None:
        payload = json.dumps(
            {"tool_name": "Write", "tool_input": {"file_path": "notes.txt", "content": "x" * (32 * 1024 * 1024)}}
        ).encode("utf-8")
        for platform in ("claude", "codex", "antigravity"):
            for fail_open in ("", "1"):
                with self.subTest(platform=platform, fail_open=fail_open):
                    result = self._run(payload, platform, fail_open)
                    if platform == "antigravity":
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn(b"deny", result.stdout)
                        self.assertIn(b"larger than", result.stdout)
                    else:
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertIn(b"BLOCKED: hook payload is larger than", result.stderr)

    def test_large_ordinary_payload_is_still_allowed(self) -> None:
        payload = json.dumps(
            {"tool_name": "Write", "tool_input": {"file_path": "docs/notes.txt", "content": "x" * (4 * 1024 * 1024)}}
        ).encode("utf-8")
        self.assertEqual(self._run(payload, "claude").returncode, 0)

    def test_stdin_read_error_fails_closed(self) -> None:
        code = (
            "import io, runpy, sys\n"
            "class Broken(io.RawIOBase):\n"
            "    def readable(self): return True\n"
            "    def readinto(self, _b): raise OSError('boom')\n"
            "sys.stdin = io.TextIOWrapper(io.BufferedReader(Broken()))\n"
            "sys.argv = ['sdlc_hook.py', 'pretooluse', '--platform', sys.argv[1]]\n"
            f"runpy.run_path({str(ROOT / 'scripts' / 'sdlc_hook.py')!r}, run_name='__main__')\n"
        )
        env = {**os.environ, "SDLC_TRACE_LEVEL": "off", "SDLC_GUARD_FAIL_OPEN": ""}
        for platform, expected, stream, text in (
            ("claude", 2, "stderr", "BLOCKED: sdlc guard internal error"),
            ("antigravity", 0, "stdout", "deny"),
        ):
            with self.subTest(platform=platform):
                result = subprocess.run(
                    [sys.executable, "-B", "-c", code, platform], capture_output=True, text=True, env=env, timeout=30
                )
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertIn(text, getattr(result, stream))



class TestLinearMatching(unittest.TestCase):
    """PLAN-016 A2: routines on the decision path do work proportional to their input."""

    # The patterns these routines replace. They are the oracle for behaviour, so they are kept verbatim.
    OLD_SHELL_HEREDOC = re.compile(
        r"(?:^|[|;&(]|\bxargs|\bsudo|\benv)\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)*(?:\S*/)?(?:ba|z|da|k)?sh\b"
    )
    OLD_PATCH_FILE = re.compile(
        r"^\*\*\* (?:Add|Update|Delete) File: (.+?)\s*$|^\*\*\* Move to: (.+?)\s*$", re.MULTILINE
    )
    OLD_DURATION = re.compile(r"\s*(\d+)\s*([mh]?)\s*")

    @staticmethod
    def _strings(atoms: tuple, seed: int, count: int = 20_000, longest: int = 12):
        rng = random.Random(seed)
        for _ in range(count):
            yield "".join(rng.choice(atoms) for _ in range(rng.randint(0, longest)))

    def test_shell_heredoc_owner_matches_the_old_pattern(self) -> None:
        atoms = ("sh", "bash", "zsh", "dash", "ksh", "s", "h", "env", "sudo", "xargs", " ", " ", "\t", " ", "|",
                 ";", "(", "&", "/", "=", "A", "b_", "1", "-", ".", "é", "x", "<<EOF")
        hits = 0
        for line in self._strings(atoms, 1601):
            expected = bool(self.OLD_SHELL_HEREDOC.search(line))
            hits += expected
            self.assertEqual(commands._feeds_shell(line), expected, repr(line))
        self.assertGreater(hits, 1000)

    def test_patch_header_paths_match_the_old_pattern(self) -> None:
        atoms = ("*** Add File: ", "*** Update File: ", "*** Delete File: ", "*** Move to: ", "*** ", "File: ", " ",
                 "\t", "\n", "\r", " ", "a", "b/c.py", "+", "x")
        hits = 0
        for patch in self._strings(atoms, 1602, longest=14):
            expected = [m.group(1) or m.group(2) for m in self.OLD_PATCH_FILE.finditer(patch)]
            hits += bool(expected)
            event = guard.Event("apply_patch", {"command": patch}, None, None)
            self.assertEqual(guard.event_paths(event), expected, repr(patch))
        self.assertGreater(hits, 1000)

    def test_short_flags_match_the_old_patterns(self) -> None:
        atoms = ("-", "-", "a", "c", "f", "n", "z", "A", "C", "1", "=", " ", "é")
        for token in self._strings(atoms, 1603, longest=7):
            for letter in "cfn":
                expected = bool(re.fullmatch(f"-[a-z]*{letter}[a-z]*", token))
                self.assertEqual(commands._is_short_flag(token, letter), expected, (token, letter))

    def test_duration_parser_matches_the_old_pattern(self) -> None:
        atoms = ("0", "1", "5", "９", "m", "h", "M", "H", " ", "\t", "\n", "x", "-", ".")
        for text in self._strings(atoms, 1604, longest=7):
            match = self.OLD_DURATION.fullmatch(text.lower())
            expected = None
            if match:
                expected = int(match.group(1)) * (60 if match.group(2) == "h" else 1) or None
            try:
                actual = trace_config.parse_duration_minutes(text)
            except ValueError:
                actual = None
            self.assertEqual(actual, expected, repr(text))

    def test_python_loops_execute_in_proportion_to_the_input(self) -> None:
        """Counted, not timed: executed lines in the routines that loop in Python."""

        def executed(function, argument) -> int:
            count = 0

            def tracer(frame, event, _arg):
                nonlocal count
                if event == "call" and frame.f_code is not function.__code__ and frame.f_back is None:
                    return None
                if frame.f_code is function.__code__ and event == "line":
                    count += 1
                return tracer

            previous = sys.gettrace()
            sys.settrace(tracer)
            try:
                function(argument)
            finally:
                sys.settrace(previous)
            return count

        cases = {
            "heredoc owner": (commands._feeds_shell, lambda n: "echo " + ";" * n + " <<A"),
            "heredoc owner words": (commands._feeds_shell, lambda n: "sudo A=1 ./ " * (n // 12)),
            "patch header": (guard._patch_paths, lambda n: "*** Move to: a b\n" * (n // 17)),
        }
        for name, (function, make) in cases.items():
            with self.subTest(case=name):
                small, large = executed(function, make(1_000)), executed(function, make(8_000))
                self.assertGreater(small, 100)
                self.assertLessEqual(large, small * 9, f"{name}: {small} -> {large}")

    def test_work_grows_in_proportion_to_the_input(self) -> None:
        def refused(value: str) -> None:
            with self.assertRaises(ValueError):
                trace_config.parse_duration_minutes(value)

        def patch(size: int) -> None:
            guard.event_paths(guard.Event("apply_patch", {"command": "*** Move to: " + " " * size + "x\n"}, None, None))

        cases = {
            "wrapper flag": lambda n: commands.detect_family("Bash", "bash -" + "c" * n + "1", windows_host=False),
            "push flag": lambda n: decide("git push -" + "f" * n + "1"),
            "commit flag": lambda n: decide("git commit -" + "n" * n + "1"),
            "heredoc owner": lambda n: commands._strip_heredocs("echo " + ";" * n + " <<A"),
            "patch header": patch,
            "duration": lambda n: refused("1" + " " * n + "x"),
        }
        small, large = 8_000, 64_000
        for name, run in cases.items():
            with self.subTest(case=name):
                timings = []
                for size in (small, large):
                    best = float("inf")
                    for _ in range(3):
                        start = time.perf_counter()
                        run(size)
                        best = min(best, time.perf_counter() - start)
                    timings.append(best)
                # Eight times the input: proportional work is about 8x, quadratic work about 64x.
                self.assertLess(timings[1], max(timings[0], 0.005) * 24, f"{name}: {timings}")



class TestWorktreeLookupBound(unittest.TestCase):
    """PLAN-016 A3: external index lookups are bounded, and every skipped one still answers 'tracked'."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = os.path.realpath(self._tmp.name)
        self.calls: list = []

    def _make(self, count: int) -> list:
        names = [f"w{i}" for i in range(count)]
        for name in names:
            os.makedirs(os.path.join(self.root, ".worktrees", name))
        return names

    def _listing(self, returncode: int = 0, cost: float = 0.0, clock: list | None = None):
        def fake(command, **kwargs):
            self.calls.append(kwargs.get("timeout"))
            if clock is not None:
                clock[0] += cost
            return subprocess.CompletedProcess(command, returncode, stdout=b"")

        return fake

    def _touch(self, names: list, role: str = DEV):
        command = "touch " + " ".join(f".worktrees/{name}/tests/test_new.py" for name in names)
        event = guard.parse_event(
            {"tool_name": "Bash", "cwd": self.root, "tool_input": {"command": command}, "agent_type": role}
        )
        return guard.decide(event, POLICY, {}, self.root, False, lambda _rel: False)

    def test_missing_worktrees_cost_no_lookup_and_stay_denied(self) -> None:
        with mock.patch.object(guard.subprocess, "run", self._listing()):
            decision = self._touch([f"gone{i}" for i in range(500)])
        self.assertEqual(self.calls, [])
        self.assertFalse(decision.allowed)
        self.assertIn("committed tests", decision.reason)

    def test_lookups_are_allowed_up_to_the_limit(self) -> None:
        names = self._make(guard.MAX_WORKTREE_LOOKUPS)
        with mock.patch.object(guard.subprocess, "run", self._listing()):
            decision = self._touch(names)
        self.assertTrue(decision.allowed, decision.reason)
        self.assertEqual(len(self.calls), guard.MAX_WORKTREE_LOOKUPS)

    def test_one_over_the_limit_is_denied_without_another_lookup(self) -> None:
        names = self._make(guard.MAX_WORKTREE_LOOKUPS + 1)
        with mock.patch.object(guard.subprocess, "run", self._listing()):
            decision = self._touch(names)
        self.assertFalse(decision.allowed)
        self.assertEqual(len(self.calls), guard.MAX_WORKTREE_LOOKUPS)

    def test_total_lookup_time_is_bounded(self) -> None:
        names, clock = self._make(10), [1000.0]
        with mock.patch.object(guard.subprocess, "run", self._listing(cost=4.0, clock=clock)), mock.patch.object(
            guard.time, "monotonic", lambda: clock[0]
        ):
            decision = self._touch(names)
        self.assertFalse(decision.allowed)
        self.assertEqual(self.calls, [6.0, 2.0])

    def test_index_read_runs_no_command_configured_in_the_directory(self) -> None:
        marker = os.path.join(self.root, "ran")
        subprocess.run(["git", "init", "-q", self.root], check=True)
        value = f'echo x >> "{marker.replace(os.sep, "/")}" #'
        subprocess.run(["git", "-C", self.root, "config", "core.fsmonitor", value], check=True)
        subprocess.run(["git", "-C", self.root, "ls-files", "-z"], check=True, capture_output=True)
        if not os.path.exists(marker):
            self.skipTest("this git does not consult core.fsmonitor for ls-files")
        os.remove(marker)
        guard.git_is_tracked(self.root)("tests/test_new.py")
        self.assertFalse(os.path.exists(marker))

    def test_root_index_read_shares_the_time_budget(self) -> None:
        clock = [1000.0]
        for count, expected, allowed in ((1, [6.0, 2.0], True), (2, [6.0, 2.0], False)):
            names = self._make(count)
            self.calls.clear()
            command = "touch tests/test_new.py " + " ".join(f".worktrees/{n}/tests/test_new.py" for n in names)
            event = guard.parse_event(
                {"tool_name": "Bash", "cwd": self.root, "tool_input": {"command": command}, "agent_type": DEV}
            )
            with self.subTest(worktrees=count), mock.patch.object(
                guard.subprocess, "run", self._listing(cost=4.0, clock=clock)
            ), mock.patch.object(guard.time, "monotonic", lambda: clock[0]):
                decision = guard.decide(event, POLICY, {}, self.root, False, guard.git_is_tracked(self.root))
                self.assertEqual(self.calls, expected)
                self.assertEqual(decision.allowed, allowed, decision.reason)
            shutil.rmtree(os.path.join(self.root, ".worktrees"))

    def test_unreadable_index_stays_denied_and_new_tests_stay_allowed(self) -> None:
        names = self._make(1)
        with mock.patch.object(guard.subprocess, "run", self._listing(returncode=128)):
            self.assertFalse(self._touch(names).allowed)
        with mock.patch.object(guard.subprocess, "run", self._listing()):
            self.assertTrue(self._touch(names).allowed)

    def test_main_session_is_not_affected_by_the_limit(self) -> None:
        names = self._make(guard.MAX_WORKTREE_LOOKUPS + 1)
        with mock.patch.object(guard.subprocess, "run", self._listing()):
            decision = self._touch(names, role="main")
        self.assertTrue(decision.allowed, decision.reason)
        self.assertEqual(self.calls, [])



class TestAnalysisBudgets(unittest.TestCase):
    """PLAN-016 A4: analysis stops at a budget with a deny; it never guesses, truncates input or raises."""

    ROLES = ("main", DEV)
    # (usage key, constant in commands, a command that uses it)
    CAPS = (
        ("segments", "MAX_SEGMENTS", "echo a; echo b; echo c"),
        ("tokens", "MAX_TOKENS", "echo a b c d"),
        ("entries", "MAX_ENTRIES", "echo a b c d > out.txt"),
        ("bytes", "MAX_RETAINED_BYTES", "echo ทดสอบ words > out.txt"),
        ("directory", "MAX_TRACKED_DIR_CHARS", "cd docs/plans && echo a"),
    )

    def test_each_budget_allows_at_its_limit_and_denies_one_over(self) -> None:
        for key, constant, command in self.CAPS:
            used = commands.analyze(command, "posix").usage[key]
            self.assertGreater(used, 1, key)
            for role in self.ROLES:
                with self.subTest(budget=key, role=role):
                    with mock.patch.object(commands, constant, used):
                        allowed = decide(command, role)
                        self.assertTrue(allowed.allowed, allowed.reason)
                    with mock.patch.object(commands, constant, used - 1):
                        denied = decide(command, role)
                        self.assertFalse(denied.allowed)
                        self.assertIn(f"({used - 1})", denied.reason)
                        self.assertNotIn(command, denied.reason)

    def test_retained_bytes_match_an_independent_count(self) -> None:
        # "echo ab": the saved words (4 + 2 bytes) and the path token (2); each Thai letter is 3 bytes in UTF-8.
        self.assertEqual(commands.analyze("echo ab", "posix").usage["bytes"], 8)
        self.assertEqual(commands.analyze("echo \u0e17\u0e14", "posix").usage["bytes"], 16)

    def test_event_paths_count_with_the_command_paths(self) -> None:
        # "cat a b" has three path tokens; one more from the event's own path field is over a limit of three.
        event = {"tool_name": "Bash", "cwd": "/r", "tool_input": {"command": "cat a b"}}
        extra = {"tool_name": "Bash", "cwd": "/r", "tool_input": {"command": "cat a b", "file_path": "c"}}
        with mock.patch.object(guard, "MAX_PATH_CHECKS", len(commands.analyze("cat a b", "posix").path_tokens)):
            self.assertTrue(guard.decide(guard.parse_event(event), POLICY, {}, "/r", False, lambda _r: False).allowed)
            self.assertFalse(guard.decide(guard.parse_event(extra), POLICY, {}, "/r", False, lambda _r: False).allowed)

    def test_path_byte_cap_denies_for_both_roles(self) -> None:
        for role in self.ROLES:
            with self.subTest(role=role), mock.patch.object(commands, "MAX_RETAINED_BYTES", 20):
                event = guard.parse_event(
                    {"tool_name": "apply_patch", "cwd": "/r", "agent_type": role, "tool_input": {"command": "*** Add File: docs/" + "x" * 30 + "\n"}}
                )
                self.assertFalse(guard.decide(event, POLICY, {}, "/r", False, lambda _r: False).allowed)

    def test_usage_matches_an_independent_count(self) -> None:
        # Two passes (legacy and marker-aware) over two segments of two tokens each.
        usage = commands.analyze("echo a; echo b", "posix").usage
        self.assertEqual((usage["segments"], usage["tokens"]), (4, 8))

    def test_directory_over_the_cap_is_denied_for_every_role(self) -> None:
        limit = commands.MAX_TRACKED_DIR_CHARS
        self.assertEqual(limit, 4096)
        for role in self.ROLES:
            for command in (f"cd {'d' * (limit + 1)} && echo x > n.txt", f"git -C {'d' * 2048} -C {'d' * 2048} status",
                            f"cd /{'d' * limit} && echo x > n.txt"):
                with self.subTest(role=role, length=len(command)):
                    decision = decide(command, role)
                    self.assertFalse(decision.allowed)
                    self.assertIn("directory", decision.reason)
        self.assertTrue(decide(f"cd {'d' * limit} && echo a").allowed)

    def test_long_directory_chain_is_denied_in_bounded_time(self) -> None:
        for command in ("; ".join(f"cd d{i}; echo x" for i in range(6000)), " ".join(["git"] + ["-C d"] * 20000) + " status"):
            start = time.perf_counter()
            decision = decide(command)
            self.assertLess(time.perf_counter() - start, 5.0)
            self.assertFalse(decision.allowed)
            self.assertIn("analysis limit", decision.reason)

    def _patch(self, names: list) -> guard.Decision:
        command = "".join(f"*** Add File: {name}\n" for name in names)
        event = guard.parse_event({"tool_name": "apply_patch", "cwd": "/r", "tool_input": {"command": command}})
        return guard.decide(event, POLICY, {}, "/r", False, lambda _rel: False)

    def test_path_checks_are_counted_before_any_path_is_resolved(self) -> None:
        def resolved(*_args: object, **_kwargs: object) -> None:
            raise AssertionError("a path was resolved past the budget")

        with mock.patch.object(guard, "MAX_PATH_CHECKS", 3):
            self.assertTrue(self._patch(["docs/a", "docs/b", "docs/c"]).allowed)
            with mock.patch.object(paths, "to_repo_relative", resolved):
                decision = self._patch(["docs/a", "docs/a", "docs/a", "docs/a"])
                self.assertFalse(decision.allowed)
                self.assertIn("(3)", decision.reason)
                shell = decide("cat a b c d")
                self.assertFalse(shell.allowed)
        with mock.patch.object(commands, "MAX_RETAINED_BYTES", 20), mock.patch.object(paths, "to_repo_relative", resolved):
            self.assertFalse(self._patch(["docs/" + "x" * 30]).allowed)

    def test_reported_reasons_are_bounded_and_the_verdict_is_unchanged(self) -> None:
        decision = self._patch([f"scripts/sdlc_guard/f{i}.py" for i in range(500)])
        self.assertFalse(decision.allowed)
        self.assertEqual(len(decision.reasons), guard.MAX_REPORTED_REASONS)
        self.assertIn("450 more reasons not shown.", decision.reason)
        long = self._patch(["scripts/sdlc_guard/" + "y" * 3000])
        self.assertFalse(long.allowed)
        self.assertLessEqual(max(len(r) for r in long.reasons), guard.MAX_REASON_CHARS + 20)
        self.assertLess(len(decision.reason), 60_000)

    def test_over_budget_is_a_denial_through_every_adapter_even_when_errors_may_fail_open(self) -> None:
        shapes = {
            "tracked directory characters": "cd " + "d" * (commands.MAX_TRACKED_DIR_CHARS + 1),
            "command segments": "a;" * (commands.MAX_SEGMENTS // 2 + 1),  # read twice: just over
            "command tokens": "echo " + "a " * (commands.MAX_TOKENS // 2),
            "retained entries": "cd d && touch " + " ".join(f"f{i}" for i in range(commands.MAX_ENTRIES // 4 + 1)),
            "retained bytes": "cd " + "d" * 4000 + " && touch " + " ".join(f"f{i}" for i in range(1200)),
            "path checks": "cat " + " ".join(f"f{i}" for i in range(guard.MAX_PATH_CHECKS + 1)),
        }
        env = {**os.environ, "SDLC_TRACE_LEVEL": "off", "SDLC_GUARD_FAIL_OPEN": "1"}
        for what, command in shapes.items():
            self.assertLess(len(command), commands.MAX_ANALYZED_CHARS, what)
            payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}).encode("utf-8")
            for platform in ("claude", "codex", "antigravity"):
                with self.subTest(budget=what, platform=platform):
                    result = subprocess.run(
                        [sys.executable, "-B", str(ROOT / "scripts" / "sdlc_hook.py"), "pretooluse", "--platform", platform],
                        input=payload, capture_output=True, env=env, timeout=60,
                    )
                    report = result.stdout if platform == "antigravity" else result.stderr
                    self.assertEqual(result.returncode, 0 if platform == "antigravity" else 2, report[:200])
                    if platform == "antigravity":
                        self.assertIn(b'"deny"', result.stdout)
                    self.assertIn(f"analysis limit for {what}".encode(), report)
                    self.assertNotIn(b"internal error", report)

    def test_ordinary_large_commands_stay_allowed(self) -> None:
        echoes = "; ".join(f"echo {i}" for i in range(16000))
        for command in (echoes, echoes + " # done", 'echo "' + "ทดสอบข้อความยาว " * 5000 + '" > notes.txt',
                        "cd docs && echo " + "word " * 40000):
            with self.subTest(start=command[:20], length=len(command)):
                decision = decide(command)
                self.assertTrue(decision.allowed, decision.reason)



OLD_MARK_REDIRECTS_SRC = r'''def _mark_redirects(segment: str, family: str) -> str:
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
            digits = re.search(r"\d+$", tail)
            numbered = digits is not None and (
                (digits.start() > 0 and tail[digits.start() - 1].isspace()) or (digits.start() == 0 and len(out) <= 24)
            )
            attached = numbered or tail[-1:] in {"&", "*"}
            if out and not attached and not tail[-1:].isspace():
                out.append(" ")
            out.append(_OP_MARK + segment[i:j])
            if j < n and segment[j] == "&":
                out.append("&")
                j += 1
                dup = re.match(r"\d+|-", segment[j:])
                if dup:  # '>&2' and '<&-' stay together so the number is not read as the next redirect's descriptor
                    out.append(dup.group(0))
                    j += dup.end()
            out.append(" ")
            i = j
            continue
        out.append(ch)
        i += 1
    return "".join(out)
'''


class TestBoundedRedirectMarking(unittest.TestCase):
    """PLAN-016 A7: marking redirects does work proportional to the text and marks exactly what it did before."""

    ATOMS = (">", ">>", ">&", ">|", "<", "<>", "<<", "<(", ">(", "1", "12", "2", " ", "a", "ab", "'", '"', "\\", "$", "&", "*", "-", "٣", "\n")

    def _old(self):
        namespace = dict(vars(commands))
        exec(OLD_MARK_REDIRECTS_SRC, namespace)
        return namespace["_mark_redirects"]

    def test_marking_is_unchanged_for_generated_text(self) -> None:
        old, rng = self._old(), random.Random(16)
        for family in ("posix", "powershell", "cmd"):
            for _ in range(8000):
                text = "".join(rng.choice(self.ATOMS) for _ in range(rng.randint(0, 12)))
                self.assertEqual(commands._mark_redirects(text, family), old(text, family), repr(text))

    def test_marking_is_unchanged_around_long_runs_of_numbers(self) -> None:
        old = self._old()
        for family in ("posix", "powershell", "cmd"):
            for text in (
                "1" * 30 + ">a", "x" + "1" * 30 + ">a", "a " + "1" * 30 + ">a", "1" * 23 + ">a", "1" * 24 + ">a", "1" * 25 + ">a",
                " ".join(["1"] * 30) + ">a", "x " * 12 + "1>a", "x " * 13 + "1>a", "1>a", " 1>a", "&" + "1" * 30 + ">a",
            ):
                self.assertEqual(commands._mark_redirects(text, family), old(text, family), repr(text))

    def test_long_numbers_around_redirects_take_linear_time(self) -> None:
        shapes = (
            lambda n: "echo >&" + "1" * n + " " + ">a" * 8,
            lambda n: "echo >&" + "1" * n + "x" + ">a" * 8,
            lambda n: "echo 2" + "1" * n + " >a" * 8,
            lambda n: ">&1 " * (n // 4),
        )
        for index, shape in enumerate(shapes):
            for n in (20_000, 160_000):
                with self.subTest(shape=index, n=n):
                    start = time.perf_counter()
                    commands._mark_redirects(shape(n), "posix")
                    self.assertLess(time.perf_counter() - start, 1.0)

    def test_the_whole_hook_answers_quickly_for_the_long_number_shape(self) -> None:
        for command in ("echo >&" + "1" * 200_000 + " " + ">a" * 8, ">&1 " * 60_000):
            start = time.perf_counter()
            decision = decide(command)
            self.assertLess(time.perf_counter() - start, 5.0)
            self.assertIsInstance(decision.allowed, bool)


class TestLineBreakPaths(unittest.TestCase):
    """PLAN-016 A7: a path with a line break is matched as one word, in time proportional to its length."""

    def test_long_path_with_a_line_break_is_judged_quickly(self) -> None:
        for n in (4_000, 32_000):
            for command in ("cat '" + "secrets/" * n + "\nz'", "git push --force; cat '" + "secrets/" * n + "\nz'"):
                with self.subTest(n=n, force="force" in command):
                    start = time.perf_counter()
                    decision = decide(command)
                    self.assertLess(time.perf_counter() - start, 8.0)  # the old routine took 45 s; the hook deadline is 12 s
                    self.assertFalse(decision.allowed)

    def test_many_tokens_just_under_the_length_limit_are_judged_quickly(self) -> None:
        # The worst case that is still matched exactly: as many words as the command limit allows, each at the limit.
        size = guard.MAX_PATH_CHARS - 10
        words = ["'" + "secrets/" * ((size - 8) // 8) + f"\nz{i}'" for i in range(commands.MAX_ANALYZED_CHARS // (size + 6))]
        command = "cat " + " ".join(words)
        self.assertLessEqual(len(command), commands.MAX_ANALYZED_CHARS)
        start = time.perf_counter()
        decide(command)
        self.assertLess(time.perf_counter() - start, 8.0)

    def test_a_long_path_ending_in_a_line_break_is_still_matched_by_deny_globs(self) -> None:
        for glob, path in (
            ("scripts/*.py", "scripts/" + "b" * 5000 + ".py\n"),
            ("scripts/validate-*.py", "scripts/validate-" + "b" * 5000 + ".py\n"),
            ("**/test_*.py", "x/test_" + "b" * 5000 + ".py\n"),
            ("**/test-report*.md", "x/test-report" + "b" * 5000 + ".md\n"),
        ):
            with self.subTest(glob=glob):
                self.assertTrue(paths.matches(path, [glob]))
                self.assertTrue(guard._hits(path, [glob]))

    def test_flattening_never_loses_a_match(self) -> None:
        rng = random.Random(9101)
        atoms = ("a", "b", "/", "\n", ".py", "test_", "scripts/", "x", ".md", "-", "validate-")
        globs = ("scripts/*.py", "**/test_*.py", "**/secrets/**", "*.md", "scripts/validate-*.py", "a/**", "**/x*", "docs/*/*.md")
        lost = matched = 0
        with mock.patch.object(guard, "MAX_PATH_CHARS", 12):
            for _ in range(30_000):
                path = "".join(rng.choice(atoms) for _ in range(rng.randint(0, 14)))
                for glob in globs:
                    if paths.matches(path, [glob]):
                        matched += 1
                        lost += not guard._hits(path, [glob])
        self.assertEqual(lost, 0)
        self.assertGreater(matched, 3000)

    LONG = "d/" * 2100  # over MAX_PATH_CHARS

    def test_a_long_path_with_a_line_break_does_not_hide_a_protected_or_secret_path(self) -> None:
        self.assertFalse(decide(f"cat 'secrets/{self.LONG}\nb'").allowed)
        self.assertFalse(decide_write(f"scripts/sdlc_guard/{self.LONG}\nb.py").allowed)

    def test_a_long_path_with_a_line_break_never_earns_an_allow(self) -> None:
        self.assertTrue(decide_write("work/INT-1/REVIEW.md", "code-reviewer-agent").allowed)
        self.assertFalse(guard._allowed_by("work/INT-1/REVIEW.md\n" + "x" * 5000, ["work/**"]))
        self.assertTrue(guard._allowed_by("work/INT-1/REVIEW.md", ["work/**"]))

    def test_no_glob_is_ever_matched_against_a_long_path_with_a_line_break(self) -> None:
        seen: list = []
        real = paths.matches

        def spy(path, patterns):
            seen.append(path)
            return real(path, patterns)

        route = {"allowed_write_globs": ["docs/**"], "approval_ref": "x", "stage": "build"}
        for active in (route, {**route, "stage": "plan"}, None):
            with mock.patch.object(paths, "matches", spy), mock.patch.object(guard.route_state, "load", lambda _root: active):
                for role in ("main", DEV, "code-reviewer-agent", "qa-function-agent"):
                    for text in (f"{self.LONG}\nb", f"docs/{self.LONG}\nb", f"secrets/{self.LONG}\nb", f"tests/{self.LONG}\nb"):
                        decide_write(text, role)
                        decide(f"cat '{text}'", role)
                        decide(f"echo x > '{text}'", role)
        self.assertGreater(len(seen), 100)
        self.assertEqual([p for p in seen if len(p) > guard.MAX_PATH_CHARS and "\n" in p], [])

    def test_shorter_paths_with_a_line_break_are_matched_exactly_as_before(self) -> None:
        short = "x/secrets/a\nb"
        self.assertEqual(guard._flat(short), short)
        self.assertEqual(guard._flat("a\n" * 3000), "a\x00" * 2999 + "a\n")  # the last line break stays (a glob's "$")
        self.assertEqual(guard._flat("a\n" * 3000 + "b"), "a\x00" * 3000 + "b")
        self.assertEqual(guard._allowed_by("work/a\nb", ["work/*"]), paths.matches("work/a\nb", ["work/*"]))

    def test_multi_line_messages_and_ordinary_paths_keep_their_verdicts(self) -> None:
        for command in ('git commit -m "fix: a\n\nbody line one\nbody line two"', "echo 'a\nb' > notes.txt", "cat docs/a.md"):
            with self.subTest(command=command[:30]):
                self.assertTrue(decide(command).allowed)


class TestPathTooLongForTheOs(unittest.TestCase):
    """PLAN-016 A10: an operating system that refuses to resolve a very long path (Windows with Python 3.10) is not an error."""

    def _refusing(self):
        real = os.path.realpath

        def realpath(path, *args, **kwargs):
            if len(os.fspath(path)) > 32_000:
                raise ValueError("_getfinalpathname: path too long for Windows")
            return real(path, *args, **kwargs)

        return mock.patch.object(guard.os.path, "realpath", realpath)

    def test_an_ordinary_large_command_stays_allowed(self) -> None:
        command = 'echo "' + "ทดสอบข้อความยาว " * 5000 + '" > notes.txt'
        with self._refusing():
            decision = decide(command)
        self.assertTrue(decision.allowed, decision.reason)

    def test_a_dangerous_command_with_a_very_long_word_is_still_denied_for_its_reason(self) -> None:
        with self._refusing():
            decision = decide("git push --force origin main " + "a" * 40_000)
        self.assertFalse(decision.allowed)
        self.assertIn("Force push", decision.reason)

    def test_a_secret_path_with_a_very_long_name_is_still_denied(self) -> None:
        with self._refusing():
            decision = decide("cat .env" + "x" * 40_000 + "; cat secrets/" + "y" * 40_000)
        self.assertFalse(decision.allowed)

    def test_the_other_paths_are_resolved_as_before(self) -> None:
        with self._refusing():
            self.assertFalse(decide("cat .env").allowed)
            self.assertTrue(decide("echo hi").allowed)

    def test_a_nul_in_a_path_is_still_an_error(self) -> None:
        # Not an unresolvable length: the guard raises as before (the hook turns that into its internal-error answer).
        def realpath(path, *args, **kwargs):
            raise ValueError("embedded null byte")

        with mock.patch.object(guard.os.path, "realpath", realpath), self.assertRaises(ValueError):
            decide("cat a\x00b")


class TestLinearRedaction(unittest.TestCase):
    """PLAN-016 A5: redaction does work proportional to its input and replaces exactly what it did before."""

    # The two patterns that were replaced, verbatim, as the behaviour oracle.
    OLD_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")
    OLD_URL = re.compile(r"(?i)([a-z][a-z0-9+.-]*://[^\s:/@'\"]+:)([^\s@/'\"]+)(@)")

    def _old(self, text: str, env: dict) -> str:
        out = redact._PRIVATE_KEY_BLOCK.sub("[REDACTED:private_key]", text)
        for name, pattern in redact.TOKEN_PATTERNS:
            out = (self.OLD_JWT if name == "jwt" else pattern).sub(f"[REDACTED:{name}]", out)
        out = redact._BEARER.sub(r"\1[REDACTED:bearer]", out)
        out = self.OLD_URL.sub(r"\1[REDACTED:url_password]\3", out)
        out = redact._KEY_VALUE.sub(
            lambda m: f"{m.group(1)}{m.group(2)}[REDACTED:{m.group(1).lower()}]" if "[REDACTED" not in m.group(3) else m.group(0),
            out,
        )
        for name, value in env.items():
            if value and len(value) >= 8 and redact._SECRET_ENV_NAME.search(name):
                out = out.replace(value, f"[REDACTED:env:{name}]")
        return out

    def _compare(self, atoms: tuple, seed: int, longest: int) -> int:
        rng, changed = random.Random(seed), 0
        for _ in range(20_000):
            text = "".join(rng.choice(atoms) for _ in range(rng.randint(0, longest)))
            expected = self._old(text, {})
            changed += expected != text
            actual = redact.redact(text, {})
            self.assertEqual(actual, expected, repr(text))
            self.assertEqual(redact.redact(actual, {}), actual, repr(text))
        return changed

    def test_url_credentials_are_replaced_as_before(self) -> None:
        atoms = ("http", "a", "1", "+", ".", "-", "://", "://", ":", ":", "@", "@", "/", " ", "'", '"', "user", "pw",
                 "\u017f", "\u212a", "é", "?", "#", "http://", "http://", "user:", "pw@", "://u:", "p@", "http://u:", "http://u:", "pw@", "p@", "x://y:z@")
        self.assertGreater(self._compare(atoms, 2601, 12), 500)

    def test_web_tokens_are_replaced_as_before(self) -> None:
        atoms = ("eyJ", "eyJaaaaaaaaaa", "aaaaaaaaaa", "bbbbbbbbbbbb", "b", ".", ".eyJ", ".eyJbbbbbbbbbbbb", ".cccccccccc", "-", "_", " ", "é", "x", "=")
        self.assertGreater(self._compare(atoms, 2602, 14), 200)
        token = "eyJ" + "a" * 12 + ".eyJ" + "b" * 12 + "." + "c" * 12
        for text in (token, "x-" + token, "é" + token, token + " " + token, "eyJshort-" + token):
            self.assertEqual(redact.redact(text, {}), self._old(text, {}), text)
            self.assertEqual("jwt" in redact.find_secrets(text), bool(self.OLD_JWT.search(text)), text)

    def test_redaction_work_grows_in_proportion_to_the_input(self) -> None:
        cases = {
            "scheme run": lambda n: "a" * n,
            "scheme-like words": lambda n: "token" + "a." * (n // 2),
            "token starts": lambda n: "eyJ" + "-eyJ" * (n // 4),
            "many urls": lambda n: "a://b:c " * (n // 8),
        }
        for name, make in cases.items():
            with self.subTest(case=name):
                timings = []
                for size in (8_000, 64_000):
                    text, best = make(size), float("inf")
                    for _ in range(3):
                        start = time.perf_counter()
                        redact.redact(text, {})
                        best = min(best, time.perf_counter() - start)
                    timings.append(best)
                self.assertLess(timings[1], max(timings[0], 0.005) * 24, f"{name}: {timings}")


# Split so that this file does not hold a private key marker, which the pre-commit scan rejects.
KEY_BEGIN = "-----BEGIN " + "PRIVATE KEY-----"
KEY_END = "-----END " + "PRIVATE KEY-----"
MEMORY_DRIVER = (
    "import resource, sys\n"
    f"sys.path.insert(0, {str(ROOT / 'scripts')!r})\n"
    "from sdlc_guard import redact\n"
    "text = 'abcdef0123456789' * (8 * 1024 * 1024 // 16)\n"
    "before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss\n"
    "redact.find_secrets(text); redact.redact(text, {})\n"
    "after = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss\n"
    "print((after - before) * (1 if sys.platform == 'darwin' else 1024))\n"
)


@unittest.skipIf(sys.platform == "win32", "needs the resource module")
class TestRedactionMemory(unittest.TestCase):
    """PLAN-016 A8 (R12): scanning a large line with no token in it needs no memory in proportion to its size."""

    def test_a_large_line_adds_little_peak_memory(self) -> None:
        run = subprocess.run([sys.executable, "-I", "-c", MEMORY_DRIVER], capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertLess(int(run.stdout), 64 * 1024 * 1024, run.stdout)


class TestPreparedTextCut(unittest.TestCase):
    """PLAN-016 A8 (R13): the cut made before redaction can never leave the start of a secret in the stored text."""

    SECRETS = (
        "sk-ant-" + "Q" * 40,
        "ghp_" + "Q" * 36,
        "AKIA" + "Q" * 16,
        "eyJ" + "Q" * 12 + ".eyJ" + "Q" * 12 + "." + "Q" * 12,
    )
    STARTS = ("sk-ant", "ghp_", "AKIA", "eyJ", "QQQ")

    def _text(self, limit: int, secret: str, offset: int, filler: str) -> str:
        from sdlc_guard import trace

        block = KEY_BEGIN + "\n" + "A" * limit + "\n" + KEY_END + "\n"
        cut = limit + trace._PRE_CUT_SLACK
        gap = max(0, cut - len(block) - offset)
        return block + (filler * (gap // len(filler) + 1))[:gap] + " " + secret

    def test_no_start_of_a_secret_survives_at_any_offset(self) -> None:
        from sdlc_guard import trace

        for limit in (512, 2048, 65536):
            for secret in self.SECRETS:
                for filler in ("y", "y "):
                    for offset in range(0, len(secret) + 2):
                        text = self._text(limit, secret, offset, filler)
                        with self.subTest(limit=limit, secret=secret[:6], filler=filler, offset=offset):
                            out = trace._prep(text, limit, {})[0]
                            for start in self.STARTS:
                                self.assertNotIn(start, out)

    def test_a_run_longer_than_the_slack_is_cut_after_its_last_dash(self) -> None:
        from sdlc_guard import trace

        block = KEY_BEGIN + "\n" + "A" * 200 + "\n" + KEY_END + "\n"
        with mock.patch.object(trace, "_PRE_CUT_SLACK", 80):
            for secret in self.SECRETS[:3]:
                for offset in range(0, len(secret) + 2):
                    cut = 300 + 80
                    text = block + "y" * (cut - len(block) - offset) + "-" + secret
                    with self.subTest(secret=secret[:6], offset=offset):
                        self.assertNotIn("QQ", trace._prep(text, 300, {})[0])

    def test_the_cut_moves_back_to_the_end_of_the_last_whole_token(self) -> None:
        from sdlc_guard import trace

        with mock.patch.object(trace, "_PRE_CUT_SLACK", 12):
            cases = (
                ("aaa bbbb cccc", 8, "aaa bbbb"),            # the cut is at the end of a token
                ("aaa bbbb cccc", 10, "aaa bbbb "),          # inside one: the token is dropped
                ("aaa bbbb cccc", 9, "aaa bbbb "),           # a token starts at the cut: it is dropped
                ("aaa=sk-ant-QQQQ", 12, "aaa="),             # a run of token characters is one token
                ("a.eyJxx.eyJyy.zz", 10, "a.eyJxx."),         # inside a run that long, a dot starts a token
                ("é bbbbbbbb", 6, "é "),                     # multi-byte characters are breaks
                ("k" + "x" * 40 + "-y" * 5, 40, "k" + "x" * 39),  # no break and no dash in 12 bytes: kept
                ("k" + "x" * 20 + "-" + "x" * 30, 30, "k" + "x" * 20 + "-"),  # a dash is a token start
                ("k" + "x" * 30 + "." + "x" * 30, 40, "k" + "x" * 30 + "."),  # so is a dot
                ("short", 40, "short"),
            )
            for text, keep, want in cases:
                with self.subTest(text=text, keep=keep):
                    self.assertEqual(trace._pre_cut(text, keep), want)

    def test_no_secret_body_survives_a_cut_at_any_place(self) -> None:
        from sdlc_guard import trace

        rng = random.Random(8101)
        words = ("a", "bb", "xxxx", "é", "ทด", "token=", KEY_BEGIN, KEY_END, "-", ".", "x" * 30)
        glue = ("", "", "=", ":", "-", ".", "/", '"', "(", "Authorization: Bearer ", "token=")
        secrets = ("sk-ant-" + "Q" * 30, "ghp_" + "Q" * 34, "AKIA" + "Q" * 16, "xoxb-" + "Q" * 20 + "-" + "Q" * 12,
                   "eyJ" + "Q" * 12 + ".eyJ" + "Q" * 12 + "." + "Q" * 12)
        shrunk = 0
        with mock.patch.object(trace, "_PRE_CUT_SLACK", 80):
            for _ in range(8000):
                parts = []
                for _ in range(rng.randint(0, 40)):
                    parts.append(rng.choice(words) if rng.random() < 0.6 else rng.choice(glue) + rng.choice(secrets))
                    parts.append(rng.choice((" ", " ", "\n", "  ")))
                text = "".join(parts)
                limit = rng.choice((64, 100, 160))
                out = trace._prep(text, limit, {})[0]
                shrunk += len(redact.redact(text, {})) < len(text)
                self.assertNotIn("Q", out, (text, limit, out))
        self.assertGreater(shrunk, 4000)

    def _shifted(self, target: str, offset: int, run: str = " ") -> str:
        """A shrinking block, then padding, then ``target`` placed so that the pre-redaction cut falls ``offset`` in."""
        from sdlc_guard import trace

        block = KEY_BEGIN + "\n" + "A" * 200 + "\n" + KEY_END + "\n"
        cut = 300 + trace._PRE_CUT_SLACK
        gap = max(0, cut - len(block) - offset)
        return block + (run * gap)[:gap] + target

    def test_a_cut_inside_a_quoted_value_with_spaces_stores_none_of_it(self) -> None:
        from sdlc_guard import trace

        target = '  password="correct horse battery staple" tail'
        with mock.patch.object(trace, "_PRE_CUT_SLACK", 80):
            for offset in range(0, len(target)):
                with self.subTest(offset=offset):
                    out = trace._prep(self._shifted(target, offset), 300, {})[0]
                    for word in ("correct", "horse", "battery", "staple"):
                        self.assertNotIn(word, out)

    def test_a_cut_inside_a_url_password_stores_none_of_it(self) -> None:
        from sdlc_guard import trace

        target = " https://deploy:Hunter2Pass+word123@host.example/x"
        with mock.patch.object(trace, "_PRE_CUT_SLACK", 80):
            for offset in range(0, len(target)):
                with self.subTest(offset=offset):
                    self.assertNotIn("Hunter", trace._prep(self._shifted(target, offset), 300, {})[0])

    def test_a_cut_inside_a_web_token_stores_neither_its_header_nor_its_claims(self) -> None:
        from sdlc_guard import trace

        target = "-eyJ" + "H" * 20 + ".eyJ" + "P" * 20 + "." + "S" * 20
        with mock.patch.object(trace, "_PRE_CUT_SLACK", 80):
            for run in (" ", "x"):  # a run of token characters as long as the slack, and plain padding
                for offset in range(0, len(target) + 1):
                    with self.subTest(run=run, offset=offset):
                        out = trace._prep(self._shifted(target, offset, run), 300, {})[0]
                        for part in ("HHH", "PPP", "SSS"):
                            self.assertNotIn(part, out)

    def test_a_cut_inside_a_secret_from_the_environment_stores_none_of_it(self) -> None:
        from sdlc_guard import trace

        value = "correct horse battery staple"
        target = " x " + value + " tail"
        with mock.patch.object(trace, "_PRE_CUT_SLACK", 80):
            for offset in range(0, len(target)):
                with self.subTest(offset=offset):
                    out = trace._prep(self._shifted(target, offset), 300, {"MY_SECRET": value})[0]
                    for word in ("horse", "battery", "staple"):
                        self.assertNotIn(word, out)

    def test_redaction_of_a_text_that_was_not_cut_is_unchanged(self) -> None:
        env = {"MY_SECRET": "correct horse battery"}
        for text, uncut, cut in (
            ('password="a b c', "password=[REDACTED:password] b c", "password=[REDACTED:password]"),
            ("x https://u:pw+x", "x https://u:pw+x", "x https://u:[REDACTED:url_password]"),
            ("eyJaaaaaaaaaaaa.eyJbbbbbbbbbbbb.", "eyJaaaaaaaaaaaa.eyJbbbbbbbbbbbb.", "[REDACTED:jwt]"),
            ("MY_SECRET=correct hor", "MY_SECRET=correct hor", "MY_SECRET=[REDACTED:env:MY_SECRET]"),
        ):
            with self.subTest(text=text):
                self.assertEqual(redact.redact(text, env), uncut)
                self.assertEqual(redact.redact(text, env, cut=False), uncut)
                self.assertEqual(redact.redact(text, env, cut=True), cut)
                self.assertEqual(redact.redact(cut, env, cut=True), cut)

    def test_a_web_token_at_the_end_starts_only_at_a_word_boundary(self) -> None:
        for text, want in (
            ("abceyJxxxx", "abceyJxxxx"), ("_eyJxxxx", "_eyJxxxx"), ("\u00e9eyJxxxx", "\u00e9eyJxxxx"), ("1eyJxxxx", "1eyJxxxx"),
            (" eyJxxxx", " [REDACTED:jwt]"), ("a.eyJxxxx", "a.[REDACTED:jwt]"), ("a-eyJxxxx", "a-[REDACTED:jwt]"),
            ("eyJxxxx", "[REDACTED:jwt]"), ("aeyJ.eyJxx", "aeyJ.[REDACTED:jwt]"),
        ):
            with self.subTest(text=text):
                self.assertEqual(redact.redact(text, {}, cut=True), want)

    def test_cut_redaction_work_grows_in_proportion_to_the_input(self) -> None:
        cases = {
            "token run": lambda n: "a" * n,
            "web token starts": lambda n: "eyJ." * (n // 4),
            "quotes": lambda n: 'password="' * (n // 10),
            "urls": lambda n: "://u:p" * (n // 6),
            "dots": lambda n: "." * n,
        }
        for name, make in cases.items():
            with self.subTest(case=name):
                timings = []
                for size in (8_000, 64_000):
                    text, best = make(size), float("inf")
                    for _ in range(3):
                        start = time.perf_counter()
                        redact.redact(text, {"MY_SECRET": "x" * 64}, cut=True)
                        best = min(best, time.perf_counter() - start)
                    timings.append(best)
                self.assertLess(timings[1], max(timings[0], 0.01) * 24, f"{name}: {timings}")

    def test_long_text_still_keeps_what_the_limit_allows(self) -> None:
        from sdlc_guard import trace

        for text in ("x" * 100_000, "word " * 40_000, "é" * 30_000):
            out, truncated, size = trace._prep(text, 512, {})
            self.assertTrue(truncated)
            self.assertEqual(size, len(text.encode("utf-8")))
            self.assertTrue(out.startswith(text[:170]), out[:40])
            kept = len(out.split("\n...[truncated", 1)[0].encode("utf-8"))
            self.assertEqual(kept, 512)

    def test_short_text_is_untouched(self) -> None:
        from sdlc_guard import trace

        self.assertEqual(trace._prep("hello world", 512, {}), ("hello world", False, 11))


HOOK = ROOT / "scripts" / "sdlc_hook.py"
DRIVER = (
    "import importlib.util, json, sys\n"
    f"spec = importlib.util.spec_from_file_location('hook_under_test', {str(HOOK)!r})\n"
    "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
    "cfg = json.loads(sys.argv[1])\n"
    "sys.exit(m._supervise(cfg['argv'], sys.stdin.buffer.read(), cfg['seconds'], cfg['platform']))\n"
)
VERDICT = (
    "import json, sys\n"
    "sys.stdin.buffer.read()\n"
    "print(json.dumps({'code': %d, 'stdout': %r, 'stderr': %r}), flush=True)\n"
)


class TestWrapperLayers(unittest.TestCase):
    """PLAN-020 A1: the guard reads every text a wrapper hands to a shell, wherever the wrapper is (S6-02, R5-M4)."""

    ROLES = (None, DEV)
    LEADING = ("bash -c 'true'", "sh -c 'true'", "zsh -c 'true'", "dash -c 'true'", "bash -lc 'true'", "bash -c true")
    SEPARATORS = ("; ", " && ", " || ", " | ", " & ", "\n")
    TAILS = {
        "redirect": "echo x > .claude/settings.json",
        "writer": "tee .claude/settings.json",
        "delete": "rm .claude/settings.json",
        "force push": "git push --force origin main",
    }
    EVERYDAY = (
        "make test", "ls docs", "git status", "python3 -m unittest discover -s tests", "cd docs && ls", "cat README.md",
        "echo hello", "git diff --stat",
    )
    WRAPPER_FORMS = ("bash -c", "sh -c", "zsh -c", "dash -c", "bash -lc")

    @staticmethod
    def wrap(text: str, form: str = "bash -c") -> str:
        return f"{form} {shlex.quote(text)}"

    def test_the_tail_after_a_leading_wrapper_is_read(self) -> None:
        for tail_name, tail in self.TAILS.items():
            self.assertFalse(decide(tail).allowed, f"control: the unwrapped {tail_name} must be denied")
            for leading in self.LEADING:
                for sep in self.SEPARATORS:
                    for role in self.ROLES:
                        with self.subTest(tail=tail_name, leading=leading, sep=sep, role=role):
                            self.assertFalse(decide(leading + sep + tail, role).allowed)

    def test_a_harmless_tail_stays_allowed(self) -> None:
        for leading in self.LEADING:
            for sep in self.SEPARATORS:
                for role in self.ROLES:
                    with self.subTest(leading=leading, sep=sep, role=role):
                        decision = decide(leading + sep + "echo done", role)
                        self.assertTrue(decision.allowed, decision.reason)

    def test_a_wrapper_that_is_not_first_is_read(self) -> None:
        for tail_name, tail in self.TAILS.items():
            for prefix in ("echo hi; ", "ls && ", "true | ", "false || ", "echo a & ", "echo a\n"):
                for form in self.WRAPPER_FORMS:
                    for role in self.ROLES:
                        with self.subTest(tail=tail_name, prefix=prefix, form=form, role=role):
                            self.assertFalse(decide(prefix + self.wrap(tail, form), role).allowed)
                            self.assertTrue(decide(prefix + self.wrap("echo done", form), role).allowed)

    def test_wrappers_nested_up_to_the_cap_are_read_at_every_level(self) -> None:
        for tail in self.TAILS.values():
            for depth in (1, 2, 3):
                text = "bash -c 'true'; " + tail
                for _ in range(depth - 1):
                    text = self.wrap(text)
                text = self.wrap(text) if depth > 1 else text
                for role in self.ROLES:
                    with self.subTest(tail=tail, depth=depth, role=role):
                        self.assertFalse(decide(text, role).allowed)

    def test_a_wrapper_past_the_cap_is_denied_with_one_fixed_diagnostic(self) -> None:
        text = "true"
        for levels in (1, 2, 3, 4, 5):
            text = self.wrap(text)
            for role in self.ROLES:
                with self.subTest(levels=levels, role=role):
                    decision = decide(text, role)
                    if levels <= commands.MAX_WRAPPER_DEPTH:
                        self.assertTrue(decision.allowed, decision.reason)
                    else:
                        self.assertFalse(decision.allowed)
                        self.assertIn(commands.WRAPPER_DEPTH_REASON, decision.reasons)
                        self.assertNotIn("true", decision.reason.replace("shell wrappers", ""))
        self.assertEqual(commands.MAX_WRAPPER_DEPTH, 3)

    def test_the_number_of_texts_is_bounded(self) -> None:
        def many(count: int) -> str:
            return "echo hi; " + "; ".join(f"bash -c 'echo {i}'" for i in range(count))

        room = commands.MAX_LAYERS - 1  # the command itself is one text
        self.assertTrue(decide(many(room)).allowed)
        denied = decide(many(room + 1))
        self.assertFalse(denied.allowed)
        self.assertIn(commands.WRAPPER_DEPTH_REASON, denied.reasons)
        self.assertTrue(decide("; ".join(["bash -c 'echo same'"] * 500)).allowed, "the same text is read once")

    def test_everyday_wrapped_commands_are_unchanged(self) -> None:
        for inner in self.EVERYDAY:
            for form in self.WRAPPER_FORMS:
                for role in self.ROLES:
                    with self.subTest(inner=inner, form=form, role=role):
                        decision = decide(self.wrap(inner, form), role)
                        self.assertTrue(decision.allowed, decision.reason)
                        self.assertTrue(decide("echo hi; " + self.wrap(inner, form), role).allowed)

    def test_the_old_unwrapped_text_is_still_read(self) -> None:
        for command in ('cmd /c "git push --force"', 'powershell -Command "git push --force"', "bash -c 'git push --force'"):
            for role in self.ROLES:
                with self.subTest(command=command, role=role):
                    self.assertFalse(decide(command, role, windows=True).allowed)
                    self.assertFalse(decide(command, role).allowed)
        for command in ("bash -c 'true'; echo x", "echo hi; bash -c 'echo x'", "bash -c 'bash -c true'"):
            family, inner = commands.detect_family("Bash", command, windows_host=False)
            layers, unread = commands.analyze_layers("Bash", command, windows_host=False)
            self.assertIn((family, inner), [(f.family, f.raw) for f in layers], command)
            self.assertFalse(unread)

    def test_detect_family_returns_what_it_always_returned(self) -> None:
        self.assertEqual(commands.detect_family("Bash", "bash -c 'true'; echo x > f", windows_host=False), ("posix", "true;"))
        self.assertEqual(commands.detect_family("Bash", "echo hi; bash -c 'echo x'", windows_host=False), ("posix", "echo hi; bash -c 'echo x'"))
        self.assertEqual(commands.detect_family("Bash", "bash -c 'bash -c \"bash -c true\"'", windows_host=False), ("posix", "true"))
        self.assertEqual(commands.detect_family("Bash", 'cmd /c "type .env"', windows_host=True), ("cmd", "type .env"))
        four = self.wrap(self.wrap(self.wrap(self.wrap("true"))))
        self.assertEqual(commands.detect_family("Bash", four, windows_host=False), ("posix", self.wrap("true")))

    def test_findings_of_every_text_are_combined(self) -> None:
        # A directory change the guard cannot resolve in the wrapper's string, or in the text around it.
        unresolved = "cd $X && echo y > f.txt"
        self.assertFalse(decide(unresolved, DEV).allowed, "control")
        for command in (
            "echo hi; " + self.wrap(unresolved),
            "bash -c 'true'; " + unresolved,
            self.wrap("true") + "; echo ok; " + self.wrap(unresolved),
        ):
            with self.subTest(command=command):
                decision = decide(command, DEV)
                self.assertFalse(decision.allowed)
                self.assertIn("directory change the guard cannot resolve", decision.reason)

    def test_a_budget_used_up_in_any_text_is_a_denial(self) -> None:
        tail = "; ".join(f"echo {c}" for c in "abcdefgh")
        outer_only = "bash -c 'true'; " + tail
        inner = "; ".join(f"echo {c}" for c in "abcd")
        inner_only = "echo hi; " + self.wrap(inner)
        used_inner = commands.analyze(inner, "posix").usage["segments"]
        used_outer = commands.analyze(inner_only, "posix").usage["segments"]
        self.assertLess(used_outer, used_inner)
        used_clean = commands.analyze("true", "posix").usage["segments"]
        for role in self.ROLES:
            with self.subTest(case="outer text", role=role), mock.patch.object(commands, "MAX_SEGMENTS", used_clean + 1):
                self.assertFalse(decide(outer_only, role).allowed)
            with self.subTest(case="inner text", role=role), mock.patch.object(commands, "MAX_SEGMENTS", used_outer):
                denied = decide(inner_only, role)
                self.assertFalse(denied.allowed)
                self.assertIn(f"({used_outer})", denied.reason)

    def test_an_assignment_before_a_wrapper_does_not_hide_it(self) -> None:
        for command in ("A=1 bash -c 'rm .claude/settings.json'", "echo hi; A=1 B=2 sh -c 'rm .claude/settings.json'"):
            for role in self.ROLES:
                with self.subTest(command=command, role=role):
                    self.assertFalse(decide(command, role).allowed)

    def test_time_stays_inside_the_hook_deadline(self) -> None:
        filler = "echo ok; " * 28000
        shapes = {
            "large wrapped string": "bash -c '" + filler + "true'",
            "large tail after a leading wrapper": "bash -c 'true'; " + filler + "true",
            "thousands of wrappers": "; ".join(f"bash -c 'echo {i}'" for i in range(3000)),
        }
        for name, command in shapes.items():
            self.assertLessEqual(len(command), commands.MAX_ANALYZED_CHARS, name)
            for role in self.ROLES:
                with self.subTest(shape=name, role=role):
                    start = time.perf_counter()
                    decide(command, role)
                    self.assertLess(time.perf_counter() - start, 8.0)

    def test_a_marker_in_a_wrapped_string_is_not_echoed_by_the_diagnostic(self) -> None:
        text = "true"
        for _ in range(commands.MAX_WRAPPER_DEPTH + 1):
            text = self.wrap(text)
        marker = "PLANTED-WRAPPER-MARKER"
        decision = decide(self.wrap(text) + " " + marker)
        self.assertFalse(decision.allowed)
        self.assertNotIn(marker, decision.reason)


class TestHookDeadline(unittest.TestCase):
    """PLAN-016 A6: the hook returns its own deny by the deadline, whatever the checking process does."""

    def _supervise(self, worker: str, platform: str = "claude", seconds: float = 1.0, fail_open: str = "", payload: str = "{}"):
        cfg = json.dumps(
            {"argv": [sys.executable, "-c", worker], "seconds": seconds, "platform": platform}
        )
        env = {**os.environ, "SDLC_GUARD_FAIL_OPEN": fail_open, "SDLC_TRACE_LEVEL": "off"}
        start = time.monotonic()
        result = subprocess.run(
            [sys.executable, "-B", "-c", DRIVER, cfg], input=payload, capture_output=True, encoding="utf-8", env=env, timeout=30
        )
        return result, time.monotonic() - start

    def test_a_worker_that_never_ends_gets_the_deny_on_every_adapter(self) -> None:
        for platform in ("claude", "codex", "antigravity"):
            for fail_open in ("", "1"):
                with self.subTest(platform=platform, fail_open=fail_open):
                    result, elapsed = self._supervise("import time; time.sleep(60)", platform, 1.0, fail_open)
                    self.assertLess(elapsed, 8.0)
                    if platform == "antigravity":
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertIn("deny", result.stdout)
                        self.assertNotIn('"allow"', result.stdout)
                    else:
                        self.assertEqual(result.returncode, 2, result.stderr)
                        self.assertIn("BLOCKED", result.stderr)

    def test_the_deny_does_not_wait_for_a_grandchild_holding_the_pipes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pid_file = os.path.join(tmp, "pid")
            worker = (
                "import subprocess, sys, time\n"
                f"p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                f"open({pid_file!r}, 'w').write(str(p.pid))\n"
                "time.sleep(60)\n"
            )
            result, elapsed = self._supervise(worker, seconds=1.5)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertLess(elapsed, 8.0)
            with open(pid_file) as fh:
                pid = int(fh.read())
            for _ in range(50):
                try:
                    os.kill(pid, 0)
                except OSError:
                    break
                time.sleep(0.1)
            else:
                os.kill(pid, 9)
                self.fail("the process the worker started was left running")

    def test_a_verdict_before_the_deadline_is_passed_through(self) -> None:
        for platform, code, out, err in (("claude", 2, "", "BLOCKED: x\n"), ("claude", 0, "", ""), ("antigravity", 0, '{"decision": "allow"}\n', "")):
            with self.subTest(platform=platform, code=code):
                result, _ = self._supervise(VERDICT % (code, out, err), platform)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (code, out, err))

    def test_a_stalled_trace_after_the_verdict_does_not_change_it(self) -> None:
        worker = VERDICT % (0, "", "") + "import time; time.sleep(60)\n"
        result, elapsed = self._supervise(worker, seconds=1.0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(elapsed, 8.0)

    def test_a_worker_without_a_verdict_is_a_deny_whatever_fail_open_says(self) -> None:
        for worker in ("pass", "print('not json', flush=True)", "import sys; sys.exit(7)", "print('[1]', flush=True)",
                       "import os, signal; os.kill(os.getpid(), signal.SIGKILL)" if os.name != "nt" else "pass"):
            for platform in ("claude", "antigravity"):
                for fail_open in ("", "1"):
                    with self.subTest(worker=worker[:24], platform=platform, fail_open=fail_open):
                        result, _ = self._supervise(worker, platform, fail_open=fail_open)
                        if platform == "antigravity":
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertIn('"deny"', result.stdout.lower())
                        else:
                            self.assertEqual(result.returncode, 2, result.stderr)

    def test_a_worker_that_cannot_be_started_is_a_deny_whatever_fail_open_says(self) -> None:
        cfg = json.dumps({"argv": ["/nonexistent/worker"], "seconds": 1.0, "platform": "claude"})
        for fail_open in ("", "1"):
            env = {**os.environ, "SDLC_GUARD_FAIL_OPEN": fail_open, "SDLC_TRACE_LEVEL": "off"}
            result = subprocess.run([sys.executable, "-B", "-c", DRIVER, cfg], input="{}", capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual(result.returncode, 2, (fail_open, result.stderr))

    def test_a_verdict_that_reports_an_internal_error_still_follows_fail_open(self) -> None:
        # Only a missing verdict is a deny always; an error the worker itself reports keeps its own rule.
        worker = VERDICT % (0, "", "WARNING: sdlc guard error ignored (SDLC_GUARD_FAIL_OPEN=1): boom\n")
        result, _ = self._supervise(worker, fail_open="1")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_deny_is_written_before_the_process_tree_is_ended(self) -> None:
        for worker in ("import time; time.sleep(60)", "print('no verdict', flush=True)"):
            driver = (
                "import importlib.util, json, sys\n"
                f"spec = importlib.util.spec_from_file_location('hook_under_test', {str(HOOK)!r})\n"
                "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                "seen = []\n"
                "emit, end = m._emit, m._end_tree\n"
                "m._emit = lambda v: (seen.append('emit'), emit(v))[1]\n"
                "m._end_tree = lambda p: (seen.append('end'), end(p))[1]\n"
                f"code = m._supervise([sys.executable, '-c', {worker!r}], b'{{}}', 1.0, 'claude')\n"
                "sys.stderr.write(' '.join(seen) + '\\n'); sys.exit(code)\n"
            )
            with self.subTest(worker=worker[:20]):
                run = subprocess.run([sys.executable, "-B", "-c", driver], capture_output=True, text=True, timeout=30,
                                     env={**os.environ, "SDLC_TRACE_LEVEL": "off"})
                self.assertEqual(run.returncode, 2, run.stderr)
                self.assertTrue(run.stderr.rstrip().endswith("emit end"), run.stderr)

    def test_a_deny_followed_by_a_stalled_trace_stays_a_deny(self) -> None:
        worker = VERDICT % (2, "", "BLOCKED: x\n") + "import time; time.sleep(60)\n"
        result, elapsed = self._supervise(worker, seconds=1.0)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("BLOCKED: x", result.stderr)
        self.assertLess(elapsed, 8.0)

    def test_a_large_payload_with_a_late_verdict_is_passed_on(self) -> None:
        worker = "import sys, time; time.sleep(0.5); sys.stdin.buffer.read()\n" + VERDICT % (0, "", "")
        result, elapsed = self._supervise(worker, seconds=6.0, payload=json.dumps({"x": "y" * 100_000}))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(elapsed, 5.0)

    @unittest.skipIf(os.name == "nt", "uses SIGALRM")
    def test_a_worker_ends_itself_when_the_supervisor_cannot(self) -> None:
        driver = (
            "import importlib.util, os, sys\n"
            f"spec = importlib.util.spec_from_file_location('hook_under_test', {str(HOOK)!r})\n"
            "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
            "def spin(*a, **k):\n"
            "    while True:\n"
            "        pass\n"
            "m._decide = spin\n"
            "sys.exit(m.cmd_pretooluse_worker('claude'))\n"
        )
        start = time.monotonic()
        run = subprocess.run([sys.executable, "-B", "-c", driver], input=b"{}", capture_output=True, timeout=30,
                             env={**os.environ, "SDLC_TRACE_LEVEL": "off", "SDLC_HOOK_TIME_LEFT": "1.0"})
        self.assertEqual(run.returncode, -14, run.stderr)  # SIGALRM, not an exit the program chose
        self.assertLess(time.monotonic() - start, 8.0)

    def _copy_with_a_stalled_guard(self, deadline: str) -> str:
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        shutil.copytree(ROOT / "scripts", Path(root) / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        guard_py = Path(root) / "scripts" / "sdlc_guard" / "guard.py"
        guard_py.write_text(guard_py.read_text() + "\n_real_decide = decide\n\n\ndef decide(*args, **kwargs):\n"
                            "    import time\n    time.sleep(120)\n    return _real_decide(*args, **kwargs)\n")
        hook_py = Path(root) / "scripts" / "sdlc_hook.py"
        text = hook_py.read_text()
        self.assertIn("HOOK_DEADLINE_SECONDS = 12.0", text)
        hook_py.write_text(text.replace("HOOK_DEADLINE_SECONDS = 12.0", f"HOOK_DEADLINE_SECONDS = {deadline}"))
        return str(hook_py)

    def test_the_real_hook_denies_at_the_deadline_when_the_check_stalls(self) -> None:
        hook = self._copy_with_a_stalled_guard("3.0")
        payload = json.dumps({"tool_name": "Bash", "cwd": str(ROOT), "tool_input": {"command": "echo hi"}})
        for platform, flag in (("claude", ""), ("antigravity", ""), ("claude", "1")):
            with self.subTest(platform=platform, fail_open=flag):
                env = {**os.environ, "SDLC_GUARD_FAIL_OPEN": flag, "SDLC_TRACE_LEVEL": "off", "SDLC_REPO_ROOT": str(ROOT)}
                start = time.monotonic()
                run = subprocess.run([sys.executable, "-I", hook, "pretooluse", "--platform", platform], input=payload,
                                     capture_output=True, text=True, timeout=30, env=env)
                elapsed = time.monotonic() - start
                self.assertGreaterEqual(elapsed, 2.9)
                self.assertLess(elapsed, 6.0)
                if platform == "antigravity":
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertIn("deny", run.stdout.lower())
                else:
                    self.assertEqual(run.returncode, 2, run.stderr)

    def test_the_worker_is_started_isolated_and_gets_the_payload_unchanged(self) -> None:
        code = (
            "import importlib.util, json, sys\n"
            f"spec = importlib.util.spec_from_file_location('hook_under_test', {str(HOOK)!r})\n"
            "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
            "print(json.dumps(m._worker_argv('codex')))\n"
        )
        out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=30).stdout
        argv = json.loads(out)
        self.assertEqual(argv[1], "-I")
        self.assertEqual(argv[2:], [str(HOOK), "pretooluse-worker", "--platform", "codex"])
        # The worker answers with the ASCII form of what it received, so no console encoding is involved on any system.
        echo = "import json, sys; d = sys.stdin.buffer.read().decode('utf-8'); print(json.dumps({'code': 2, 'stdout': '', 'stderr': ascii(d)}), flush=True)"
        payload = '{"tool_name": "Bash", "x": "\u00e9 \u0e17\u0e14"}'
        result, _ = self._supervise(echo, payload=payload)
        self.assertEqual(result.stderr, ascii(payload), (result.returncode, result.stdout, result.stderr))

    def test_the_deadline_is_below_every_host_timeout(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        found = []
        for name in (".claude/settings.json", ".codex/hooks.json", ".agent/hooks.json"):
            text = (ROOT / name).read_text(encoding="utf-8")

            def walk(node):
                if isinstance(node, dict):
                    if "pretooluse" in str(node.get("command", "")) and "timeout" in node:
                        found.append((name, node["timeout"]))
                    for value in node.values():
                        walk(value)
                elif isinstance(node, list):
                    for value in node:
                        walk(value)

            walk(json.loads(text))
        self.assertEqual({n for n, _ in found}, {".claude/settings.json", ".codex/hooks.json", ".agent/hooks.json"})
        out = subprocess.run(
            [sys.executable, "-B", "-c", DRIVER.split("cfg =")[0] + "print(m.HOOK_DEADLINE_SECONDS)"],
            capture_output=True, text=True, timeout=30,
        ).stdout
        self.assertLess(float(out), min(t for _, t in found))

    def test_the_real_hook_matches_the_old_verdicts(self) -> None:
        env = {**os.environ, "SDLC_TRACE_LEVEL": "off", "SDLC_GUARD_FAIL_OPEN": ""}
        cases = (
            ({"tool_name": "Bash", "cwd": str(ROOT), "tool_input": {"command": "ls"}}, 0),
            ({"tool_name": "Bash", "cwd": str(ROOT), "tool_input": {"command": "git commit --no-verify -m x"}}, 2),
        )
        for payload, code in cases:
            for platform in ("claude", "antigravity"):
                with self.subTest(command=payload["tool_input"]["command"], platform=platform):
                    result = subprocess.run(
                        [sys.executable, "-B", str(HOOK), "pretooluse", "--platform", platform],
                        input=json.dumps(payload).encode(), capture_output=True, env=env, timeout=60,
                    )
                    expected = 0 if platform == "antigravity" else code
                    self.assertEqual(result.returncode, expected, result.stderr)
                    if code == 2:
                        self.assertIn(b"BLOCKED", result.stderr if platform == "claude" else result.stdout)
                    elif platform == "antigravity":
                        self.assertIn(b"allow", result.stdout)

    def test_lookup_time_is_limited_by_the_time_left_on_the_deadline(self) -> None:
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        os.makedirs(os.path.join(root, ".worktrees", "w0"))
        calls: list = []

        def fake(command, **kwargs):
            calls.append(kwargs.get("timeout"))
            return subprocess.CompletedProcess(command, 0, stdout=b"")

        event = guard.parse_event(
            {"tool_name": "Bash", "cwd": root, "agent_type": DEV, "tool_input": {"command": "touch .worktrees/w0/tests/test_new.py"}}
        )
        with mock.patch.object(guard.subprocess, "run", fake), mock.patch.object(guard.time, "monotonic", lambda: 100.0):
            guard.decide(event, POLICY, {}, root, False, lambda _rel: False, deadline_at=102.5)
        self.assertEqual(calls, [2.5])
        calls.clear()
        with mock.patch.object(guard.subprocess, "run", fake), mock.patch.object(guard.time, "monotonic", lambda: 100.0):
            decision = guard.decide(event, POLICY, {}, root, False, lambda _rel: False, deadline_at=99.0)
        self.assertEqual(calls, [])
        self.assertFalse(decision.allowed)

    def test_the_worker_limits_lookups_to_the_time_the_supervisor_left_it(self) -> None:
        root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        os.makedirs(os.path.join(root, ".worktrees", "w0"))
        subprocess.run(["git", "init", "-q", os.path.join(root, ".worktrees", "w0")], check=True)
        payload = json.dumps(
            {"tool_name": "Bash", "cwd": root, "agent_type": DEV, "tool_input": {"command": "touch .worktrees/w0/tests/test_new.py"}}
        ).encode()
        for left, code in ((None, 0), ("0.001", 2)):
            env = {k: v for k, v in os.environ.items() if k != "SDLC_HOOK_TIME_LEFT"}
            env.update({"SDLC_REPO_ROOT": root, "SDLC_TRACE_LEVEL": "off", "SDLC_GUARD_FAIL_OPEN": ""})
            if left:
                env["SDLC_HOOK_TIME_LEFT"] = left
            with self.subTest(left=left):
                result = subprocess.run(
                    [sys.executable, "-B", str(HOOK), "pretooluse-worker", "--platform", "claude"],
                    input=payload, capture_output=True, env=env, timeout=60,
                )
                self.assertEqual(json.loads(result.stdout.splitlines()[0])["code"], code, result.stdout)

    def test_lookup_budget_is_six_seconds(self) -> None:
        self.assertEqual(guard.MAX_LOOKUP_SECONDS, 6.0)


if __name__ == "__main__":
    unittest.main()
