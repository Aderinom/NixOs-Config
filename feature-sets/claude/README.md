# Claude Code

This feature set installs Claude Code and keeps its user setup in this repo. The setup holds the instructions, the rules, the skills, and a check of the text that Claude writes.

## How the parts load

Home Manager links `CLAUDE.md`, the rules, and the skills from `user/` into `~/.claude/` as out-of-store links. An edit in the repo takes effect in the next session, without a rebuild.

The text check is a plugin. The managed settings register it, so a new plugin needs a rebuild.

| Part              | Path in `user/`       | Loads                                              |
| ----------------- | --------------------- | -------------------------------------------------- |
| User instructions | `CLAUDE.md`           | In each session.                                   |
| Rules             | `rules/*.md`          | In each session.                                   |
| Skills            | `skills/<name>/`      | When a request matches the description of a skill. |
| Text check        | `plugins/text-rules/` | At the end of each turn, as a Stop hook.           |

`CLAUDE.md` and the rules hold what applies everywhere. A skill holds the steps for one kind of task, so it costs context only when that task comes up.

## Skills

Each skill name has the form `<family>-<word>`, such as `review-peer` or `make-tests`. The family groups the skills in the `/` menu, in the folder, and in [skills/README.md](user/skills/README.md).

`make-skills/scripts/skills.py` holds the families and builds that README. It refuses a skill whose name has no known family.

Other feature sets add skills through `myConfig.claude.extraSkills`. Activation links them into the skills folder and keeps the links out of git.

## Text check

The `text-rules` plugin runs an agent at the end of each turn. The agent checks the comments and docs of that turn against `rules/writing.md`, and Claude fixes each finding.

[check.md](user/plugins/text-rules/check.md) holds the steps of the agent.

## Managed settings

`system/default.nix` writes `/etc/claude-code/managed-settings.json`. No user setting overrides a key in that file.

Each feature set can add keys through `myConfig.claude.managedSettings`. This feature set adds the local plugin marketplace, enables `text-rules`, and allows the reads that its agent needs.

## Tasks

- To change a rule or the instructions, edit the file in `user/`. The next session uses it.
- To add or change a skill, load `make-skills`. It sets the frontmatter, the layout, and the scripts, and it rebuilds the skills README.
- To add a plugin, add its folder in `user/plugins/` and its entry in `marketplace.json`. Then enable it in `system/default.nix`, and rebuild.
- To improve the setup after a session, run `/task-retro`. It proposes changes to the rules, skills, and scripts.
