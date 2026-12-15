---
name: make-pr-description
description: Write a pull request description. Use when the user asks for a PR description, PR body, or PR summary, and when you open a pull request yourself.
metadata:
  summary: Writes a pull request description.
---

# PR description

Write a rough overview. Do not write detailed changes.

## Draft first

Write the title and the body to `_local/<branch>/PR.md`.

After the user approves the draft, open or edit the PR.

## Images

- If the PR has a diagram or a screenshot, put the file next to `PR.md`.
  Reference it in the draft: `![<alt text>](./<file>.png)`.
- Upload a PNG, not the `.drawio.svg`.
- Upload the file with `gh pr create --attach ./<file>.png` or
  `gh pr edit <n> --attach ./<file>.png`. Run the command from the folder
  of the file.
- `gh` replaces the local path in the body with the URL of the uploaded
  file.

## Check the PR after a push

After you open a PR or push to it, start a background job that waits one
minute and then runs `gh pr checks <n> --repo <owner/repo>`. Report each
failed check to the user, with the error from its log.

If a check is still pending, check it again when it ends.

## Format

```
<title>

closes: #<n>
stacked on: #<n>

<The problem or the missing feature, in one sentence.>

<What the code does now, in one sentence.>

Changes:

- <change>
- <change>

Behavior changes:

- <behavior change>

BREAKING CHANGE: <what breaks, in one sentence>
- <API and its new shape>
```

Rules:

- Title: one line.
- If the project sets a title format, use it. Else use a lowercase
  conventional commit title.
- If the user only wants the body, drop the title.
- Put the issue tags at the top of the body.
- If the project names its tags, use them. Else write `closes: #<n>`, or
  `Fixes #<n>` for a bug fix.
- If the PR sits on another PR, add `stacked on: #<n>` below the issue
  tags.
- Lead: at most two sentences before `Changes:`.
- Put the reason in the lead. Put only what changed in the items.
- If the lead has a problem and a solution, put each in its own paragraph.
  If a ticket exists and the PR does what it says, one sentence is enough.
- If the PR differs from the ticket, say how in the lead.
- `Changes:`: always present, followed by a blank line.
- One change per list item. Use a `- ` markdown list. No sub-lists. No blank
  lines between items.
- 2 to 5 items. Group small edits into one item.
- 15 words per item at most.
- One clause per item. No relative clause. No second sentence.
- Do not write "which", "so that", "and also", or "including".
- Start each item with a past tense verb: Replaced, Added, Migrated,
  Implemented, Removed, Fixed.
- Name the component or type. Do not name single files, functions, or line
  counts.
- Do not explain how the component works.
- If the PR touches several packages, prefix an item with its package in
  parentheses, for example `(parser): ...`.
- Leave out of the `Changes:` items: behavior, caching, defaults, limits,
  and reasons. The reviewer reads the diff for those.
- No sections for testing, motivation, or screenshots, unless the user asks
  for them.
- Write package names, paths, and code identifiers in backticks, for
  example `http-client` or `Client::builder`.
- Never add an attribution footer. Never write
  `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.

Rules for `Behavior changes:` and the `BREAKING CHANGE:` footer:

- If a caller, a user, or an operator sees a different result, add
  `Behavior changes:`. Name the component and the new behavior.
- Count only the API that the users of a package are meant to call.
  Internal units that are public only for the workspace do not count.

  If unsure, ask.
- Before you decide that nothing breaks, check each changed dependency of a
  public crate.
- If a `pub use` re-exports the dependency, a public type implements one of
  its traits, or a public signature uses its types, the change breaks the
  public API.
- If a dependency change crosses a major version, or a minor version of a
  `0.x` crate, it counts.
- If a dependency change turns a feature off, it counts too.
- If the change breaks a public API, end the message with a
  `BREAKING CHANGE:` footer, as Conventional Commits defines it. Nothing
  follows the footer.
- The footer starts with one sentence about what breaks. Then name each API
  that breaks, and its new shape, one item per line.
- If the message has the footer, mark the conventional title with `!` before
  the colon, for example `fix(deps)!: <title>`.
- If a section has no item, leave it out.
- One point per item, 15 words at most. Write each item as a statement in
  the present tense, about the state after the merge.

Example:

```
Behavior changes:

- HTTP clients and servers no longer accept gzip compression

BREAKING CHANGE: http-client moves to rustls 0.23.
- Client::with_tls takes a ClientConfig from rustls 0.23
```

## Examples

```
refactor: replace the hand-written parser with nom

Changes:

- Replaced the hand-written parser with nom in the config loader and the CLI
- Migrated the token, span, and error types to the nom API
- Changed most usages of RawSpan to Span
```

```
Changes:

- Replaced the old parser in the import tool
```

```
Changes:

- Removed the old parser from the API models
- Replaced many usages of the old Token type
- Implemented conversions from the old types to the nom types
- Added missing combinators to the parser package
```

## Too much detail

Wrong. The items explain the behavior:

```
- Added a DnsCache to the gateway. It stores each answer as the union of all DNS replies, refreshes a name on request, and also caches failed lookups.
- Implemented the ResolveName endpoint, which returns the upstream addresses for a <service>.<domain> name, and renamed the RPC from resolveName to ResolveName.
```

Right. The items name the change only:

```
- Added a DnsCache to the gateway
- Implemented the ResolveName endpoint
```
