#!/usr/bin/env python3
"""Tests the `list --json` command, the thread keys, and the review names of threads.py.

    python3 tests/threads.py

The tests run threads.py on a temporary workspace.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

THREADS = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) / "threads.py"
REVIEW = "test-review"


class ListJson(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "a.rs").write_text("one\ntwo\nthree\n")

        # One thread of the agent that waits for no one, and one of the user that waits for us.
        self.ours = self.threads("add", str(self.root / "a.rs"), "1", "🤖 ours")
        self.theirs = self.threads("add", str(self.root / "a.rs"), "2", "3", "nit: theirs", "--author", "reviewer")

    def threads(self, *args):
        command = [sys.executable, "-I", str(THREADS), "--root", str(self.root), "--review", REVIEW, *args]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()

    def test_should_print_only_the_waiting_threads_without_all(self):
        threads = json.loads(self.threads("list", "--json"))

        self.assertEqual([t["key"] for t in threads], [self.theirs])

    def test_should_print_every_thread_with_all_with_the_fields_of_review_threads(self):
        threads = json.loads(self.threads("list", "--all", "--json"))

        self.assertEqual([t["key"] for t in threads], [self.ours, self.theirs])
        thread_id = threads[1]["id"]
        self.assertEqual(
            threads[1],
            {
                "id": thread_id,
                "key": "T2",
                "file": "a.rs",
                "range": {"startLine": 2, "endLine": 3},
                "status": "open",
                "waiting": True,
                "comments": [{"id": f"{thread_id}.c1", "author": "reviewer", "body": "T2: nit: theirs"}],
            },
        )


class Keys(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "a.rs").write_text("one\ntwo\nthree\n")
        self.log = self.root / ".review" / f"{REVIEW}.log.jsonl"

    def threads(self, *args):
        command = [sys.executable, "-I", str(THREADS), "--root", str(self.root), "--review", REVIEW, *args]
        return subprocess.run(command, input="", capture_output=True, text=True)

    def listed(self):
        return json.loads(self.threads("list", "--all", "--json").stdout)

    def extension_thread(self, thread_id):
        """Appends a thread the way the extension writes one, with no key prefix."""
        self.log.parent.mkdir(exist_ok=True)
        event = {"op": "add_thread", "id": thread_id, "file": "a.rs", "range": {"startLine": 1, "endLine": 1}}
        with self.log.open("a") as f:
            f.write(json.dumps({**event, "snapshot": "one", "author": "reviewer", "body": "mine"}) + "\n")

    def test_should_print_the_key_and_put_it_in_front_of_the_body(self):
        first = self.threads("add", str(self.root / "a.rs"), "1", "🤖 a").stdout.strip()
        second = self.threads("add", str(self.root / "a.rs"), "2", "🤖 b").stdout.strip()

        self.assertEqual((first, second), ("T1", "T2"))
        self.assertEqual([t["comments"][0]["body"] for t in self.listed()], ["T1: 🤖 a", "T2: 🤖 b"])

    def test_should_count_a_thread_of_the_extension_in_the_keys(self):
        self.extension_thread("ext-1")

        key = self.threads("add", str(self.root / "a.rs"), "2", "🤖 a").stdout.strip()

        self.assertEqual(key, "T2")
        self.assertEqual([(t["key"], t["comments"][0]["body"]) for t in self.listed()], [("T1", "mine"), ("T2", "T2: 🤖 a")])

    def test_should_count_a_repeated_id_once_as_the_extension_does(self):
        self.extension_thread("ext-1")
        self.extension_thread("ext-1")
        self.extension_thread("ext-2")

        self.assertEqual([(t["id"], t["key"]) for t in self.listed()], [("ext-1", "T1"), ("ext-2", "T2")])

    def test_should_take_the_key_or_the_id_of_a_thread(self):
        self.extension_thread("ext-1")
        self.extension_thread("ext-2")

        self.threads("resolve", "T1")
        self.threads("reply", "ext-2", "🤖 answer")

        [first, second] = self.listed()
        self.assertEqual(first["status"], "resolved")
        self.assertEqual(second["comments"][-1]["body"], "🤖 answer")

    def test_should_stop_on_a_key_that_names_no_thread(self):
        self.extension_thread("ext-1")

        result = self.threads("resolve", "T9")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no thread has the key or ID T9", result.stderr)


class ReviewName(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)

    def threads(self, *args):
        command = [sys.executable, "-I", str(THREADS), "--root", str(self.root), *args]
        return subprocess.run(command, capture_output=True, text=True)

    def test_should_turn_each_slash_of_a_branch_name_into_a_dash(self):
        result = self.threads("use", "user/topic-review")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.root / ".review" / "user-topic-review.log.jsonl").is_file())
        state = json.loads((self.root / ".review" / "state.json").read_text())
        self.assertEqual(state, {"active": "user-topic-review"})

    def test_should_reject_a_name_that_starts_with_a_dot(self):
        result = self.threads("use", ".hidden")

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not a valid review name", result.stderr)


if __name__ == "__main__":
    unittest.main()
