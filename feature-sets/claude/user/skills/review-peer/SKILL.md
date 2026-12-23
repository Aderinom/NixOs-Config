---
name: review-peer
description: Review the pull request of a colleague together with the user. Map the change and its open discussions first. Collect the findings as code threads, so the user can rewrite them. Publish them to Reviewable after approval. Use when the user asks to review a PR of someone else.
metadata:
  summary: Reviews the PR of a colleague with the user and publishes to Reviewable.
---

# Peer review

Review the pull request of a colleague together with the user. The user owns
the review, so the user decides the text of each published comment.

The rules in `~/.claude/rules/` are private to the user. Do not hold the
code of the colleague to them.

## Files

All files go in `_local/<branch>/`, as the "Local files" rules of
`~/.claude/rules/workflow.md` set.

- `DISCUSSIONS.md` holds the discussions that already exist on the PR.
- `MAP.md` holds the files for the user to read and what to check in each.
- `REVIEW.md` holds the new comments. Each comment keeps the key of its
  thread, such as T3.

## 1. Check out the PR

If the user names no PR, ask for it.

If the working tree has changes, ask before you switch.

If the project `CLAUDE.md` or `CLAUDE.local.md` sets a prefix for the
branches of a person, check out the head branch under that prefix:

1. Read the author and the head branch with
   `gh pr view <n> --json author,headRefName`.
2. Fill the login of the author into the prefix.
3. If the head branch already starts with the prefix, check it out under its
   own name with `gh pr checkout <n>`.
4. Otherwise, run `gh pr checkout <n> --branch <prefix><head branch>`.

If the project sets no prefix, check out the branch with `gh pr checkout <n>`.

`<branch>` in the paths and review names below is the full local name.

## 2. Pull the discussions

Run the `pull` command of the `review-received` script:

```bash
python3 -I ~/.claude/skills/review-received/scripts/review.py pull <owner/repo/pr> --file _local/<branch>/DISCUSSIONS.md --open-only
```

The script also puts each open discussion on its line of code, in the
review `<branch>-feedback` of the `util-code-threads` skill. Tell the user the
name of the review.

Skip the done discussions in all later steps. `DISCUSSIONS.md` lists
them under "Done".

## 3. Map the change

Write `MAP.md` before any finding.

Keep it under about 30 lines.

- The goal of the PR, in one sentence.
- The discussions where the user acts next, with the action.
- The files that carry the design, in reading order, at most about 5.
  Give each file one line on its role and one question to check.
- One line that names the files to skip.
- The flow, in at most about 6 lines.
- Each point where the PR description and the code disagree.

Get the login of the user with `gh api user --jq .login`.

If "Last reviews" in `DISCUSSIONS.md` puts the user at an older commit
than the head, add a section "Since the last review" to `MAP.md`.

If the commit is an ancestor of the head, put
`git log --oneline <commit>..HEAD` and the changed files in the section.

If the author rewrote the branch, fetch the commit, and list the files
that the PR added or dropped since then. Point to `git range-diff`.

Steps 4 and 5 still cover the whole PR.

Start step 4 in the background, then tell the user that the map is ready.

If the user asks about the design, answer from the code in chat.

## 4. Find

Run the two passes below in parallel. Do not change the code.

### Team pass

If the repository has `.claude/commands/pr-review.md`, follow its steps 1
to 6 for the PR. Skip its output step, because the findings go to step 5.

If the command asks for one agent per axis, give related axes to one
agent, for example tests, security, and performance. Tell each agent the
axes of the other agents, so that it does not report their findings.

If the repository has no such command, run the agent of the `review-own`
skill. Tell it that `review-peer` started it, and that the change is not
the user's own:

- Check the code layout, the comments, and the docs only against the
  project rules.
- Skip `~/.claude/rules/code-layout.md`. Use `writing.md` only for facts
  that are stale or wrong.
- Fix nothing in place, and report each `rule` finding as a finding of
  the kind Style.

### Design pass

Run one agent of type `general-purpose`. Give it the diff, `MAP.md`, and
the path of the `util-review-checks` skill.

Tell it to ask only the design questions of that skill. It proves each
finding, and returns it in the output of the skill. It changes no code.

### Merge

Merge the findings of the two passes. Add each point where the PR
description and the code disagree, from `MAP.md`. If two findings name
the same defect, keep one.

If an open discussion in `DISCUSSIONS.md` already holds a finding, drop the
finding.

Drop a finding if no caller, user, or operator can see its effect.

The kinds and the severities are those of the `util-review-checks`
skill. If the team pass gives a finding no kind, give it one, and a
severity for a defect kind.

Open a thread for each finding of these kinds, also if its trigger
is rare:

- each defect kind
- Design
- Missing test, if the test is missing for the main use case of the
  change

State how often the trigger happens, for example the length of a window.

If a finding has the severity `question`, open its thread as a question.

Collect the nits in one thread for the agent of the author. A nit is a
finding of the kind Style that holds a stale or wrong comment or doc, or a
point where the PR description and the code disagree.

Drop the other findings of the kind Style. List each other finding in
chat, one line each, so the user can pull one in.

## 5. Collect at the code

Load the `util-code-threads` skill. Run `use <branch>-review`, and tell the user
the name of the review.

Open one thread for each finding, on the lines that it names. Start each
body with `🤖`. Then write the finding by `~/.claude/rules/writing.md`, as
a short case in plain words, in three paragraphs:

1. The case: who does what, what the code concludes, and what is true
   instead.
2. The effect: what else goes wrong for a caller, a user, or an
   operator.
3. The cause and the ask: why the code cannot tell the cases apart, if
   that is the point. Then the fix, or a question if the point rests on
   a guess.

Leave out the names of code, line numbers, and exact numbers.

If the author needs one of them to find the case, keep it.

Explain a concept the author does not see from the diff in one sentence,
or leave the finding out.

Put the proof, such as lines in other files, in a reply to the thread,
not in the body.

Write the thread of the nits for an agent, not for the author. Give each
nit a link to its lines at the head commit, and the fix in one sentence.

Open the thread on the lines of the first nit. Reply in it that the
publish creates it as a general comment.

The user adds threads of their own to the same review:

- A resolved thread drops out of the review.
- A reply of the user to a thread says what to change.

Run `list --all` before you act on the threads.

## 6. Write REVIEW.md

When the user says that the threads are done, run `list --all`. Then write
`REVIEW.md` from the threads that are still open:

```bash
python3 -I <skill folder>/scripts/review_md.py build --pr <n> \
  --topic <thread>=<topic> ... --blocking <thread>,<thread>
```

The docstring of `scripts/review_md.py` holds the format of the file and
the rule for the text of each comment.

Give each open thread a topic of a few words. The script stops if a topic
is missing.

The state is the Reviewable disposition of the comment, `blocking` or
`discussing`:

- `blocking`: an important fix, for example a bug, a security risk, a
  wrong behavior, or a broken contract.
- `discussing`: a nit, a question, or a point that is not important.

List the threads that you propose as `blocking` in `--blocking`. All other
threads get `discussing`.

If a thread sits on a poor line, fix the line in the heading of its
comment after the build.

The user edits the comment text and the state in the file.

If the table and a `State:` line disagree, ask the user.

If the user asks, fix the typos. Change nothing else.

## 7. Publish

Publish only when the user says so.

1. Turn `REVIEW.md` into the payloads:
   `python3 -I <skill folder>/scripts/review_md.py parse`. If it stops on
   a state that disagrees with the table, ask the user.
2. Run the `pull` of step 2 again, with `--no-use`, so that VS Code keeps
   the review of step 5. If a comment repeats a discussion, list it, and
   ask the user.
3. Read `reviewable://skills/choose-review-provider` and
   `reviewable://skills/review-code` of the `reviewable` MCP server.
4. Get the latest revision with `review_revisions_list`, and the file keys
   with `review_files_list`.
5. List the drafts of the user with `review_discussions_list` and the query
   `+draft`. If drafts exist, ask the user.
6. Create each comment of the `parse` output at the latest revision with
   `review_discussions_create`. Send its `body`, `path`, `line`, and
   `disposition` unchanged, also for `discussing`.

   If a comment sits on a file that the PR does not change, create it
   without a location. Put the path and the line as the first line of the
   body.

   Create the comment of the nits without a location.
7. Run `review_state` directly before the publish. If `files.toReview` is
   0 and no comment is `blocking`, stop and ask the user. See "Approval
   guard" below.
8. Publish with `review_publish`.
9. Check the state of the review on GitHub:
   `gh api repos/<owner>/<repo>/pulls/<n>/reviews --jq '.[-1].state'`.

The GitHub state follows from the dispositions and the file marks:

| Comments                | Files of the user         | State               |
| ----------------------- | ------------------------- | ------------------- |
| at least one `blocking` | any                       | `CHANGES_REQUESTED` |
| only `discussing`       | at least one not reviewed | `COMMENTED`         |
| only `discussing`       | all reviewed              | `APPROVED`          |

### Approval guard

If all files carry a review mark of the user and no comment is
`blocking`, `review_publish` sends an LGTM and a GitHub approval.

No tool of the MCP server can stop the approval or remove it later. The
user can set a mark in the Reviewable page during the review, so check
right before the publish.

If the guard stops, offer the user these choices:

- Publish the drafts from the Reviewable page, and pick "Comment" there.
- Make one comment `blocking`. The review then requests changes.
- Publish with the approval, if the user wants it.

If an approval went out by mistake, offer to dismiss it on GitHub. The
dismissal needs write access, and its message shows in the PR timeline:

```bash
gh api -X PUT repos/<owner>/<repo>/pulls/<n>/reviews/<id>/dismissals \
  -f message='<text>' -f event=DISMISS
```

The `github_state` of the `parse` output holds the expected state.

If the GitHub state does not match it, tell the user.

Never send an approval or an LGTM unless the user asks for it.

The summary line of Reviewable can show `@<user>+LGTM` without an approval.
Use the GitHub state, not the summary line.

Never create a GitHub pending review. Reviewable does not publish while
one exists.

## Experiment: passes

If `~/.nixos-config/_local/review-peer-experiment.md` holds
`Status: running`, record each run in it. The file defines its terms and
the number of rounds.

While the experiment runs, do not change step 4 or the
`util-review-checks` skill, so that the rounds stay comparable. Propose
each change for the report.

Collect the data of a round only after the publish. Up to the publish,
the experiment changes the run in these points only:

- In step 4, give each agent a label, such as `team:correctness` or
  `design`.
- In step 5, also open a thread for each finding that the merge sends to
  the chat list or drops. Skip a duplicate, and a finding that an open
  discussion holds.

  Open it with `add --prefix N`, so that its key is `N1`, `N2`, and so
  on. Start its body with `🤖`.

  One short paragraph is enough.

  Do not name the agent in a thread, so that the user decides without
  knowing the source.
- Keep the thread logs until the collection.

  If the user asks to remove the threads before it, move the logs from
  `.review/` to `_local/<branch>/`.

After the publish, add the round to the file in one pass:

1. The `subagent_tokens` of each agent, from its task notification.
2. The sources of each agent thread: each agent that reported the
   finding, or `map`.
3. Each agent thread and each `N` thread as kept or not. Kept means open
   at the build of `REVIEW.md`.
4. For each thread of the user, the agent that also reported the finding,
   or `none`.
5. The reason for each resolved agent thread, from the replies of the
   user in the thread and in chat.
6. Each confirmation of an agent. A confirmation is a check that let you
   drop a false finding or answer the user.
7. Each question of the user about the code in chat, and the agent whose
   output answered it, or `none`.

If the context lost a fact, read it from the transcript of the session.

Then ask once for the reasons that are still missing. Update the summary
table, and count the round in `Rounds done`.

If `Rounds done` reaches `Rounds planned`, write the report in chat. It
compares the agents by kept threads, matched threads, confirmations,
and cost.

The report then proposes changes to this skill, as `task-retro` does.
After the user decides, set `Status: done`.
