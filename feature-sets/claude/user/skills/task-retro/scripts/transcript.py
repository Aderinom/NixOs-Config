#!/usr/bin/env python3
"""Reads the transcript of a Claude Code session, for a retro.

    transcript.py path [<dir>]
    transcript.py digest <transcript> [--replies] [--width <n>]

`path` prints the newest transcript of the working directory `<dir>`, by default the current one.
Claude Code keeps it in `~/.claude/projects/<dir with each / and . as ->/`.

`digest` prints the events that a retro looks for, one line each, in the order of the transcript:

    <line> <kind>: <text>

`<line>` is the line of the event in the transcript, so `sed -n '<line>p'` shows the full event.

The kinds:

- `user`: a message that the user typed, a slash command, or a code selection in the editor.
- `interrupt`: the user stopped a turn or a tool call.
- `denied`: the user rejected a tool call.
- `blocked`: the auto mode classifier or a safety check refused a tool call.
- `failed`: a tool call returned an error.
- `hook`: a stop hook flagged the turn.
- `compact`: the session was compacted.
- `reply`: a text block of Claude. Only with `--replies`.

`digest` skips the events of subagents, the reminders of the harness, and the lines that do not
parse. A text with several lines becomes one line, with `⏎` in place of each line break.

`--width` cuts each text to `<n>` characters, by default 300.
"""

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

WIDTH = 300

# The text of a message that the harness adds, not the user.
HARNESS_PREFIXES = (
    "<ide_opened_file>",
    "<system-reminder>",
    "Base directory for this skill:",
    "Another Claude session sent a message",
    "<task-notification>",
    "<local-command",
    "Caveat: The messages below",
)

DENIED = "The user doesn't want to proceed"
BLOCKED = "Permission for this"


def main():
    args = Cli.parse()

    if args.command == "path":
        print(Transcript.newest(Path(args.dir).resolve()))
    elif args.command == "digest":
        for event in Transcript.read(Path(args.transcript), args.replies):
            print(event.render(args.width))


class Cli:
    @staticmethod
    def parse():
        parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        sub = parser.add_subparsers(dest="command", required=True)

        path = sub.add_parser("path")
        path.add_argument("dir", nargs="?", default=os.getcwd())

        digest = sub.add_parser("digest")
        digest.add_argument("transcript")
        digest.add_argument("--replies", action="store_true")
        digest.add_argument("--width", type=int, default=WIDTH)

        return parser.parse_args()


@dataclass(frozen=True)
class Event:
    """One event of the digest."""

    line: int
    kind: str
    text: str

    def render(self, width):
        """Returns the event as one line, with its text cut to `width` characters."""
        text = self.text.strip().replace("\n", " ⏎ ")
        if len(text) > width:
            text = text[: width - 1] + "…"
        return f"{self.line} {self.kind}: {text}"


class Transcript:
    """The transcript files of Claude Code."""

    @staticmethod
    def newest(cwd):
        """Returns the newest transcript of the working directory `cwd`, or stops if it has none."""
        folder = Path.home() / ".claude" / "projects" / re.sub(r"[/.]", "-", str(cwd))
        files = sorted(folder.glob("*.jsonl"), key=lambda f: f.stat().st_mtime)
        if not files:
            sys.exit(f"no transcript in {folder}")
        return files[-1]

    @staticmethod
    def read(path, replies=False):
        """Returns the events of the digest from the transcript at `path`."""
        events = []
        tools = {}
        with path.open() as f:
            for number, line in enumerate(f, 1):
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if entry.get("isSidechain"):
                    continue

                events += Transcript.events(number, entry, tools, replies)

        return events

    @staticmethod
    def events(number, entry, tools, replies):
        """Returns the events of one entry, and notes each tool call in `tools` by its ID."""
        kind = entry.get("type")
        message = entry.get("message") or {}
        content = message.get("content")

        # A stop hook that flags the turn.
        if kind == "system" and entry.get("subtype") == "stop_hook_summary":
            return [Event(number, "hook", error) for error in entry.get("hookErrors") or []]

        if kind == "system" and entry.get("subtype") == "compact_boundary":
            return [Event(number, "compact", "the session was compacted")]

        # The tool calls and the text of Claude.
        if kind == "assistant" and isinstance(content, list):
            events = []
            for block in content:
                if block.get("type") == "tool_use":
                    tools[block.get("id")] = Transcript.call(block)
                elif block.get("type") == "text" and replies:
                    events.append(Event(number, "reply", block.get("text", "")))
            return events

        # A harness message, such as the feedback of a stop hook, which the hook event already holds.
        if kind != "user" or entry.get("isMeta") or entry.get("isCompactSummary"):
            return []

        if isinstance(content, str):
            return Transcript.user_text(number, content)

        events = []
        for block in content or []:
            if block.get("type") == "text":
                events += Transcript.user_text(number, block.get("text", ""))
            elif block.get("type") == "tool_result" and block.get("is_error"):
                events.append(Transcript.tool_error(number, block, tools))
        return events

    @staticmethod
    def user_text(number, text):
        """Returns the event of a text in a message of the user, if the user wrote it."""
        if text.startswith(HARNESS_PREFIXES):
            return []

        if text.startswith("[Request interrupted"):
            return [Event(number, "interrupt", text)]

        # A slash command: its name and its arguments.
        command = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
        if command:
            args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
            return [Event(number, "user", f"{command.group(1)} {args.group(1) if args else ''}")]

        # A code selection: only its place, because the code is in the file.
        selection = re.match(r"<ide_selection>The user selected the lines (\d+) to (\d+) from (\S+?):", text)
        if selection:
            start, end, file = selection.groups()
            return [Event(number, "user", f"selection: {file} lines {start} to {end}")]

        return [Event(number, "user", text)]

    @staticmethod
    def tool_error(number, block, tools):
        """Returns the event of a tool result that holds an error, with the call that caused it."""
        content = block.get("content")
        if isinstance(content, list):
            content = " ".join(part.get("text", "") for part in content if isinstance(part, dict))
        text = str(content or "")

        if text.startswith(DENIED):
            kind = "denied"
        elif text.startswith(BLOCKED):
            kind = "blocked"
        else:
            kind = "failed"

        call = tools.get(block.get("tool_use_id"), "unknown call")
        return Event(number, kind, f"{call}: {text}")

    @staticmethod
    def call(block):
        """Returns a short form of a tool call: its name, and the description or the target of its input."""
        name = block.get("name", "")
        given = block.get("input") or {}
        for key in ("description", "file_path", "command", "skill", "query"):
            if given.get(key):
                return f"{name} ({given[key]})"
        return f"{name} ({json.dumps(given)[:80]})"


if __name__ == "__main__":
    main()
