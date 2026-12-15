---
name: task-flow
description: The general flow for a task type that no skill or rule covers, such as a deploy or a data migration. Holds the roles, the gates, the plan in TODO.md, and the review file for tasks with one output per input item. Use when the user gives a task and no other skill fits.
metadata:
  summary: Sets the roles, gates, and plan for a task type that no other skill covers.
---

# Task flow

The user sets the goal and makes the decisions. You do the work in steps,
and you stop at each gate so that the user can check the result before it
counts.

## Roles

- The user owns the goal, the names, the structure, and each go or no-go.
- You read, search, run, and draft. You check your own result before you
  show it to the user.
- You give your own opinion. `CLAUDE.md` holds the rules for disagreement.
- If you propose a decision, mark it as unconfirmed until the user agrees.

## Rules for each task

1. Find the goal and the done state. If either is not clear, ask before
   you start.
2. Write the plan to `TODO.md`, never only in chat. Split the work into
   steps. Each step ends in a result that the user can check, for example a
   diff, a draft, or a command list.
3. If a result leaves this machine, write it as a local draft first.
   Examples are a PR comment, an issue, a message, and a deploy plan.
4. Before an action that others see or that is hard to undo, stop. Show
   the exact action, then wait for the go of the user. Examples are a push, a comment,
   a deploy, and a delete.
5. Before you show a result, check it yourself. Use a review skill, a
   test, or a dry run where one exists.
6. After the task, look for repeats. If the user corrected the same
   mistake twice, propose a change to a rule or a skill.

## Review files

If a task has one output for each input item, keep a review file next to
`TODO.md`. Examples are review comments that need a reply, and a diff
that needs findings.

The `review-received` skill and its `REVIEW.md` show the layout:

- A table at the top lists each item with its key, its place, its topic,
  and the state of its output.
- Each item has its own section: the input, with links to the code or the
  source, and the output below it.
- Each item keeps its key for the whole task, for example R1 or F1.

The user reads the file and edits it in the editor, so the file is the
source of truth:

- If the user edits an output, keep the edit.
- Read the file again before you act on it or publish from it.
- In chat, name the items by their key.
- If the user skips an item, set its state to skipped, and name it again at the
  next stop.

If a task has no such list, `TODO.md` is enough.

## Examples

| Task           | Steps                                                               | Gates                                                      |
| -------------- | ------------------------------------------------------------------- | ---------------------------------------------------------- |
| Deploy         | Write the commands and the rollback to `TODO.md`. Run the dry run.  | Before the apply. After it, check health.                  |
| Data migration | Write the mapping and a check query to `TODO.md`. Run it on a copy. | Before the run on real data. After it, compare the counts. |
| Talk outline   | Draft the points in a doc. The user cuts and reorders them.         | Before you build the slides.                               |
