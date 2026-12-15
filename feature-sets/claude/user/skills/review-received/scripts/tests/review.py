#!/usr/bin/env python3
"""Tests of review.py that need no network.

    python3 tests/review.py
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from review import Thread  # noqa: E402

PR = "Anapaya/scion/1"


def suggestion(original, suggested):
    """Returns a comment that holds only a suggested change, as the Reviewable CLI sends it."""
    return {
        "author": {"username": "reviewer", "userKey": "github:1"},
        "codeblocks": [{"originalText": original, "suggestedText": suggested}],
        "key": "-comment",
    }


def thread(*comments):
    return Thread({"key": "-thread", "comments": list(comments)}, PR, own_keys=set())


class WithBodyTest(unittest.TestCase):
    def test_a_comment_with_a_body_stays_the_same(self):
        comment = {"markdownBody": "nit: rename", "codeblocks": []}

        self.assertIs(Thread.with_body(comment), comment)

    def test_a_suggestion_gets_the_suggested_text_as_body(self):
        comment = Thread.with_body(suggestion("files and from", "files or from"))

        self.assertEqual(comment["markdownBody"], "Suggested change:\n\n```\nfiles or from\n```")

    def test_each_suggestion_gets_a_block(self):
        comment = suggestion("a", "b")
        comment["codeblocks"].append({"originalText": "c", "suggestedText": "d"})

        body = Thread.with_body(comment)["markdownBody"]

        self.assertEqual(body.count("Suggested change:"), 2)
        self.assertIn("```\nb\n```", body)
        self.assertIn("```\nd\n```", body)

    def test_the_input_comment_stays_the_same(self):
        comment = suggestion("a", "b")

        Thread.with_body(comment)

        self.assertNotIn("markdownBody", comment)


class SuggestionThreadTest(unittest.TestCase):
    def test_a_thread_that_starts_with_a_suggestion_has_a_topic(self):
        self.assertEqual(thread(suggestion("a", "b")).default_topic(), "Suggested change:")

    def test_a_suggestion_of_another_user_is_not_own(self):
        self.assertEqual(thread(suggestion("a", "b")).own_bodies(), set())


if __name__ == "__main__":
    unittest.main()
