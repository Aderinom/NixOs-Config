#!/usr/bin/env python3
"""Writes synthetic Prometheus history as OpenMetrics, for a `promtool` backfill.

    synth.py write --series <series.py> --out <file.om> [--hours 6] [--step 15] [--seed 7]

The series file is a Python file with two names:

- `NODES`: a list of label dicts, one per node. Each series of a node carries these labels.
- `series(m, node)`: a generator that yields `(name, labels, values)` for one node. `m` is a
  `Model`. `values` holds one value per sample time, as the `Model` builders return them.

Example of a series file:

    NODES = [
        {"project": "demo", "product": "web", "shortname": "web-1"},
        {"project": "demo", "product": "web", "shortname": "web-2"},
    ]

    def series(m, node):
        load = 1.0 if node["shortname"] == "web-1" else 0.6
        yield "up", {}, m.constant(1)
        for result, rate in [("ok", 30.0), ("error", 0.3)]:
            yield "http_requests_total", {"result": result}, m.counter(
                lambda t, r=rate * load: r * m.daily(t) * m.noise()
            )
        yield from m.histogram(
            "http_request_duration_seconds", {}, m.BUCKETS,
            lambda t: 30.0 * load,
            lambda t: 2.0 if m.during(t, 60, 80) else 0.1,
        )

A builder takes a function of the sample time `t`, in Unix seconds. `m.during(t, a, b)` marks an
incident from `a` to `b` minutes before the end.

The output gives each family the type `unknown`, so the names keep their `_total`, `_bucket`,
`_count`, and `_sum` suffixes. `History.parse` reads the output back into the same model.
"""

import argparse
import importlib.util
import math
import random
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Series:
    """One time series: a metric name, its labels, and one value per sample time."""

    name: str
    labels: dict
    values: list


@dataclass
class History:
    """The sample times and all series, ready for OpenMetrics."""

    times: list
    series: list = field(default_factory=list)

    def to_openmetrics(self) -> str:
        """Writes each family as one block, because OpenMetrics needs the samples of a family together."""
        families = {}
        for s in self.series:
            families.setdefault(s.name, []).append(s)

        lines = []
        for name, members in families.items():
            lines.append(f"# TYPE {name} unknown")
            for s in members:
                label_text = ",".join(f'{k}="{v}"' for k, v in sorted(s.labels.items()))
                for t, value in zip(self.times, s.values):
                    lines.append(f"{name}{{{label_text}}} {format_value(value)} {t}")
        lines.append("# EOF")
        return "\n".join(lines) + "\n"

    @classmethod
    def parse(cls, text: str) -> "History":
        """Reads the output of `to_openmetrics` back. Series come out in the order of the text."""
        by_key = {}
        times = []
        for line in text.splitlines():
            if not line or line.startswith("#"):
                continue

            head, value, t = line.rsplit(" ", 2)
            name, _, label_text = head.partition("{")
            labels = dict(pair.split("=", 1) for pair in label_text.rstrip("}").split(",") if pair)
            labels = {k: v.strip('"') for k, v in labels.items()}
            key = (name, tuple(sorted(labels.items())))
            if key not in by_key:
                by_key[key] = Series(name, labels, [])

            by_key[key].values.append(parse_value(value))
            if int(t) not in times:
                times.append(int(t))

        return cls(times, list(by_key.values()))


def format_value(value) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value)


def parse_value(text: str):
    number = float(text)
    if number.is_integer() and "." not in text:
        return int(number)

    return number


class Model:
    """Builds the values of synthetic series over the sample times."""

    # Latency buckets from 1 ms to 10 s.
    BUCKETS = [0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]

    def __init__(self, end: int, hours: int, step: int, seed: int):
        self.end = end
        self.step = step
        self.times = list(range(end - hours * 3600, end + 1, step))
        self.rng = random.Random(seed)

    def constant(self, value):
        return [value] * len(self.times)

    def counter(self, rate):
        """Sums `rate(t)` events per second into a cumulative counter.

        The counter keeps fractions, so a rare event draws a smooth low rate, not spikes of one.
        """
        total = 0.0
        values = []
        for t in self.times:
            total += max(0.0, rate(t)) * self.step
            values.append(round(total, 3))

        return values

    def gauge(self, level):
        """Rounds `level(t)` with noise to a whole number per sample."""
        return [round(max(0.0, level(t) * self.noise())) for t in self.times]

    def histogram(self, name, labels, buckets, rate, median):
        """Yields the `_bucket`, `_count`, and `_sum` series of a log-normal latency.

        `rate(t)` gives the observations per second, and `median(t)` their median in seconds.
        """
        cumulative = [0.0] * (len(buckets) + 1)
        total_sum = 0.0
        bounds = [*buckets, "+Inf"]
        rows = {le: [] for le in bounds}
        counts, sums = [], []
        for t in self.times:
            n = max(0.0, rate(t)) * self.step
            m = median(t)
            for i, le in enumerate(buckets):
                cumulative[i] += n * lognormal_cdf(le, m)
            cumulative[-1] += n
            total_sum += n * m * 1.2
            for i, le in enumerate(bounds):
                rows[le].append(round(cumulative[i], 3))
            counts.append(round(cumulative[-1], 3))
            sums.append(round(total_sum, 3))

        for le, values in rows.items():
            yield f"{name}_bucket", {**labels, "le": str(le)}, values
        yield f"{name}_count", labels, counts
        yield f"{name}_sum", labels, sums

    def daily(self, t):
        """A factor from 0.5 to 1.0 that follows the time of day."""
        return 0.75 + 0.25 * math.sin(2 * math.pi * t / 86400)

    def noise(self):
        return self.rng.uniform(0.85, 1.15)

    def during(self, t, start_min, end_min):
        """Tests whether `t` lies from `start_min` to `end_min` minutes before the end."""
        return self.end - end_min * 60 <= t < self.end - start_min * 60


def lognormal_cdf(x, median, sigma=0.8):
    return 0.5 * (1 + math.erf(math.log(x / median) / (sigma * math.sqrt(2))))


def build_history(series_file: Path, end: int, hours: int, step: int, seed: int) -> History:
    """Runs the series file for each node, and adds the node labels to each series."""
    spec = importlib.util.spec_from_file_location("series", series_file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    model = Model(end, hours, step, seed)
    history = History(model.times)
    for node in module.NODES:
        for name, labels, values in module.series(model, node):
            if len(values) != len(model.times):
                sys.exit(f"{name}{labels}: {len(values)} values for {len(model.times)} times")

            history.series.append(Series(name, {**node, **labels}, values))

    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    write = sub.add_parser("write", help="write the history of a series file as OpenMetrics")
    write.add_argument("--series", type=Path, required=True, help="the series file")
    write.add_argument("--out", type=Path, required=True, help="the OpenMetrics file to write")
    write.add_argument("--hours", type=int, default=6)
    write.add_argument("--step", type=int, default=15, help="seconds between samples")
    write.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    # The history ends at the last full step before now, so the dashboard shows it at `now`.
    end = int(time.time()) // args.step * args.step
    history = build_history(args.series, end, args.hours, args.step, args.seed)
    args.out.write_text(history.to_openmetrics())
    print(f"{args.out}: {len(history.series)} series, {len(history.times)} samples each")


if __name__ == "__main__":
    main()
