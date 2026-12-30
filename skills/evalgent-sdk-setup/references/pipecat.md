# Pipecat

Connect a Pipecat agent with the Evalgent SDK: one call at start-up, before the pipeline
worker is built.

## Versions

- Python 3.11 or newer, OpenTelemetry 1.39 or newer.
- **Pipecat 0.0.68 and newer:** fully supported (traces, both sides of the audio, the setup and
  each call's details).
- **Pipecat 0.0.55 to 0.0.67:** in part. Each call's details, both sides of the audio and the
  setup, but no step traces (Pipecat had no tracing yet), and the SDK names each call itself.
  Before 0.0.66, Pipecat's speech-to-text services don't pass the caller's audio on unless they
  get `audio_passthrough=True`; without it the caller's side of the recording is silent. Point
  this out; don't change it without asking.

## Install

Always with a minimum version (`evalgent` on PyPI also holds an old `0.0.0` placeholder):

```bash
pip install "evalgent[pipecat]>=0.1.0b5"
```

`>=0.1.0b5` names a pre-release, so pip takes the beta without `--pre`. In a venv made by uv
(no pip): `uv pip install --python .venv/bin/python "evalgent[pipecat]>=0.1.0b5"`. Other tools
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

## Init

Call `init()` once when the agent starts, before any `PipelineWorker` (`PipelineTask` before
Pipecat 1.3) is built:

```python
import evalgent

evalgent.init()

# ...then build each call's pipeline worker as you do today:
worker = PipelineWorker(pipeline, params=PipelineParams(enable_metrics=True))
```

Where to put it:

- A script that runs one call (`async def main()` with `if __name__ == "__main__":`): at module
  level after the imports and any `load_dotenv()`, or the first line of `main()`.
- A server that starts a pipeline per call (FastAPI, websocket, Daily/Twilio webhooks): at
  module level of the server's entry module, or in its start-up hook. Not inside the per-call
  handler (a second `init()` does nothing, but it belongs at start-up).
- Pipecat Cloud or a runner that imports `bot()`: at module level of the bot's module.

Give each worker the call's own ID as its `conversation_id` if the code has one; Evalgent names
the call by it. Without one (or before Pipecat 0.0.68) the SDK makes one. Don't add one just
for Evalgent.

A worker is observed when its pipeline has an input and an output transport (a call).
Pipecat's own LLM-only workers are left alone.

## The agent's ID

The user adds the agent in Evalgent with their own ID for it. Evalgent keeps a call only when
it carries the ID of an agent the user added. Each call's agent ID is the first of:

1. the ID given for the call, `with evalgent.agent(agent_id):`;
2. the service's ID, `EVALGENT_AGENT_ID` (or `init(agent_id=...)`);
3. the service's or program's name (`OTEL_SERVICE_NAME`, else `booking_agent.py` is
   `booking-agent`). Calls are kept only if an agent was added with that ID; the SDK says so
   once in the logs.

An ID is up to 128 letters, digits, `.`, `_` and `-`, starting with a letter or digit.
`AG-1029` and `ag-1029` are the same agent.

## Several agents in one service

Leave `EVALGENT_AGENT_ID` out and name each call's agent where its worker is built, with the
user's own ID for it (each agent added with its ID in Evalgent):

```python
with evalgent.agent(agent_id):
    worker = PipelineWorker(pipeline, ...)
```

Use the variable the code already has for the agent or tenant; ask the user which one if it
isn't clear.

## OpenTelemetry

For every call the SDK turns on Pipecat's tracing. If the worker already had
`enable_tracing=True`, its spans still go to the user's tracer provider, and to Evalgent too.
If it didn't, the spans go only to Evalgent and the user's exporters see what they saw before.
Don't add `enable_tracing` or a tracer provider for Evalgent.

## Recording consent

Both sides of the call are recorded in stereo (caller left, agent right) as a 16-bit WAV,
uploaded when the call ends, then deleted locally. To skip recording:

```python
evalgent.init(record=False)
```

To decide per call (for consent), pass a function of the call's ID; the recording is uploaded
only if it returns true:

```python
consented: set[str] = set()  # filled in by your agent when the caller agrees
evalgent.init(record=lambda call_id: call_id in consented)
```

To wait for consent during the call, use `defer_upload=True` and call
`evalgent.upload_recording(call)` when the caller agrees. See [privacy.md](privacy.md) for
this and the other switches.

## A prompt filled in per call

If the system prompt is filled in per call (a caller's name, their account), pass the prompt as
written so Evalgent gets the agent's setup at the first call:

```python
evalgent.init(prompt_template="You help {caller_name} reschedule a visit.")
```

Only offer this when the code clearly fills the prompt per call.

## Check the setup

```bash
python -m evalgent verify --agent-id <id>   # with the agent's environment loaded
```

`--agent-id` is needed when the ID is passed in code (verify reads only the environment). For
settings in `.env`: `( set -a; . ./.env; set +a; python -m evalgent verify --agent-id <id> )`.
It exits 0 when every check passes and never prints the key itself.

## Troubleshooting

- **`evalgent: not started: EVALGENT_OBS_API_KEY isn't an Evalgent SDK key (they start with
  ev_)`**: the key isn't set in the process's environment (check `load_dotenv()` runs before
  `init()`), or it isn't an SDK key: an old `evg_…` key no longer works. The user creates an SDK
  key in Settings › API keys. With an `ev_…` key and this message, the installed SDK is older
  than 0.1.0b5: upgrade it.
- **`evalgent: Evalgent refused ... (401)` or `(403)`**: the line says why. A 401 means the
  key was revoked, expired or mistyped; a 403 usually means it isn't an SDK key (another kind of
  key can't send calls). The user creates an SDK key in Settings › API keys and sets it again.
- **Calls don't appear, agent ID unknown**: the ID the calls carry doesn't match an agent added
  in Evalgent. Check the log line `evalgent: observing agent <id> (...)` and that the same ID
  is added in Evalgent (IDs ignore case).
- **No calls showing at all**: check `init()` runs before the worker is built (an `init()`
  after it misses that call), the process can reach the internet over https, and the call
  ended (details and the recording are sent when the call ends). In Evalgent, check the
  environment (`production` or `staging`, from `EVALGENT_ENVIRONMENT`) and the date range shown.
- **Caller's side of the recording is silent** (Pipecat before 0.0.66): see Versions above.
- **No `evalgent:` lines in the logs at all**: the SDK logs with Python's standard `logging`;
  Pipecat apps log with loguru, so its lines don't show unless standard logging is set up, for
  example `logging.basicConfig(level=logging.INFO)`. Use `python -m evalgent verify`
  instead of reading logs.
- **Still stuck:** the SDK logs under the `evalgent` logger, never the key or content. Ask
  the user to share those lines (with any key removed).
