#!/usr/bin/env python3
"""Tests drawio.py. Needs no display and no draw.io.

    python3 tests/drawio.py
"""

import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from drawio import Diagram, Edge, Export, Vertex, title  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "drawio.py"


def sample() -> Diagram:
    """A diagram with each kind of cell: container, child box, stack, edge with counts, legend."""
    d = Diagram("sample")
    org = d.container("Customer <org>", 20, 20, 400, 200, stroke="#1f6feb")
    a = d.box(title("Client", "sees: a < b"), 30, 60, 160, 80, parent=org)
    b = d.box(title("Relay"), 230, 60, 140, 80, parent=org, stack=True)
    d.edge(a, b, "session\nE2E", exit=(1, 0.5), entry=(0, 0.5), points=[(200, 100)], both=True, counts=("1", "N"))
    d.edge(b, a, "trusts", exit=(0, 0.9), entry=(1, 0.9), dashed=True, label_x=0.3)
    d.legend(["<b>Stack</b>: many instances", "<b>(open)</b>: not confirmed"], 20, 260)
    return d


class Model(unittest.TestCase):
    def test_xml_reads_back_into_the_same_model(self):
        d = sample()
        self.assertEqual(Diagram.parse(d.to_xml()), d)

    def test_a_stack_draws_two_copies_before_the_front_box(self):
        d = Diagram("s")
        front = d.box("front", 10, 10, 100, 50, stack=True)
        copies = [c for c in d.cells if c.id != front]
        self.assertEqual([(c.x, c.y) for c in copies], [(26, 26), (18, 18)])
        self.assertEqual(d.cells[-1].id, front)

    def test_a_child_takes_the_id_of_its_container(self):
        d = Diagram("s")
        org = d.container("org", 0, 0, 100, 100)
        child = d.box("x", 10, 40, 50, 20, parent=org)
        cell = next(c for c in d.cells if c.id == child)
        self.assertEqual(cell.parent, org)

    def test_edge_pins_its_exit_and_entry(self):
        d = Diagram("s")
        d.edge("a", "b", "x", exit=(1, 0.25), entry=(0, 0.75))
        style = d.cells[0].style
        self.assertIn("exitX=1;exitY=0.25;", style)
        self.assertIn("entryX=0;entryY=0.75;", style)
        self.assertIn("endSize=10;", style)

    def test_edge_pads_each_label_line(self):
        d = Diagram("s")
        d.edge("a", "b", "one\ntwo", exit=(1, 0.5), entry=(0, 0.5))
        self.assertEqual(d.cells[0].value, "&nbsp;&nbsp;one&nbsp;&nbsp;<br>&nbsp;&nbsp;two&nbsp;&nbsp;")

    def test_counts_become_children_of_the_edge(self):
        d = Diagram("s")
        edge = d.edge("a", "b", "x", exit=(1, 0.5), entry=(0, 0.5), counts=("1", "N"))
        counts = [c for c in d.cells if isinstance(c, Vertex) and c.parent == edge]
        self.assertEqual([(c.value, c.x) for c in counts], [("1", -0.9), ("N", 0.9)])


class Escaping(unittest.TestCase):
    def test_title_escapes_its_text(self):
        self.assertEqual(title("A & B", "x < y"), "<b>A &amp; B</b><br>x &lt; y")

    def test_xml_has_no_raw_markup_in_attributes(self):
        xml = sample().to_xml()
        self.assertNotIn('value="<', xml)
        self.assertIn("&lt;br&gt;", xml)


class ExportCommands(unittest.TestCase):
    def test_writes_an_embedded_svg_and_a_png_per_file(self):
        commands = Export.commands(["/s/traffic.drawio"], "/out", "/png")
        self.assertIn("-e", commands[0])
        self.assertIn("/out/traffic.drawio.svg", commands[0])
        self.assertIn("/png/traffic.png", commands[1])

    def test_dry_run_prints_and_runs_nothing(self):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "export", "/nowhere/a.drawio", "--out", "/o", "--png", "/p", "--dry-run"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("env -u ELECTRON_RUN_AS_NODE", result.stdout)
        self.assertIn("/o/a.drawio.svg", result.stdout)


if __name__ == "__main__":
    unittest.main()
