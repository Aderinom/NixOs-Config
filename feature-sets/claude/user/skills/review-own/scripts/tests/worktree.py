#!/usr/bin/env python3
"""Tests of worktree.py. They run git in temporary folders and need no network.

    python3 tests/worktree.py
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from worktree import LOCK, ReviewWorktree  # noqa: E402


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


class ReviewWorktreeTest(unittest.TestCase):
    def setUp(self):
        # Keep the git config of the user out of the tests.
        self.folder = tempfile.TemporaryDirectory()
        base = Path(self.folder.name)
        config = base / "gitconfig"
        config.write_text("[user]\n\tname = test\n\temail = test@example.com\n")
        self.env = {"GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"}
        self.saved_env = {key: os.environ.get(key) for key in self.env}
        os.environ.update(self.env)

        # A main checkout with one commit and an ignored build folder.
        self.root = base / "repo"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        (self.root / "lib.rs").write_text("old\n")
        (self.root / ".gitignore").write_text("target/\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-q", "-m", "first")
        self.commit = git(self.root, "rev-parse", "HEAD").strip()

    def tearDown(self):
        for key, value in self.saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

        self.folder.cleanup()

    def worktree(self, name="review"):
        return self.root / ".claude" / "worktrees" / name

    def test_should_create_and_lock_a_clean_worktree_without_a_patch(self):
        prepared = ReviewWorktree.prepare(self.root)

        self.assertEqual(prepared.worktree, self.worktree())
        self.assertEqual(prepared.commit, self.commit)
        self.assertIsNone(prepared.patch)
        self.assertTrue((self.worktree() / LOCK).exists())
        self.assertEqual(git(self.worktree(), "rev-parse", "HEAD").strip(), self.commit)

    def test_should_apply_the_uncommitted_and_untracked_changes_in_the_worktree(self):
        (self.root / "lib.rs").write_text("new\n")
        (self.root / "added.rs").write_text("added\n")

        prepared = ReviewWorktree.prepare(self.root)

        self.assertEqual(prepared.patch, self.root / "_local" / "main" / "review.patch")
        self.assertEqual((self.worktree() / "lib.rs").read_text(), "new\n")
        self.assertEqual((self.worktree() / "added.rs").read_text(), "added\n")

    def test_should_apply_an_untracked_file_if_the_repository_ignores_the_worktrees(self):
        (self.root / ".gitignore").write_text("target/\n.claude/worktrees\n_local\n")
        git(self.root, "commit", "-q", "-am", "ignore")
        (self.root / "added.rs").write_text("added\n")

        ReviewWorktree.prepare(self.root)

        self.assertEqual((self.worktree() / "added.rs").read_text(), "added\n")

    def test_should_keep_the_index_of_the_main_checkout(self):
        (self.root / "added.rs").write_text("added\n")

        ReviewWorktree.prepare(self.root)

        self.assertEqual(git(self.root, "status", "--porcelain", "--", "added.rs"), "?? added.rs\n")

    def test_should_take_the_next_worktree_if_the_first_is_locked(self):
        ReviewWorktree.prepare(self.root)

        prepared = ReviewWorktree.prepare(self.root)

        self.assertEqual(prepared.worktree, self.worktree("review-2"))

    def test_should_reset_a_used_worktree_but_keep_the_ignored_files(self):
        ReviewWorktree.prepare(self.root)
        ReviewWorktree.release(self.worktree())
        (self.worktree() / "lib.rs").write_text("left over\n")
        (self.worktree() / "stray.rs").write_text("stray\n")
        (self.worktree() / "target").mkdir()
        (self.worktree() / "target" / "cache").write_text("cache\n")

        ReviewWorktree.prepare(self.root)

        self.assertEqual((self.worktree() / "lib.rs").read_text(), "old\n")
        self.assertFalse((self.worktree() / "stray.rs").exists())
        self.assertTrue((self.worktree() / "target" / "cache").exists())
        self.assertTrue((self.worktree() / LOCK).exists())

    def test_should_free_the_worktree_on_release(self):
        ReviewWorktree.prepare(self.root)

        ReviewWorktree.release(self.worktree())

        self.assertFalse((self.worktree() / LOCK).exists())
        self.assertEqual(ReviewWorktree.prepare(self.root).worktree, self.worktree())

    def test_should_change_nothing_on_a_dry_run(self):
        (self.root / "lib.rs").write_text("new\n")

        prepared = ReviewWorktree.prepare(self.root, dry_run=True)

        self.assertEqual(prepared.worktree, self.worktree())
        self.assertIsNotNone(prepared.patch)
        self.assertFalse(self.worktree().exists())
        self.assertFalse(prepared.patch.exists())


if __name__ == "__main__":
    unittest.main()
