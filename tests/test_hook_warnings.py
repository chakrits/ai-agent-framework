"""PLAN-018 I1: unrouted-write warnings are recorded in the trace, bounded and counted; no decision or adapter output changes.

Golden files in tests/fixtures/ were captured by running the baseline `0861d9e` (see their `_meta`), not written by hand:
  hook_outputs_0861d9e.json      exit code, stdout, stderr of the hook for every adapter x outcome row (C2)
  guard_decisions_0861d9e.json   allowed, reasons and warnings of guard.decide on a corpus of tool calls (C1, G2-1)
Markers are distinct per field so a leak can be attributed to the field that caused it. The tests depend on the
shipped policy.json (`unrouted_write_mode: "warn"`, role `main` protected paths); if a later packet changes those
defaults, the golden tests fail on purpose and the fixtures must be re-captured from a reviewed baseline.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from sdlc_guard import guard, trace, trace_cli  # noqa: E402

ENTRY = ROOT / "scripts" / "sdlc_hook.py"
CLI = ROOT / "scripts" / "sdlc_trace.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
SCHEMA = ROOT / "docs" / "contracts" / "trace-event.schema.json"
BASE_ENV = {k: v for k, v in os.environ.items() if not k.startswith("SDLC_") and k != "CLAUDE_PROJECT_DIR"}
GH = "ghp_" + "a1B2c3D4" * 5  # sdlc-allow-secret (synthetic token shape used to test redaction)
W_MARK, R_MARK, C_MARK = "WARNMARK7f3a", "REASONMARK91bc", "CMDMARK42de"
AGY_ALLOW = json.dumps({"decision": "allow"})
MAX_RECORDED = 20  # must equal trace.MAX_RECORDED_WARNINGS; the schema test pins the same number


def _init_repo(path: Path) -> None:
    for args in (("init", "-b", "main"), ("config", "user.email", "t@example.com"), ("config", "user.name", "T")):
        subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)
    (path / "README.md").write_text("# repo\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "README.md"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "commit", "-m", "chore: init"], check=True, capture_output=True)


def hook_cases(repo: Path) -> dict[str, tuple[str, dict | str, str]]:
    """name -> (platform, payload or '' for empty stdin, mode) where mode is normal | off | broken (trace store)."""
    def claude(tool: str, tool_input: dict, session: str) -> dict:
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input,
                "cwd": str(repo)}

    def agy(name: str, args: dict, session: str) -> dict:
        return {"conversationId": session, "modelName": "gemini-4-hydrogen", "hookEventName": "PreToolUse",
                "cwd": str(repo), "toolCall": {"id": "t1", "name": name, "args": args}}

    def patch(*rels: str) -> dict:
        text = "*** Begin Patch\n" + "".join(f"*** Add File: {r}\n+x\n" for r in rels) + "*** End Patch\n"
        return claude("apply_patch", {"command": text}, "s-patch")

    cases: dict[str, tuple[str, dict | str, str]] = {}
    for platform in ("claude", "codex"):
        cases[f"{platform}/allow"] = (platform, claude("Read", {"file_path": "README.md"}, "s-read"), "normal")
        cases[f"{platform}/allow_warning"] = (platform, claude("Write", {"file_path": "scripts/new_mod.py"}, "s-w"), "normal")
        cases[f"{platform}/deny"] = (platform, claude("Bash", {"command": "git push --force"}, "s-deny"), "normal")
        cases[f"{platform}/deny_warning"] = (platform, claude("Write", {"file_path": "scripts/sdlc_guard/guard.py"}, "s-dw"), "normal")
        cases[f"{platform}/internal_error"] = (platform, "", "normal")
        cases[f"{platform}/off_allow_warning"] = (platform, claude("Write", {"file_path": "scripts/new_mod.py"}, "s-w"), "off")
        cases[f"{platform}/off_deny"] = (platform, claude("Bash", {"command": "git push --force"}, "s-deny"), "off")
        cases[f"{platform}/broken_allow_warning"] = (platform, claude("Write", {"file_path": "scripts/new_mod.py"}, "s-w"), "broken")
        cases[f"{platform}/broken_deny"] = (platform, claude("Bash", {"command": "git push --force"}, "s-deny"), "broken")
    cases["codex/patch_two_targets"] = ("codex", patch("scripts/a_mod.py", "scripts/b_mod.py"), "normal")
    cases["codex/patch_deny_warning"] = ("codex", patch("scripts/a_mod.py", "scripts/sdlc_guard/guard.py"), "normal")
    new_mod = str(repo / "scripts" / "new_mod.py")
    cases["antigravity/allow"] = ("antigravity", agy("view_file", {"AbsolutePath": str(repo / "README.md")}, "a-read"), "normal")
    cases["antigravity/allow_warning"] = ("antigravity", agy("write_to_file", {"TargetFile": new_mod}, "a-w"), "normal")
    cases["antigravity/deny"] = ("antigravity", agy("run_command", {"CommandLine": "git push --force"}, "a-deny"), "normal")
    cases["antigravity/deny_warning"] = (
        "antigravity", agy("write_to_file", {"TargetFile": str(repo / "scripts" / "sdlc_guard" / "guard.py")}, "a-dw"), "normal")
    cases["antigravity/internal_error"] = ("antigravity", "", "normal")
    cases["antigravity/off_allow_warning"] = ("antigravity", agy("write_to_file", {"TargetFile": new_mod}, "a-w"), "off")
    cases["antigravity/off_deny"] = ("antigravity", agy("run_command", {"CommandLine": "git push --force"}, "a-deny"), "off")
    cases["antigravity/broken_allow_warning"] = ("antigravity", agy("write_to_file", {"TargetFile": new_mod}, "a-w"), "broken")
    cases["antigravity/broken_deny"] = ("antigravity", agy("run_command", {"CommandLine": "git push --force"}, "a-deny"), "broken")
    return cases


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

    def env_for(self, mode: str) -> dict:
        if mode == "off":
            return dict(self.env, SDLC_TRACE_LEVEL="off")
        if mode == "broken":
            blocker = Path(self.tmp.name) / "file"
            blocker.write_text("x", encoding="utf-8")
            return dict(self.env, SDLC_TRACE_DIR=str(blocker / "sub"))
        return self.env

    def run_hook(self, platform: str, payload: dict | str, env: dict | None = None, entry: Path = ENTRY) -> subprocess.CompletedProcess:
        data = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(
            [sys.executable, str(entry), "pretooluse", "--platform", platform],
            input=data, capture_output=True, text=True, encoding="utf-8", env=env or self.env, check=False,
        )

    def normalized(self, res: subprocess.CompletedProcess) -> dict:
        def norm(text: str) -> str:
            for root in {str(self.repo), os.path.realpath(self.repo)}:
                text = text.replace(root, "<REPO>")
            return text
        return {"returncode": res.returncode, "stdout": norm(res.stdout), "stderr": norm(res.stderr)}

    def events(self) -> list[dict]:
        out: list[dict] = []
        for f in sorted(self.traces.rglob("*.jsonl")):
            out.extend(json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line)
        return out

    def pre_events(self) -> list[dict]:
        return [e for e in self.events() if e.get("event") == "PreToolUse"]

    def claude_write(self, rel: str, session: str = "s-write") -> dict:
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": "Write",
                "tool_input": {"file_path": rel}, "cwd": str(self.repo)}

    def codex_patch(self, *rels: str, session: str = "s-patch") -> dict:
        patch = "*** Begin Patch\n" + "".join(f"*** Add File: {r}\n+x\n" for r in rels) + "*** End Patch\n"
        return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": "apply_patch",
                "tool_input": {"command": patch}, "cwd": str(self.repo)}


class TestAdapterOutputsMatchTheBaseline(HookCase):
    """C2: every adapter x outcome row is byte-identical to what the baseline 0861d9e printed."""

    def test_every_row_equals_the_golden_capture(self) -> None:
        golden = json.loads((FIXTURES / "hook_outputs_0861d9e.json").read_text(encoding="utf-8"))["cases"]
        cases = hook_cases(self.repo)
        self.assertEqual(sorted(golden), sorted(cases), "fixture and case list must describe the same rows")
        for name, (platform, payload, mode) in sorted(cases.items()):
            with self.subTest(row=name):
                self.assertEqual(self.normalized(self.run_hook(platform, payload, env=self.env_for(mode))), golden[name])

    def test_tracing_off_and_broken_store_write_no_event(self) -> None:
        for mode in ("off", "broken"):
            self.run_hook("claude", self.claude_write("scripts/new_mod.py"), env=self.env_for(mode))
        self.assertEqual(list(self.traces.rglob("*.jsonl")) if self.traces.exists() else [], [])

    def test_the_warning_text_never_reaches_any_hook_output(self) -> None:
        for name, (platform, payload, mode) in sorted(hook_cases(self.repo).items()):
            res = self.normalized(self.run_hook(platform, payload, env=self.env_for(mode)))
            with self.subTest(row=name):
                self.assertNotIn("without .sdlc/active-route.json", res["stdout"] + res["stderr"])


class TestGuardDecisionsMatchTheBaseline(unittest.TestCase):
    """C1 / G2-1: allowed, reasons and warnings of guard.decide equal the baseline on a recorded corpus.

    guard.decide re-checks every path at its realpath, which depends on the host: on Windows `/x` resolves to a
    drive path and adds a second warning. The fixture was captured with realpath as the identity and is compared the
    same way, so the test compares the decision logic only; the symlink re-check has its own tests in the guard suites.
    """

    def test_recorded_corpus(self) -> None:
        data = json.loads((FIXTURES / "guard_decisions_0861d9e.json").read_text(encoding="utf-8"))
        policy = guard.load_policy()
        self.assertGreaterEqual(len(data["cases"]), 500)
        with_warning = 0
        mismatches: list[str] = []
        with mock.patch.object(os.path, "realpath", lambda path, *args, **kwargs: os.fspath(path)):
            for i, case in enumerate(data["cases"]):
                payload = {"tool_name": case["tool"], "tool_input": case["input"], "cwd": "/r"}
                if case.get("role"):
                    payload["agent_type"] = case["role"]
                d = guard.decide(guard.parse_event(payload), policy, {}, "/r", bool(case["windows"]), lambda _rel: False)
                got = {"allowed": d.allowed, "reasons": list(d.reasons), "warnings": list(d.warnings)}
                if got != case["expect"]:
                    mismatches.append(f"case {i} {case['tool']} {json.dumps(case['input'])[:120]} role={case.get('role')}: "
                                      f"{got} != {case['expect']}")
                with_warning += bool(got["warnings"])
        # Report every difference at once: a host that differs shows its whole pattern in one CI run.
        self.assertEqual(mismatches, [], f"{len(mismatches)} of {len(data['cases'])} decisions differ")
        self.assertGreaterEqual(with_warning, 100, "the corpus must exercise the warning path")


class TestWarningsAreRecorded(HookCase):
    """C3."""

    def test_normal_read_records_an_empty_list_and_a_zero_total(self) -> None:
        payload = {"session_id": "s", "hook_event_name": "PreToolUse", "tool_name": "Read",
                   "tool_input": {"file_path": "README.md"}, "cwd": str(self.repo)}
        self.assertEqual(self.run_hook("claude", payload).returncode, 0)
        (ev,) = self.pre_events()
        self.assertEqual((ev["decision"]["warnings"], ev["decision"]["warnings_total"]), ([], 0))

    def test_two_target_patch_is_one_call_with_two_entries(self) -> None:
        self.assertEqual(self.run_hook("codex", self.codex_patch("scripts/a_mod.py", "scripts/b_mod.py")).returncode, 0)
        (ev,) = self.pre_events()
        self.assertTrue(ev["decision"]["allowed"])
        self.assertEqual((len(ev["decision"]["warnings"]), ev["decision"]["warnings_total"]), (2, 2))
        self.assertTrue(all("active-route" in w for w in ev["decision"]["warnings"]))

    def test_deny_keeps_reasons_and_records_warnings(self) -> None:
        res = self.run_hook("claude", self.claude_write("scripts/sdlc_guard/guard.py"))
        self.assertEqual(res.returncode, 2)
        (ev,) = self.pre_events()
        self.assertFalse(ev["decision"]["allowed"])
        self.assertTrue(ev["decision"]["reasons"])
        self.assertTrue(ev["decision"]["warnings"])

    def test_antigravity_records_the_warning(self) -> None:
        payload = {"conversationId": "agy-1", "modelName": "gemini-4-hydrogen", "hookEventName": "PreToolUse", "cwd": str(self.repo),
                   "toolCall": {"id": "t1", "name": "write_to_file", "args": {"TargetFile": str(self.repo / "scripts" / "new_mod.py")}}}
        self.run_hook("antigravity", payload)
        (ev,) = self.pre_events()
        self.assertEqual(len(ev["decision"]["warnings"]), 1)

    def test_secret_shaped_token_in_a_path_is_redacted(self) -> None:
        self.run_hook("claude", self.claude_write(f"scripts/{GH}.py"))
        (ev,) = self.pre_events()
        self.assertTrue(ev["decision"]["warnings"])
        self.assertNotIn(GH, json.dumps(ev))

    def test_recorded_entries_are_bounded_and_the_total_stays_exact(self) -> None:
        rels = [f"scripts/m{i}.py" for i in range(3000)]
        started = time.perf_counter()
        res = self.run_hook("codex", self.codex_patch(*rels))
        elapsed = time.perf_counter() - started
        self.assertEqual(res.returncode, 0)
        (ev,) = self.pre_events()
        self.assertEqual(len(ev["decision"]["warnings"]), MAX_RECORDED)
        self.assertEqual(ev["decision"]["warnings_total"], 3000)
        size = sum(f.stat().st_size for f in self.traces.rglob("*.jsonl"))
        self.assertLess(size, 64 * 1024, "one decision must not grow the trace line with the number of targets")
        self.assertLess(elapsed, 10.0)

    def test_over_long_names_stay_within_a_time_bound(self) -> None:
        # Before the bound, 300 targets with 4,000-character names took 11.5 s on the measuring machine (baseline 0.16 s).
        rels = [f"scripts/{'a' * 4000}{i}.py" for i in range(300)]
        started = time.perf_counter()
        res = self.run_hook("codex", self.codex_patch(*rels))
        elapsed = time.perf_counter() - started
        self.assertEqual(res.returncode, 0)
        (ev,) = self.pre_events()
        self.assertTrue(all(len(w) < 600 for w in ev["decision"]["warnings"]))  # 500 bytes kept plus the truncation marker
        self.assertLess(elapsed, 5.0)

    def test_warnings_are_redacted_exactly_like_reasons(self) -> None:
        # Redactable text ahead of a secret shrinks, which pulls whatever follows into the 500 bytes that are kept.
        # A warning cut shorter than a reason before redaction would then keep a fragment of the secret.
        token = "ghp_" + "Z9" * 20  # sdlc-allow-secret (synthetic token shape used to test redaction)
        filler = ("token=" + "q" * 300 + " ") * 2
        texts = [filler + "p" * (start - len(filler) - 1) + "/" + token for start in (700, 976, 996, 1500, 3000)]
        decision = {"allowed": True, "reasons": texts, "warnings": texts}
        event = trace.build_event({"session_id": "s", "hook_event_name": "PreToolUse", "tool_name": "Write"},
                                  platform="claude", env={}, repo_root=str(ROOT), decision=decision)
        recorded = event["decision"]
        self.assertEqual(recorded["warnings"], recorded["reasons"])
        for i, entry in enumerate(recorded["warnings"]):
            with self.subTest(entry=i):
                self.assertNotIn(token[:8], entry)

    def test_total_counts_what_the_guard_returned_not_what_was_kept(self) -> None:
        self.run_hook("codex", self.codex_patch(*[f"scripts/n{i}.py" for i in range(MAX_RECORDED + 5)]))
        (ev,) = self.pre_events()
        self.assertEqual((len(ev["decision"]["warnings"]), ev["decision"]["warnings_total"]), (MAX_RECORDED, MAX_RECORDED + 5))


class TestSchemaPinsTheNewFields(unittest.TestCase):
    def test_decision_schema(self) -> None:
        decision = json.loads(SCHEMA.read_text(encoding="utf-8"))["properties"]["decision"]
        props = decision["properties"]
        self.assertEqual(props["warnings"], {"type": "array", "items": {"type": "string"}, "maxItems": MAX_RECORDED})
        self.assertEqual(props["warnings_total"], {"type": "integer", "minimum": 0})
        self.assertEqual(sorted(decision["required"]), ["allowed", "reasons"])

    def test_the_recorder_limit_matches_the_schema(self) -> None:
        self.assertEqual(trace.MAX_RECORDED_WARNINGS, MAX_RECORDED)


def _event(session: str, *, allowed: bool, reasons: list[str], warnings: list[str] | None, command: str = "echo ok",
           tool_use_id: str = "t", total: int | None = None) -> dict:
    decision: dict = {"allowed": allowed, "reasons": reasons}
    if warnings is not None:
        decision["warnings"] = warnings
        if total is not None:
            decision["warnings_total"] = total
    return {
        "v": 1, "ts": "2026-12-06T12:00:00+07:00", "level": "info", "framework_version": "0.0.0", "platform": "claude",
        "os": "darwin", "session_id": session, "event": "PreToolUse", "operation": "gate_decision",
        "tool_name": "Bash", "tool_use_id": tool_use_id, "work_item": "PLAN-018",
        "input": {"command": command}, "decision": decision,
    }


class CountCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "traces"
        (self.dir / "2026-12-06").mkdir(parents=True)
        self.env = dict(BASE_ENV, SDLC_TRACE_DIR=str(self.dir))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def store(self, events: list[dict]) -> None:
        (self.dir / "2026-12-06" / "s1.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")

    def cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CLI), "--dir", str(self.dir), *args],
                              capture_output=True, text=True, encoding="utf-8", env=self.env, check=False)

    def summary(self) -> dict:
        res = self.cli("summary", "--work-item", "PLAN-018", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)


class TestSummaryAndExportCounts(CountCase):
    """C4, G2-2, G2-3."""

    MIXED = None

    def setUp(self) -> None:
        super().setUp()
        self.store([
            _event("s1", allowed=True, reasons=[], warnings=[f"w1 {W_MARK}", "w2"], tool_use_id="a"),
            _event("s1", allowed=False, reasons=[f"deny {R_MARK}"], warnings=["w3"], command=f"echo {C_MARK}", tool_use_id="b"),
            _event("s1", allowed=True, reasons=[], warnings=[], tool_use_id="c"),
            _event("s1", allowed=True, reasons=[], warnings=None, tool_use_id="d"),  # recorded before I1: no key
        ])

    def test_gate2_mixed_store_counts_in_json_text_and_export(self) -> None:
        data = self.summary()
        self.assertEqual((data["warning_items"], data["allowed_calls_with_warning"], data["denied_calls_with_warning"],
                          data["events_with_warning_data"]), (3, 1, 1, 3))
        text = self.cli("summary", "--work-item", "PLAN-018").stdout
        for needle in ("warning_items=3", "allowed_calls_with_warning=1", "denied_calls_with_warning=1", "events_with_warning_data=3"):
            self.assertIn(needle, text)
        out = Path(self.tmp.name) / "trace-summary.md"
        self.assertEqual(self.cli("export", "--work-item", "PLAN-018", "--out", str(out)).returncode, 0)
        md = out.read_text(encoding="utf-8")
        for needle in ("| Warning items | 3 |", "| Allowed calls with a warning | 1 |", "| Denied calls with a warning | 1 |",
                       "| Events with warning data | 3 |"):
            self.assertIn(needle, md)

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
        self.assertIn(R_MARK, reports["summary"])  # reasons already appear in the baseline reports
        self.assertIn(C_MARK, reports["summary_json"])  # and so do the commands of blocked calls

    def test_raw_event_reader_is_a_local_reader_of_the_full_event(self) -> None:
        self.assertIn(W_MARK, self.cli("show", "s1", "--json").stdout)  # documented: `show --json` prints the whole local event

    def test_warning_fields_in_reports_are_numbers(self) -> None:
        data = trace_cli.summarize(trace_cli.load_events(self.dir))
        for key in ("warning_items", "allowed_calls_with_warning", "denied_calls_with_warning", "events_with_warning_data"):
            self.assertIsInstance(data[key], int, key)


class TestCountersAreNotSymmetric(CountCase):
    """A swap of the allowed and denied counters, or of items and calls, must change an expected value."""

    def test_two_allowed_one_denied_with_distinct_totals(self) -> None:
        self.store([
            _event("s1", allowed=True, reasons=[], warnings=["a", "b"], tool_use_id="1"),
            _event("s1", allowed=True, reasons=[], warnings=["c"], tool_use_id="2"),
            _event("s1", allowed=False, reasons=["r"], warnings=["d", "e", "f", "g"], tool_use_id="3"),
            _event("s1", allowed=True, reasons=[], warnings=[], tool_use_id="4"),
        ])
        data = self.summary()
        self.assertEqual((data["warning_items"], data["allowed_calls_with_warning"], data["denied_calls_with_warning"],
                          data["events_with_warning_data"]), (7, 2, 1, 4))

    def test_denied_only_store(self) -> None:
        self.store([_event("s1", allowed=False, reasons=["r"], warnings=["x"], tool_use_id="1")])
        data = self.summary()
        self.assertEqual((data["allowed_calls_with_warning"], data["denied_calls_with_warning"]), (0, 1))

    def test_capped_events_report_the_true_total(self) -> None:
        self.store([_event("s1", allowed=True, reasons=[], warnings=["w"] * MAX_RECORDED, total=3000, tool_use_id="1")])
        self.assertEqual(self.summary()["warning_items"], 3000)

    def test_an_inconsistent_total_falls_back_to_the_entries(self) -> None:
        events = [
            _event("s1", allowed=True, reasons=[], warnings=["a", "b", "c"], total=1, tool_use_id="1"),
            _event("s1", allowed=True, reasons=[], warnings=["a"], total=True, tool_use_id="2"),
            _event("s1", allowed=True, reasons=[], warnings=["a"], total="5", tool_use_id="3"),
        ]
        self.store(events)
        self.assertEqual(self.summary()["warning_items"], 5)  # 3 + 1 + 1

    def test_malformed_decisions_do_not_crash_or_count(self) -> None:
        bad = _event("s1", allowed=True, reasons=[], warnings=["x"], tool_use_id="1")
        bad["decision"]["warnings"] = "not a list"
        # A decision that is not an object crashes the baseline readers too (pre-existing, not part of I1).
        self.store([bad])
        data = self.summary()
        self.assertEqual((data["warning_items"], data["events_with_warning_data"]), (0, 0))


class TestOlderEventsAreNoData(CountCase):
    def test_a_store_without_the_key_prints_no_data_instead_of_zero(self) -> None:
        self.store([_event("s1", allowed=True, reasons=[], warnings=None)])
        data = self.summary()
        self.assertEqual((data["warning_items"], data["events_with_warning_data"]), (0, 0))
        text = self.cli("summary", "--work-item", "PLAN-018").stdout
        self.assertIn("n/a (no warning data)", text)
        self.assertNotIn("warning_items=0", text)
        out = Path(self.tmp.name) / "trace-summary.md"
        self.cli("export", "--work-item", "PLAN-018", "--out", str(out))
        self.assertIn("n/a (no warning data)", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
