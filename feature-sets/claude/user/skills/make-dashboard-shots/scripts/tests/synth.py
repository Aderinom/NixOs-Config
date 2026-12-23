#!/usr/bin/env python3
"""Tests synth.py. Needs no network.

    python3 tests/synth.py
"""

import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from synth import History, Model, Series, build_history  # noqa: E402

SCRIPT = Path(__file__).resolve().parents[1] / "synth.py"

SERIES_FILE = textwrap.dedent(
    """
    NODES = [{"project": "demo", "shortname": "web-1"}, {"project": "demo", "shortname": "web-2"}]

    def series(m, node):
        yield "up", {}, m.constant(1)
        yield "http_requests_total", {"result": "ok"}, m.counter(lambda t: 2.0)
        yield from m.histogram("latency_seconds", {}, [0.1, 1.0], lambda t: 1.0, lambda t: 0.1)
    """
)


def model() -> Model:
    return Model(end=36000, hours=1, step=60, seed=1)


class Format(unittest.TestCase):
    def test_openmetrics_reads_back_into_the_same_model(self):
        history = History(
            [100, 115, 130],
            [
                Series("up", {"node": "a"}, [1, 1, 1]),
                Series("x_total", {"node": "a", "result": "ok"}, [0.5, 1.25, 3]),
                Series("up", {"node": "b"}, [1, 0, 1]),
            ],
        )
        parsed = History.parse(history.to_openmetrics())
        by_key = lambda h: {(s.name, tuple(sorted(s.labels.items()))): s.values for s in h.series}
        self.assertEqual(parsed.times, history.times)
        self.assertEqual(by_key(parsed), by_key(history))

    def test_the_samples_of_a_family_stay_together(self):
        history = History([1], [Series("a", {"n": "1"}, [1]), Series("b", {}, [1]), Series("a", {"n": "2"}, [1])])
        names = [line.split("{")[0] for line in history.to_openmetrics().splitlines() if not line.startswith("#")]
        self.assertEqual(names, ["a", "a", "b"])

    def test_each_family_has_the_type_unknown_and_the_file_ends_with_eof(self):
        text = History([1], [Series("x_total", {}, [1])]).to_openmetrics()
        self.assertIn("# TYPE x_total unknown\n", text)
        self.assertTrue(text.endswith("# EOF\n"))


class Builders(unittest.TestCase):
    def test_times_cover_the_hours_up_to_the_end(self):
        m = model()
        self.assertEqual(m.times[0], 36000 - 3600)
        self.assertEqual(m.times[-1], 36000)
        self.assertEqual(len(m.times), 61)

    def test_a_counter_never_falls_and_keeps_fractions(self):
        m = model()
        values = m.counter(lambda t: 0.001 if t % 120 else -5.0)
        self.assertEqual(values, sorted(values))
        self.assertAlmostEqual(values[-1], 0.001 * 60 * 30, places=2)

    def test_histogram_buckets_rise_and_inf_equals_count(self):
        series = {(name, labels.get("le")): values for name, labels, values in model().histogram(
            "lat", {}, [0.01, 0.1, 1.0], lambda t: 2.0, lambda t: 0.1
        )}
        last = [series[("lat_bucket", le)][-1] for le in ["0.01", "0.1", "1.0", "+Inf"]]
        self.assertEqual(last, sorted(last))
        self.assertEqual(series[("lat_bucket", "+Inf")], series[("lat_count", None)])
        self.assertAlmostEqual(series[("lat_bucket", "0.1")][-1] / last[-1], 0.5, places=2)

    def test_during_covers_start_and_excludes_end(self):
        m = model()
        self.assertTrue(m.during(36000 - 20 * 60, 10, 20))
        self.assertTrue(m.during(36000 - 10 * 60 - 1, 10, 20))
        self.assertFalse(m.during(36000 - 10 * 60, 10, 20))
        self.assertFalse(m.during(36000 - 20 * 60 - 1, 10, 20))


class SeriesFile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.series = Path(self.tmp.name) / "series.py"
        self.series.write_text(SERIES_FILE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_each_series_gets_the_labels_of_its_node(self):
        history = build_history(self.series, end=36000, hours=1, step=60, seed=1)
        ups = [s.labels for s in history.series if s.name == "up"]
        self.assertEqual(ups, [{"project": "demo", "shortname": "web-1"}, {"project": "demo", "shortname": "web-2"}])
        self.assertEqual(len(history.series), 2 * (2 + 3 + 2))

    def test_write_command_writes_openmetrics(self):
        out = Path(self.tmp.name) / "h.om"
        subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "write", "--series", str(self.series), "--out", str(out), "--hours", "1"],
            check=True,
            capture_output=True,
        )
        history = History.parse(out.read_text())
        self.assertEqual(len(history.times), 241)
        self.assertIn("http_requests_total", {s.name for s in history.series})

    def test_a_series_of_the_wrong_length_stops_the_run(self):
        self.series.write_text('NODES = [{}]\ndef series(m, node):\n    yield "x", {}, [1]\n')
        with self.assertRaises(SystemExit):
            build_history(self.series, end=36000, hours=1, step=60, seed=1)


if __name__ == "__main__":
    unittest.main()
