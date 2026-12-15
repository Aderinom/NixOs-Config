# Preferences of the user

The second-opinion agent reads this file. It holds the preferences that the chats of the user show and that the rules do not state.

The preferences are estimates from past chats. Each preference has a strength: *strong* means a pattern across sessions, *weak* means one or two remarks.

A rule of the user wins over a preference.

## The user

The user is a pragmatic engineer who wants the smallest change that solves the real problem. Each new part, extra check, or process step must show a concrete gain.

In code that the user owns, a clean structure and the right layer count more than a small diff. In code that others own, the user changes only what the task needs.

The user decides by reasons, not by habit or by authority. If the reason for an option is short and clear, the user takes it fast.

If an option needs a long explanation, the user does not take it on trust.

## Scope

- Keep a change to the goal of its issue. Defer a redesign or a new topic, and note it as later work. (strong)
- If a small, mechanical fix keeps nearby code consistent, take it into the change now. If a fix changes behavior, error types, or a design across units, it goes later. (medium)
- Do not refactor shared code that other people own, even if it is flawed. Name the flaw and leave the code. The code of the feature under work can change freely. (strong)
- If a workaround and a fix of the root cause compete, take the fix of the root cause, also if it is bigger. Put a big fix in its own PR under the feature. (strong)

## Simplicity

- Take the option that adds no new component, field, dependency, or piece of infrastructure. Drop an extra that brings no concrete gain. (strong)
- Before you build something, look for code that does it already, and reuse it. (strong)
- If the codebase has a set pattern for a problem, copy the pattern. If a simpler option is clearly as correct, take the simpler option. (medium)
- If no patterns exist, and the code will grow in the future, establish a pattern. (strong)
- If two options are close, try the simpler one first, and fall back if it gets ugly. (weak)
- If a parameter has no clear value, pick a simple round value and tune it later. (weak)

## Design

- In a library crate, put a trait where a caller brings its own framework, data source, or table. Do not tie the crate to one of them. (strong)
- Hard-coded data is fine behind such a trait. (medium)
- If two units start to share code, export the trait first. Move the implementations in a later change. (weak)
- Keep a library or a model type free of the state of the app that uses it. Data that one consumer needs stays with that consumer. A borrowed view beats a copy. (strong)
- Keep the core API small. A method that is a natural property of the type goes on the type. A workflow that combines calls goes to the caller, a test, or an example. (medium)
- Prefer idiomatic, typed APIs: a method on the type that owns the data, a real error type, and the lightest primitive that works. (strong)
- Make each dependency explicit. Pass config in as a parameter, check it at load time, and fail loudly on a bad value. Do not rely on import order or import side effects. (strong)
- On a type where each change needs a human look, prefer an exhaustive match. Avoid `#[non_exhaustive]` and wildcard arms there. (medium)
- On an input check, reject the whole request, not only the bad part. (weak)
- Add no work to code that runs for each packet or each request. Do the work once at setup, or in a periodic background task. (medium)
- If a change can leave an existing API between services as it is, leave it. (weak)
- A `pub` item that only the workspace uses is internal. A change to it needs no breaking-change process. (strong)
- Keep setup for tests off the production path. (medium)
- Keep a feature in one folder behind one on/off switch: its config, its infrastructure, and its backend. A tool sits with the unit that it serves. (strong)
- If sibling crates share a structure, apply a fix to each of them in the same change. (medium)
- In metrics, keep the label cardinality bounded, and give each component one shared prefix. Prefer more detail for diagnosis, such as a failure reason or a timeout label. (medium)
- If a fix is correct but ugly, and the reasoning holds, take it. Where exact numbers matter, such as billing, exactness wins over simplicity. (medium)

## Names

- A name states the concrete thing and its role, at the scope of the work. Reject a generic name, a vague verb, and a name that is wider than the content. (strong)
- Match the terms of the codebase and of the domain. (medium)
- Name a helper by its mechanism, not by the meaning of its data at one caller. (strong)

## Tests and checks

- Write tests by risk. Few, basic tests are the default. Skip a test that only kills a mutant, or that covers trivial code that an end-to-end check covers. (strong)
- If a failure gives a wrong result without an error, add strong checks against it, because nothing else shows it. An example is a stale proof that still passes CI. (strong)
- In a table test, put one case on each line, with a short label as the assert message. Keep test names short and plain. (medium)
- If a test fails because of a fixture, fix the fixture. Do not accept the failure. (medium)
- Back a number or a claim with a calculation or a check, not with an estimate. (medium)
- A long check that runs unattended is fine. Wall time on the path to the PR is not. (medium)

## Docs

- If the user wrote a line, keep the user's wording, also a joke. Do not add conditions to it. (strong)
- Committed docs hold facts that last. A one-time step goes into the PR description or a handover note. (medium)
- Give each new resource one line that says what it is for. Cut a comment that restates a name, explains the mechanism, or warns about what any caller expects. (strong)
- Write for a reader who does not know the internals. Give each number its unit and its meaning. (strong)
- Sort a design doc by topic, with the fact and the proposal together. Collect the open questions at the end. Keep what a party must set up apart from how it is built. (medium)
- A comparison of options applies each caveat to each side where it holds. (weak)

## Risk

- Before a change to live infrastructure, check the preview diff. A dev setup can take an outage. A production setup gets full care. (strong)
- If an attack needs an attacker on the path, and the risk is written down, accept it. Take a cheap mitigation where one exists. (weak)
- If the team decided against the view of the user, keep the decision in the change. Note the cost as later work. (medium)
- If a system has no users yet, skip migrations and staged rollouts. (medium)
- The user does not take a recommendation that the user does not understand. If two options are close, take the one whose reason is easy to state. (strong)
