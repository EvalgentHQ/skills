# Evalgent skills

Skills that let your coding agent set up [Evalgent](https://evalgent.com) in your code. They use
the open Agent Skills format, so they work with Claude Code, Cursor, OpenAI Codex, GitHub
Copilot, Gemini CLI and other agents that read skills.

## Skills

| Skill | What it does |
| --- | --- |
| [`evalgent-sdk-setup`](skills/evalgent-sdk-setup/SKILL.md) | Connects a Pipecat or LiveKit Agents voice agent to Evalgent: installs the SDK, adds its lines, sets up the key and agent ID, and checks the connection. |

## Install

```bash
npx skills add EvalgentHQ/skills
```

In Claude Code you can also add it as a plugin:

```text
/plugin marketplace add EvalgentHQ/skills
/plugin install evalgent@evalgent
```

Without the CLI, copy `skills/evalgent-sdk-setup` into the folder your agent reads skills from
(for example `.claude/skills/` or `.cursor/skills/`).

## Use

Ask your coding agent, in your project:

> Set up the Evalgent SDK in this project for agent `your-agent-id`.

It never asks you to paste your Evalgent key into the chat: you put it in your environment
yourself.

## License

Apache-2.0. See [LICENSE](LICENSE).
