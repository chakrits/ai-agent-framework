"""Guard analysis properties (PLAN-013 round 6): the marker-aware reading never loses a finding of the legacy reading,
a '#' that is not a comment cannot hide a redirect, and analysis time stays linear with a hard size limit."""

from __future__ import annotations

import importlib.util
import os
import random
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from sdlc_guard import commands, guard  # noqa: E402

_spec = importlib.util.spec_from_file_location("guard_diff_fuzz", ROOT / "scripts" / "guard_diff_fuzz.py")
fuzz = importlib.util.module_from_spec(_spec)
_saved_path = list(sys.path)  # the script's import-isolation block removes its own directory from sys.path
_spec.loader.exec_module(fuzz)
sys.path[:] = _saved_path

POLICY = guard.load_policy()
DEV = "dev-coding-agent"
PROTECTED = "scripts/sdlc_guard/guard.py"


def decide(command: str, role: str | None = None, *, tool: str = "Bash"):
    payload = {"tool_name": tool, "cwd": "/r", "tool_input": {"command": command}}
    if role:
        payload["agent_type"] = role
    return guard.decide(guard.parse_event(payload), POLICY, {}, "/r", False, lambda _rel: False)


def legacy_facts(command: str, family: str) -> commands.CommandFacts:
    facts = commands.CommandFacts(family=family, raw=command)
    text = commands._strip_heredocs(command) if family == "posix" else command
    commands._analyze_pass(facts, text, family, marked=False)
    return facts


class TestSupersetOfLegacyReading(unittest.TestCase):
    """Whatever the legacy (whitespace) reading finds, the combined analysis finds too."""

    def check(self, command: str, family: str) -> None:
        legacy = legacy_facts(command, family)
        both = commands.analyze(command, family)
        self.assertLessEqual(legacy.write_targets, both.write_targets, command)
        self.assertLessEqual(legacy.path_tokens, both.path_tokens, command)
        self.assertLessEqual(legacy.assignments, both.assignments, command)
        self.assertLessEqual(legacy.unresolved_writes, both.unresolved_writes, command)
        self.assertLessEqual({tuple(s) for s in legacy.segments}, {tuple(s) for s in both.segments}, command)

    def test_generated_posix_commands(self) -> None:
        rng = random.Random(11)
        for _ in range(1500):
            self.check(fuzz.generate_posix(rng), "posix")

    def test_generated_powershell_and_cmd_commands(self) -> None:
        rng = random.Random(12)
        for _ in range(400):
            command = fuzz.generate_windows(rng)
            self.check(command, "powershell")
            self.check(command, "cmd")


class TestCommentStripperCannotHideRedirects(unittest.TestCase):
    """S5-01: a '#' that the shell does not treat as a comment must not hide the rest of the command."""

    SHAPES = (
        "${{x:- #}}; echo x>{p}",
        "$((2 #)); echo x>{p}",
        '"$(echo " #")"; echo x>{p}',
        "echo ${{y:-a #b}}; echo x>{p}",
        "echo `echo #`; echo x>{p}",
        "echo ${{y:-a #b}}; echo x >>| {p}",
        "$((2 #)); echo x &>{p}",
    )

    def test_glued_redirects_after_a_hash_that_is_not_a_comment_are_blocked(self) -> None:
        for role in (None, DEV):
            for shape in self.SHAPES:
                with self.subTest(role=role or "main", shape=shape):
                    self.assertFalse(decide(shape.format(p=PROTECTED), role).allowed)

    def test_real_comments_still_do_not_hide_or_block_anything(self) -> None:
        self.assertFalse(decide("# don't worry\necho x>" + PROTECTED).allowed)
        self.assertFalse(decide("echo x>" + PROTECTED + " # trailing").allowed)
        for command in ("# it's fine\necho ok", "echo a#b", "echo ${#PATH}", "echo $#", "echo x > docs/plans/a.md # note"):
            with self.subTest(command=command):
                result = decide(command)
                self.assertTrue(result.allowed, result.reason)

    def test_comment_text_alone_never_reports_an_unreadable_redirect(self) -> None:
        facts = commands.analyze("echo x # arrow ->\necho y", "posix")
        self.assertEqual(facts.unreadable_redirects, [])


class TestEverydayCommandsStayAllowed(unittest.TestCase):
    def test_everyday_commands(self) -> None:
        for command in fuzz.EVERYDAY:
            for role in (None, DEV):
                with self.subTest(role=role or "main", command=command):
                    result = decide(command, role)
                    self.assertTrue(result.allowed, result.reason)


class TestDescriptorNumbersStayAttached(unittest.TestCase):
    """The look-back in the marker pass is limited to a few characters; a descriptor number must still stay attached."""

    def test_descriptor_after_a_long_prefix(self) -> None:
        for prefix_length in (0, 5, 23, 24, 25, 100, 5000):
            command = "echo " + "a" * prefix_length + " 2>docs/plans/a.md"
            with self.subTest(prefix_length=prefix_length):
                facts = commands.analyze(command, "posix")
                self.assertIn("docs/plans/a.md", facts.write_targets)
                self.assertTrue(all(token != "2" for segment in facts.segments for token in segment))

    def test_wide_descriptors(self) -> None:
        for command in ("echo x 12>docs/plans/a.md", "echo x 100>>docs/plans/a.md"):
            facts = commands.analyze(command, "posix")
            self.assertIn("docs/plans/a.md", facts.write_targets, command)


class TestSizeLimitAndTime(unittest.TestCase):
    def test_limit_covers_the_measured_safe_size(self) -> None:
        # Round 6 measured 200 KB commands of every tested shape well under 5 s; the limit must not be set below that.
        self.assertGreaterEqual(commands.MAX_ANALYZED_CHARS, 200_000)
        self.assertLessEqual(commands.MAX_ANALYZED_CHARS, 1_000_000)

    def test_command_over_the_limit_is_refused(self) -> None:
        with mock.patch.object(commands, "MAX_ANALYZED_CHARS", 2000):
            result = decide("echo " + "a" * 2001)
            self.assertFalse(result.allowed)
            self.assertIn("cannot be analysed in time", result.reason)
            for role in (None, DEV):
                self.assertFalse(decide("echo x > docs/plans/a.md\n" + "#" * 2000, role).allowed)

    def test_command_at_the_limit_is_still_analysed(self) -> None:
        with mock.patch.object(commands, "MAX_ANALYZED_CHARS", 2000):
            result = decide("echo " + "a" * 1995)
            self.assertTrue(result.allowed, result.reason)

    def test_analysis_time_is_not_quadratic(self) -> None:
        # Before round 6 these took about 8 s and 10 s on a developer machine; now well under a second.
        shapes = {
            "operators": "echo a " + " ".join(f">f{i}" for i in range(8000)),
            "segments": "; ".join(f"echo {i}" for i in range(16000)),
        }
        for name, command in shapes.items():
            with self.subTest(shape=name):
                started = time.perf_counter()
                commands.analyze(command, "posix")
                self.assertLess(time.perf_counter() - started, 3.0, f"{name} analysis is too slow")


if __name__ == "__main__":
    unittest.main()
