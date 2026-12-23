# Skills

Claude Code loads each folder here as a skill, through the link `~/.claude/skills`.

`make-skills/scripts/skills.py readme` writes this file from the name and the summary of each `SKILL.md`.

## task

Plan a task, run it in steps, and look back on it.

| Skill        | What it does                                                                      |
| ------------ | --------------------------------------------------------------------------------- |
| `task-afk`   | Runs a task without the user, logs the key decisions, and reports them on return. |
| `task-flow`  | Sets the roles, gates, and plan for a task type that no other skill covers.       |
| `task-plan`  | Writes and keeps the `TODO.md` of a task over several steps or sessions.          |
| `task-retro` | Looks back on the session and proposes changes to rules, skills, and scripts.     |

## design

Work out a design before the code.

| Skill                 | What it does                                                                  |
| --------------------- | ----------------------------------------------------------------------------- |
| `design-discussion`   | Runs a design discussion over sessions, with each decision in `QUESTIONS.md`. |
| `design-requirements` | Writes the requirements of a design as testable MUST and MAY rules.           |

## make

Make something new, such as tests, issues, or a diagram.

| Skill                  | What it does                                                                                              |
| ---------------------- | --------------------------------------------------------------------------------------------------------- |
| `make-dashboard-shots` | Runs a local Grafana with synthetic Prometheus history, and renders dashboard rows to PNG files for a PR. |
| `make-diagrams`        | Draws a diagram in draw.io and exports it as an editable `.drawio.svg`.                                   |
| `make-issues`          | Plans GitHub issues as Markdown drafts, then creates or changes them with `gh`.                           |
| `make-metrics`         | Sets the help string, the outcome level, and the series of a Prometheus metric.                           |
| `make-pr-description`  | Writes a pull request description.                                                                        |
| `make-skills`          | Writes or changes a skill and its scripts, then rebuilds this README.                                     |
| `make-tests`           | Lists the test cases of a unit, agrees on them, then writes the tests.                                    |

## code

Keep code in shape: its layout, its structure, and its dependencies.

| Skill            | What it does                                                               |
| ---------------- | -------------------------------------------------------------------------- |
| `code-cleanup`   | Fixes the layout of function bodies and the prose of comments and docs.    |
| `code-rustsec`   | Works through the RUSTSEC advisories and `cargo audit` findings of a repo. |
| `code-structure` | Holds the rules for where code goes and what to call it.                   |

## review

Review code: your own change, the PR of a colleague, or the comments on your PR.

| Skill             | What it does                                                             |
| ----------------- | ------------------------------------------------------------------------ |
| `review-commits`  | Walks a branch commit by commit and folds the fixes into their commits.  |
| `review-own`      | Reviews a change of the user, fixes rule findings, and threads the rest. |
| `review-peer`     | Reviews the PR of a colleague with the user and publishes to Reviewable. |
| `review-received` | Pulls the review comments of a PR into one file and drafts the replies.  |

## util

Helpers that other skills load. You can also call them yourself.

| Skill                | What it does                                                                           |
| -------------------- | -------------------------------------------------------------------------------------- |
| `util-code-threads`  | Puts comment threads on lines of code in VS Code and reads the replies.                |
| `util-diff-target`   | Finds the change that "the diff" means, with the right base.                           |
| `util-gh-stack`      | Opens and keeps a stack of GitHub PRs with gh stack.                                   |
| `util-review-checks` | Lists what a review looks for, how it proves a finding, and how it sorts the findings. |
