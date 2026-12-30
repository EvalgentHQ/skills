# LiveKit Agents

Connect a LiveKit agent with the Evalgent SDK: one call at start-up, and one line in each job
before its session starts. LiveKit Agents 1.2.3 or newer, in Python. An agent written for
Node.js connects another way (OpenTelemetry); this skill doesn't cover it.

## Versions

- Python 3.11 or newer, OpenTelemetry 1.39 or newer.
- **LiveKit Agents 1.2.3 and newer:** fully supported (traces, both sides of the audio, the
  setup and each call's details). Before 1.8.0 LiveKit doesn't name its spans' call; the SDK
  stamps each with the room's ID.

## Install

Always with a minimum version (`evalgent` on PyPI also holds an old `0.0.0` placeholder):

```bash
pip install "evalgent[livekit]>=0.1.0b5"
```

`>=0.1.0b5` names a pre-release, so pip takes the beta without `--pre`. In a venv made by uv
(no pip): `uv pip install --python .venv/bin/python "evalgent[livekit]>=0.1.0b5"`. Other tools
and a wheel file from Evalgent: see SKILL.md step 2. Then check
`python -c "import evalgent; print(evalgent.__version__)"` is `0.1.0b5` or newer (stop
on `0.0.0`).

## Environment

```bash
export EVALGENT_OBS_API_KEY="ev_..."  # your SDK key (the user sets this, never the agent)
export EVALGENT_AGENT_ID="..."         # your own ID for the agent
export EVALGENT_BUILD="v14"            # optional: the release you deploy
export EVALGENT_ENVIRONMENT="production"  # optional: or staging
```

Or pass the agent's ID in code, `evalgent.init(agent_id="...")`, instead of
`EVALGENT_AGENT_ID`.

The SDK reads the process environment. If the project keeps these in a `.env` that nothing
loads, set them where the agent runs, or call `load_dotenv()` (python-dotenv; ask before adding
it) at the top of the entry point, before `init()`.

Production customers set no address: the SDK uses Evalgent's own address. Set
`EVALGENT_INGEST_URL` (or `init(ingest_url=...)`) only if Evalgent gave you a different address,
for example for a test setup.

## Init and the per-job line

Call `init()` once when the agent starts, and `observe()` in each job before
`session.start()`:

```python
import evalgent
from evalgent import livekit as evalgent_livekit

evalgent.init()  # once at start-up


async def entrypoint(ctx: JobContext) -> None:
    session = AgentSession(...)  # as you build it today
    evalgent_livekit.observe(ctx, session)  # before session.start()
    await session.start(agent=MyAgent(), room=ctx.room)
```

Where to put it:

- `init()`: module level of the worker's entry module, after the imports and any
  `load_dotenv()`. A second call in the same process does nothing.
- `observe(ctx, session)`: in the job entry point (the function given to
  `WorkerOptions(entrypoint_fnc=...)`, or decorated with `@server.rtc_session`), right after the
  `AgentSession` is built and before `await session.start(...)`. If the code calls
  `ctx.connect()`, it can stay where it is.

The room's ID (`RM_…`) becomes the call's ID in Evalgent.

## Shutdown timeout

The call's end (its details, setup and recording) starts when the session closes and takes at
most about 8 s; the process then sends its last spans as it exits, within about 5 s more.
LiveKit kills a job's process `shutdown_process_timeout` after it starts shutting down (10 s by
default), which can cut those last spans off. Suggest raising it to 20 s, and ask before
changing it:

```python
cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, shutdown_process_timeout=20))
```

## The agent's ID

The user adds the agent in Evalgent with their own ID for it. Evalgent keeps a call only when
it carries the ID of an agent the user added. Each call's agent ID is the first of:

1. the ID given for the call, `observe(ctx, session, agent_id=agent_id)` (or
   `evalgent.agent(...)` around it);
2. the service's ID, `EVALGENT_AGENT_ID` (or `init(agent_id=...)`);
3. LiveKit's agent name, the one the job was dispatched to, when it has one;
4. the service's or program's name (`OTEL_SERVICE_NAME`, else `booking_agent.py` is
   `booking-agent`). Calls are kept only if an agent was added with that ID; the SDK says so
   once in the logs.

An ID is up to 128 letters, digits, `.`, `_` and `-`, starting with a letter or digit.
`AG-1029` and `ag-1029` are the same agent.

## Several agents in one service

Leave `EVALGENT_AGENT_ID` out and name each call's agent in `observe()`, with the user's own ID
for it (each agent added with its ID in Evalgent):

```python
evalgent_livekit.observe(ctx, session, agent_id=agent_id)
```

Without either, a job dispatched to a named LiveKit agent takes that name. Use the variable the
code already has for the agent or tenant (often from job or room metadata); ask the user which
one if it isn't clear.

## OpenTelemetry

The SDK sends LiveKit's traces through the tracer provider the app gave LiveKit (or the global
one), so the user's own exporters keep working. With neither, LiveKit gets the SDK's own. Don't
add a tracer provider for Evalgent, and don't remove the user's.

## Recording consent

Both sides of the call are recorded with LiveKit's own recorder and sent as LiveKit made it
(stereo, Ogg/Opus). To skip recording:

```python
evalgent.init(record=False)
```

To decide per call (for consent), pass a function of the call's ID (the room's ID); the
recording is uploaded only if it returns true:

```python
consented: set[str] = set()  # filled in by your agent when the caller agrees
evalgent.init(record=lambda call_id: call_id in consented)
```

To wait for consent during the call, use `defer_upload=True` and call
`evalgent.upload_recording(call)` when the caller agrees. See [privacy.md](privacy.md) for
this and the other switches.

## Instructions filled in per call

If the agent's instructions are filled in per call (a caller's name, their account), pass them
as written so Evalgent gets the agent's setup at the first call:

```python
evalgent.init(prompt_template="You help {caller_name} reschedule a visit.")
```

Only offer this when the code clearly fills the instructions per call.

## Check the setup

```bash
python -m evalgent verify --agent-id <id>   # with the agent's environment loaded
```

`--agent-id` is needed when the ID is passed in code (verify reads only the environment). For
settings in `.env`: `( set -a; . ./.env; set +a; python -m evalgent verify --agent-id <id> )`.
It exits 0 when every check passes and never prints the key itself.

## Troubleshooting

- **`evalgent: not started: EVALGENT_OBS_API_KEY isn't an Evalgent SDK key (they start with
  ev_)`**: the key isn't set in the worker's environment (check `load_dotenv()` runs before
  `init()`), or it isn't an SDK key: an old `evg_…` key no longer works. The user creates an SDK
  key in Settings › API keys. With an `ev_…` key and this message, the installed SDK is older
  than 0.1.0b5: upgrade it.
- **`evalgent: observe() before a successful init(); this call isn't observed`**: `init()`
  didn't run or didn't start; look for an `evalgent: not started` line above it.
- **`evalgent: Evalgent refused ...`**: the line says why. A 401 means the key was revoked,
  expired or mistyped; a 403 usually means it isn't an SDK key (another kind of key can't send
  calls). The user creates an SDK key in Settings › API keys and sets it again.
- **Calls don't appear, agent ID unknown**: the ID the calls carry doesn't match an agent added
  in Evalgent. Check the log line `evalgent: observing agent <id> (...)` and that the same ID
  is added in Evalgent (IDs ignore case).
- **No calls showing at all**: check `observe()` runs before `session.start()`, the worker can
  reach the internet over https, and the call ended. In Evalgent, check the environment
  (`production` or `staging`) and the date range shown.
- **Last spans missing**: raise `shutdown_process_timeout` (see above).
- **Still stuck:** the SDK logs under the `evalgent` logger, never the key or content. Ask
  the user to share those lines (with any key removed).
