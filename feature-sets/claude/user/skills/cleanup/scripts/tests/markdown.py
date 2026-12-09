#!/usr/bin/env python3
"""Tests markdown.py.

    python3 tests/markdown.py
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from markdown import Document, Numbers, Table, Text, width  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "markdown.py"

RAGGED = """# Title

| Key | Question |
| --- | --- |
| Q1 | A long question here |
| Q10 | Short |

Text after.
"""

ALIGNED = """# Title

| Key | Question             |
| --- | -------------------- |
| Q1  | A long question here |
| Q10 | Short                |

Text after.
"""


class Tables(unittest.TestCase):
    def test_aligns_a_ragged_table(self):
        self.assertEqual(Document.parse(RAGGED).serialize(), ALIGNED)

    def test_keeps_an_aligned_file_byte_exact(self):
        self.assertEqual(Document.parse(ALIGNED).serialize(), ALIGNED)

    def test_output_reads_back_into_the_same_model(self):
        first = Document.parse(RAGGED)
        second = Document.parse(first.serialize())
        self.assertEqual(first, second)

    def test_keeps_text_outside_tables_byte_exact(self):
        source = "a  *b*   _c_\n\n- item\n  1. x\n\ttab\n"
        self.assertEqual(Document.parse(source).serialize(), source)

    def test_keeps_a_missing_trailing_newline(self):
        self.assertEqual(Document.parse("| a |\n| - |\n| bb |").serialize(), "| a   |\n| --- |\n| bb  |")

    def test_skips_tables_in_fenced_code(self):
        source = "```\n| a | b |\n| - | - |\n| ccc | d |\n```\n"
        self.assertEqual(Document.parse(source).serialize(), source)

    def test_skips_rows_without_a_separator(self):
        source = "| not | a table |\n| just | pipes |\n"
        self.assertEqual(Document.parse(source).serialize(), source)

    def test_keeps_the_alignment_markers(self):
        source = "| l | c | r |\n|:-|:-:|-:|\n| left | mid | right |\n"
        expected = "| l    |  c  |     r |\n| :--- | :-: | ----: |\n| left | mid | right |\n"
        self.assertEqual(Document.parse(source).serialize(), expected)

    def test_pads_a_short_row_with_empty_cells(self):
        source = "| a | b |\n| - | - |\n| x |\n"
        expected = "| a   | b   |\n| --- | --- |\n| x   |     |\n"
        self.assertEqual(Document.parse(source).serialize(), expected)

    def test_keeps_an_escaped_pipe_in_its_cell(self):
        table = Document.parse("| a |\n| - |\n| x \\| y |\n").tables()[0]
        self.assertEqual(table.rows, [["x \\| y"]])

    def test_keeps_the_indent_of_a_table_in_a_list(self):
        source = "- item\n\n  | a | b |\n  | - | - |\n  | ccc | d |\n"
        expected = "- item\n\n  | a   | b   |\n  | --- | --- |\n  | ccc | d   |\n"
        self.assertEqual(Document.parse(source).serialize(), expected)

    def test_splits_text_and_tables_into_blocks(self):
        blocks = Document.parse(RAGGED).blocks
        self.assertEqual([type(block) for block in blocks], [Text, Table, Text])

    def test_counts_wide_characters_twice(self):
        self.assertEqual(width("ab"), 2)
        self.assertEqual(width("日本"), 4)
        self.assertEqual(width("é"), 1)


class NumberGaps(unittest.TestCase):
    def test_finds_no_gap_in_a_clean_list(self):
        self.assertEqual(Numbers.gaps("1. a\n2. b\n3. c\n"), [])

    def test_finds_a_gap(self):
        gaps = Numbers.gaps("1. a\n2. b\n4. c\n")
        self.assertEqual([(g.line, g.expected, g.found) for g in gaps], [(3, 3, 4)])

    def test_continues_a_list_across_blank_and_deeper_lines(self):
        source = "1. a\n\n   more text\n   - sub\n\n2. b\n"
        self.assertEqual(Numbers.gaps(source), [])

    def test_a_heading_starts_a_new_list(self):
        self.assertEqual(Numbers.gaps("1. a\n2. b\n\n## Next\n\n1. c\n"), [])

    def test_a_nested_list_counts_on_its_own(self):
        source = "1. a\n   1. x\n   3. y\n2. b\n"
        gaps = Numbers.gaps(source)
        self.assertEqual([(g.line, g.expected, g.found) for g in gaps], [(3, 2, 3)])

    def test_a_list_may_start_at_any_number(self):
        self.assertEqual(Numbers.gaps("5. a\n6. b\n"), [])

    def test_skips_fenced_code(self):
        self.assertEqual(Numbers.gaps("```\n1. a\n3. b\n```\n"), [])

    def test_fix_rewrites_numbers_and_never_reorders(self):
        source = "1. first\n2. second\n7. third\n9. fourth\n"
        fixed = Numbers.fix(source, Numbers.gaps(source))
        self.assertEqual(fixed, "1. first\n2. second\n3. third\n4. fourth\n")

    def test_fix_output_has_no_gaps(self):
        source = "1. a\n1. b\n1. c\n"
        self.assertEqual(Numbers.gaps(Numbers.fix(source, Numbers.gaps(source))), [])


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = Path(self.dir.name) / "doc.md"

    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), *args, str(self.file)], capture_output=True, text=True
        )

    def test_tables_check_writes_nothing_and_exits_1(self):
        self.file.write_text(RAGGED)
        result = self.run_script("tables", "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("+| Q1  | A long question here |", result.stdout)
        self.assertEqual(self.file.read_text(), RAGGED)

    def test_tables_writes_the_aligned_file(self):
        self.file.write_text(RAGGED)
        result = self.run_script("tables")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.file.read_text(), ALIGNED)

    def test_numbers_reports_and_writes_nothing(self):
        self.file.write_text("1. a\n3. b\n")
        result = self.run_script("numbers")
        self.assertEqual(result.returncode, 1)
        self.assertIn("doc.md:2: expected 2, found 3", result.stdout)
        self.assertEqual(self.file.read_text(), "1. a\n3. b\n")

    def test_numbers_fix_writes_the_file(self):
        self.file.write_text("1. a\n3. b\n")
        result = self.run_script("numbers", "--fix")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.file.read_text(), "1. a\n2. b\n")


if __name__ == "__main__":
    unittest.main()
