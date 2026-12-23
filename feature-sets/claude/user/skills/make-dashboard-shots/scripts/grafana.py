#!/usr/bin/env python3
"""Runs a local Prometheus and Grafana with synthetic history, and renders dashboards to PNG files.

    grafana.py up --dir <dir> --dashboards <dir> --series <series.py>
                  [--hours 6] [--step 15] [--seed 7]
                  [--grafana-port 3000] [--prometheus-port 9090] [--dry-run]
    grafana.py down --dir <dir> [--dry-run]
    grafana.py shot page --dir <dir> --uid <uid> [--from now-6h] [--to now] [--dry-run]
    grafana.py shot row --dir <dir> --uid <uid> --title <row title> [--from] [--to] [--dry-run]
    grafana.py shot panel --dir <dir> --uid <uid> --title <panel title> [--from] [--to] [--dry-run]

`up` writes a compose file and the Grafana provisioning into `<dir>`, backfills the history of
`synth.py write` into a fresh `<dir>/data`, and starts Prometheus, Grafana, and the Grafana image
renderer. It stops a stack of the same `<dir>` first.

If another container or program holds a port of the stack, `up` exits and changes nothing. It
prints each holder and the command that stops it.

Grafana provisions every dashboard JSON in `--dashboards`, and reloads a changed file within 5 s.

`<dir>/stack.json` holds the settings, so `down` and `shot` need only `--dir`.

`shot` writes into `<dir>/shots/`:

- `page`: the whole dashboard as `page.png`, and slices of 1400 px as `page-NN.png` if `magick`
  exists.
- `row`: one row with its panels, as `row-<title>.png`, without the time picker and the
  variables. If `magick` exists, it cuts the empty space below the panels, as for a PR picture.
- `panel`: one panel at its size on a page of 1920 px, as `panel-<title>.png`. If several panels
  share the title, it renders the first. The image renderer clamps a shot to at least
  1000 x 500 px, so `panel` scales a smaller panel up and keeps its aspect ratio.

For `row` and `panel`, Grafana renders a copy of the dashboard, `<uid>-row` or `<uid>-shot`. The
copy opens collapsed rows, and the panel copy numbers the panels, because the renderer finds a
panel only by its id.

`--dry-run` prints the files and the commands or URLs, and changes nothing.
"""

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

SYNTH = Path(__file__).resolve().parent / "synth.py"
PROMETHEUS_IMAGE = "prom/prometheus:latest"
WIDTH = 1920
SLICE = 1400
# Grafana grid: 24 columns, and 30 px per row plus 8 px of margin.
ROW_PX = 38
# The image renderer clamps each shot to at least 1000 x 500 px.
MIN_SHOT = (1000, 500)
# The background of the dark Grafana theme.
BACKGROUND = "#111217"
HIDE_BARS = "kiosk=true&_dash.hideTimePicker=true&_dash.hideVariables=true&_dash.hideLinks=true"


@dataclass
class Stack:
    """The settings of one local stack, kept in `<dir>/stack.json`."""

    dir: Path
    dashboards: Path
    project: str
    grafana_port: int = 3000
    prometheus_port: int = 9090

    @property
    def grafana(self) -> str:
        return f"http://127.0.0.1:{self.grafana_port}"

    def to_json(self) -> str:
        fields = {**asdict(self), "dir": str(self.dir), "dashboards": str(self.dashboards)}
        return json.dumps(fields, indent=2) + "\n"

    @classmethod
    def parse(cls, text: str) -> "Stack":
        fields = json.loads(text)
        fields["dir"] = Path(fields["dir"])
        fields["dashboards"] = Path(fields["dashboards"])
        return cls(**fields)

    @classmethod
    def load(cls, dir: Path) -> "Stack":
        path = dir / "stack.json"
        if not path.exists():
            sys.exit(f"{path} is missing: run `grafana.py up` first")

        return cls.parse(path.read_text())

    def files(self, uid_gid: str) -> dict:
        """Returns the text of each file that `up` writes, by its path in `dir`."""
        compose = f"""\
# Written by grafana.py of the make-dashboard-shots skill.
services:
  prometheus:
    image: {PROMETHEUS_IMAGE}
    user: "{uid_gid}"
    command:
      - --storage.tsdb.path=/data/tsdb
      - --storage.tsdb.retention.time=30d
      - --config.file=/etc/prometheus/prometheus.yml
    volumes:
      - ./data:/data
    ports:
      - "127.0.0.1:{self.prometheus_port}:9090"
  grafana:
    image: grafana/grafana:latest
    environment:
      GF_AUTH_ANONYMOUS_ENABLED: "true"
      GF_AUTH_ANONYMOUS_ORG_ROLE: Admin
      GF_AUTH_DISABLE_LOGIN_FORM: "true"
      GF_RENDERING_SERVER_URL: http://renderer:8081/render
      GF_RENDERING_CALLBACK_URL: http://grafana:3000/
      GF_RENDERING_RENDERER_TOKEN: local-render-token
    volumes:
      - ./provisioning:/etc/grafana/provisioning:ro
      - {self.dashboards}:/dashboards:ro
    ports:
      - "127.0.0.1:{self.grafana_port}:3000"
  renderer:
    image: grafana/grafana-image-renderer:latest
    environment:
      AUTH_TOKEN: local-render-token
"""
        datasource = """\
apiVersion: 1
datasources:
  - name: prometheus
    type: prometheus
    uid: prometheus
    url: http://prometheus:9090
    access: proxy
    isDefault: true
"""
        dashboards = """\
apiVersion: 1
providers:
  - name: local
    type: file
    updateIntervalSeconds: 5
    options:
      path: /dashboards
"""
        return {
            "compose.yml": compose,
            "provisioning/datasources/prometheus.yml": datasource,
            "provisioning/dashboards/local.yml": dashboards,
            "stack.json": self.to_json(),
        }

    def compose(self, *args) -> list:
        return ["docker", "compose", "-p", self.project, "-f", str(self.dir / "compose.yml"), *args]


def project_name(dir: Path) -> str:
    """Names the compose project after the folder above `dir`, for example the branch folder."""
    base = dir.resolve().parent.name or dir.resolve().name
    return "shots-" + re.sub(r"[^a-z0-9_-]+", "-", base.lower()).strip("-")


def up(args):
    stack = Stack(
        dir=args.dir.resolve(),
        dashboards=args.dashboards.resolve(),
        project=project_name(args.dir),
        grafana_port=args.grafana_port,
        prometheus_port=args.prometheus_port,
    )
    if not stack.dashboards.is_dir():
        sys.exit(f"{stack.dashboards} is not a folder")

    # Exit if another stack holds a port, so the user decides what to stop.
    holders = find_port_holders(stack)
    if holders and not args.dry_run:
        sys.exit("\n".join(holders))

    for message in holders:
        print(message)

    uid_gid = f"{os.getuid()}:{os.getgid()}"
    data = stack.dir / "data"
    history = data / "history.om"
    steps = [
        stack.compose("down"),
        [sys.executable, "-I", str(SYNTH), "write", "--series", str(args.series.resolve()),
         "--out", str(history), "--hours", str(args.hours), "--step", str(args.step),
         "--seed", str(args.seed)],
        ["docker", "run", "--rm", "--user", uid_gid, "-v", f"{data}:/data", "--entrypoint", "promtool",
         PROMETHEUS_IMAGE, "tsdb", "create-blocks-from", "openmetrics", "/data/history.om", "/data/tsdb"],
        stack.compose("up", "-d"),
    ]

    # Dry run: show what up writes and runs.
    if args.dry_run:
        for path, text in stack.files(uid_gid).items():
            print(f"--- {stack.dir / path}\n{text}")
        print(f"remove and create {data}")
        for argv in steps:
            print("$", " ".join(argv))
        return

    # Write the compose file, the provisioning, and the settings.
    for path, text in stack.files(uid_gid).items():
        target = stack.dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    # Stop the old stack, then backfill fresh history into an empty data folder.
    subprocess.run(steps[0], check=True)
    shutil.rmtree(data, ignore_errors=True)
    data.mkdir(parents=True)
    subprocess.run(steps[1], check=True)
    subprocess.run(steps[2], check=True)
    history.unlink()

    # Start the stack, and wait until Grafana answers.
    subprocess.run(steps[3], check=True)
    wait_for(f"{stack.grafana}/api/health", timeout=90)
    print(f"Grafana: {stack.grafana}/dashboards")


PS_FORMAT = (
    '{{.Names}}\t{{.Ports}}\t{{.Label "com.docker.compose.project"}}'
    '\t{{.Label "com.docker.compose.project.working_dir"}}'
)


@dataclass
class PortHolder:
    """A container that publishes a host port, with its compose project if it has one."""

    port: int
    container: str
    project: str
    working_dir: str

    def describe(self) -> str:
        if self.project:
            return (
                f"port {self.port}: container {self.container} of compose project {self.project}"
                f" ({self.working_dir})\n  stop it: docker compose -p {self.project} down"
            )

        return f"port {self.port}: container {self.container}\n  stop it: docker stop {self.container}"


def parse_port_holders(listing: str) -> list:
    """Reads the output of `docker ps --format PS_FORMAT` into one holder per published port."""
    holders = []
    for line in listing.splitlines():
        if not line.strip():
            continue

        name, ports, project, working_dir = (line.split("\t") + ["", "", ""])[:4]
        published = sorted({int(p) for p in re.findall(r":(\d+)->", ports)})
        holders.extend(PortHolder(port, name, project, working_dir) for port in published)

    return holders


def find_port_holders(stack: Stack) -> list:
    """Returns one message for each port of the stack that another container or program holds.

    The containers of the stack itself do not count, because `up` stops them first.
    """
    try:
        listing = subprocess.run(["docker", "ps", "--format", PS_FORMAT], capture_output=True, text=True, check=True)
    except FileNotFoundError:
        return ["docker is missing"]

    by_port = {h.port: h for h in parse_port_holders(listing.stdout)}

    messages = []
    for port in [stack.grafana_port, stack.prometheus_port]:
        holder = by_port.get(port)
        if holder is None:
            if not port_is_free(port):
                messages.append(f"port {port}: a program outside docker")
            continue

        if holder.project != stack.project:
            messages.append(holder.describe())

    return messages


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False

    return True


def down(args):
    stack = Stack.load(args.dir)
    argv = stack.compose("down")
    if args.dry_run:
        print("$", " ".join(argv))
        return

    subprocess.run(argv, check=True)


def wait_for(url: str, timeout: int):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5):
                return
        except OSError:
            time.sleep(2)

    sys.exit(f"{url} did not answer within {timeout} s")


def open_rows(panels: list) -> list:
    """Moves the panels of each collapsed row into the top list, after their row."""
    flat = []
    for panel in panels:
        nested = []
        if panel.get("type") == "row":
            nested = panel.get("panels", [])
            panel = {**panel, "collapsed": False, "panels": []}

        flat.append(panel)
        flat.extend(nested)

    return flat


def copy_dashboard(dashboard: dict, uid: str, row: str = None) -> dict:
    """Returns a copy with open rows and numbered panels, or with only the panels of `row`."""
    panels = open_rows(dashboard["panels"])
    if row is not None:
        keep, inside = [], False
        for panel in panels:
            if panel.get("type") == "row":
                inside = panel.get("title") == row
            if inside:
                keep.append(panel)

        if not keep:
            titles = [p.get("title") for p in panels if p.get("type") == "row"]
            sys.exit(f"no row titled {row!r}; rows: {titles}")

        panels = keep

    panels = [{**panel, "id": i} for i, panel in enumerate(panels, 1)]
    return {**dashboard, "uid": uid, "id": None, "title": f"{dashboard['title']} ({uid})", "panels": panels}


def find_panel(dashboard: dict, title: str) -> tuple:
    """Returns the id, the grid width, and the grid height of the first panel titled `title`."""
    for panel in dashboard["panels"]:
        if panel.get("title") == title and panel.get("type") != "row":
            grid = panel["gridPos"]
            return panel["id"], grid["w"], grid["h"]

    sys.exit(f"no panel titled {title!r}")


def panel_size(w: int, h: int) -> tuple:
    """Returns the pixel size of a panel of `w` x `h` grid units, scaled up to the renderer minimum."""
    width = w * WIDTH // 24
    height = h * ROW_PX
    scale = max(1.0, MIN_SHOT[0] / width, MIN_SHOT[1] / height)
    return round(width * scale), round(height * scale)


def grid_height(panels: list) -> int:
    """Returns the grid units from the top of the first panel to the bottom of the lowest panel."""
    top = min(p["gridPos"]["y"] for p in panels)
    bottom = max(p["gridPos"]["y"] + p["gridPos"]["h"] for p in panels)
    return bottom - top


def file_name(kind: str, title: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-")
    return f"{kind}-{slug}.png"


def shot(args):
    stack = Stack.load(args.dir)
    shots = stack.dir / "shots"
    window = f"from={args.from_}&to={args.to}"

    # Page: render the provisioned dashboard as it is.
    if args.kind == "page":
        out = shots / "page.png"
        url = f"{stack.grafana}/render/d/{args.uid}/_?{window}&width={WIDTH}&height=-1&kiosk=true&timeout=120"
        if args.dry_run:
            print(f"GET {url} -> {out}")
            return

        shots.mkdir(exist_ok=True)
        for old in shots.glob("page*.png"):
            old.unlink()
        render(url, out)
        slice_page(out)
        return

    # Row and panel: save a copy of the dashboard in Grafana, and render the copy.
    if args.title is None:
        sys.exit(f"shot {args.kind} needs --title")

    source = get_json(f"{stack.grafana}/api/dashboards/uid/{args.uid}")
    if args.kind == "row":
        copy = copy_dashboard(source["dashboard"], f"{args.uid}-row", row=args.title)
        url = f"{stack.grafana}/render/d/{copy['uid']}/_?{window}&width={WIDTH}&height=-1&{HIDE_BARS}&timeout=120"
    else:
        copy = copy_dashboard(source["dashboard"], f"{args.uid}-shot")
        panel_id, w, h = find_panel(copy, args.title)
        width, height = panel_size(w, h)
        url = (
            f"{stack.grafana}/render/d-solo/{copy['uid']}/_?panelId={panel_id}&{window}"
            f"&width={width}&height={height}&timeout=60"
        )

    out = shots / file_name(args.kind, args.title)
    if args.dry_run:
        print(f"POST {stack.grafana}/api/dashboards/db (copy {copy['uid']})")
        print(f"GET {url} -> {out}")
        return

    shots.mkdir(exist_ok=True)
    post_json(f"{stack.grafana}/api/dashboards/db", {"dashboard": copy, "overwrite": True})
    render(url, out)
    if args.kind == "row":
        cut_row(out, grid_height(copy["panels"]))


def get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)


def post_json(url: str, body: dict):
    data = json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30):
        pass


def render(url: str, out: Path):
    with urllib.request.urlopen(url, timeout=300) as response:
        out.write_bytes(response.read())
    print(out)


def slice_page(page: Path):
    """Cuts a page into slices of 1400 px, so a reader of the PNG files sees the panels at full size."""
    pattern = page.with_name("page-%02d.png")
    done = run_magick([str(page), "-crop", f"{WIDTH}x{SLICE}", "+repage", str(pattern)])
    if not done:
        return

    for path in sorted(page.parent.glob("page-*.png")):
        print(path)


def cut_row(shot: Path, units: int):
    """Cuts a row shot below its panels, and leaves a margin of 12 px.

    The cut first drops all below the grid height, because the "Powered by Grafana" footer at the
    page bottom stops the trim. Then it trims the empty space at the bottom edge only.
    """
    height = units * ROW_PX + 40
    run_magick([
        str(shot), "-crop", f"{WIDTH}x{height}+0+0", "+repage",
        "-fuzz", "2%", "-define", "trim:edges=south", "-trim", "+repage",
        "-gravity", "south", "-background", BACKGROUND, "-splice", "0x12", str(shot),
    ])


def run_magick(args: list) -> bool:
    """Runs magick, and returns false if it is missing."""
    magick = shutil.which("magick")
    if magick is None:
        print("magick is missing: the shot stays uncut")
        return False

    # A nix shell can put libraries on LD_LIBRARY_PATH that break magick.
    env = {k: v for k, v in os.environ.items() if k != "LD_LIBRARY_PATH"}
    subprocess.run([magick, *args], check=True, env=env)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("up", help="write the stack, backfill the history, and start it")
    p.add_argument("--dir", type=Path, required=True, help="the folder of the stack")
    p.add_argument("--dashboards", type=Path, required=True, help="the folder of the dashboard JSON files")
    p.add_argument("--series", type=Path, required=True, help="the series file of synth.py")
    p.add_argument("--hours", type=int, default=6)
    p.add_argument("--step", type=int, default=15)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--grafana-port", type=int, default=3000)
    p.add_argument("--prometheus-port", type=int, default=9090)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(run=up)

    p = sub.add_parser("down", help="stop the stack")
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(run=down)

    p = sub.add_parser("shot", help="render a dashboard, a row, or a panel to PNG")
    p.add_argument("kind", choices=["page", "row", "panel"])
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--uid", required=True, help="the uid of the dashboard")
    p.add_argument("--title", help="the title of the row or the panel")
    p.add_argument("--from", dest="from_", default="now-6h")
    p.add_argument("--to", default="now")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(run=shot)

    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
