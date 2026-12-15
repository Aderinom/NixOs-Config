#!/usr/bin/env python3
"""Builds draw.io diagrams by the layout rules of the `make-diagrams` skill, and exports them.

    drawio.py export <file.drawio>... --out <dir> --png <dir> [--dry-run]

As a library, a generator script builds a `Diagram` and writes it:

    sys.path.insert(0, os.path.expanduser("~/.claude/skills/make-diagrams/scripts"))
    from drawio import Diagram, title

    d = Diagram("traffic")
    org = d.container("Customer org", 20, 20, 400, 200, stroke="#1f6feb")
    a = d.box(title("Client", "sees: content"), 30, 60, 160, 80, parent=org)
    b = d.box(title("Relay"), 230, 60, 140, 80, parent=org, stack=True)
    d.edge(a, b, "session", exit=(1, 0.5), entry=(0, 0.5))
    d.legend(["<b>Stack</b>: many instances"], 20, 260)
    d.write("traffic.drawio")

`Diagram` holds `Vertex` and `Edge` cells. It serializes them to draw.io XML, and
`Diagram.parse` reads that XML back into the same cells.

The labels are HTML. `title` and `Diagram.edge` escape their text, and the XML writer escapes each
attribute, so a raw `<br>` never reaches the file.

`export` writes `<out>/<name>.drawio.svg` with the diagram embedded, and
`<png>/<name>.png` for the visual check. It starts Xvfb for the display and unsets
`ELECTRON_RUN_AS_NODE`, because draw.io fails under that variable. With `--dry-run`, it prints the
commands and runs nothing.
"""

import argparse
import os
import shlex
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

NBSP = "&nbsp;&nbsp;"
SHAPE = "rounded=1;absoluteArcSize=1;arcSize=14;whiteSpace=wrap;html=1;fontSize=14;"
CONTAINER = (
    "swimlane;startSize=0;rounded=1;absoluteArcSize=1;arcSize=14;html=1;fontSize=14;fontStyle=1;"
    "align=left;verticalAlign=top;spacingLeft=10;spacingTop=6;fillColor=#fafafa;container=1;collapsible=0;"
)
EDGE = "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;fontSize=14;endSize=10;"
COUNT = "edgeLabel;resizable=0;html=1;fontSize=14;"
STACK_OFFSET = 8


@dataclass
class Diagram:
    """One draw.io page: its name and its cells, in drawing order."""

    name: str
    cells: list = field(default_factory=list)

    def box(self, label, x, y, w, h, fill="#ffffff", stroke="#333333", parent="1", stack=False):
        """Adds a box and returns its id. A stack draws two copies behind it first."""
        style = SHAPE + f"fillColor={fill};strokeColor={stroke};"
        if stack:
            for offset in (2 * STACK_OFFSET, STACK_OFFSET):
                self.add_vertex("", x + offset, y + offset, w, h, style, parent)
        return self.add_vertex(label, x, y, w, h, style, parent)

    def container(self, label, x, y, w, h, stroke="#333333"):
        """Adds a container and returns its id. Its children take coordinates relative to it."""
        return self.add_vertex(escape(label), x, y, w, h, CONTAINER + f"strokeColor={stroke};", "1")

    def edge(
        self,
        source,
        target,
        label,
        exit,
        entry,
        points=(),
        dashed=False,
        both=False,
        label_x=0.0,
        background="#ffffff",
        counts=None,
    ):
        """Adds an edge pinned to the sides of its boxes, and returns its id.

        `label` takes one line per `\\n`, each padded with non-breaking spaces. `points` are the
        waypoints in absolute coordinates. `counts` puts a cardinality at each end, for example
        `("1", "N")`.
        """
        style = EDGE + f"labelBackgroundColor={background};"
        style += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        if dashed:
            style += "dashed=1;"
        if both:
            style += "startArrow=classic;startSize=10;"
        value = "<br>".join(NBSP + escape(line) + NBSP for line in label.split("\n"))
        edge_id = self.next_id()
        self.cells.append(Edge(edge_id, value, source, target, style, list(points), label_x))

        # Put each count beside the line, near the box it counts.
        if counts:
            for count, x in zip(counts, (-0.9, 0.9)):
                self.cells.append(Vertex(self.next_id(), count, x, 0, 0, 0, COUNT + "verticalAlign=bottom;", edge_id))

        return edge_id

    def legend(self, items, x, y, height=40, gap=20, char_width=9):
        """Adds one row of legend boxes, each as wide as its text, and returns their ids."""
        ids = []
        for item in items:
            plain = item.replace("<b>", "").replace("</b>", "")
            w = len(plain) * char_width + 40
            ids.append(self.box(item, x, y, w, height))
            x += w + gap
        return ids

    def add_vertex(self, value, x, y, w, h, style, parent):
        vertex_id = self.next_id()
        self.cells.append(Vertex(vertex_id, value, x, y, w, h, style, parent))
        return vertex_id

    def next_id(self):
        return f"c{len(self.cells) + 1}"

    def to_xml(self) -> str:
        """Returns the page as draw.io XML."""
        root = ET.Element("root")
        ET.SubElement(root, "mxCell", id="0")
        ET.SubElement(root, "mxCell", id="1", parent="0")
        for cell in self.cells:
            root.append(cell.to_element())

        mxfile = ET.Element("mxfile")
        diagram = ET.SubElement(mxfile, "diagram", name=self.name)
        model = ET.SubElement(diagram, "mxGraphModel")
        model.append(root)
        return ET.tostring(mxfile, encoding="unicode")

    @classmethod
    def parse(cls, xml: str) -> "Diagram":
        """Reads draw.io XML into a diagram. The two base cells `0` and `1` stay implicit."""
        mxfile = ET.fromstring(xml)
        diagram = mxfile.find("diagram")
        cells = []
        for element in diagram.find("mxGraphModel/root"):
            if element.get("id") in ("0", "1"):
                continue
            cell = Edge.from_element(element) if element.get("edge") == "1" else Vertex.from_element(element)
            cells.append(cell)
        return cls(diagram.get("name"), cells)

    def write(self, path):
        Path(path).write_text(self.to_xml())


@dataclass
class Vertex:
    """A box, a container, a stack copy, or the count label of an edge."""

    id: str
    value: str
    x: float
    y: float
    w: float
    h: float
    style: str
    parent: str

    def to_element(self) -> ET.Element:
        element = ET.Element("mxCell", id=self.id, value=self.value, style=self.style, vertex="1", parent=self.parent)
        geometry = {"as": "geometry", "x": fmt(self.x), "y": fmt(self.y)}

        # A count label sits on its edge, so its geometry is relative and has no size.
        if self.style.startswith("edgeLabel"):
            geometry["relative"] = "1"
        else:
            geometry["width"] = fmt(self.w)
            geometry["height"] = fmt(self.h)
        ET.SubElement(element, "mxGeometry", geometry)
        return element

    @classmethod
    def from_element(cls, element: ET.Element) -> "Vertex":
        geometry = element.find("mxGeometry")
        number = lambda key: float(geometry.get(key, 0))  # noqa: E731
        return cls(
            element.get("id"),
            element.get("value", ""),
            number("x"),
            number("y"),
            number("width"),
            number("height"),
            element.get("style"),
            element.get("parent"),
        )


@dataclass
class Edge:
    """A line between two cells, with its waypoints and the position of its label."""

    id: str
    value: str
    source: str
    target: str
    style: str
    points: list = field(default_factory=list)
    label_x: float = 0.0

    def to_element(self) -> ET.Element:
        element = ET.Element(
            "mxCell", id=self.id, value=self.value, style=self.style, edge="1", parent="1",
            source=self.source, target=self.target,
        )
        geometry = ET.SubElement(element, "mxGeometry", {"x": fmt(self.label_x), "relative": "1", "as": "geometry"})
        if self.points:
            array = ET.SubElement(geometry, "Array", {"as": "points"})
            for px, py in self.points:
                ET.SubElement(array, "mxPoint", x=fmt(px), y=fmt(py))
        return element

    @classmethod
    def from_element(cls, element: ET.Element) -> "Edge":
        geometry = element.find("mxGeometry")
        points = [(float(p.get("x")), float(p.get("y"))) for p in geometry.findall("Array/mxPoint")]
        return cls(
            element.get("id"),
            element.get("value", ""),
            element.get("source"),
            element.get("target"),
            element.get("style"),
            points,
            float(geometry.get("x", 0)),
        )


def title(main, *lines):
    """Returns a box label: `main` in bold, each further line below it. Escapes all text."""
    return f"<b>{escape(main)}</b>" + "".join(f"<br>{escape(line)}" for line in lines)


def fmt(number) -> str:
    """Writes 20.0 as `20`, so that the XML stays short."""
    return str(int(number)) if float(number).is_integer() else str(number)


class Export:
    """Exports `.drawio` files to an SVG with the diagram embedded, and to a PNG for the check."""

    @staticmethod
    def commands(files, out, png):
        """Returns the draw.io commands, two per file."""
        base = ["drawio", "--no-sandbox", "--disable-gpu", "-x"]
        commands = []
        for file in files:
            name = Path(file).name.removesuffix(".drawio")
            commands.append(base + ["-f", "svg", "-e", "-o", str(Path(out) / f"{name}.drawio.svg"), str(file)])
            commands.append(base + ["-f", "png", "-s", "1.5", "-o", str(Path(png) / f"{name}.png"), str(file)])
        return commands

    @staticmethod
    def run(files, out, png, dry_run) -> int:
        """Runs the commands under Xvfb. With `dry_run`, prints them and runs nothing."""
        commands = Export.commands(files, out, png)
        if dry_run:
            print("Xvfb :99 -screen 0 1600x1200x24")
            for command in commands:
                print("env -u ELECTRON_RUN_AS_NODE DISPLAY=:99 " + shlex.join(command))
            return 0

        # draw.io needs a display, and fails if ELECTRON_RUN_AS_NODE is set.
        env = {k: v for k, v in os.environ.items() if k != "ELECTRON_RUN_AS_NODE"}
        env["DISPLAY"] = ":99"
        xvfb = subprocess.Popen(
            ["Xvfb", ":99", "-screen", "0", "1600x1200x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        try:
            time.sleep(1)
            for command in commands:
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                if result.returncode != 0:
                    sys.stderr.write(result.stderr)
                    return result.returncode
                # The output path stands before the input file.
                print(command[-2])
        finally:
            xvfb.terminate()
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="export to .drawio.svg and .png")
    export.add_argument("files", nargs="+", type=Path)
    export.add_argument("--out", required=True, type=Path, help="folder of the .drawio.svg files")
    export.add_argument("--png", required=True, type=Path, help="folder of the .png files for the check")
    export.add_argument("--dry-run", action="store_true", help="print the commands, run nothing")
    args = parser.parse_args()
    return Export.run(args.files, args.out, args.png, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
