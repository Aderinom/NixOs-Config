#!/usr/bin/env python3
"""Aligns the tables of Markdown files, and checks the numbers of their ordered lists.

    markdown.py tables <file>... [--check]
    markdown.py numbers <file>... [--fix]

`tables` reads each file into a `Document`: a list of text blocks and tables. It serializes the
document back with each table padded to its column widths, as Prettier does. Text outside the
tables stays byte-exact.

With `--check`, `tables` prints a diff and writes no file. It exits with 1 if a file changes.

`numbers` reports each item of an ordered list whose number does not follow the item before it.
It exits with 1 if it finds a gap.

With `--fix`, `numbers` rewrites each such number. It never reorders the items, because other text
can point at an item by its number.

Both commands skip fenced code blocks. A table must start each row with `|` and have a separator
row below its header row.
"""

import argparse
import difflib
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

FENCE = re.compile(r"^\s*(```|~~~)")
ROW = re.compile(r"^(\s*)\|")
SEPARATOR_CELL = re.compile(r"^:?-+:?$")
ORDERED_ITEM = re.compile(r"^(\s*)(\d+)([.)])(\s)")


@dataclass
class Document:
    """A Markdown file as a list of text blocks and tables."""

    blocks: list
    trailing_newline: bool

    @classmethod
    def parse(cls, source: str) -> "Document":
        """Reads a file. A run of rows becomes a table if its second line is a separator row."""
        lines = source.split("\n")
        trailing_newline = source.endswith("\n")
        if trailing_newline:
            lines = lines[:-1]

        blocks: list = []
        text: list[str] = []
        in_fence = False
        i = 0
        while i < len(lines):
            line = lines[i]

            # Leave fenced code untouched.
            if FENCE.match(line):
                in_fence = not in_fence
            if in_fence or not ROW.match(line):
                text.append(line)
                i += 1
                continue

            # Collect the run of rows, and keep it as text if it has no separator row.
            j = i
            while j < len(lines) and ROW.match(lines[j]) and not FENCE.match(lines[j]):
                j += 1
            run = lines[i:j]
            if len(run) < 2 or not is_separator(run[1]):
                text += run
                i = j
                continue

            if text:
                blocks.append(Text(text))
                text = []
            blocks.append(Table.parse(run))
            i = j

        if text:
            blocks.append(Text(text))
        return cls(blocks, trailing_newline)

    def serialize(self) -> str:
        lines = [line for block in self.blocks for line in block.serialize()]
        out = "\n".join(lines)
        if self.trailing_newline:
            out += "\n"
        return out

    def tables(self) -> list["Table"]:
        return [block for block in self.blocks if isinstance(block, Table)]


@dataclass
class Text:
    """Lines outside any table. They stay byte-exact."""

    lines: list[str]

    def serialize(self) -> list[str]:
        return self.lines


@dataclass
class Table:
    """A pipe table: its indent, its header row, the alignment of each column, and its body rows."""

    indent: str
    header: list[str]
    aligns: list[str]
    rows: list[list[str]] = field(default_factory=list)

    @classmethod
    def parse(cls, lines: list[str]) -> "Table":
        """Reads the lines of one table. The second line is the separator row."""
        indent = ROW.match(lines[0]).group(1)
        header = split_row(lines[0])
        aligns = [cls.align_of(cell) for cell in split_row(lines[1])]
        rows = [split_row(line) for line in lines[2:]]
        return cls(indent, header, aligns, rows)

    @staticmethod
    def align_of(cell: str) -> str:
        """Returns `left`, `right`, `center`, or `none` for one cell of the separator row."""
        starts = cell.startswith(":")
        ends = cell.endswith(":")
        if starts and ends:
            return "center"
        if ends:
            return "right"
        if starts:
            return "left"
        return "none"

    def serialize(self) -> list[str]:
        """Returns the lines of the table, with each column padded to its widest cell."""
        # Give each row the same number of cells.
        columns = max([len(self.header), len(self.aligns)] + [len(row) for row in self.rows])
        header = pad_list(self.header, columns)
        aligns = pad_list(self.aligns, columns, "none")
        rows = [pad_list(row, columns) for row in self.rows]

        # A separator cell needs 3 characters at least.
        widths = [max(3, *(width(row[k]) for row in [header] + rows)) for k in range(columns)]

        lines = [self.format_row(header, aligns, widths)]
        lines.append(self.indent + "| " + " | ".join(separator(a, w) for a, w in zip(aligns, widths)) + " |")
        lines += [self.format_row(row, aligns, widths) for row in rows]
        return lines

    def format_row(self, cells: list[str], aligns: list[str], widths: list[int]) -> str:
        """Returns one row with each cell padded by the alignment of its column."""
        padded = [pad_cell(cell, align, w) for cell, align, w in zip(cells, aligns, widths)]
        return self.indent + "| " + " | ".join(padded) + " |"


def split_row(line: str) -> list[str]:
    """Returns the cells of one row. A pipe after a backslash stays in its cell."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", body)]


def is_separator(line: str) -> bool:
    cells = split_row(line)
    return bool(cells) and all(SEPARATOR_CELL.match(cell) for cell in cells)


def width(text: str) -> int:
    """Returns the width of `text` in a monospace editor: 2 for a wide character, 0 for a mark."""
    total = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        total += 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
    return total


def pad_list(values: list[str], length: int, filler: str = "") -> list[str]:
    return values + [filler] * (length - len(values))


def pad_cell(cell: str, align: str, target: int) -> str:
    missing = target - width(cell)
    if align == "right":
        return " " * missing + cell
    if align == "center":
        left = missing // 2
        return " " * left + cell + " " * (missing - left)
    return cell + " " * missing


def separator(align: str, target: int) -> str:
    if align == "center":
        return ":" + "-" * (target - 2) + ":"
    if align == "right":
        return "-" * (target - 1) + ":"
    if align == "left":
        return ":" + "-" * (target - 1)
    return "-" * target


@dataclass
class Gap:
    """An item of an ordered list whose number does not follow the item before it."""

    line: int
    expected: int
    found: int


class Numbers:
    """Finds and fixes the gaps in the ordered lists of a file."""

    @staticmethod
    def gaps(source: str) -> list[Gap]:
        """Returns each gap, with the line number counted from 1.

        An item continues the list of the item before it if it has the same indent and only blank
        lines or deeper lines sit between them.
        """
        gaps: list[Gap] = []
        # Open lists, as (indent, last number), from the outermost to the innermost.
        open_lists: list[tuple[int, int]] = []
        in_fence = False
        for n, line in enumerate(source.split("\n"), start=1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence or not line.strip():
                continue

            # A line that is no item closes each list that is not shallower than it.
            indent = len(line) - len(line.lstrip())
            item = ORDERED_ITEM.match(line)
            if not item:
                open_lists = [entry for entry in open_lists if entry[0] < indent]
                continue

            # Close the deeper lists, then continue or open the list at this indent.
            number = int(item.group(2))
            open_lists = [entry for entry in open_lists if entry[0] <= indent]
            if open_lists and open_lists[-1][0] == indent:
                expected = open_lists[-1][1] + 1
                if number != expected:
                    gaps.append(Gap(n, expected, number))
                open_lists[-1] = (indent, expected)
            else:
                open_lists.append((indent, number))

        return gaps

    @staticmethod
    def fix(source: str, gaps: list[Gap]) -> str:
        """Rewrites the number of each gap to its expected number."""
        lines = source.split("\n")
        for gap in gaps:
            renumbered = ORDERED_ITEM.sub(
                lambda m: f"{m.group(1)}{gap.expected}{m.group(3)}{m.group(4)}", lines[gap.line - 1], count=1
            )
            lines[gap.line - 1] = renumbered
        return "\n".join(lines)


def run_tables(paths: list[Path], check: bool) -> int:
    """Aligns the tables of each file. With `check`, prints the diff instead of a write."""
    changed = False
    for path in paths:
        source = path.read_text()
        aligned = Document.parse(source).serialize()
        if aligned == source:
            continue

        changed = True
        if check:
            diff = difflib.unified_diff(
                source.splitlines(keepends=True), aligned.splitlines(keepends=True), str(path), str(path)
            )
            sys.stdout.writelines(diff)
        else:
            path.write_text(aligned)
            print(f"aligned {path}")

    return 1 if changed and check else 0


def run_numbers(paths: list[Path], fix: bool) -> int:
    """Reports the gaps of each file. With `fix`, rewrites them."""
    found = False
    for path in paths:
        source = path.read_text()
        gaps = Numbers.gaps(source)
        for gap in gaps:
            print(f"{path}:{gap.line}: expected {gap.expected}, found {gap.found}")
        if not gaps:
            continue

        found = True
        if fix:
            path.write_text(Numbers.fix(source, gaps))
            print(f"fixed {path}")

    return 1 if found and not fix else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    tables = commands.add_parser("tables", help="align the tables")
    tables.add_argument("files", nargs="+", type=Path)
    tables.add_argument("--check", action="store_true", help="print the diff, write nothing")
    numbers = commands.add_parser("numbers", help="check the numbers of ordered lists")
    numbers.add_argument("files", nargs="+", type=Path)
    numbers.add_argument("--fix", action="store_true", help="rewrite the numbers of the gaps")
    args = parser.parse_args()

    if args.command == "tables":
        return run_tables(args.files, args.check)
    return run_numbers(args.files, args.fix)


if __name__ == "__main__":
    sys.exit(main())
