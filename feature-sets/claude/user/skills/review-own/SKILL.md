---
name: review-own
description: Review a code change of the user. Fix the style findings. Put the findings that need a decision as comment threads on the code. Use when the user asks to review their own diff, branch, commit, PR, or files, and after each implementation step of a TODO.md. For a PR of someone else, use review-peer.
metadata:
  summary: Reviews a change of the user, fixes rule findings, and threads the rest.
---

# Review

Find what is wrong with a change. Fix the style findings.

Ask the user about the rest.

## Target

Load the `util-diff-target` skill. It finds the change and its base.

If the change is a pull request of someone else, load `review-peer`
instead. Skip this check if `review-peer` started you.

## Run in an agent

Run the review in a new agent of type `general-purpose`, not in the main
session. Do not set `isolation`: the agent works in the review worktree.

If you are that agent, skip this section.

### The review worktree

The review worktree sits at `.claude/worktrees/review` in the repository.
It keeps one path across reviews, so the build cache of its crates stays
warm and a review rebuilds only the crates that the patch touches.

Before you start the agent, prepare the worktree from the repository
root:

```bash
python3 -I <skill folder>/scripts/worktree.py prepare
```

The script picks a worktree that no other review locks, and locks it. It
resets the worktree to `HEAD`, and applies the uncommitted changes as a
patch.

The docstring of the script holds the details.

When the agent returns, release the worktree:

```bash
python3 -I <skill folder>/scripts/worktree.py release <worktree>
```

### The agent

- Tell the agent the path of the review worktree. It runs every command
  there.
- Tell it that the worktree is ready. It does not reset or clean the
  worktree, because a clean deletes the lock.
- Give the agent the base, the target, the patch, and the path of this
  skill. Tell it to follow the skill.
- Do not give it your summary of the change or your guess where the bugs
  are.
- Tell it which checks already pass in the main checkout, such as clippy
  and the tests. It builds only to reproduce a suspected bug.

When the agent returns, follow "Apply and report". Do not add findings of
your own.

## Checks

Load the `util-review-checks` skill, and run all of its checks. It sets
how to prove a finding, its kind and severity, and the output.

Check the code layout, the comments, and the docs against
`~/.claude/rules/code-layout.md` and `~/.claude/rules/writing.md`.

Reproduce each suspected defect in the review worktree.

## Rule findings

A `rule` finding is any finding of the kind Style. Examples are a thought
comment, a binding before a call, a nested helper, the order of items, a
private name, or the wording of a comment or a doc.

A fix in test code that keeps what each test checks, and only makes its
failures clearer or its form shorter, is a `rule` finding too.

Mark each `rule` finding with `rule` in front of its kind. All other
findings need a decision of the user.

If you are not sure that a finding is a `rule` finding, it is not one.

## Missing tests

If the review runs as a step of a `TODO.md`, the tests of the step come
after the review. Then open no thread for a finding of the kind Missing
test.

Write its cases under the step in `TODO.md` as `Test cases:`, so that
`make-tests` starts from them.

## Apply and report

Do this in the main session, after the agent returns.

1. Fix every `rule` finding in place, without asking first. Run the
   formatter and the tests of the touched packages.
2. Give each other finding a key: F1, F2, and so on, worst first. If the
   review of the branch already has findings, continue its numbering.
3. Open a thread for each of these findings with the `util-code-threads`
   skill, in the review `<branch>-review`. See "Threads".
4. Report in chat:
   - the name of the review, so the user finds the threads;
   - one short block with the applied `rule` fixes, one line each;
   - a table of the other findings: key, kind, severity, file link, and
     the defect in a few words.

Then stop, and wait for the user.

## Threads

Put each finding on the lines that it names. Write the body like this:

```markdown
**F1 (<kind>, <severity>):** <one-sentence defect>

Trigger: <input or state that causes it>

Fix: <the concrete change>
```

If the finding has no severity, leave it out of the heading.

For a `bug`, add the test of the agent in a code block.

## The answer

The user answers in the threads, or in chat by key. Run `list` of the
`util-code-threads` script before you act.

- A reply says what to do. If the reply is not clear, ask in the thread.
- A resolve without a reply means: ignore the finding.
- A finding without a reply is still open.

If a chat answer and a thread disagree, ask the user.

## After the answer

- Apply what the user decides. For a `bug`, keep the test of the agent as
  the regression test.
- Keep each key. A fixed or ignored finding keeps its key, so the other
  keys stay the same.
- After a fix, reply in the thread with one line that says what changed.
  Then resolve the thread.
- Delete `review.patch` when the review ends.
