# Privacy and consent

Explain the defaults to the user, then offer the switches. Don't turn anything off unless the
user asks: call content and recordings are on by default. These are the switches of SDK
0.1.0b4 and newer.

## What is sent by default

- **Start-up:** once, when `init()` runs: the framework and its version, the SDK's and Python's
  versions, the environment and build, where the agent's ID came from, and its readable name if
  given. Nothing the agent says or is told.
- **Traces:** the framework's own spans for each call. They carry the conversation's text (what
  the caller said, what the agent said, the LLM's prompts and replies) and timings. The user's
  other spans go nowhere new.
- **The agent's setup:** the system prompt as written, the tools, and each service's vendor,
  model, voice and language. Sent once Evalgent asks for it (after the same setup has run in a
  few calls), or at the first call with `prompt_template`. Evalgent turns a new setup into the
  agent's next version.
- **Each call's details at its end:** its ID, agent, build, environment, start and end, which
  setup it ran, and how it ended when known.
- **The phone line:** one span per call; keypad presses as times only, never the digits.
- **The recording:** both sides of the call in stereo, written to a temporary file during the
  call, uploaded when it ends, then deleted locally.

Evalgent applies the organization's privacy mode to everything it receives (masking, or metrics
only); the SDK sends and the server decides. The SDK never logs content or the key.

## Switches

Each is an `init()` argument; most also have an environment variable (`true`/`false`, `1`/`0`,
`yes`/`no`, `on`/`off`; any other value is refused and the SDK stays off).

| Argument | Environment variable | Default | Effect when changed |
|---|---|---|---|
| `enabled` | `EVALGENT_ENABLED` | on | `False`: kill switch; nothing patched, nothing sent, no code change needed |
| `capture_content` | `EVALGENT_CAPTURE_CONTENT` | on | `False`: no transcripts, LLM messages, prompts or tool arguments/results on the spans; timings, token counts, models and errors stay. Doesn't stop the setup or the recording |
| `redact` | | none | `fn(attribute_name, value)` returns the value to send, or `None` to drop it; runs on every span attribute and on the announced setup |
| `trace` | `EVALGENT_TRACE` | on | `False`: no spans at all; call details and recordings still go |
| `record` | | on | `False` records nothing; a function `fn(call_id)` is asked when the call ends and the recording is uploaded only if it returns true (may be async, 5 s to answer; failure or timeout counts as no) |
| `defer_upload` | `EVALGENT_DEFER_UPLOAD` | off | `True`: a recording is uploaded only after `evalgent.upload_recording(call)`, during the call or within `defer_timeout_s` (default 30 s) after it; otherwise deleted unsent |
| `announce` | | on | `False`: keeps the agent's setup (prompt, tools) in the process |

Per-call recording functions (each returns `False` if the call can't be named; none raises):

- `evalgent.upload_recording(call)`: consent given.
- `evalgent.discard_recording(call)`: delete it unsent at the call's end. Final.
- `evalgent.abort_recording(call)`: stop recording now and delete what was recorded; the
  call stays observed. Final.

`call` is the call's ID or its handle: Pipecat's `PipelineWorker` (or its `conversation_id`),
LiveKit's `AgentSession` given to `observe` (or the room's SID). On LiveKit, decide during the
call: the job's process stops soon after it ends.

The organization can also switch off reading setups in Evalgent.

Several US states and many countries require every party's consent to record a call. Where
that applies, suggest `defer_upload=True` with `upload_recording`, a `record=` function, or
`record=False`. The user is responsible for the consent their recordings need.

Consent example:

```python
consented: set[str] = set()  # filled in by your agent when the caller agrees
evalgent.init(record=lambda call_id: call_id in consented)
```

Wire `consented` to the place the agent already learns consent (a tool call, a keypad answer,
a CRM flag). If the code has no such place, ask the user how consent is collected; don't invent
a consent flow.

## Older SDK versions

Before 0.1.0b4 only `record` and `announce` exist. Don't branch on what an old install has: ask
the user to upgrade to `evalgent>=0.1.0b5` (with the framework's extra; 0.1.0b5 is also the
first release that accepts SDK keys, `ev_…`). To see what is
installed:

```bash
python -c "import evalgent; print(evalgent.__version__)"
```
