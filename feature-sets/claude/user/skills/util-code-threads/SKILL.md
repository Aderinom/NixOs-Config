---
name: util-code-threads
description: Put comment threads on lines of code that the user sees inline in VS Code, and read the user's replies, through the CodeReview.json extension. Use when you want to point the user at code, ask about a line, walk through a change, or report review findings, and when another skill writes review threads.
metadata:
  summary: Puts comment threads on lines of code in VS Code and reads the replies.
---

# Code threads

Put a comment thread on lines of code. The user sees it inline in VS Code,
replies in it, and resolves it. You read the replies from the same log.

The CodeReview.json extension (`poalrom.codereview-json`) shows the threads.

## How it works

A review is the log `.review/<review>.log.jsonl` at the workspace root, one
event per line: a new thread, a reply, a resolve, or a reopen.

The extension and the script only append to the log, so neither overwrites
the other. The extension shows new events at once.

The extension shows one review at a time: the active review in
`.review/state.json`.

## The script

```bash
python3 -I <skill folder>/scripts/threads.py <command>
```

| Command                             | Does                                                |
| ----------------------------------- | --------------------------------------------------- |
| `use <review>`                      | Makes the review active, and creates its log.       |
| `add <file> <start> [<end>] <body>` | Opens a thread on the lines, and prints its key.    |
| `reply <thread> <body>`             | Adds a comment to the thread.                       |
| `edit <thread> <body>`              | Replaces the body of a comment of the agent.        |
| `resolve <thread>`                  | Resolves the thread.                                |
| `reopen <thread>`                   | Opens the thread again.                             |
| `list [--all]`                      | Shows the threads that wait for us, or all threads. |

- Each command takes `--review <review>`. Without it, the command acts on
  the active review.
- A body of `-` reads the text from stdin. Use stdin for a body with
  several lines or with quotes.
- `add` reads the lines of the file as the snapshot. The extension uses the
  snapshot to find the lines again when the code moves.
- Each thread has a key, `T1`, `T2`, and so on, in the order of the log.
  `add` puts the key in front of the body, as in `T3: 🤖 Text.`, so the
  user sees it in VS Code.
- If a group of threads needs its own keys, pass `--prefix <letter>` to
  `add`. The keys of the group then count on their own, for example `N1`
  and `N2` beside `T1` to `T5`.
- `<thread>` is the key or the ID of a thread.
- `edit` replaces the first comment by default. Pass `--comment <n>` for
  comment `n`. In the first comment, `edit` keeps the key in front of the
  body. `--dry-run` prints the event and writes nothing.

The docstring of the script holds the rule for when a thread waits for us.

## Rules

- Name a review after the branch and the purpose, for example
  `rate-limit-review`. The script turns each `/` of the name into a `-`.
- Run `use` before the first `add` of a review, so the user sees the
  threads. Tell the user the name of the review.
- Write only through the script. Never edit or rewrite a log.
- Write each body as Markdown, by `~/.claude/rules/writing.md`.
- The extension names the user `reviewer`. Your comments carry the author
  `agent`.
- Write a comment of someone else, for example a colleague who reviewed a
  pull request, with `--author <name>`.
- The user can edit only the comments of the author `reviewer`. To correct
  a comment of yours, the user replies to it.
- If the user asks you to change a comment of yours, replace it with
  `edit`. Do not post the new text as a reply.
- Run `list` before you act on the threads, so you see each reply of the
  user.
- In chat, name a thread by its key, a link to its file and line, and its
  topic in a few words. Never show the ID of a thread: the user cannot look
  it up.

## Setup

- The extension keeps the logs in `.review/` at the root of the first
  workspace folder. The global git ignore holds `.review/`.
- If the user has no workspace open at the repository root, pass the root
  with `--root <path>`.
