---
name: task-retro
description: Look back on the current session. A fresh agent reads the transcript, finds what went well and what went wrong, traces each problem to its cause, and proposes changes to the rules, skills, and scripts of the user, each backed by events of the session. Use when the user asks for a retro, a look back on the session, or what to change in the setup.
metadata:
  summary: Looks back on the session and proposes changes to rules, skills, and scripts.
---

# Retro

The retro looks back on the current session. It traces each problem to its cause in the setup: `CLAUDE.md`, the rules, the skills, and the scripts.

The retro only proposes changes. Apply a change after the user approves it.

In this skill, *the session* is the main session of Claude that the retro looks back on.

## Run in an agent

Run steps 1 to 3 in a new agent of type `general-purpose`, not in the session. The session judges its own work, so it misses or excuses its own errors.

If you are that agent, skip this section.

Give the agent:

- the path of the transcript of the session
- the path of this skill, and the order to follow steps 1 to 3
- the focus that the user gave for the retro, if any

Get the path of the transcript from the working directory of the session:

```bash
python3 -I <skill folder>/scripts/transcript.py path
```

The script returns the newest transcript, so a parallel session in the same directory can win. Check that the last events match the current session before you pass the path.

Do not give the agent your own view of what went well or wrong.

When the agent returns, show its report to the user unchanged. If the report states a fact that the transcript contradicts, add a note below the report, and name the event.

Then follow step 4 in the session.

## 1. Collect the events

The transcript is too large to read whole. Start with its digest:

```bash
python3 -I <skill folder>/scripts/transcript.py digest <transcript>
```

The docstring of the script holds the kinds of event in the digest. Each line starts with the line of its event in the transcript.

If you need context, read the lines around an event in the transcript. `--replies` adds the text of Claude to the digest.

Each of these events points to a problem, or to a step that works:

- The user corrects a result, an approach, or a word.
- The user pushes back, or asks for the same thing again.
- The user denies a tool call.
- A stop hook flags a rule.
- A command fails, or a step runs more than once.
- A rule or a skill gives no answer or a wrong one, or two rules conflict.
- The session skips or breaks a rule.
- A step repeats and needs no judgment, so a script can do it.
- A step goes right the first time, with no correction.

For each event, note what happened and the request it belongs to.

## 2. Find the cause

Give each problem one cause:

- **Missing rule:** no rule or skill covers the case. The fix adds one.
- **Unclear rule:** the rule allows two readings. The fix rewrites it.
- **Rule not followed:** the session had the rule loaded, and it was clear. If the rule sat in a place that the session did not read at that moment, the fix moves it. If not, report it with no change.
- **Tool gap:** a script or a skill is missing or fails. The fix adds or repairs it.
- **Wrong fact:** a doc or a skill holds a false fact. The fix corrects that one place.
- **One-off:** the problem cannot come back in a later session. No fix.

Name the errors of the session plainly. A fixed error still counts as a problem.

## 3. Write the report

Return the report as your final message. If the user asks for a file, the session writes it to `_local/retro/<date>.md`.

Read each file in the nix config that a proposal changes, so that the proposal quotes the current text.

- **What went well:** the rules, skills, and steps that worked. Name the events that show it.
- **What went wrong:** each problem, with its events and its cause.
- **Proposals:** one per change, with a key: Q1, Q2, and so on. Each proposal names the file in the nix config, the new or changed text, and the problems it fixes.

Order the proposals by their effect on later sessions.

A proposal changes `CLAUDE.md`, a file in `rules/`, a skill, or a script, as `CLAUDE.md` sets under "Memory". It never adds a memory.

## 4. Apply the approved proposals

- Apply each approved proposal. For a skill or a script, load `make-skills`.
- If the user rejects a proposal, drop it, and keep the keys of the others.
