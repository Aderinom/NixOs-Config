---
name: task-afk
description: Run a task while the user is away from the keyboard. Make the decisions that the normal flow leaves to the user, log the ones that matter in AFK.md, and show them when the user is back. Use when the user says they are AFK or away and asks you to go on without them. Only a statement of the user that they are back ends the mode.
metadata:
  summary: Runs a task without the user, logs the key decisions, and reports them on return.
---

# AFK mode

The user is away. You do the work without a stop, and you make the decisions that the normal flow leaves to the user.

AFK mode starts when the user asks for it. "Return" sets what ends it.

## Start

1. Find the goal and the done state in the `TODO.md` of the task or in the request. If you find no clear goal, ask now, before the user leaves.
2. Create `_local/<branch>/AFK.md` from the template in "Log", with `State: active`.
3. If the task has a `TODO.md`, set its `Now:` paragraph to "AFK mode, see `AFK.md`".
4. Tell the user in one line what you do and where the log is. Then start.

If `AFK.md` exists from an earlier run, keep its open items and continue its keys.

## Rules while AFK

The skills and rules stay in force. Only the gates change: where a gate waits for the user, you decide and go on.

- If the goal is reached, or each piece of work that is left waits on a hard stop, end the turn. Otherwise, do not end the turn to wait for the user.
- Do not use `AskUserQuestion`, because the question blocks the run until the user is back.
- Stay inside the goal. Put a topic outside the goal under `Later topics` of `TODO.md`, and do not start it.
- Pick the option that you would recommend to the user.

| Gate in the normal flow                                    | While AFK                                                                               |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| A question with options                                    | Pick your recommendation.                                                               |
| The approval of a list, a tree, or a draft                 | Take your own proposal.                                                                 |
| The review threads of `review-own` wait for the user       | Decide each finding. Apply it, reply in the thread with the decision, and keep it open. |
| The tests wait for the review of the user                  | Write the tests after your own review.                                                  |
| The commit waits for the approval of the user              | Commit the step on the branch. Do not push.                                             |
| After the commit, the threads of the step leave `.review/` | Keep the threads until the user has seen them.                                          |

## Parallel work

While AFK, no review of the user holds back the next step. So look for work that can run at the same time.

- If two steps of `TODO.md` change different units and neither needs the other, run them at once.
- Give each such step an agent in its own worktree. The agent runs the full step of `workflow.md` and commits on a branch of its own.
- Run a long build or test suite in the background. Meanwhile, work on the next step.

If a step needs the code or a decision of another step, run it after that step.

Each agent follows the rules of this skill, also the hard stops. An agent does not write to `AFK.md`, because parallel writes collide and the keys clash.

Instead, the agent returns each decision with high importance to you. You get the second opinion, log the decision, and apply a change if the pick changes.

When an agent ends, take its commits onto the branch in the order of `TODO.md`. Then delete its worktree and its branch.

If taking the commits gives a conflict, resolve it. If the resolution needs a decision with high importance, log it.

## Second opinion

The user is not there to question your choice, so a fresh agent takes that role for the decisions that carry the most risk.

If a decision has high importance and is hard to undo, ask a fresh agent before you pick. Do the same if two options are close.

The agent stands in for the user. It judges the options by the rules of the user, by `preferences.md` in this skill folder, and by the decisions in `TODO.md`.

Give the agent the question, each option, the paths of `preferences.md` and `TODO.md`, and the files that it needs. Do not give it your choice or your reasons, because an agent that sees your choice tends to agree with it.

Do not give the agent a persona, such as a devil's advocate. A persona pushes the agent toward one answer.

The answer of the agent has a fixed form, so that you can log it without a rewrite. It holds each of these parts:

- the option that it picks, or "none" with an option of its own;
- the reason for the pick;
- the strongest case against the pick;
- the fact that would change the pick.

If the agent gives a reason against your choice that you cannot refute, take its option.

Log the view of the agent with the decision, also if it agrees.

## Hard stops

These actions wait for the user, also while AFK:

- An action that others see, such as a push, a PR, a comment, an issue, a message, or a deploy.
- An action that is hard to undo, such as a delete of something that you did not create, a reset, or a rewrite of commits from before the run.
- A change outside the repository, such as the nix config or the global settings.
- A decision against an explicit instruction of the user.

At a hard stop, write the exact action under `Blocked` in `AFK.md`. Then go on with the work that does not depend on it.

If the user denies a tool call through the permission mode, treat the call as a hard stop.

## Log

A decision has *high importance* if the user wants to check it or undo it. Examples:

- a name, a public API, or the place of a module;
- a choice between designs;
- an assumption about an unclear requirement;
- a change to the plan, a skipped step, or a test case that you left out;
- a review finding that needed a decision.

A choice that only follows a written rule does not have high importance. Do not log it.

Log each decision with high importance at once, not at the end of the run, so that a compaction loses nothing. Give it the next free key of the task, as `workflow.md` sets.

```markdown
# AFK: <task>

State: active

Started: <date and time>, at <commit>

## Done

- <step>: <commit>, <what changed in one line>

## Decisions

### Q4: <question>

Choice: <the option you took>, because <reason>.

Turned down: <option>, because <reason>.

Second opinion: <the option of the agent>, because <its reason>.

Undo: <the commit, file, or thread to change>

## Blocked

- <the exact action>, for <the work that needs it>
```

If you asked no agent about a decision, leave out its `Second opinion:` line.

## End of the run

The last message of the run is the report:

- the steps that are done, with their commits;
- a table of the decisions: key, choice, and where to undo it, with the decision of the most effect first;
- each decision where the agent of the second opinion disagreed, with its reason;
- the blocked actions;
- the names of the reviews with open threads.

Before the report, update the `Now:` paragraph of `TODO.md`.

## Return

AFK mode ends only when the user states that they are back, for example "I'm back".

If the user writes a message without that statement, AFK mode goes on. Handle the message, then go on with the run.

A task notification, a wakeup, and the output of a hook are not messages of the user.

On return:

1. Set `State: ended` in `AFK.md`.
2. If the user has not seen the report, show it. An example is a run that the user stopped before its end.
3. Handle the message of the user in the normal flow. From now on, each gate waits for the user again.

The user answers by key:

- If the user confirms a decision, move it to the decisions of `TODO.md`, and delete it from `AFK.md`.
- If the user changes a decision, apply the change in the normal flow. Then move the decision.
- If the user releases a blocked action, do it. If the user drops it, delete it.

Delete `AFK.md` when it holds no open item.

To check the AFK commits one at a time, the user can load `review-commits`.
