#!/usr/bin/env python3
"""Tests the parts of issues.py that need no network.

    python3 tests/offline.py

The tests replace the calls to GitHub with fakes.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import issues  # noqa: E402

PROJECT = {"id": "BOARD", "title": "Test", "number": 1, "status": None, "priority": None}
REPO = "o/r"
SECTIONS = "## Goal\n\nG.\n\n## Scope\n\n- [ ] S.\n\n## Definition of done\n\n- [ ] D.\n"


def remote(number, **fields):
    """A fake `Remote` of an open issue without labels, assignees, parent, or blockers."""
    values = dict(
        number=number, title=f"x: issue {number}", body="Body.", state="open", updated="T0",
        labels=[], assignees=[], parent=None, blocked_by=[], status="", priority="", children=[],
    )
    values.update(fields)
    return issues.Remote(**values)


class Folder(unittest.TestCase):
    """A test with a temporary folder of drafts."""

    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)

    def write(self, relative, front, body=SECTIONS):
        path = os.path.join(self.folder, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as out:
            out.write(f"---\n{front}\n---\n\n{body}")
        return path


class Parse(unittest.TestCase):
    """Read the front matter."""

    def parse(self, front):
        meta, _, unread = issues.parse(f"---\n{front}\n---\n\nBody.")
        return meta, unread

    def test_quoted_list_items_hold_commas_and_brackets(self):
        meta, _ = self.parse('labels: ["a, b", c, "[WIP]", "say \\"hi\\""]')
        self.assertEqual(meta["labels"], ["a, b", "c", "[WIP]", 'say "hi"'])

    def test_bare_brackets_inside_a_list(self):
        meta, _ = self.parse("blocked_by: [[WIP], #5]")
        self.assertEqual(meta["blocked_by"], ["[WIP]", "#5"])

    def test_empty_list_and_empty_value(self):
        meta, unread = self.parse("labels: []\nassignees:\npriority:")
        self.assertEqual((meta["labels"], meta["assignees"], meta["priority"], unread), ([], [], "", []))

    def test_block_list_and_unknown_key_stay_unread(self):
        meta, unread = self.parse("assignees: alice\nlabels:\n  - a\nmilestone: 3")
        self.assertEqual(unread, ["assignees: alice", "  - a", "milestone: 3"])
        self.assertEqual(meta["labels"], [])

    def test_quoted_title(self):
        meta, _ = self.parse('title: "x: a \\"quoted\\": title"')
        self.assertEqual(meta["title"], 'x: a "quoted": title')


class Drafts(Folder):
    """Missing keys, written keys, and references."""

    def setUp(self):
        super().setUp()
        self.write("12-top.sub/01-alpha.md", 'title: "x: alpha"\nissue: https://github.com/o/r/issues/30', "Alpha.\r\nSecond line.\r\n")
        self.write("12-top.sub/01-alpha.sub/01-child.md", "title: x: child\nparent: ../01-alpha.md\nissue:", "Child of #ref:../01-alpha.md and #ref:../02-beta.md.")
        self.write("12-top.sub/02-beta.md", 'title: x: beta\nblocked_by: ["01-alpha.md", "#5", "a/b#6", "01-alpha.sub/01-child.md"]\nissue:', "Beta.")
        self.tree = issues.Tree(os.path.join(self.folder, "12-top.sub"))

    def test_missing_keys_are_none(self):
        alpha = self.tree.drafts[0]
        self.assertEqual((alpha.labels, alpha.assignees, alpha.blocked_by, alpha.state, alpha.status), (None,) * 5)

    def test_body_line_ends(self):
        self.assertEqual(issues.normalize(self.tree.drafts[0].body), "Alpha.\nSecond line.")

    def test_parent_of(self):
        alpha, child, _ = self.tree.walk()
        self.assertEqual((self.tree.parent_of(alpha), self.tree.parent_of(child)), (12, 30))

    def test_refs_resolve_only_with_issue(self):
        child = self.tree.drafts[0].children[0]
        self.assertEqual(self.tree.body_of(child), "Child of #30 and #ref:../02-beta.md.")

    def test_blockers(self):
        beta = self.tree.drafts[1]
        self.assertEqual(self.tree.blockers_of(beta, REPO), (["o/r#30", "o/r#5", "a/b#6"], ["01.01"]))

    def test_set_meta_replaces_and_adds(self):
        beta = self.tree.drafts[1]
        beta.set_meta("issue", "https://github.com/o/r/issues/31")
        beta.set_meta("updated", "2026-01-01T00:00:00Z")
        again = issues.Draft(beta.path, "02", None)
        self.assertEqual((again.issue, again.updated, again.body), (31, "2026-01-01T00:00:00Z", "Beta."))


class Images(Folder):
    """Local images in a body, and the URLs that `apply` writes back."""

    BODY = "See ![a](../img/a.png), ![web](https://x/y.png), ![b](b.png), and ![a again](../img/a.png).\n"

    def draft(self):
        path = self.write("12-top.sub/01-a.md", 'title: "x: a"\nissue: https://github.com/o/r/issues/30', self.BODY)
        return issues.Draft(path, "01", None)

    def test_images_skip_urls_and_repeats(self):
        self.assertEqual(self.draft().images, ["../img/a.png", "b.png"])

    def test_set_body_keeps_front_matter(self):
        draft = self.draft()
        draft.set_body("New.\n")
        again = issues.Draft(draft.path, "01", None)
        self.assertEqual((again.issue, again.title, again.body), (30, "x: a", "New.\n"))

    def test_uploaded_pairs_images_in_order(self):
        remote_body = "See ![a](https://u/1), ![web](https://x/y.png), ![b](https://u/2), and ![a again](https://u/3)."
        expected = "See ![a](https://u/1), ![web](https://x/y.png), ![b](https://u/2), and ![a again](https://u/3).\n"
        self.assertEqual(issues.uploaded(self.BODY, remote_body), expected)

    def test_uploaded_stops_on_other_count(self):
        with self.assertRaises(SystemExit):
            issues.uploaded(self.BODY, "![a](https://u/1)")

    def test_with_body_attaches_from_the_draft_folder(self):
        draft = self.draft()
        sync = issues.Sync(issues.Tree(os.path.join(self.folder, "12-top.sub")), REPO, None)
        with mock.patch.object(issues, "gh", return_value="") as gh:
            sync.with_body(draft, ["issue", "edit", "30"])
        args, kwargs = gh.call_args
        self.assertEqual(args[-4:], ("--attach", "../img/a.png", "--attach", "b.png"))
        self.assertEqual(kwargs["cwd"], os.path.dirname(os.path.abspath(draft.path)))

    def test_take_uploads_writes_the_urls(self):
        draft = self.draft()
        sync = issues.Sync(issues.Tree(os.path.join(self.folder, "12-top.sub")), REPO, None)
        uploaded_body = "See ![a](https://u/1), ![web](https://x/y.png), ![b](https://u/2), and ![a again](https://u/3)."
        with mock.patch.object(issues.Remote, "fetch", return_value=remote(30, body=uploaded_body)):
            sync.take_uploads(draft)
        again = issues.Draft(draft.path, "01", None)
        self.assertEqual((again.images, issues.normalize(again.body)), ([], uploaded_body))

    def test_plan_notes_the_uploads(self):
        self.draft()
        sync = issues.Sync(issues.Tree(os.path.join(self.folder, "12-top.sub")), REPO, None)
        with mock.patch.object(issues.Remote, "fetch", return_value=remote(30, title="x: a")):
            changes, _ = sync.plan()
        self.assertTrue(changes[0].text.endswith("upload 2 images"))


class Compare(Folder):
    """The changes that `plan` finds, with a fake GitHub."""

    def tree(self):
        return issues.Tree(os.path.join(self.folder, "12-top.sub"))

    def plan(self, remotes, board=None):
        sync = issues.Sync(self.tree(), REPO, board)
        with mock.patch.object(issues.Remote, "fetch", side_effect=lambda repo, number, board: remotes[number]):
            changes, conflicts = sync.plan()
        return [change.text.split()[:2] for change in changes], conflicts

    def test_missing_keys_change_nothing(self):
        self.write("12-top.sub/01-a.md", 'title: "x: issue 30"\nparent: "#12"\nissue: https://github.com/o/r/issues/30', "Body.")
        changes, _ = self.plan({30: remote(30, parent=12, state="closed", labels=["l"], assignees=["alice"], blocked_by=["o/r#5"])})
        self.assertEqual(changes, [])

    def test_lists_and_state_change(self):
        front = 'title: "x: issue 30"\nparent: "#12"\nlabels: [new]\nassignees: []\nblocked_by: ["#6"]\nstate: closed\nissue: https://github.com/o/r/issues/30'
        self.write("12-top.sub/01-a.md", front, "Body.")
        changes, _ = self.plan({30: remote(30, parent=12, labels=["old"], assignees=["alice"], blocked_by=["o/r#5"])})
        self.assertEqual(changes, [["unblock", "#30"], ["labels", "#30"], ["assign", "#30"], ["block", "#30"], ["close", "#30"]])

    def test_move_and_block_on_new_drafts_show_in_plan(self):
        self.write("12-top.sub/01-new.md", "title: x: new\nstatus: Todo\nissue:")
        self.write("12-top.sub/01-new.sub/01-old.md", 'title: "x: issue 30"\nparent: ../01-new.md\nblocked_by: [../01-new.md]\nissue: https://github.com/o/r/issues/30', "Body.")
        changes, _ = self.plan({30: remote(30, parent=12)})
        self.assertEqual(changes, [["create", "01"], ["move", "#30"], ["block", "#30"]])

    def test_children_close_before_parents(self):
        self.write("12-top.sub/01-p.md", 'title: "x: issue 30"\nstate: closed\nissue: https://github.com/o/r/issues/30', "Body.")
        self.write("12-top.sub/01-p.sub/01-c.md", 'title: "x: issue 31"\nstate: closed\nissue: https://github.com/o/r/issues/31', "Body.")
        changes, _ = self.plan({30: remote(30, parent=12), 31: remote(31, parent=30)})
        self.assertEqual(changes, [["close", "#31"], ["close", "#30"]])

    def test_conflict_only_with_updated(self):
        self.write("12-top.sub/01-a.md", 'title: "x: issue 30"\nupdated: T0\nissue: https://github.com/o/r/issues/30', "Body.")
        self.write("12-top.sub/02-b.md", 'title: "x: issue 31"\nissue: https://github.com/o/r/issues/31', "Body.")
        _, conflicts = self.plan({30: remote(30, parent=12, updated="T1"), 31: remote(31, parent=12, updated="T1")})
        self.assertEqual(len(conflicts), 1)
        self.assertIn("#30", conflicts[0])

    def test_board_field_none_keeps_and_empty_clears(self):
        board = issues.Board({**PROJECT, "status": {"id": "S", "options": [{"id": "1", "name": "Todo"}]}, "priority": {"id": "P", "options": [{"id": "2", "name": "high"}]}})
        self.write("12-top.sub/01-a.md", 'title: "x: issue 30"\npriority:\nissue: https://github.com/o/r/issues/30', "Body.")
        changes, _ = self.plan({30: remote(30, parent=12, status="Todo", priority="high")}, board)
        self.assertEqual(changes, [["priority", "#30"]])


class Check(Folder):
    """`check` refuses drafts that would edit the wrong issue or lose data."""

    def problems(self):
        tree = issues.Tree(os.path.join(self.folder, "12-top.sub"))

        def gh(*args):
            fake = "[]" if args[0] == "label" else ""
            return fake

        with mock.patch.object(issues, "gh", side_effect=gh):
            problems = issues.check(tree, REPO, None)
        return "\n".join(problems)

    def front(self, issue):
        return f'title: "x: {issue[-2:]}"\nlabels: []\nparent: "#12"\nstatus:\nissue: {issue}'

    def test_issue_of_another_repository(self):
        self.write("12-top.sub/01-a.md", self.front("https://github.com/o/other/issues/30"), "Body.")
        self.assertIn("is in o/other, not in o/r", self.problems())

    def test_bad_issue_url(self):
        self.write("12-top.sub/01-a.md", self.front("#30"), "Body.")
        self.assertIn("is not `https://github.com/<owner>/<repo>/issues/<n>`", self.problems())

    def test_two_drafts_with_one_issue(self):
        self.write("12-top.sub/01-a.md", self.front("https://github.com/o/r/issues/30"), "Body.")
        self.write("12-top.sub/02-b.md", self.front("https://github.com/o/r/issues/30").replace("x: 30", "x: other"), "Body.")
        self.assertIn("the same issue as", self.problems())

    def test_empty_body_of_an_existing_issue(self):
        self.write("12-top.sub/01-a.md", self.front("https://github.com/o/r/issues/30"), "")
        self.assertIn("an empty body would erase", self.problems())

    def test_unread_line(self):
        self.write("12-top.sub/01-a.md", self.front("https://github.com/o/r/issues/30") + "\nassignees: alice", "Body.")
        self.assertIn("cannot read `assignees: alice`", self.problems())


    def test_missing_image(self):
        self.write("12-top.sub/01-a.md", self.front("https://github.com/o/r/issues/30"), "![a](a.png)")
        self.assertIn("the image `a.png` does not exist", self.problems())

    def test_referenced_image_among_the_drafts(self):
        self.write("12-top.sub/01-a.md", self.front("https://github.com/o/r/issues/30"), "![a](a.png)")
        self.write("12-top.sub/a.png", "", "")
        self.write("12-top.sub/b.png", "", "")
        problems = self.problems()
        self.assertNotIn("a.png", problems)
        self.assertIn("b.png: the name is not", problems)


class BoardRace(unittest.TestCase):
    """The board adds an issue on its own while `apply` adds it too."""

    def test_existing_item_after_content_already_exists(self):
        board = issues.Board(PROJECT)
        refused = subprocess.CompletedProcess([], 1, "", "gh: Content already exists in this project")
        items = {"repository": {"issue": {"projectItems": {"nodes": [
            {"id": "OTHER", "project": {"id": "ELSEWHERE"}},
            {"id": "ITEM", "project": {"id": "BOARD"}},
        ]}}}}
        with mock.patch.object(issues, "gh", return_value="NODE"), \
                mock.patch.object(issues.subprocess, "run", return_value=refused), \
                mock.patch.object(issues, "graphql", return_value=items):
            item = board.item(REPO, 7)
        self.assertEqual(item, "ITEM")

    def test_other_errors_stop_the_run(self):
        board = issues.Board(PROJECT)
        failed = subprocess.CompletedProcess([], 1, "", "gh: Something else")
        with mock.patch.object(issues, "gh", return_value="NODE"), \
                mock.patch.object(issues.subprocess, "run", return_value=failed):
            with self.assertRaises(SystemExit):
                board.item(REPO, 7)


class Updated(unittest.TestCase):
    """`updated` covers the issue and its item on the board."""

    def fetch(self, issue_time, item_time):
        board = issues.Board(PROJECT)
        empty = {"totalCount": 0, "nodes": []}
        issue = {
            "number": 7, "title": "x: seven", "body": "", "state": "OPEN", "updatedAt": issue_time,
            "labels": empty, "assignees": empty, "parent": None, "blockedBy": empty, "subIssues": empty,
            "projectItems": {"totalCount": 1, "nodes": [{"updatedAt": item_time, "project": {"id": "BOARD"}, "status": None, "priority": None}]},
        }
        with mock.patch.object(issues, "graphql", return_value={"repository": {"issue": issue}}):
            remote = issues.Remote.fetch(REPO, 7, board)
        return remote.updated

    def test_board_change_after_issue_change(self):
        self.assertEqual(self.fetch("2026-11-12T09:08:03Z", "2026-11-12T09:08:36Z"), "2026-11-12T09:08:36Z")

    def test_issue_change_after_board_change(self):
        self.assertEqual(self.fetch("2026-11-12T09:09:00Z", "2026-11-12T09:08:36Z"), "2026-11-12T09:09:00Z")


class ExportSingle(Folder):
    """`export --single` into the folder of a parent that exists already."""

    def export(self, number):
        remotes = {12: remote(12, title="x: top"), 30: remote(30, parent=12), 31: remote(31, parent=12)}
        with mock.patch.object(issues.Remote, "fetch", side_effect=lambda repo, number, board: remotes[number]):
            folder = issues.export(REPO, number, self.folder, None, single=True)
        return folder

    def test_new_folder_starts_at_01(self):
        folder = self.export(30)
        self.assertEqual(os.listdir(folder), ["01-issue-30.md"])

    def test_existing_folder_appends_after_the_last_draft(self):
        self.write("12-top.sub/03-a.md", 'title: "x: issue 30"\nissue: https://github.com/o/r/issues/30', "Body.")
        folder = self.export(31)
        self.assertEqual(sorted(os.listdir(folder)), ["03-a.md", "04-issue-31.md"])

    def test_existing_draft_of_the_issue_stops(self):
        self.write("12-top.sub/01-a.md", 'title: "x: issue 30"\nissue: https://github.com/o/r/issues/30', "Body.")
        with self.assertRaises(SystemExit):
            self.export(30)


class Helpers(unittest.TestCase):

    def test_slug(self):
        self.assertEqual(issues.slug("api/web: 02.01 Add a cache, now!"), "add-a-cache-now")

    def test_slug_length(self):
        self.assertLessEqual(len(issues.slug("c: " + "word " * 30)), 60)

    def test_short(self):
        self.assertEqual((issues.short("o/r#5", REPO), issues.short("a/b#6", REPO)), ("#5", "a/b#6"))


if __name__ == "__main__":
    unittest.main()
