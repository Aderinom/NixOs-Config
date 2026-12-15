#!/usr/bin/env python3
"""Tests skills.py.

    python3 tests/skills.py
"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skills import FAMILIES, Entry, Frontmatter, Index, Skill, read_skills, run_readme  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "skills.py"


def skill_md(name: str, summary: str = "Does a thing.") -> str:
    return f"""---
name: {name}
description: Does a thing. Use when the user asks.
metadata:
  summary: {summary}
---

# {name}
"""


class FrontmatterTests(unittest.TestCase):
    def test_reads_plain_keys(self):
        fields = Frontmatter.parse("---\nname: a\ndescription: b: c\n---\nbody\n")
        self.assertEqual(fields, {"name": "a", "description": "b: c"})

    def test_reads_a_nested_block(self):
        fields = Frontmatter.parse("---\nmetadata:\n  group: Design\n  summary: x\n---\n")
        self.assertEqual(fields, {"metadata": {"group": "Design", "summary": "x"}})

    def test_strips_quotes(self):
        fields = Frontmatter.parse("---\nname: \"a\"\ndescription: 'b'\n---\n")
        self.assertEqual(fields, {"name": "a", "description": "b"})

    def test_rejects_a_file_without_frontmatter(self):
        with self.assertRaises(ValueError):
            Frontmatter.parse("# Title\n")

    def test_rejects_an_unclosed_frontmatter(self):
        with self.assertRaises(ValueError):
            Frontmatter.parse("---\nname: a\n")

    def test_rejects_an_indented_line_without_a_key(self):
        with self.assertRaises(ValueError):
            Frontmatter.parse("---\n  group: x\n---\n")


class SkillTests(unittest.TestCase):
    def test_reads_the_metadata(self):
        skill = Skill.parse(skill_md("review-own", "Reviews."))
        self.assertEqual(skill, Skill("review-own", "Does a thing. Use when the user asks.", "Reviews."))
        self.assertEqual(skill.family, "review")

    def test_a_valid_skill_has_no_problems(self):
        self.assertEqual(Skill.parse(skill_md("review-own")).problems("review-own"), [])

    def test_finds_a_name_that_differs_from_the_folder(self):
        problems = Skill.parse(skill_md("review-own")).problems("other")
        self.assertEqual(len(problems), 1)
        self.assertIn("differs from the folder", problems[0])

    def test_finds_a_missing_metadata_block(self):
        skill = Skill.parse("---\nname: task-a\ndescription: b\n---\n")
        self.assertEqual(skill.problems("task-a"), ["has no metadata.summary"])

    def test_finds_a_pipe_in_the_summary(self):
        problems = Skill.parse(skill_md("review-own", summary="a | b")).problems("review-own")
        self.assertIn("holds a |", problems[0])

    def test_finds_a_name_without_a_family(self):
        problems = Skill.parse(skill_md("retro")).problems("retro")
        self.assertEqual(len(problems), 1)
        self.assertIn("does not start with", problems[0])

    def test_finds_an_unknown_family(self):
        problems = Skill.parse(skill_md("misc-retro")).problems("misc-retro")
        self.assertEqual(len(problems), 1)
        self.assertIn("does not start with", problems[0])


class IndexTests(unittest.TestCase):
    SKILLS = [
        Skill("review-zeta", "d", "Z."),
        Skill("review-alpha", "d", "A longer summary."),
        Skill("task-plan", "d", "Plans."),
    ]

    def test_orders_families_by_the_map_and_skills_by_name(self):
        index = Index.build(self.SKILLS)
        self.assertEqual(list(index.families), ["task", "review"])
        self.assertEqual([entry.name for entry in index.families["review"]], ["review-alpha", "review-zeta"])

    def test_puts_the_line_of_the_family_under_its_heading(self):
        lines = Index.build(self.SKILLS).serialize().split("\n")
        heading = lines.index("## task")
        self.assertEqual(lines[heading + 2], FAMILIES["task"])

    def test_pads_each_column_to_its_widest_cell(self):
        lines = Index.table([Entry("alpha", "A longer summary."), Entry("zeta", "Z.")])
        self.assertEqual(
            lines,
            [
                "| Skill   | What it does      |",
                "| ------- | ----------------- |",
                "| `alpha` | A longer summary. |",
                "| `zeta`  | Z.                |",
            ],
        )

    def test_output_reads_back_into_the_same_model(self):
        index = Index.build(self.SKILLS)
        self.assertEqual(Index.parse(index.serialize()), index)


class ReadmeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for name in ["review-own", "task-plan"]:
            (self.root / name).mkdir()
        (self.root / "review-own" / "SKILL.md").write_text(skill_md("review-own"))
        (self.root / "task-plan" / "SKILL.md").write_text(skill_md("task-plan"))

    def tearDown(self):
        self.tmp.cleanup()

    def run_quietly(self, check: bool) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return run_readme(self.root, check)

    def test_skips_links_and_folders_without_a_skill(self):
        (self.root / "synced" / "inner").mkdir(parents=True)
        (self.root / "synced" / "inner" / "SKILL.md").write_text(skill_md("task-inner"))
        (self.root / "extra").symlink_to(self.root / "review-own")
        skills, problems = read_skills(self.root)
        self.assertEqual([skill.name for skill in skills], ["review-own", "task-plan"])
        self.assertEqual(problems, [])

    def test_writes_the_readme(self):
        self.assertEqual(self.run_quietly(check=False), 0)
        index = Index.parse((self.root / "README.md").read_text())
        self.assertEqual(list(index.families), ["task", "review"])

    def test_check_writes_nothing_and_fails_on_a_change(self):
        self.assertEqual(self.run_quietly(check=True), 1)
        self.assertFalse((self.root / "README.md").exists())

    def test_check_passes_on_a_current_readme(self):
        self.run_quietly(check=False)
        self.assertEqual(self.run_quietly(check=True), 0)

    def test_a_problem_stops_the_write(self):
        (self.root / "review-own" / "SKILL.md").write_text(skill_md("misc-own"))
        self.assertEqual(self.run_quietly(check=False), 2)
        self.assertFalse((self.root / "README.md").exists())

    def test_command_line_check(self):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "readme", "--check", "--root", str(self.root)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("+## review", result.stdout)


if __name__ == "__main__":
    unittest.main()
