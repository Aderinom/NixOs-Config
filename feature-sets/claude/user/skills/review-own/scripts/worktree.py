#!/usr/bin/env python3
"""Prepares and releases the review worktree of the `review-own` skill.

    worktree.py prepare [--root <path>] [--dry-run]
    worktree.py release <worktree> [--dry-run]

`prepare` takes the first review worktree without a lock: `.claude/worktrees/review`, then
`review-2`, `review-3`, and so on. If the worktree does not exist, `prepare` creates it, detached.

`prepare` then locks the worktree with the file `.review-lock`, and resets it to `HEAD` of the main
checkout. The reset keeps the ignored files, so the build cache stays warm.

If the main checkout has uncommitted changes, `prepare` writes them to
`_local/<branch>/review.patch`, with the untracked files. Then it applies the patch in the worktree.

`prepare` prints the worktree, the commit, and the patch.

`release` deletes the lock of the worktree.

`--root` is the main checkout. The default is the checkout of the current directory.
"""

import argparse
import itertools
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

LOCK = ".review-lock"
WORKTREES = Path(".claude") / "worktrees"

# The patch leaves out the review worktrees and the local files, also in a repository that does
# not ignore them.
EXCLUDED = (f":(exclude){WORKTREES}", ":(exclude)_local")


@dataclass
class Prepared:
    """A locked review worktree at the commit of the main checkout."""

    worktree: Path
    commit: str
    patch: Path | None


class ReviewWorktree:
    """The review worktrees of one main checkout."""

    @staticmethod
    def prepare(root: Path, dry_run: bool = False) -> Prepared:
        commit = git(root, "rev-parse", "HEAD").decode().strip()
        worktree = ReviewWorktree.find_free_worktree(root)
        changes = ReviewWorktree.diff_uncommitted_changes(root)

        # The patch sits next to the TODO.md of the branch.
        branch = git(root, "branch", "--show-current").decode().strip() or "detached"
        patch = root / "_local" / branch / "review.patch" if changes else None

        if dry_run:
            return Prepared(worktree, commit, patch)

        # Create and lock the worktree.
        if not worktree.exists():
            git(root, "worktree", "add", "--detach", str(worktree), commit)

        with open(worktree / LOCK, "x"):
            pass

        # Reset the worktree, but keep the lock and the build cache.
        git(worktree, "checkout", "--detach", "--force", commit)
        git(worktree, "clean", "-fd", "-e", LOCK)

        if patch:
            patch.parent.mkdir(parents=True, exist_ok=True)
            patch.write_bytes(changes)
            git(worktree, "apply", "--binary", str(patch))

        return Prepared(worktree, commit, patch)

    @staticmethod
    def release(worktree: Path, dry_run: bool = False) -> Path:
        lock = worktree / LOCK
        if not dry_run:
            lock.unlink()

        return lock

    @staticmethod
    def find_free_worktree(root: Path) -> Path:
        for number in itertools.count(1):
            name = "review" if number == 1 else f"review-{number}"
            worktree = root / WORKTREES / name

            # A lock means that another review uses the worktree.
            if not (worktree / LOCK).exists():
                return worktree

        raise AssertionError("unreachable")

    @staticmethod
    def diff_uncommitted_changes(root: Path) -> bytes:
        # Mark the untracked files in a copy of the index, so the index of the user stays the same.
        # `git add` rejects an exclude of an ignored folder, so list the untracked files first.
        index = git(root, "rev-parse", "--git-path", "index").decode().strip()
        untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", ".", *EXCLUDED)
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "index"
            shutil.copy(root / index, copy)
            env = {**os.environ, "GIT_INDEX_FILE": str(copy)}
            if untracked:
                list_file = Path(folder) / "untracked"
                list_file.write_bytes(untracked)
                git(root, "add", "-N", f"--pathspec-from-file={list_file}", "--pathspec-file-nul", env=env)

            diff = git(root, "diff", "--binary", "HEAD", "--", ".", *EXCLUDED, env=env)

        return diff


def git(cwd: Path, *args: str, env: dict[str, str] | None = None) -> bytes:
    result = subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)
    return result.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--root", type=Path)
    prepare.add_argument("--dry-run", action="store_true")
    release = commands.add_parser("release")
    release.add_argument("worktree", type=Path)
    release.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        if args.command == "prepare":
            root = args.root or Path(git(Path.cwd(), "rev-parse", "--show-toplevel").decode().strip())
            prepared = ReviewWorktree.prepare(root.resolve(), args.dry_run)
            print(f"worktree: {prepared.worktree}")
            print(f"commit: {prepared.commit}")
            print(f"patch: {prepared.patch or 'none'}")
        else:
            lock = ReviewWorktree.release(args.worktree.resolve(), args.dry_run)
            print(f"released: {lock}")
    except subprocess.CalledProcessError as error:
        print(f"git {' '.join(error.cmd[1:])} failed:\n{error.stderr.decode()}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
