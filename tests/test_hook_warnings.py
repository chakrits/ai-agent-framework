"""PLAN-018 I1: unrouted-write warnings are recorded in the trace and counted, and no adapter output changes.

C2 (adapter x outcome matrix) holds the outputs observed on the baseline `0861d9e`; those tests must pass on the
baseline and on the candidate. C3 and C4 describe new behaviour. Markers are distinct per field so a leak can be
attributed to the field that caused it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from sdlc_guard import trace, trace_cli  # noqa: E402

ENTRY = ROOT / "scripts" / "sdlc_hook.py"
CLI = ROOT / "scripts" / "sdlc_trace.py"
BASE_ENV = {k: v for k, v in os.environ.items() if not k.startswith("SDLC_") and k != "CLAUDE_PROJECT_DIR"}
GH = "ghp_" + "a1B2c3D4" * 5  # sdlc-allow-secret (synthetic token shape used to test redaction)
W_MARK, R_MARK, C_MARK = "WARNMARK7f3a", "REASONMARK91bc", "CMDMARK42de"
AGY_ALLOW = json.dumps({"decision": "allow"})


def _init_repo(path: Path) -> None:
    for args in (("init", "-b", "main"), ("config", "user.email", "t@example.com"), ("config", "user.name", "T")):
        subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)
    (path / "README.md").write_text("# repo\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "README.md"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "commit", "-m", "chore: init"], check=True, capture_output=True)


class HookCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        self.repo.mkdir()
        _init_repo(self.repo)
        self.traces = Path(self.tmp.name) / "traces"
        self.env = dict(BASE_ENV, SDLC_REPO_ROOT=str(self.repo), SDLC_TRACE_DIR=str(self.traces))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_hook(self, platform: str, payload: dict | str, env: dict | None = None) -> subprocess.CompletedProcess:
        data = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(
            [sys.executable, str(ENTRY), "pretooluse", "--platform", platform],
            input=data, capture_output=True, text=True, encoding="utf-8", env=env or self.env, check=False,
        )

    def events(self) -> list[dict]:
        out: list[dict] = []
        for f in sorted(self.traces.rglob("*.jsonl")):
            out.extend(json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line)
        return out

    def pre_events(self) -> list[dict]:
        return [e for e in self.events() if e.get("event") == "PreToolUse"]

    # payload builders -------------------------------------------------------------------------------------
    def claude_write(self, rel: str, session: str = "s-write") -> dict:
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": "Write",
                "tool_input": {"file_path": rel}, "cwd": str(self.repo)}

    def claude_read(self, session: str = "s-read") -> dict:
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": "Read",
                "tool_input": {"file_path": "README.md"}, "cwd": str(self.repo)}

    def claude_deny(self, session: str = "s-deny") -> dict:
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                "tool_input": {"command": "git push --force"}, "cwd": str(self.repo)}

    def codex_patch(self, *rels: str, session: str = "s-patch") -> dict:
        patch = "*** Begin Patch\n" + "".join(f"*** Add File: {r}\n+x\n" for r in rels) + "*** End Patch\n"
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": "apply_patch",
                "tool_input": {"command": patch}, "cwd": str(self.repo)}

    def agy(self, name: str, args: dict, session: str = "agy-1") -> dict:
        return {"conversationId": session, "modelName": "gemini-4-hydrogen", "hookEventName": "PreToolUse",
                "cwd": str(self.repo), "toolCall": {"id": "t1", "name": name, "args": args}}


class TestAdapterMatrixIsUnchanged(HookCase):
    """C2. Outputs below were observed on the baseline; each row must stay byte-identical."""

    def assert_claude_silent_allow(self, res: subprocess.CompletedProcess) -> None:
        self.assertEqual((res.returncode, res.stdout, res.stderr), (0, "", ""))

    def assert_claude_deny(self, res: subprocess.CompletedProcess) -> None:
        self.assertEqual(res.returncode, 2)
        self.assertEqual(res.stdout, "")
        self.assertTrue(res.stderr.startswith("BLOCKED:"), res.stderr)

    def assert_agy_deny(self, res: subprocess.CompletedProcess) -> None:
        self.assertEqual(res.returncode, 0)
        out = json.loads(res.stdout)
        self.assertEqual(out["decision"], "deny")
        self.assertTrue(out["reason"].startswith("BLOCKED:"), out)

    def test_claude_and_codex_rows(self) -> None:
        for platform in ("claude", "codex"):
            with self.subTest(platform=platform, row="allow"):
                self.assert_claude_silent_allow(self.run_hook(platform, self.claude_read()))
            with self.subTest(platform=platform, row="allow_with_warning"):
                self.assert_claude_silent_allow(self.run_hook(platform, self.claude_write("scripts/new_mod.py")))
            with self.subTest(platform=platform, row="deny"):
                self.assert_claude_deny(self.run_hook(platform, self.claude_deny()))
            with self.subTest(platform=platform, row="internal_error"):
                res = self.run_hook(platform, "")
                self.assert_claude_deny(res)
                self.assertIn("internal error", res.stderr)

    def test_antigravity_rows(self) -> None:
        allow = self.run_hook("antigravity", self.agy("view_file", {"AbsolutePath": str(self.repo / "README.md")}))
        self.assertEqual((allow.returncode, allow.stdout.strip(), allow.stderr), (0, AGY_ALLOW, ""))
        warn = self.run_hook("antigravity", self.agy("write_to_file", {"TargetFile": str(self.repo / "scripts" / "new_mod.py")}))
        self.assertEqual((warn.returncode, warn.stdout.strip(), warn.stderr), (0, AGY_ALLOW, ""))
        self.assert_agy_deny(self.run_hook("antigravity", self.agy("run_command", {"CommandLine": "git push --force"})))
        self.assert_agy_deny(self.run_hook("antigravity", ""))

    def test_tracing_off_and_recorder_failure_rows(self) -> None:
        off = dict(self.env, SDLC_TRACE_LEVEL="off")
        self.assert_claude_silent_allow(self.run_hook("claude", self.claude_write("scripts/new_mod.py"), env=off))
        self.assert_claude_deny(self.run_hook("claude", self.claude_deny(), env=off))
        self.assertEqual(list(self.traces.rglob("*.jsonl")) if self.traces.exists() else [], [])

        blocker = Path(self.tmp.name) / "file"
        blocker.write_text("x", encoding="utf-8")
        broken = dict(self.env, SDLC_TRACE_DIR=str(blocker / "sub"))
        self.assert_claude_silent_allow(self.run_hook("claude", self.claude_write("scripts/new_mod.py"), env=broken))
        self.assert_claude_deny(self.run_hook("claude", self.claude_deny(), env=broken))
        self.assertEqual(
            self.run_hook("antigravity", self.agy("write_to_file", {"TargetFile": str(self.repo / "scripts" / "n.py")}), env=broken).stdout.strip(),
            AGY_ALLOW,
        )

    def test_decision_and_allowed_reasons_are_the_same_with_tracing_on_and_off(self) -> None:
        off = dict(self.env, SDLC_TRACE_LEVEL="off")
        for payload in (self.claude_read(), self.claude_write("scripts/new_mod.py"), self.claude_deny(),
                        self.claude_write("scripts/sdlc_guard/guard.py")):
            on_res = self.run_hook("claude", payload)
            off_res = self.run_hook("claude", payload, env=off)
            self.assertEqual((on_res.returncode, on_res.stdout, on_res.stderr),
                             (off_res.returncode, off_res.stdout, off_res.stderr), payload)


class TestWarningsAreRecorded(HookCase):
    """C3."""

    def test_normal_read_records_an_empty_list(self) -> None:
        self.assertEqual(self.run_hook("claude", self.claude_read()).returncode, 0)
        (ev,) = self.pre_events()
        self.assertEqual(ev["decision"]["warnings"], [])

    def test_two_target_patch_is_one_call_with_two_entries(self) -> None:
        self.assertEqual(self.run_hook("codex", self.codex_patch("scripts/a_mod.py", "scripts/b_mod.py")).returncode, 0)
        (ev,) = self.pre_events()
        self.assertTrue(ev["decision"]["allowed"])
        self.assertEqual(len(ev["decision"]["warnings"]), 2)
        self.assertTrue(all("active-route" in w for w in ev["decision"]["warnings"]))

    def test_deny_keeps_reasons_and_records_warnings(self) -> None:
        res = self.run_hook("claude", self.claude_write("scripts/sdlc_guard/guard.py"))
        self.assertEqual(res.returncode, 2)
        (ev,) = self.pre_events()
        self.assertFalse(ev["decision"]["allowed"])
        self.assertTrue(ev["decision"]["reasons"])
        self.assertTrue(ev["decision"]["warnings"])

    def test_antigravity_records_the_warning_and_keeps_its_output(self) -> None:
        res = self.run_hook("antigravity", self.agy("write_to_file", {"TargetFile": str(self.repo / "scripts" / "new_mod.py")}))
        self.assertEqual(res.stdout.strip(), AGY_ALLOW)
        (ev,) = self.pre_events()
        self.assertEqual(len(ev["decision"]["warnings"]), 1)

    def test_secret_shaped_token_in_a_path_is_redacted(self) -> None:
        self.run_hook("claude", self.claude_write(f"scripts/{GH}.py"))
        (ev,) = self.pre_events()
        self.assertTrue(ev["decision"]["warnings"])
        self.assertNotIn(GH, json.dumps(ev))

    def test_events_with_warnings_still_validate(self) -> None:
        self.run_hook("claude", self.claude_write("scripts/new_mod.py"))
        (ev,) = self.pre_events()
        self.assertEqual(trace.validate_event(ev), [])


def _event(session: str, *, allowed: bool, reasons: list[str], warnings: list[str] | None, command: str = "echo ok",
           tool_use_id: str = "t") -> dict:
    decision: dict = {"allowed": allowed, "reasons": reasons}
    if warnings is not None:
        decision["warnings"] = warnings
    return {
        "v": 1, "ts": "2026-12-06T12:00:00+07:00", "level": "info", "framework_version": "0.0.0", "platform": "claude",
        "os": "darwin", "session_id": session, "event": "PreToolUse", "operation": "gate_decision",
        "tool_name": "Bash", "tool_use_id": tool_use_id, "work_item": "PLAN-018",
        "input": {"command": command}, "decision": decision,
    }


class TestSummaryAndExportCounts(unittest.TestCase):
    """C4 and conditions G2-2, G2-3."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "traces"
        day = self.dir / "2026-12-06"
        day.mkdir(parents=True)
        events = [
            _event("s1", allowed=True, reasons=[], warnings=[f"w1 {W_MARK}", "w2"], tool_use_id="a"),
            _event("s1", allowed=False, reasons=[f"deny {R_MARK}"], warnings=["w3"], command=f"echo {C_MARK}", tool_use_id="b"),
            _event("s1", allowed=True, reasons=[], warnings=[], tool_use_id="c"),
            _event("s1", allowed=True, reasons=[], warnings=None, tool_use_id="d"),  # recorded before I1: no key
        ]
        (day / "s1.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
        self.env = dict(BASE_ENV, SDLC_TRACE_DIR=str(self.dir))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CLI), "--dir", str(self.dir), *args],
                              capture_output=True, text=True, encoding="utf-8", env=self.env, check=False)

    def test_mixed_store_counts_in_json(self) -> None:
        res = self.cli("summary", "--work-item", "PLAN-018", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["warning_items"], 3)
        self.assertEqual(data["allowed_calls_with_warning"], 1)
        self.assertEqual(data["denied_calls_with_warning"], 1)
        self.assertEqual(data["events_with_warning_data"], 3)

    def test_mixed_store_counts_in_text_and_export(self) -> None:
        text = self.cli("summary", "--work-item", "PLAN-018").stdout
        for needle in ("warning_items=3", "allowed_calls_with_warning=1", "denied_calls_with_warning=1", "events_with_warning_data=3"):
            self.assertIn(needle, text)
        out = Path(self.tmp.name) / "trace-summary.md"
        self.assertEqual(self.cli("export", "--work-item", "PLAN-018", "--out", str(out)).returncode, 0)
        md = out.read_text(encoding="utf-8")
        for needle in ("| Warning items | 3 |", "| Allowed calls with a warning | 1 |", "| Denied calls with a warning | 1 |",
                       "| Events with warning data | 3 |"):
            self.assertIn(needle, md)

    def test_older_events_are_reported_as_no_data_not_zero(self) -> None:
        (self.dir / "2026-12-06" / "s1.jsonl").write_text(
            json.dumps(_event("s1", allowed=True, reasons=[], warnings=None)) + "\n", encoding="utf-8")
        data = json.loads(self.cli("summary", "--work-item", "PLAN-018", "--json").stdout)
        self.assertEqual((data["warning_items"], data["events_with_warning_data"]), (0, 0))
        text = self.cli("summary", "--work-item", "PLAN-018").stdout
        self.assertIn("events_with_warning_data=0", text)

    def test_warning_marker_never_reaches_the_reports(self) -> None:
        out = Path(self.tmp.name) / "trace-summary.md"
        self.cli("export", "--work-item", "PLAN-018", "--out", str(out))
        reports = {
            "summary": self.cli("summary", "--work-item", "PLAN-018").stdout,
            "summary_json": self.cli("summary", "--work-item", "PLAN-018", "--json").stdout,
            "export": out.read_text(encoding="utf-8"),
        }
        for name, body in reports.items():
            with self.subTest(report=name):
                self.assertNotIn(W_MARK, body)
        # The baseline reports already show reasons and commands; this pins that only the warning field is new-and-silent.
        self.assertIn(R_MARK, reports["summary"])
        self.assertIn(C_MARK, reports["summary_json"])

    def test_raw_event_reader_is_a_local_reader_of_the_full_event(self) -> None:
        shown = self.cli("show", "s1", "--json").stdout
        self.assertIn(W_MARK, shown)  # documented: `show --json` prints the whole local event

    def test_warning_fields_in_reports_are_numbers(self) -> None:
        data = trace_cli.summarize(trace_cli.load_events(self.dir))
        for key in ("warning_items", "allowed_calls_with_warning", "denied_calls_with_warning", "events_with_warning_data"):
            self.assertIsInstance(data[key], int, key)


if __name__ == "__main__":
    unittest.main()
