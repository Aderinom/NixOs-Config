---
name: design-discussion
description: Run an open design discussion over several sessions. Keep one doc per topic, keep each question, decision, and assumption in one QUESTIONS.md, ask in batches with a recommendation, and check that no decision from the chat gets lost. Use when the user wants to architect, flesh out, or think through a product or a system before the work splits into steps.
metadata:
  summary: Runs a design discussion over sessions, with each decision in `QUESTIONS.md`.
---

# Design discussion

A design discussion jumps between topics, and decisions fall out of the chat at any time. This skill keeps each decision and each open question in a file, so that the next session and the user find them.

Load `task-flow` for the roles and the layout of a review file. Load `task-plan` for `TODO.md`.

## Files

If the design stays in the repository, the topic docs and `QUESTIONS.md` go to `docs/`. Ask the user once at the start.

If the design does not stay, they go to the local folder that `workflow.md` sets: `_local/<branch>/`, or `_local/` for the whole repository.

`TODO.md` is the local plan, so it always goes to the local folder.

| File           | Holds                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------- |
| `TODO.md`      | The goal, the Now paragraph, the steps, the later topics, and an index of the docs          |
| `QUESTIONS.md` | Each question, decision, and assumption, as the review file of `task-flow`                  |
| Topic docs     | One doc per topic: what is decided, and how it works. Folders per area, as the user agrees. |

A topic doc points at an open question with an inline mark, for example `*(open: Q26)*`. It holds no question table of its own.

`TODO.md` holds no decisions. Its Decisions section points at `QUESTIONS.md`.

## QUESTIONS.md

The table at the top lists each item:

```markdown
| Key | Topic                  | Doc          | State |
| --- | ---------------------- | ------------ | ----- |
| Q26 | Names: tree or labels  | mesh/node.md | open  |
```

Each item has a section:

```markdown
## Q26: Names: tree or labels

Context: <what the reader needs to answer, without the chat>

Options: <each option with its cost>

Recommendation: <your recommendation>

Answer: <the answer of the user>, because <reason>.

Turned down: <option>, because <reason>.
```

The states:

- `open`: nobody answered yet.
- `skipped`: you asked, and the user moved on without an answer.
- `proposed`: you proposed a decision, and the user did not confirm it yet.
- `answered`: the user decided.

A key never changes. An answer keeps its key.

If the user decides something in the chat without a question, add it as a new key with the state `answered`.

If a fact in a topic doc rests on your own proposal, give it a key with the state `proposed`.

## Assumptions

An *assumption* is a claim that a decision rests on and that nobody checked, for example a platform limit, a date in a law, or a statement of the user about customers.

If a decision rests on an assumption, add it to `QUESTIONS.md` in the same turn, with an `A` key. Mark it inline in the topic doc, for example `*(assumes: A7)*`.

`QUESTIONS.md` lists the assumptions in a table of their own, below the table of the questions:

```markdown
| Key | Assumption             | Depends on        | State     |
| --- | ---------------------- | ----------------- | --------- |
| A7  | UDP reaches the relays | Q21, mesh/node.md | unchecked |
```

Each assumption has a section:

```markdown
## A7: UDP reaches the relays

Claim: <the assumption>

Source: <who said it: you, the user, or a doc>

Check: <how to verify it, for example a link or a test>

If wrong: <what changes in the design>
```

The states:

- `unchecked`: nobody verified it.
- `checked`: verified. Add the source under Check.
- `wrong`: refuted. Add what changed under If wrong, and update each doc and key under Depends on.

A fact that you state from memory is an assumption, not a checked fact.

## Ask

- Ask in batches. Group the questions by topic, and put the questions that shape the product first.
- Give each question its key, its full text with its context, and your recommendation. The user then answers "agree" or gives an answer per item.
- In chat, name an item by its key and a short form of the question, for example "Q20, the scopes of the mesh firewall". A bare key forces the user to search.
- If an answer raises a new problem, add an open key for it, and name it in the same reply.
- If the user adds scope or calls something a must, state its cost in one line before you record it: what it needs, and what it delays.
- If an open product decision blocks a technical point, raise it as a blocker: its key, its short form, and what it blocks.

## Record

- Write each answer to `QUESTIONS.md` and to its topic doc in the same turn.
- If an answer changes a rule in another doc, change that doc too. Renumber nothing that other docs point at.
- After each edit, run the Markdown tool of the `code-cleanup` skill on the changed files:

  ```bash
  python3 -I ~/.claude/skills/code-cleanup/scripts/markdown.py tables <files>
  python3 -I ~/.claude/skills/code-cleanup/scripts/markdown.py numbers <files>
  ```

## Before each stop

- Check that each decision of the chat is in `QUESTIONS.md`, and that its topic doc shows it.
- Name the items with the state `skipped` or `proposed`, by key and short form.
- Check that each claim you stated from memory in this session has an `A` key.
- Update the Now paragraph of `TODO.md`.

## Disagreement

`CLAUDE.md` holds the rules for disagreement. If the user decides against your recommendation, write the reason of the user under Answer, and your option under Turned down.
