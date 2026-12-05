"""Tests for Wave 2 continuity kernel: active-route, context-sync, stage gating, and PLAN-xxx trace binding."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from sdlc_guard import guard, route_state, trace, trace_binding, trace_cli  # noqa: E402

_ROUTE_SPEC = importlib.util.spec_from_file_location("sdlc_route", ROOT / "scripts" / "sdlc_route.py")
sdlc_route = importlib.util.module_from_spec(_ROUTE_SPEC)
sys.modules["sdlc_route"] = sdlc_route
_ROUTE_SPEC.loader.exec_module(sdlc_route)

ENTRY = ROOT / "scripts" / "sdlc_hook.py"
ROUTE_CLI = ROOT / "scripts" / "sdlc_route.py"
BASE_ENV = {k: v for k, v in os.environ.items() if not k.startswith("SDLC_")}


def _init_repo(path: Path) -> None:
    for args in (
        ("init", "-b", "main"),
        ("config", "user.email", "test@example.com"),
        ("config", "user.name", "Test User"),
    ):
        subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)
    (path / "README.md").write_text("# repo\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "README.md"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(path), "commit", "-m", "chore: init"], check=True, capture_output=True)


class TestRouteCliAndStageGate(unittest.TestCase):
    def test_route_cli_requires_tty_and_is_blocked_in_agent_shell(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            _init_repo(repo)
            env = dict(BASE_ENV, SDLC_TRACE_LEVEL="off", SDLC_REPO_ROOT=str(repo))

            non_tty_devnull = subprocess.run(
                [sys.executable, str(ROUTE_CLI), "init", "--root", str(repo), "--work-id", "PLAN-015", "--type", "framework_change", "--tier", "framework"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, check=False,
            )
            self.assertEqual(non_tty_devnull.returncode, 3)

            non_tty_pipe = subprocess.run(
                [sys.executable, str(ROUTE_CLI), "init", "--root", str(repo), "--work-id", "PLAN-015", "--type", "framework_change", "--tier", "framework"],
                input="", capture_output=True, text=True, env=env, check=False,
            )
            self.assertEqual(non_tty_pipe.returncode, 3)

            for cmd in (
                "python3 scripts/sdlc_route.py approve --ref self",
                "SDLC_ALLOW_PROTECTED_TOOLS=1 git status",
            ):
                ev = guard.parse_event({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": str(repo)})
                d = guard.decide(ev, guard.load_policy(), env, str(repo), False, lambda _: False)
                self.assertFalse(d.allowed, cmd)

    def test_route_cli_lifecycle_stage_gate_symlinks_and_unrouted_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            _init_repo(repo)
            env = dict(BASE_ENV, SDLC_TRACE_LEVEL="off", SDLC_REPO_ROOT=str(repo))
            policy = guard.load_policy()

            # unrouted_write_mode=warn vs enforce
            code_ev = guard.parse_event({"tool_name": "Write", "tool_input": {"file_path": "scripts/new_mod.py"}, "cwd": str(repo)})
            d_warn = guard.decide(code_ev, policy, env, str(repo), False, lambda _: False)
            self.assertTrue(d_warn.allowed)
            self.assertTrue(d_warn.warnings)
            d_enf = guard.decide(code_ev, {**policy, "unrouted_write_mode": "enforce"}, env, str(repo), False, lambda _: False)
            self.assertFalse(d_enf.allowed)

            # Empty --ref rejected
            self.assertEqual(
                sdlc_route.main(
                    ["init", "--root", str(repo), "--work-id", "PLAN-015", "--type", "framework_change", "--tier", "framework", "--pack", "ebmc"],
                    is_tty=lambda: True,
                ),
                0,
            )
            self.assertEqual(sdlc_route.main(["approve", "--root", str(repo), "--ref", "   "], is_tty=lambda: True), 1)

            # Direct Write to .sdlc/active-route.json is ALWAYS blocked even for main.
            direct_route_ev = guard.parse_event({"tool_name": "Write", "tool_input": {"file_path": ".sdlc/active-route.json"}, "cwd": str(repo)})
            self.assertFalse(guard.decide(direct_route_ev, policy, env, str(repo), False, lambda _: False).allowed)

            # While stage=plan & unapproved, code edits are blocked while plan doc writes are allowed.
            self.assertFalse(guard.decide(code_ev, policy, env, str(repo), False, lambda _: False).allowed)
            doc_ev = guard.parse_event({"tool_name": "Write", "tool_input": {"file_path": "docs/plans/plan-015.md"}, "cwd": str(repo)})
            self.assertTrue(guard.decide(doc_ev, policy, env, str(repo), False, lambda _: False).allowed)

            # Symlinked parent directory under docs/plans -> scripts/sdlc_guard is caught even for non-existent child!
            if os.name != "nt":
                (repo / "docs" / "plans").mkdir(parents=True, exist_ok=True)
                (repo / "scripts" / "sdlc_guard").mkdir(parents=True, exist_ok=True)
                (repo / "docs" / "plans" / "escape").symlink_to(repo / "scripts" / "sdlc_guard", target_is_directory=True)
                sym_ev = guard.parse_event({"tool_name": "Write", "tool_input": {"file_path": "docs/plans/escape/evil.py"}, "cwd": str(repo)})
                self.assertFalse(guard.decide(sym_ev, policy, env, str(repo), False, lambda _: False).allowed)

            # Approve -> build unlocks code edits; stage=build without approval_ref blocks again.
            self.assertEqual(
                sdlc_route.main(["approve", "--root", str(repo), "--ref", "Gate 2 approved", "--stage", "build"], is_tty=lambda: True),
                0,
            )
            self.assertTrue(guard.decide(code_ev, policy, env, str(repo), False, lambda _: False).allowed)

            # Test allowed_write_globs restriction
            loaded = route_state.load(repo)
            assert loaded is not None
            loaded["allowed_write_globs"] = ["scripts/**"]
            route_state.save(repo, loaded)
            self.assertFalse(guard.decide(doc_ev, policy, env, str(repo), False, lambda _: False).allowed)
            self.assertTrue(guard.decide(code_ev, policy, env, str(repo), False, lambda _: False).allowed)

            # Route validation rejects bool version and extra keys
            self.assertTrue(route_state.validate({**loaded, "version": True}))
            self.assertTrue(route_state.validate({**loaded, "extra": 1}))

            self.assertEqual(sdlc_route.main(["clear", "--root", str(repo)], is_tty=lambda: True), 0)
            self.assertIsNone(route_state.load(repo))


class TestContextSyncContinuity(unittest.TestCase):
    def _run_hook(self, sub: str, platform: str, payload: dict, env: dict[str, str]) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ENTRY), sub, "--platform", platform],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def test_casual_session_has_zero_noise_until_compact_or_model_switch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            traces = Path(tmp) / "traces"
            repo.mkdir()
            _init_repo(repo)
            env = dict(BASE_ENV, SDLC_TRACE_DIR=str(traces), SDLC_REPO_ROOT=str(repo))

            r1 = self._run_hook(
                "context-sync", "claude",
                {"session_id": "s-casual", "hook_event_name": "UserPromptSubmit", "model": "claude-sonnet-4-6"},
                env,
            )
            self.assertEqual(r1.returncode, 0)
            self.assertEqual(r1.stdout.strip(), "")

            rc = self._run_hook(
                "trace", "claude",
                {"session_id": "s-casual", "hook_event_name": "PreCompact", "trigger": "manual"},
                env,
            )
            self.assertEqual(rc.returncode, 0)

            r2 = self._run_hook(
                "context-sync", "claude",
                {"session_id": "s-casual", "hook_event_name": "UserPromptSubmit", "model": "claude-sonnet-4-6"},
                env,
            )
            out = json.loads(r2.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("[sdlc-state] reason=compact", out)
            self.assertNotIn("@unknown", out)

            r3 = self._run_hook(
                "context-sync", "claude",
                {"session_id": "s-casual", "hook_event_name": "UserPromptSubmit", "model": "claude-sonnet-4-6"},
                env,
            )
            self.assertEqual(r3.stdout.strip(), "")

            # Claude PostModelSwitch -> next UserPromptSubmit detects model switch
            rs = self._run_hook(
                "trace", "claude",
                {"session_id": "s-casual", "hook_event_name": "PostModelSwitch", "to_model": "claude-opus-4-6"},
                env,
            )
            self.assertEqual(rs.returncode, 0)
            r4 = self._run_hook(
                "context-sync", "claude",
                {"session_id": "s-casual", "hook_event_name": "UserPromptSubmit"},
                env,
            )
            out4 = json.loads(r4.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn("[sdlc-state] reason=model_switch", out4)
            self.assertIn("model=claude-opus-4-6", out4)

    def test_antigravity_preinvocation_tracks_route_and_model_switch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            traces = Path(tmp) / "traces"
            repo.mkdir()
            _init_repo(repo)
            env = dict(BASE_ENV, SDLC_TRACE_DIR=str(traces), SDLC_REPO_ROOT=str(repo))
            self.assertEqual(
                sdlc_route.main(
                    ["init", "--root", str(repo), "--work-id", "PLAN-015", "--type", "framework_change", "--tier", "framework"],
                    is_tty=lambda: True,
                ),
                0,
            )

            p1 = self._run_hook(
                "context-sync", "antigravity",
                {"conversationId": "agy-s1", "modelName": "gemini-4-hydrogen", "hookEventName": "PreInvocation"},
                env,
            )
            msg1 = json.loads(p1.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("[sdlc-state] reason=route_change", msg1)
            self.assertIn("work=PLAN-015", msg1)

            p2 = self._run_hook(
                "context-sync", "antigravity",
                {"conversationId": "agy-s1", "modelName": "gemini-4-hydrogen", "hookEventName": "PreInvocation"},
                env,
            )
            self.assertEqual(json.loads(p2.stdout), {})

            p3 = self._run_hook(
                "context-sync", "antigravity",
                {"conversationId": "agy-s1", "modelName": "gemini-4-carbon", "hookEventName": "PreInvocation"},
                env,
            )
            msg3 = json.loads(p3.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("[sdlc-state] reason=model_switch", msg3)
            self.assertIn("model=gemini-4-carbon", msg3)


class TestPlanWorkItemTraceBinding(unittest.TestCase):
    def test_detect_and_bind_plan_work_item_and_export(self) -> None:
        self.assertEqual(trace.detect_work_item({}, "docs/PLAN-015-state-driven-adlc-kernel"), "PLAN-015")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            wt = base / "wt"
            traces = base / "traces"
            repo.mkdir()
            _init_repo(repo)
            subprocess.run(
                ["git", "-C", str(repo), "worktree", "add", "-b", "docs/PLAN-015-x", str(wt), "main"],
                check=True, capture_output=True,
            )

            env = dict(BASE_ENV, SDLC_TRACE_DIR=str(traces))
            trace.record(
                {"session_id": "plan-sess-1", "hook_event_name": "SessionStart", "source": "startup"},
                platform="codex", repo_root=wt, env=env,
            )
            with self.assertRaises(ValueError):
                trace_binding.register(traces, repo, "plan-sess-1", "PLAN-015", wt, None)

            (wt / "docs" / "plans").mkdir(parents=True, exist_ok=True)
            (wt / "docs" / "plans" / "plan-015-demo.md").write_text("# PLAN-015\n", encoding="utf-8")
            trace_binding.register(traces, repo, "plan-sess-1", "PLAN-015", wt, None)

            for evt_name in ("PreToolUse", "PostToolUse"):
                trace.record(
                    {
                        "session_id": "plan-sess-1",
                        "hook_event_name": evt_name,
                        "tool_name": "Bash",
                        "tool_use_id": "tu-plan-1",
                        "tool_input": {"command": "git status"},
                        "cwd": str(wt),
                        **({"tool_response": {"stdout": "ok", "stderr": ""}} if evt_name == "PostToolUse" else {}),
                    },
                    platform="codex", repo_root=wt, env=env,
                )

            out_md = base / "plan-015-trace.md"
            rc = trace_cli.main(
                ["export", "--work-item", "PLAN-015", "--out", str(out_md)],
                trace_dir=traces, repo_root=repo, env=env,
            )
            self.assertEqual(rc, 0)
            self.assertIn("PLAN-015", out_md.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
