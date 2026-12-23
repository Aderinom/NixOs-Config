#!/usr/bin/env python3
"""Tests transcript.py.

    python3 tests/transcript.py

The tests run transcript.py on transcripts in a temporary folder.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "transcript.py"


def user(content, **extra):
    return {"type": "user", "message": {"role": "user", "content": content}, **extra}


def assistant(*blocks, **extra):
    return {"type": "assistant", "message": {"role": "assistant", "content": list(blocks)}, **extra}


def tool_use(tool_id, name, **given):
    return {"type": "tool_use", "id": tool_id, "name": name, "input": given}


def tool_error(tool_id, text):
    return user([{"type": "tool_result", "tool_use_id": tool_id, "is_error": True, "content": text}])


class Workspace(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)

    def run_script(self, *args, home=None):
        env = {**os.environ, "HOME": str(home)} if home else None
        command = [sys.executable, "-I", str(SCRIPT), *args]
        return subprocess.run(command, capture_output=True, text=True, env=env)

    def digest(self, entries, *args):
        """Writes `entries` as a transcript, and returns the lines of its digest."""
        path = self.root / "t.jsonl"
        path.write_text("".join((e if isinstance(e, str) else json.dumps(e)) + "\n" for e in entries))
        result = self.run_script("digest", str(path), *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()


class Digest(Workspace):
    def test_should_print_a_message_of_the_user_with_its_line(self):
        lines = self.digest([{"type": "queue-operation"}, user("Fix the cache.")])

        self.assertEqual(lines, ["2 user: Fix the cache."])

    def test_should_print_a_slash_command_with_its_arguments(self):
        text = "<command-message>review-peer</command-message>\n<command-name>/review-peer</command-name>\n<command-args>12</command-args>"

        self.assertEqual(self.digest([user(text)]), ["1 user: /review-peer 12"])

    def test_should_print_only_the_place_of_a_selection(self):
        selection = "<ide_selection>The user selected the lines 3 to 5 from /src/cache.rs:\nfn get() {}\n</ide_selection>"

        lines = self.digest([user([{"type": "text", "text": selection}, {"type": "text", "text": "Why?"}])])

        self.assertEqual(lines, ["1 user: selection: /src/cache.rs lines 3 to 5", "1 user: Why?"])

    def test_should_skip_the_messages_of_the_harness_and_of_subagents(self):
        entries = [
            user([{"type": "text", "text": "<ide_opened_file>The user opened a file.</ide_opened_file>"}]),
            user([{"type": "text", "text": "<system-reminder>x</system-reminder>"}]),
            user("Stop hook feedback: x", isMeta=True),
            user("This session is being continued", isCompactSummary=True),
            user("A prompt of a subagent.", isSidechain=True),
            "not json",
        ]

        self.assertEqual(self.digest(entries), [])

    def test_should_print_an_interrupt(self):
        lines = self.digest([user([{"type": "text", "text": "[Request interrupted by user]"}])])

        self.assertEqual(lines, ["1 interrupt: [Request interrupted by user]"])

    def test_should_sort_tool_errors_into_denied_blocked_and_failed_with_their_call(self):
        entries = [
            assistant(tool_use("a", "Bash", command="git push", description="Push the branch")),
            tool_error("a", "The user doesn't want to proceed with this tool use."),
            assistant(tool_use("b", "Bash", command="rm -rf build")),
            tool_error("b", "Permission for this action was denied by the Claude Code auto mode classifier."),
            assistant(tool_use("c", "Read", file_path="/src/gone.rs")),
            tool_error("c", [{"type": "text", "text": "File does not exist."}]),
        ]

        self.assertEqual(
            self.digest(entries),
            [
                "2 denied: Bash (Push the branch): The user doesn't want to proceed with this tool use.",
                "4 blocked: Bash (rm -rf build): Permission for this action was denied by the Claude Code auto mode classifier.",
                "6 failed: Read (/src/gone.rs): File does not exist.",
            ],
        )

    def test_should_print_each_error_of_a_stop_hook_and_skip_a_hook_without_errors(self):
        entries = [
            {"type": "system", "subtype": "stop_hook_summary", "hookErrors": ["Rule A.", "Rule B."]},
            {"type": "system", "subtype": "stop_hook_summary", "hookErrors": []},
        ]

        self.assertEqual(self.digest(entries), ["1 hook: Rule A.", "1 hook: Rule B."])

    def test_should_print_a_compaction(self):
        lines = self.digest([{"type": "system", "subtype": "compact_boundary"}])

        self.assertEqual(lines, ["1 compact: the session was compacted"])

    def test_should_print_the_text_of_claude_only_with_replies(self):
        entries = [assistant({"type": "text", "text": "Done."}, {"type": "thinking", "thinking": "hm"})]

        self.assertEqual(self.digest(entries), [])
        self.assertEqual(self.digest(entries, "--replies"), ["1 reply: Done."])

    def test_should_join_the_lines_and_cut_the_text_to_the_width(self):
        lines = self.digest([user("first\nsecond line of text")], "--width", "15")

        self.assertEqual(lines, ["1 user: first ⏎ second…"])


class NewestPath(Workspace):
    def test_should_print_the_newest_transcript_of_the_directory(self):
        folder = self.root / ".claude" / "projects" / "-work-my-repo"
        folder.mkdir(parents=True)
        (folder / "old.jsonl").write_text("")
        time.sleep(0.01)
        (folder / "new.jsonl").write_text("")
        os.utime(folder / "old.jsonl", (0, 0))

        result = self.run_script("path", "/work/my.repo", home=self.root)

        self.assertEqual(result.stdout.strip(), str(folder / "new.jsonl"))

    def test_should_stop_if_the_directory_has_no_transcript(self):
        result = self.run_script("path", "/work/none", home=self.root)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no transcript", result.stderr)


if __name__ == "__main__":
    unittest.main()
