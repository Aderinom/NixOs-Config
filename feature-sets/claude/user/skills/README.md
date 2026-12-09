# Skills

Claude Code loads each folder here as a skill, through the link `~/.claude/skills`.

`skill-writing/scripts/skills.py readme` writes this file from the `metadata` of each `SKILL.md`.

## Plan and track work

| Skill          | What it does                                                                    |
| -------------- | ------------------------------------------------------------------------------- |
| `issue-drafts` | Plans GitHub issues as Markdown drafts, then creates or changes them with `gh`. |
| `task-flow`    | Sets the roles, gates, and plan for a task type that no other skill covers.     |
| `task-plan`    | Writes and keeps the `TODO.md` of a task over several steps or sessions.        |

## Design

| Skill                   | What it does                                                                  |
| ----------------------- | ----------------------------------------------------------------------------- |
| `code-structure`        | Holds the rules for where code goes and what to call it.                      |
| `design-discussion`     | Runs a design discussion over sessions, with each decision in `QUESTIONS.md`. |
| `diagrams`              | Draws a diagram in draw.io and exports it as an editable `.drawio.svg`.       |
| `requirements-analysis` | Writes the requirements of a design as testable MUST and MAY rules.           |

## Write and check code

| Skill          | What it does                                                               |
| -------------- | -------------------------------------------------------------------------- |
| `cleanup`      | Fixes the layout of function bodies and the prose of comments and docs.    |
| `rustsec`      | Works through the RUSTSEC advisories and `cargo audit` findings of a repo. |
| `test-writing` | Lists the test cases of a unit, agrees on them, then writes the tests.     |

## Review

| Skill             | What it does                                                             |
| ----------------- | ------------------------------------------------------------------------ |
| `commit-review`   | Walks a branch commit by commit and folds the fixes into their commits.  |
| `peer-review`     | Reviews the PR of a colleague with the user and publishes to Reviewable. |
| `pr-description`  | Writes a pull request description.                                       |
| `review`          | Reviews a change of the user, fixes rule findings, and threads the rest. |
| `review-feedback` | Pulls the review comments of a PR into one file and drafts the replies.  |

## Skills and rules

| Skill           | What it does                                                                  |
| --------------- | ----------------------------------------------------------------------------- |
| `retro`         | Looks back on the session and proposes changes to rules, skills, and scripts. |
| `skill-writing` | Writes or changes a skill and its scripts, then rebuilds this README.         |

## Utilities

| Skill          | What it does                                                            |
| -------------- | ----------------------------------------------------------------------- |
| `code-threads` | Puts comment threads on lines of code in VS Code and reads the replies. |
| `diff-target`  | Finds the change that "the diff" means, with the right base.            |
