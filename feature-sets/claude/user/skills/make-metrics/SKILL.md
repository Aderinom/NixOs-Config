---
name: make-metrics
description: Rules for a Prometheus metric in code, in any language. Sets the help string, the metrics_level label of an outcome, and how the code holds the series. Use when a change adds, renames, or changes a metric or its labels.
metadata:
  summary: Sets the help string, the outcome level, and the series of a Prometheus metric.
---

# Metrics

## Help string

Start with one sentence about what the metric counts. End it with "by" and the name of the label, such as "by result".

Then give each label a block with one line per value:

    kind:
    - "memory": an entry that the cache holds in memory.
    - "disk": an entry that the cache holds on disk.

If the label holds an outcome, add the level to the block and to each value:

    result (metrics_level):
    - "ok" (info): the server returned the file.
    - "timeout" (error): the server did not answer in time.

If several values have the same meaning and level, put them on one line.

## Outcome labels

If a label holds an outcome, add a `metrics_level` label with the value `info`, `warn`, or `error`. The code sets the level together with each outcome value.

A dashboard then reads the level from the metric, and it needs no list of values. The name is not `level`, because log metrics often use `level` for the log level.

Levels:

- `info`: a normal result.
- `warn`: a failure that the system expects, such as a request over a limit.
- `error`: a failure that needs attention.

If the project has a type that adds the level, use it. If it has none, propose one: a wrapper around the labeled metric that takes the level with each value.

If a label only splits a quantity, such as `kind`, it gets no level.

## Series

Hold one field per label value in a struct, and build every field at start. Then each series exists with the value 0 before its first event.

Keep labels with many values, such as a peer address, off histograms, because each label value multiplies the buckets.
