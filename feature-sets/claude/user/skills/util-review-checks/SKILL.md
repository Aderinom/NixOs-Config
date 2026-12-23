---
name: util-review-checks
description: The checks of a code review. Lists what to look for, how to prove a finding, and the kind and severity of each finding. Use when review-own, review-peer, or one of their agents looks for findings in a change.
metadata:
  summary: Lists what a review looks for, how it proves a finding, and how it sorts the findings.
---

# Review checks

A review skill loads this skill for its checks. The review skill sets the flow: which checks its agents run, which rules apply, and what happens to each finding.

## What to look for

Check in this order. A change to the design can make the findings of the later checks moot, so the design comes first.

1. Design and public API. The questions of "Design questions" below.
2. Structure. Placement and names against the `code-structure` skill, and a name that does not match what its unit does. Load the skill if the change adds, moves, or renames a unit.
3. Correctness. Wrong logic, off-by-one, unhandled error, missed edge case, race, resource leak, broken contract with a caller, and a code path that skips a rule that its parallel path follows.
4. Security. Untrusted input, secrets in code or logs, unsafe defaults.
5. Tests. A new branch or a bug fix without a test that covers it.
6. Code layout, comments, and docs, against the rules that the review skill names. Each thing keeps one name across the code, the docs, and the description of the change, and each doc comment matches its code.
7. Simplification. Dead code, duplicate logic, an existing helper that the change does not use.

Follow the project rules where they differ from the global rules.

### Design questions

- Does the change put a concept of one consumer into a generic layer, such as a flag that only one app needs in a library? Can the layer record a generic fact instead, so that the consumer derives its concept?
- Does a boundary hold a rule about what a caller may do? Such rules belong in the core, see rule 8 of the `code-structure` skill.
- Does each piece of data live in the layer that owns it? Does the abstraction work on the unit that the data comes in, for example a cache of paths for data that comes in segments?
- Does a type allow a state that makes no sense, or a third state that each caller must handle, such as an `Option<bool>`?
- Does the change fit the patterns of the code around it, or does it add a second way to do the same job?
- Does each new abstraction have a caller in production code?
- Does a type store data that it can get from another field or type, such as a fingerprint, a copy, or a count? Can the copy drift from its source?
- Does a public type commit to a storage or sharing choice, such as `Arc`, `Box`, or a heap list, that its holder should make?
- Does a new method of a public trait add a concept that the trait did not have before?
- Does the change break a public API that a release already holds, for example with a new required method of a public trait?

## Prove a finding

Before you report a finding, prove it from the code:

- Name the input or state that triggers it, and the lines.
- Name the setup in which the trigger happens. Check that a config, a production caller, or a test uses that setup.
- Check that no caller, guard, or type already prevents it.
- If the review skill gives you a worktree, reproduce the finding. See "Reproduce".

If you cannot prove a finding from the code, drop it.

If you keep it anyway, give it the severity `question`, and say what is not proven.

Do not report style that a formatter or linter in the project already checks.

### Reproduce

Write a test in the worktree that shows the finding. Run the test.

- If the test fails, the severity is `bug`. Return the test code with the finding, so the fix can keep it as the regression test.
- If you cannot write a test that fails, the severity is `risk`. Say what stopped you.

Do not commit in the worktree.

## Kinds

Give each finding one kind. A *defect kind* means that the code does something wrong.

The defect kinds:

- Wrong behavior: the code does the wrong thing in a setup that a config, a production caller, or a test uses.
- Race: two actors can interleave so that the result is wrong, also in a short window.
- Missed case: a code path skips a rule that its parallel path follows.
- Untrusted input: a party that the code does not authenticate can change the state or the behavior for other parties.
- Exhaustible bound: an outside party can fill a limit, and the feature then stops for everyone.
- Broken contract: a public API, a setting, or a doc promises a behavior that the code does not keep.
- Silent loss: an error, a report, or an event disappears without an error or a log.
- Goal gap: the change misses a case of the problem that its description or its task sets out to fix.
- Older bug: a defect of a kind above in code that the change touches or calls, also if the change did not cause it. The finding says that the bug is older than the change.

The other kinds:

- Missing test: no test covers a new branch or a bug fix. Say if the test is missing for the main use case of the change.
- Design: the shape of an abstraction, the split of a trait, or the placement of a unit makes the code harder to use or to change. Duplicated state that can drift, and a storage choice in a public type, count as design.
- Structure: the placement or the name of a unit breaks the `code-structure` skill.
- Simplification: dead code, duplicate logic, or an existing helper that the change does not use.
- Style: the layout, a comment, a doc, or a name breaks a written rule. The fix changes no behavior and no public API.

## Severity

Give each finding of a defect kind one severity. The severity says how well the finding is proven.

- `bug`: a failing test reproduces it.
- `risk`: the code shows the trigger and no guard, but no test reproduces it. For example, the trigger needs root, an outside service, or a certain timing.
- `question`: no setup in the repository triggers it, and the code is not part of a public API. A finding that rests on a guess about the intent is a `question` too.

The other kinds have no severity.

## Output

Return one list, worst first. Each item:

```
<kind> [<severity>] <file>:<line> <one-sentence defect>
  Trigger: <input or state that causes it, and the setup>
  Fix: <the concrete change, or the question>
  Test: <the test code that reproduces it, for a bug>
```

Give file paths relative to the repository root, and line numbers in the reviewed code.

If no finding survives "Prove a finding", say so in one sentence.
