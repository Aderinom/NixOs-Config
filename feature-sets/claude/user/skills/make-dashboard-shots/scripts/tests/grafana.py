#!/usr/bin/env python3
"""Tests grafana.py. Needs no network and no docker.

    python3 tests/grafana.py
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from grafana import (  # noqa: E402
    PortHolder,
    Stack,
    copy_dashboard,
    file_name,
    find_panel,
    grid_height,
    open_rows,
    panel_size,
    parse_port_holders,
    project_name,
)

SCRIPT = Path(__file__).resolve().parents[1] / "grafana.py"


def dashboard() -> dict:
    """A dashboard with an open row, a collapsed row, and a panel title in both rows."""
    return {
        "uid": "web",
        "title": "Web",
        "panels": [
            {"type": "row", "title": "Traffic", "collapsed": False, "panels": []},
            {"type": "timeseries", "title": "Requests", "gridPos": {"w": 12, "h": 8}},
            {"type": "timeseries", "title": "Errors", "gridPos": {"w": 12, "h": 8}},
            {
                "type": "row",
                "title": "Cache",
                "collapsed": True,
                "panels": [
                    {"type": "stat", "title": "Hits", "gridPos": {"w": 6, "h": 4}},
                    {"type": "timeseries", "title": "Errors", "gridPos": {"w": 24, "h": 10}},
                ],
            },
        ],
    }


class Settings(unittest.TestCase):
    def test_stack_json_reads_back_into_the_same_model(self):
        stack = Stack(Path("/w/_local/b/grafana"), Path("/w/dashboards"), "shots-b", 3001, 9091)
        self.assertEqual(Stack.parse(stack.to_json()), stack)

    def test_compose_mounts_the_dashboards_and_binds_the_ports_to_localhost(self):
        stack = Stack(Path("/w/g"), Path("/w/dashboards"), "shots-b", 3001, 9091)
        compose = stack.files("1000:100")["compose.yml"]
        self.assertIn("- /w/dashboards:/dashboards:ro", compose)
        self.assertIn('"127.0.0.1:3001:3000"', compose)
        self.assertIn('"127.0.0.1:9091:9090"', compose)
        self.assertIn('user: "1000:100"', compose)

    def test_project_is_named_after_the_folder_above_the_stack(self):
        self.assertEqual(project_name(Path("/w/_local/users/Me/Fix_Thing/grafana")), "shots-fix_thing")


class Ports(unittest.TestCase):
    LISTING = (
        "web-grafana-1\t127.0.0.1:3000->3000/tcp\tweb\t/w/_local/b/grafana\n"
        "db\t0.0.0.0:5432->5432/tcp, :::5432->5432/tcp\t\t\n"
        "renderer\t8081/tcp\tweb\t/w/_local/b/grafana\n"
    )

    def test_each_published_port_gets_one_holder(self):
        holders = parse_port_holders(self.LISTING)
        self.assertEqual(
            holders,
            [
                PortHolder(3000, "web-grafana-1", "web", "/w/_local/b/grafana"),
                PortHolder(5432, "db", "", ""),
            ],
        )

    def test_a_compose_holder_names_its_project_and_the_down_command(self):
        message = PortHolder(3000, "web-grafana-1", "web", "/w/g").describe()
        self.assertIn("compose project web (/w/g)", message)
        self.assertIn("docker compose -p web down", message)

    def test_a_plain_container_holder_names_docker_stop(self):
        self.assertIn("docker stop db", PortHolder(5432, "db", "", "").describe())


class Copies(unittest.TestCase):
    def test_open_rows_moves_nested_panels_after_their_row(self):
        titles = [(p["title"], p.get("collapsed")) for p in open_rows(dashboard()["panels"])]
        self.assertEqual(
            titles,
            [("Traffic", False), ("Requests", None), ("Errors", None), ("Cache", False), ("Hits", None), ("Errors", None)],
        )

    def test_open_rows_leaves_the_source_unchanged(self):
        source = dashboard()
        open_rows(source["panels"])
        self.assertEqual(source, dashboard())

    def test_a_copy_numbers_every_panel_and_takes_the_new_uid(self):
        copy = copy_dashboard(dashboard(), "web-shot")
        self.assertEqual([p["id"] for p in copy["panels"]], [1, 2, 3, 4, 5, 6])
        self.assertEqual((copy["uid"], copy["id"]), ("web-shot", None))

    def test_a_row_copy_keeps_only_the_row_and_its_panels(self):
        copy = copy_dashboard(dashboard(), "web-row", row="Cache")
        self.assertEqual([p["title"] for p in copy["panels"]], ["Cache", "Hits", "Errors"])

    def test_an_unknown_row_stops_the_run(self):
        with self.assertRaises(SystemExit):
            copy_dashboard(dashboard(), "web-row", row="Nope")

    def test_find_panel_returns_the_first_match_and_skips_rows(self):
        copy = copy_dashboard(dashboard(), "web-shot")
        self.assertEqual(find_panel(copy, "Errors"), (3, 12, 8))
        with self.assertRaises(SystemExit):
            find_panel(copy, "Traffic")

    def test_panel_size_follows_the_grid_above_the_renderer_minimum(self):
        self.assertEqual(panel_size(24, 20), (1920, 760))

    def test_panel_size_scales_a_small_panel_up_and_keeps_its_aspect(self):
        width, height = panel_size(8, 8)
        self.assertGreaterEqual(width, 1000)
        self.assertGreaterEqual(height, 500)
        self.assertAlmostEqual(width / height, 640 / 304, places=2)

    def test_grid_height_spans_from_the_row_to_the_lowest_panel(self):
        panels = [
            {"gridPos": {"y": 40, "h": 1}},
            {"gridPos": {"y": 41, "h": 8}},
            {"gridPos": {"y": 49, "h": 10}},
            {"gridPos": {"y": 41, "h": 6}},
        ]
        self.assertEqual(grid_height(panels), 19)

    def test_file_name_turns_the_title_into_a_slug(self):
        self.assertEqual(file_name("row", "Cache: Hits & Misses"), "row-Cache-Hits-Misses.png")


class DryRun(unittest.TestCase):
    def test_up_dry_run_prints_the_plan_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            stack_dir = Path(tmp) / "branch" / "grafana"
            dashboards = Path(tmp) / "dashboards"
            dashboards.mkdir()
            result = subprocess.run(
                [sys.executable, "-I", str(SCRIPT), "up", "--dir", str(stack_dir), "--dashboards", str(dashboards),
                 "--series", "series.py", "--dry-run"],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("create-blocks-from openmetrics", result.stdout)
            self.assertIn("-p shots-branch", result.stdout)
            self.assertFalse(stack_dir.exists())


if __name__ == "__main__":
    unittest.main()
