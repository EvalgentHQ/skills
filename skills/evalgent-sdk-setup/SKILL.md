---
name: evalgent-sdk-setup
description: Connect a Python voice agent built with Pipecat or LiveKit Agents to Evalgent with the Evalgent SDK, so its calls, traces and recordings reach Evalgent Observe. Use when the user asks to add Evalgent, set up or install the Evalgent SDK, instrument or connect a Pipecat or LiveKit agent to Evalgent, or send calls or traces to Evalgent Observe.
license: Apache-2.0
---

# Set up the Evalgent SDK

The Evalgent SDK sends each call a voice agent takes to Evalgent Observe: the framework's
traces, both sides of the audio, the call's details and the agent's setup. It is one call to
`init()` at start-up (and, for LiveKit, one line per job). Follow the steps in order. Keep the
change small: add the SDK's lines, nothing else.

Read the framework's reference before editing code:

- Pipecat: [references/pipecat.md](references/pipecat.md)
- LiveKit Agents: [references/livekit.md](references/livekit.md)
- Privacy and consent: [references/privacy.md](references/privacy.md)

## Safety rules

- Never print, log, echo or commit a secret: the SDK key (`EVALGENT_OBS_API_KEY`, starts
  `ev_`). Never write it into a tracked file. Ask the user to put it in their environment or
  `.env` themselves. Don't read `.env` back to check; check only that the variable is set (for
  example `python -c "import os; print(bool(os.environ.get('EVALGENT_OBS_API_KEY')))"`).
- Never commit `.env`. Make sure it is in `.gitignore`.
- Change only what the setup needs. No refactors, renames, reformatting or dependency
  upgrades.
- Ask before installing when the project uses a lockfile (`uv.lock`, `poetry.lock`,
  `Pipfile.lock`, `pdm.lock`, pinned `requirements*.txt` made by pip-tools): say what you will
  add and with which command.
- Respect existing OpenTelemetry setup. The SDK joins the tracer provider the app already has;
  don't remove or replace the user's exporters or providers, and don't add a new one.
- Don't run the agent against real phone numbers or place calls yourself. Ask the user to place
  the test call.

## 1. Detect the project

Find out, and tell the user in one or two lines:

- **Framework:** `pipecat-ai` (imports `pipecat`) or `livekit-agents` (imports
  `livekit.agents`), from `pyproject.toml`, `requirements*.txt`, `Pipfile`, `setup.py`/`setup.cfg`
  and the imports.
- **Python version:** `python --version`, `requires-python`, `.python-version`, the
  `Dockerfile`'s base image.
- **Package manager:** `uv.lock` → uv; `poetry.lock` or `[tool.poetry]` → Poetry;
  `Pipfile` → Pipenv; `pdm.lock` → PDM; otherwise pip with `requirements.txt` or `pyproject.toml`.
- **Virtual environment:** which one the agent runs in (`.venv`, `venv`, …) and whether it has
  pip. A venv made by `uv venv` has no pip (its `pyvenv.cfg` has a `uv = ` line); install into
  it with `uv pip install --python .venv/bin/python ...`.
- **Environment loading:** whether a `.env` exists and whether anything loads it
  (`load_dotenv()`, or the framework or runner loading it). See step 4.
- **Where the agent starts:**
  - Pipecat: the module that builds `PipelineWorker` or `PipelineTask` (both work) and
    the process entry point (`if __name__ == "__main__":`, a `main()`, a FastAPI/websocket
    server that starts each call's pipeline, or a Pipecat Cloud `bot()`).
  - LiveKit: the job entry point (`async def entrypoint(ctx: JobContext)`, the function given
    to `WorkerOptions(entrypoint_fnc=...)` or `@server.rtc_session`) and where `AgentSession`
    is built and `session.start(...)` is awaited.
- **Existing OpenTelemetry:** any `TracerProvider`, `set_tracer_provider`, Logfire, Langfuse or
  `setup_tracing` calls.
- **Already installed?** `evalgent` imported or in the dependencies. If so, check its version
  (step 2) instead of adding it twice. Older pre-releases were named `evalgent-sdk`
  (`import evalgent_sdk`): replace them with `evalgent>=0.1.0b5` and change those imports to
  `import evalgent`.

Optional helper: `python scripts/detect.py [project_dir]` (stdlib only, read-only) prints these
findings as JSON. Use its output as a starting point and confirm by reading the files.

Stop politely and explain why if:

- neither Pipecat nor LiveKit Agents (Python) is used. Node.js LiveKit agents and other
  frameworks connect another way (OpenTelemetry); point the user to Evalgent's setup page for
  their agent.
- Python is older than 3.11. The SDK needs 3.11 or newer.
- Pipecat is older than 0.0.55 or LiveKit Agents older than 1.2.3. Pipecat 0.0.55 to 0.0.67 is
  supported in part (no step traces); say so and carry on if the user agrees.

## 2. Install

Use the extra that matches the framework: `evalgent[pipecat]` or `evalgent[livekit]`.

**Always give a minimum version: `>=0.1.0b5`.** The name `evalgent` on PyPI also holds an
old `0.0.0` placeholder; an unpinned install can pick it and nothing works. The SDK is in
beta: pip skips pre-releases unless the version specifier itself names one. `>=0.1.0b5` names a
pre-release, so pip accepts beta versions from 0.1.0b5 up with no extra flag. 0.1.0b5 is the
first release that accepts SDK keys (`ev_…`): don't go lower. Only an
unversioned or non-beta specifier (`evalgent`, `>=0.1`) would need `--pre`.

Add it with the project's own tool (`[livekit]` for LiveKit):

| Project | Command |
|---|---|
| pip + `requirements.txt` | add `evalgent[pipecat]>=0.1.0b5` to `requirements.txt`, then `pip install -r requirements.txt` |
| pip + `pyproject.toml` | add `"evalgent[pipecat]>=0.1.0b5"` to `[project].dependencies`, then `pip install -e .` |
| venv made by uv (no pip in it) | edit the dependency file as above, then `uv pip install --python .venv/bin/python "evalgent[pipecat]>=0.1.0b5"` |
| uv project (`uv.lock`) | `uv add "evalgent[pipecat]>=0.1.0b5"` |
| Poetry | `poetry add "evalgent[pipecat]>=0.1.0b5" --allow-prereleases` |
| Pipenv | `pipenv install "evalgent[pipecat]>=0.1.0b5"` |
| PDM | `pdm add --prerelease "evalgent[pipecat]>=0.1.0b5"` |

Install into the environment the agent actually runs with (its venv), not the system Python.
Don't pin it tighter than the project pins its other packages.

**A wheel file from Evalgent.** If Evalgent gave the user a wheel (for example before a
release is on PyPI), install it directly:

```bash
pip install "evalgent[pipecat] @ file:///path/to/evalgent-0.1.0b5-py3-none-any.whl"
# a uv-made environment without pip:
uv pip install --python .venv/bin/python "evalgent[pipecat] @ file:///path/to/evalgent-0.1.0b5-py3-none-any.whl"
```

Don't write that local path into `requirements.txt`, `pyproject.toml` or a lockfile: it won't
exist on another machine. Record `evalgent[pipecat]>=0.1.0b5` (or `[livekit]`) unless the user
says otherwise.

**Check the version.** In the agent's environment:

```bash
python -c "import evalgent; print(evalgent.__version__)"
```

- `0.0.0` (or no `__version__`): the placeholder was installed. Stop, uninstall it, and install
  again with `>=0.1.0b5`.
- Older than `0.1.0b5`: ask the user to upgrade to `>=0.1.0b5` before going on. Older releases
  refuse SDK keys (`ev_…`). This skill describes 0.1.0b5 and newer.

## 3. Add the SDK's lines

Copy the code from the framework's reference exactly. In short:

- **Pipecat:** `import evalgent` and `evalgent.init()` once when the process starts,
  before any `PipelineWorker` is built. See [references/pipecat.md](references/pipecat.md).
- **LiveKit:** `evalgent.init()` once at start-up, and
  `evalgent_livekit.observe(ctx, session)` in each job after the `AgentSession` is built and
  before `session.start()`. See [references/livekit.md](references/livekit.md).

Put `init()` where it runs once per process (module level of the entry module, or the top of
`main()`), after any `load_dotenv()` call so it sees the variables. Don't wrap it in
try/except: it never raises into the agent and returns `False` when it can't start (it logs
why).

## 4. Configure

The SDK reads its settings from the process environment (or from `init()`'s arguments).

**The SDK key, `EVALGENT_OBS_API_KEY` (required).** The user creates an SDK key in Evalgent in
**Settings › API keys** and sets it in the agent's environment. SDK keys start with `ev_`; the
SDK needs `evalgent>=0.1.0b5` to accept them (older releases only knew the old `evg_…` keys,
which no longer work). If the user still has an `evg_…` key, they create an SDK key to replace
it. Never ask for the key in chat and never write it yourself.

- If the project has a sample env file (`.env.example` or similar), add a placeholder line:
  `EVALGENT_OBS_API_KEY=`. Don't create a sample file if there isn't one. Ask the user to put
  the real value in `.env` themselves.
- Make sure `.env` is in `.gitignore`; add it if missing. If `.env` is already tracked by git,
  tell the user instead of changing it.
- In production the key goes into the hosting platform's secrets; remind the user.

**Is the `.env` loaded?** The SDK reads the process environment, not `.env`. If the project has
a `.env` but nothing loads it (no `load_dotenv()`, no framework or runner that loads it), offer
the user two options:

1. set the variables in the environment the agent runs with (deployment config, the shell,
   a process manager), or
2. load `.env` at the very top of the entry point, before `init()`:

   ```python
   from dotenv import load_dotenv

   load_dotenv()
   ```

   This needs `python-dotenv`; ask before adding it as a dependency. If nobody answers, don't
   add it: tell the user to set the variables where the agent runs.

**The agent's ID.** The user adds the agent in Evalgent with their own ID for it (any ID they
already use, up to 128 letters, digits, `.`, `_` and `-`). Evalgent keeps a call only when it
carries the ID of an agent the user added. If the user's request already names the agent (the
Evalgent dashboard's prompt does), use that ID; otherwise ask for it. Then:

- One agent per service: pass `evalgent.init(agent_id="...")`, or set `EVALGENT_AGENT_ID`
  in the environment (and in `.env.example` as a placeholder). Either works; the ID isn't a
  secret.
- Several agents in one service: leave `EVALGENT_AGENT_ID` out and name each call's agent
  (Pipecat: `with evalgent.agent(agent_id):` around building the worker; LiveKit:
  `observe(ctx, session, agent_id=agent_id)`). See the framework's reference.

**The ingest address.** Production customers set nothing: the SDK uses Evalgent's own address.
Set `EVALGENT_INGEST_URL` (or `init(ingest_url=...)`) only if Evalgent gave the
user a different address, for example for a test setup. It must be https.

Optional: `EVALGENT_BUILD` (the release you deploy), `EVALGENT_ENVIRONMENT` (`production` or
`staging`), `EVALGENT_AGENT_NAME` (a readable name).

## 5. Privacy

Tell the user plainly what is sent by default: the framework's traces (which carry the
conversation's text), both sides of each call's audio, each call's details, and the agent's
setup (system prompt, tools, models, voices). Evalgent then applies the organization's privacy
mode. Then offer the switches the installed SDK supports. Details and how to detect support:
[references/privacy.md](references/privacy.md).

- `enabled=False` / `EVALGENT_ENABLED=false`: kill switch, nothing is sent.
- `capture_content=False`: timings and usage, no conversation text.
- `redact=fn`: cleans or drops values before they leave the process.
- `trace=False`: no spans at all.
- `record=False`, or a function of the call's ID (consent); `defer_upload=True` with
  `upload_recording` / `discard_recording` / `abort_recording`.
- `announce=False`: keeps the setup (prompt, tools) in the process.

Don't turn anything off unless the user asks. Recording and content stay on by default.

## 6. Verify

Run the SDK's check in the agent's environment, with its settings loaded:

```bash
python -m evalgent verify            # --json for a machine-readable result
```

- It reads the environment only. An agent ID passed in code (`init(agent_id=...)`) isn't
  visible to it: pass it with `--agent-id <id>`.
- If the settings live in `.env`, load them into the shell for this one command without
  printing them: `set -a; . ./.env; set +a; python -m evalgent verify --agent-id <id>`
  (run it in a subshell, `( ... )`, so they don't stay in your shell).
- It checks the switches, the key, the ingest address, that Evalgent answers and takes the key
  (a key of the wrong kind fails here: the fix says to create an SDK key),
  the agent's ID (set, and added in Evalgent) and the framework version, each with a pass or a
  fail and what to fix. It exits 0 only when all pass. It sends one start-up signal, no call.
- Show the user its output. It prints only the key's prefix (`ev_…`); if any
  longer part of a key appears, mask it before showing. Treat a custom `EVALGENT_INGEST_URL` as
  private too and mask it in what you show.

Then ask the user to start the agent as they normally do, place one test call, and check in
Evalgent › Observe › the agent that the new call appears.

**Older SDK without `verify`** (before 0.1.0b4; upgrade instead): the SDK's start-up
line `evalgent: observing agent <id> (<environment>)`, or `evalgent: not started: <why>`, goes
to Python's standard `logging` at INFO. Pipecat apps log with loguru, so the line doesn't show
unless standard logging is configured, for example `logging.basicConfig(level=logging.INFO)`
in the entry point. Say so instead of concluding the SDK didn't start.

Report the result plainly: worked, didn't work and why, or not checked yet. For common
problems see "Troubleshooting" in the framework's reference.

## 7. Summarize

End with a short summary:

- the framework and versions found;
- the package added and the command used;
- each file changed and what changed in it (one line each);
- the environment variables the user still has to set, and where (never their values);
- the privacy choices made, or the defaults kept;
- the verify output (key masked), and anything left for the user to do.
