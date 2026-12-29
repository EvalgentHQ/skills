# Evalgent skills

Skills that teach coding agents how to set up Evalgent in your code. They use the open
[Agent Skills](https://agentskills.io) format: a folder with a `SKILL.md` (instructions with a
short YAML header) and optional `references/` and `scripts/`. Any agent that reads Agent Skills
can use them, such as Claude Code, Cursor, OpenAI Codex, GitHub Copilot, Gemini CLI and
Windsurf.

## Skills

| Skill | What it does |
|---|---|
| [`evalgent-sdk-setup`](skills/evalgent-sdk-setup/SKILL.md) | Connects a Python voice agent built with Pipecat or LiveKit Agents to Evalgent Observe with the Evalgent SDK: detects the project, installs the SDK, adds its lines, sets up the key and agent ID, explains privacy defaults, and checks the connection. |

## Install

With the [`skills`](https://github.com/vercel-labs/skills) CLI (Node.js needed):

```bash
npx skills add EvalgentHQ/skills
```

It asks which of your coding agents to install the skill for, and whether for this project or
for your user account.

In Claude Code you can also add it as a plugin:

```text
/plugin marketplace add EvalgentHQ/skills
/plugin install evalgent@evalgent
```

### Without the CLI

Copy the skill's folder into the folder your agent reads skills from. Typical locations (check
your agent's docs, they change):

| Agent | Project | User account |
|---|---|---|
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` |
| OpenAI Codex | `.agents/skills/` | `~/.codex/skills/` |
| GitHub Copilot | `.github/skills/` | `~/.copilot/skills/` |
| Gemini CLI | `.gemini/skills/` | `~/.gemini/skills/` |
| Windsurf | `.windsurf/skills/` | `~/.codeium/windsurf/skills/` |

For example, for Claude Code in your project:

```bash
git clone https://github.com/EvalgentHQ/skills /tmp/evalgent-skills-repo
mkdir -p .claude/skills
cp -r /tmp/evalgent-skills-repo/skills/evalgent-sdk-setup .claude/skills/
```

An agent without skills support can still follow the skill: point it at
`skills/evalgent-sdk-setup/SKILL.md` ("follow these instructions").

## Use

Ask your coding agent, in your agent's project:

> Add Evalgent to this agent.

or "set up the Evalgent SDK", "send my calls to Evalgent Observe". The agent detects Pipecat or
LiveKit Agents, installs the SDK, adds its lines, and tells you which environment variables to
set. It never asks you to paste your Evalgent key into the chat: you put it in your environment
yourself.

## What the skill depends on

- Evalgent SDK 0.1.0b4 or newer. The skill always installs `evalgent-sdk[pipecat]>=0.1.0b4`
  (or `[livekit]`): the PyPI name also holds an old `0.0.0` placeholder, so it never installs
  the SDK unpinned. It checks the installed version and asks you to upgrade an older one.
- `python -m evalgent_sdk verify` to check the setup; the privacy switches (`EVALGENT_ENABLED`,
  `capture_content`, `redact`, `trace`, `record`, `defer_upload`, `announce`) are described in
  the skill itself, so it needs no docs website.

## Format notes

- Each skill lives at `skills/<name>/SKILL.md`, the layout the `skills` CLI looks for.
- The `SKILL.md` header uses `name`, `description` and `license`. Agents that know only `name`
  and `description` ignore the rest.
- Links to `references/` are relative, so the folder works wherever it is copied.
- `scripts/detect.py` is optional, read-only, and needs only Python's standard library.

## License

Apache-2.0. See [LICENSE](LICENSE).
