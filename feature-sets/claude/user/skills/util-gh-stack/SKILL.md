---
name: util-gh-stack
description: Open and keep a stack of GitHub pull requests with the gh-stack extension (`gh stack`), where each PR builds on the PR below it. Use when the user asks for stacked PRs or a stack, when a branch builds on a branch that is not merged yet, or when another skill opens the PRs of a stack.
metadata:
  summary: Opens and keeps a stack of GitHub PRs with gh stack.
---

# PR stacks

A *stack* is a chain of PRs. The bottom PR targets the trunk, and each PR
above it targets the branch below it.

The `gh stack` extension tracks the stack in `.git/gh-stack`. It pushes the
branches and links the PRs on GitHub.

These steps need v0.3.0 or later. Check with `gh stack --version`, and
update with `gh extension upgrade gh-stack`.

## Rules

- Each branch of a stack lives in the repository of the PRs. GitHub does
  not support a stack across forks.
- Pass `--remote <remote>` to each command that fetches or pushes. If the
  repository has several remotes, `gh stack` stops without it.
- Ask before each command that changes GitHub: `push`, `link`, `submit`,
  `sync`, `merge`, and `unstack`.
- Never run `gh stack merge` unless the user asks for it. In a shell that
  is not interactive, it merges the whole stack without a prompt.
- Do not run `modify`, `switch`, or `checkout` without an argument. They
  open an interactive screen.

## Project settings

The remote of the PR repository is the remote whose URL matches the
repository of `gh repo set-default --view`.

If `gh repo set-default --view` shows no repository, ask the user.

The project `CLAUDE.md` or `CLAUDE.local.md` sets the prefix of each branch
name, such as `jdoe/`. If the project sets no prefix, ask the user.

gh-stack pushes each branch under its local name, so the local branch
carries the prefix too.

## Branch names

Name each branch of a stack `<prefix><stack>/<layer>`, such as
`jdoe/http-client/retry-policy`.

`<stack>` names the whole task, and `<layer>` says what the layer does. The
stack keeps the order, so the layer names need no numbers.

The stack name itself is never a branch. Git cannot hold a ref
`jdoe/http-client` next to `jdoe/http-client/retry-policy`.

## Start a stack

- New stack: `gh stack init --base <trunk> <prefix><stack>/<layer>`.
- Existing branches: rename each branch with `git branch -m` to follow
  "Branch names". Then adopt the branches from bottom to top with
  `gh stack init --base <trunk> <bottom> <next> <top>`.

## Add a layer

Commit on the top branch, then run `gh stack add <prefix><stack>/<layer>`.
The new branch starts at the current top.

## Change a lower layer

1. Go down with `gh stack down`, or check out the branch by name.
2. Commit the change on the branch it belongs to.
3. Rebase the branches above it with
   `gh stack rebase --upstack --remote <remote>`.
4. If the rebase stops on a conflict, fix it, stage the files, and run
   `gh stack rebase --continue`. To give up, run `gh stack rebase --abort`.

## Open the PRs

`gh stack submit` has no flag for a PR title or body. So create each PR
with `gh pr create`, and link the PRs after that.

1. Push the branches with `gh stack push --remote <remote>`.
2. For each branch, from the bottom up, write the title and body with the
   `make-pr-description` skill. Create the PR:

   ```bash
   gh pr create --draft --base <branch below> --head <branch> \
     --title "<title>" --body-file <file>
   ```

   The bottom PR uses the trunk as its base.
3. Link the PRs into a stack with
   `gh stack link --remote <remote> <bottom> <next> <top>`. The command
   uses the open PR of each branch.
4. Check the stack with `gh stack view`.

To add a branch to a stack on GitHub, create its PR the same way. Then run
`gh stack link --remote <remote> <stack number> <branch>`.

## Update the PRs

After a commit or a rebase, push again with `gh stack push --remote <remote>`.

The push uses `--force-with-lease`. GitHub keeps an approval after a
rebase if the diff of the PR does not change.

## After a merge

When the bottom PR merges, GitHub rebases the PRs above it. Update the
local stack with `gh stack sync --prune --remote <remote>`, which deletes
the local branches of the merged PRs.

The sync pushes each branch of the stack, also a branch that is not on the
remote yet. Say so when you ask the user before the sync.

If the sync stops on a conflict, it restores all branches. Then run
`gh stack rebase --remote <remote>`, and fix the conflict as in "Change a
lower layer".
