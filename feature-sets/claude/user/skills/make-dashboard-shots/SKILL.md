---
name: make-dashboard-shots
description: Show a Grafana dashboard change on a local Prometheus with synthetic history, and render its rows or panels to PNG files for a PR description. Use when the user asks to try out, check, or screenshot a dashboard change, to fill a dashboard with synthetic or fake data, or to add dashboard pictures to a PR.
metadata:
  summary: Runs a local Grafana with synthetic Prometheus history, and renders dashboard rows to PNG files for a PR.
---

# Dashboard shots

The skill runs Prometheus, Grafana, and the Grafana image renderer in docker.
Prometheus holds synthetic history from a *series file*, a Python file that
describes each series.

Grafana loads the dashboard JSON of the repository, and `grafana.py shot`
renders it to PNG files.

The module docs of `scripts/synth.py` and `scripts/grafana.py` hold the
commands, the flags, and the format of the series file.

Keep all files of a run in `_local/<branch>/grafana/`.

## 1. Collect the facts

1. Find the folder of the generated dashboard JSON, and the command that
   writes it. The project `CLAUDE.md`, the local notes, or a doc in the
   dashboards folder hold them.
2. Read the metrics that the panels query from the code that exports
   them: the names, the labels, and every label value.
3. Read `templating.list` in the dashboard JSON. Each series needs the
   labels that the variable queries filter on, with values that the
   defaults select.

If a variable lists the nodes from `up`, give each node an `up` series.

## 2. Write the series file

Write `_local/<branch>/grafana/series.py`. Follow these rules:

- Give each label value its own series, also a rare value, so that each
  legend entry exists.
- Keep the rates at real ratios. A failure result runs at a small share of
  the success result.
- Give two nodes different loads, so that a panel per node shows two
  lines.
- Add one incident for each group of panels, at a fixed time before the
  end. A panel then shows how a problem looks.
- For a histogram, raise the median during its incident.
- List the incidents with their times in the module doc of the series
  file.

## 3. Start the stack

```bash
python3 -I ~/.claude/skills/make-dashboard-shots/scripts/grafana.py up \
  --dir _local/<branch>/grafana --dashboards <dashboard JSON folder> \
  --series _local/<branch>/grafana/series.py
```

The command prints the Grafana URL.

If another stack holds port 3000 or 9090, `up` exits and prints the
command that stops it. Ask the user whether to stop that stack.

- If the user agrees, run the command, then run `up` again.
- If not, run `up` again with `--grafana-port` and `--prometheus-port`.

The history ends at the time of `up`. Run `up` again to move the end to
now, for example after a break.

## 4. Change the dashboard

Change the dashboard source, and run the command that writes the JSON.
Grafana loads the new JSON within 5 s.

Give the user the URL for the review.

## 5. Render and check

Render each new or changed row:

```bash
python3 -I ~/.claude/skills/make-dashboard-shots/scripts/grafana.py shot row \
  --dir _local/<branch>/grafana --uid <dashboard uid> --title "<row title>"
```

Use `shot page` for the whole dashboard, and `shot panel` for one panel.

Read each PNG, and check these rules:

1. No panel shows "No data". If one does, compare its query with the
   series file. A metric name, a label, or a variable value does not
   match.
2. Each incident shows in its panels.
3. Each legend shows the label values of the code.

Fix the series file or the dashboard, and render again.

## 6. Add the shots to the PR

Copy the chosen row shots next to the `PR.md` of the branch, with short
names such as `dns.png`. Put them under the line "Dashboard, with
synthetic data:".

`make-pr-description` uploads them.

## 7. Stop the stack

If the user no longer reviews the dashboard, stop the stack:

```bash
python3 -I ~/.claude/skills/make-dashboard-shots/scripts/grafana.py down \
  --dir _local/<branch>/grafana
```

Keep the folder. The series file serves again after a change from the
review.
