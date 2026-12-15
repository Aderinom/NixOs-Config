---
name: make-skills
description: Write or change a skill of the user, with its frontmatter, its folder layout, and its scripts and their tests, then rebuild the README of the skills folder. Use when the user asks to create, change, rename, or remove a skill, or approves a script for a skill.
metadata:
  summary: Writes or changes a skill and its scripts, then rebuilds this README.
---

# Skill writing

The skills live in the nix config of the user, in `feature-sets/claude/user/skills/`. `~/.claude/skills` only links to that folder, so edit the target.

The text of a skill follows `~/.claude/rules/writing.md`. For evals and for the tuning of a description, load `skill-creator`.

## New skill

Propose the name of a new skill before you create its folder. Name it `<family>-<word>`, such as `task-retro` or `review-peer`.

Pick the family from `FAMILIES` in `scripts/skills.py`. If no family fits, add one there with its line for the README.

If the main act of the skill is the verb of a family, such as `make` or `review`, that family wins over a topic family such as `code`.

If other skills load the skill more often than the user asks for it, its family is `util`. The prefix marks it as a helper and sorts it with the other helpers in the `/` menu and in the folder.

## Project content

The skills load in every repository, so they hold nothing from one project.

- Do not name the packages, types, components, hosts, PRs, or people of a project, also not in an example.
- Build each example from made-up names, such as `http-client` or `DnsCache`, or from well-known public packages, such as `rustls`.
- Put the facts of one project in the `CLAUDE.md` or a skill of that project.

## Frontmatter

```yaml
---
name: make-tests
description: Plan and write the tests of a unit. Lists the cases first. Use when the user asks to write, add, or plan tests.
metadata:
  summary: Lists the test cases of a unit, agrees on them, then writes the tests.
---
```

- `name` is the name of the folder.
- Claude loads the skill when a request matches its `description`. Say what the skill does, then "Use when" with the requests that trigger it.
- If another skill covers a near case, name it in the description: "For a PR of someone else, use review-peer."
- `metadata.summary` is one sentence for the README. It holds no `|`.

## Layout

```text
<skill>/
  SKILL.md
  scripts/
    <tool>.py         one script per tool, with its commands as subcommands
    tests/
      <tool>.py       the tests of the script
```

The skill text calls a script with `python3 -I`. A script uses the standard library only, so it runs without a virtual env.

## Scripts

- Give each command that writes or sends something a dry run, for example `--check` or `--dry-run`. The dry run prints the result and changes nothing.
- The module doc lists the commands with their flags, and the rules that the input must follow.
- If a script reads or writes a file format of its own, parse the input into a model. Serialize the model to each output format.
- Do not edit the input text into the output, for example with `sed` or regex replacements.
- Give each script tests that need no network. For a model, test that the output reads back into the same model.
- Run the tests with `python3 tests/<tool>.py` from the `scripts/` folder.

## After each change

Rebuild the README of the skills folder:

```bash
python3 -I ~/.claude/skills/make-skills/scripts/skills.py readme
```

If a skill breaks a rule of the name or the frontmatter, the command lists the problems and writes nothing. `--check` prints the diff and writes nothing.

Extra skills of other feature sets come in through `myConfig.claude.extraSkills` as links, so `skills.py` skips them.
