---
name: retro
description: Look back on the current session. Find what went well and what went wrong, trace each problem to its cause, and propose changes to the rules, skills, and scripts of the user, each backed by events of the session. Use when the user asks for a retro, a look back on the session, or what to change in the setup.
metadata:
  group: Skills and rules
  summary: Looks back on the session and proposes changes to rules, skills, and scripts.
---

# Retro

The retro looks back on the current session. It traces each problem to its cause in the setup: `CLAUDE.md`, the rules, the skills, and the scripts.

The retro only proposes changes. Apply a change after the user approves it.

## 1. Collect the events

If the context holds a summary in place of the full session, read the transcript. The transcript is the newest `.jsonl` file in `~/.claude/projects/<working directory with each / as ->/`. Each line holds one JSON event.

Look for these events:

- The user corrects a result, an approach, or a word.
- The user pushes back, or asks for the same thing again.
- The user denies a tool call.
- A stop hook flags a rule.
- A command fails, or a step runs more than once.
- A rule or a skill gives no answer or a wrong one, or two rules conflict.
- You skip or break a rule.
- A step repeats and needs no judgment, so a script can do it.
- A step goes right the first time, with no correction.

For each event, note what happened and the request it belongs to.

## 2. Find the cause

Give each problem one cause:

- **Missing rule:** no rule or skill covers the case. The fix adds one.
- **Unclear rule:** the rule allows two readings. The fix rewrites it.
- **Rule not followed:** the rule was loaded and clear. If the rule sat in a place that you did not read at that moment, the fix moves it. If not, report it with no change.
- **Tool gap:** a script or a skill is missing or fails. The fix adds or repairs it.
- **Wrong fact:** a doc or a skill states something false. The fix corrects that one place.
- **One-off:** the problem cannot come back in a later session. No fix.

Name your own errors plainly. A fixed error still counts as a problem.

## 3. Write the report

Write the report in chat. If the user asks for a file, write it to `_local/retro/<date>.md`.

- **What went well:** the rules, skills, and steps that worked. Name the events that show it.
- **What went wrong:** each problem, with its events and its cause.
- **Proposals:** one per change, with a key: Q1, Q2, and so on. Each proposal names the file in the nix config, the new or changed text, and the problems it fixes.

Order the proposals by their effect on later sessions.

A proposal changes `CLAUDE.md`, a file in `rules/`, a skill, or a script, as `CLAUDE.md` sets under "Memory". It never adds a memory.

## 4. Apply the approved proposals

- Apply each approved proposal. For a skill or a script, load `skill-writing`.
- If the user rejects a proposal, drop it, and keep the keys of the others.
