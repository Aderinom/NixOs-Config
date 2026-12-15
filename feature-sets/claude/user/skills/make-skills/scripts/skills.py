#!/usr/bin/env python3
"""Builds the README of the skills folder from the frontmatter of each skill.

    skills.py readme [--check] [--root <dir>]

`readme` reads the `SKILL.md` of each skill folder into a `Skill`. It builds an `Index` from the
skills and writes it to `README.md` in the skills folder, with one table per family.

With `--check`, `readme` prints a diff and writes no file. It exits with 1 if the README changes.

A skill folder is a real folder with a `SKILL.md`. Links and other folders stay out, so the extra
skills of other feature sets and the `synced/` folder do not show up.

The name of each skill starts with a key of `FAMILIES` and a `-`. Its `metadata.summary` is one
sentence.

If a skill breaks one of these rules, `readme` lists the problems, writes nothing, and exits with 2.

The frontmatter parser reads only `key: value` lines, with one level of nesting.
"""

import argparse
import difflib
import re
import sys
from dataclasses import dataclass
from pathlib import Path

# The name prefixes, in the order of the README, with the line under each heading. A shared prefix
# sorts a family together in the `/` menu and in the folder.
FAMILIES = {
    "task": "Plan a task, run it in steps, and look back on it.",
    "design": "Work out a design before the code.",
    "make": "Make something new, such as tests, issues, or a diagram.",
    "code": "Keep code in shape: its layout, its structure, and its dependencies.",
    "review": "Review code: your own change, the PR of a colleague, or the comments on your PR.",
    "util": "Helpers that other skills load. You can also call them yourself.",
}

INTRO = [
    "# Skills",
    "",
    "Claude Code loads each folder here as a skill, through the link `~/.claude/skills`.",
    "",
    "`make-skills/scripts/skills.py readme` writes this file from the name and the summary of each `SKILL.md`.",
]

HEADER = ("Skill", "What it does")
ROW = re.compile(r"^\| `([^`]+)` +\| (.*) \|$")


@dataclass
class Skill:
    """The frontmatter of one `SKILL.md`."""

    name: str
    description: str
    summary: str

    @classmethod
    def parse(cls, source: str) -> "Skill":
        """Reads a `SKILL.md`. Raises `ValueError` if it has no frontmatter."""
        fields = Frontmatter.parse(source)
        metadata = fields.get("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}
        return cls(fields.get("name", ""), fields.get("description", ""), metadata.get("summary", ""))

    @property
    def family(self) -> str:
        """The prefix of the name before the first `-`."""
        return self.name.partition("-")[0]

    def problems(self, folder: str) -> list[str]:
        """Returns each rule of the module doc that the skill breaks."""
        found = []
        if self.name != folder:
            found.append(f"name {self.name!r} differs from the folder {folder!r}")
        if "-" not in self.name or self.family not in FAMILIES:
            found.append(f"name {self.name!r} does not start with one of {list(FAMILIES)} and a -")
        if not self.description:
            found.append("has no description")
        if not self.summary:
            found.append("has no metadata.summary")

        # A pipe ends the table cell early.
        if "|" in self.summary:
            found.append("metadata.summary holds a |")
        return found


class Frontmatter:
    """Reads the YAML frontmatter of a `SKILL.md`."""

    @staticmethod
    def parse(source: str) -> dict:
        """Returns the keys between the `---` lines at the top.

        A key with no value and indented lines below it maps to a dict of those lines.
        """
        lines = source.split("\n")
        if lines[0].strip() != "---":
            raise ValueError("has no frontmatter")

        fields: dict = {}
        block = None
        for line in lines[1:]:
            if line.strip() == "---":
                return fields
            if not line.strip():
                continue

            key, _, value = line.strip().partition(":")
            value = Frontmatter.unquote(value.strip())

            # An indented line belongs to the block of the key above it.
            if line[0] in " \t":
                if block is None:
                    raise ValueError(f"indented line without a key above it: {line.strip()}")
                block[key] = value
                continue

            if value:
                fields[key] = value
                block = None
            else:
                block = {}
                fields[key] = block

        raise ValueError("frontmatter has no closing ---")

    @staticmethod
    def unquote(value: str) -> str:
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            return value[1:-1]
        return value


@dataclass
class Entry:
    """One row of the README."""

    name: str
    summary: str


@dataclass
class Index:
    """The README: the entries of each family, in the order of `FAMILIES`."""

    families: dict[str, list[Entry]]

    @classmethod
    def build(cls, skills: list[Skill]) -> "Index":
        """Sorts the skills by name into their families, and drops the empty families."""
        families: dict[str, list[Entry]] = {family: [] for family in FAMILIES}
        for skill in sorted(skills, key=lambda s: s.name):
            families[skill.family].append(Entry(skill.name, skill.summary))

        filled = {family: entries for family, entries in families.items() if entries}
        return cls(filled)

    @classmethod
    def parse(cls, source: str) -> "Index":
        """Reads a README that `serialize` wrote."""
        families: dict[str, list[Entry]] = {}
        current = None
        for line in source.split("\n"):
            if line.startswith("## "):
                current = []
                families[line[3:]] = current
                continue

            row = ROW.match(line)
            if current is not None and row:
                current.append(Entry(row.group(1), row.group(2).rstrip()))

        return cls(families)

    def serialize(self) -> str:
        lines = list(INTRO)
        for family, entries in self.families.items():
            lines += ["", f"## {family}", "", FAMILIES[family], ""]
            lines += Index.table(entries)
        return "\n".join(lines) + "\n"

    @staticmethod
    def table(entries: list[Entry]) -> list[str]:
        """Returns the lines of one table, with each column padded to its widest cell."""
        rows = [HEADER] + [(f"`{entry.name}`", entry.summary) for entry in entries]
        widths = [max(len(row[k]) for row in rows) for k in range(2)]

        def format_row(row: tuple[str, str]) -> str:
            return f"| {row[0].ljust(widths[0])} | {row[1].ljust(widths[1])} |"

        separator = f"| {'-' * widths[0]} | {'-' * widths[1]} |"
        return [format_row(rows[0]), separator] + [format_row(row) for row in rows[1:]]


def read_skills(root: Path) -> tuple[list[Skill], list[str]]:
    """Reads each skill folder of `root`. Returns the skills and the problems of each file."""
    skills: list[Skill] = []
    problems: list[str] = []
    for folder in sorted(root.iterdir()):
        path = folder / "SKILL.md"

        # A link is an extra skill of another feature set, so it stays out.
        if folder.is_symlink() or not path.is_file():
            continue

        try:
            skill = Skill.parse(path.read_text())
        except ValueError as error:
            problems.append(f"{path}: {error}")
            continue
        problems += [f"{path}: {problem}" for problem in skill.problems(folder.name)]
        skills.append(skill)

    return skills, problems


def run_readme(root: Path, check: bool) -> int:
    """Writes the README of `root`. With `check`, prints the diff instead of a write."""
    skills, problems = read_skills(root)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 2

    # Compare the built README with the file on disk.
    readme = root / "README.md"
    index = Index.build(skills)
    built = index.serialize()
    current = readme.read_text() if readme.exists() else ""
    if built == current:
        return 0

    if check:
        diff = difflib.unified_diff(
            current.splitlines(keepends=True), built.splitlines(keepends=True), str(readme), str(readme)
        )
        sys.stdout.writelines(diff)
        return 1

    readme.write_text(built)
    print(f"wrote {readme}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    readme = commands.add_parser("readme", help="write the README of the skills folder")
    readme.add_argument("--check", action="store_true", help="print the diff, write nothing")
    readme.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[2], help="the skills folder"
    )
    args = parser.parse_args()

    return run_readme(args.root, args.check)


if __name__ == "__main__":
    sys.exit(main())
