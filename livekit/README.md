# Sparkle with LiveKit Agents

A voice agent that answers the phone for a fictional bike shop. What the caller and the agent say goes
to Sparkle as turns. When someone needs a fact nobody on the call has, Sparkle sends a `knowledge_gap`
and the agent offers to put the caller through to a person, once per call.

It uses Sparkle's Python SDK, `sparklecomputer`. Turns are sent from a background task, one request at a
time, so the audio never waits for Sparkle and the order is kept. If Sparkle can't be reached, the call
goes on without moments.

The example stops at the offer: connect your own transfer where the caller accepts it.

## Setup

You need Python 3.11 or later; this was tested on 3.12 with LiveKit Agents 1.9.1.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -e .
cp .env.example .env
```

Fill in `.env`:

| Variable                                              | For                                                     |
| ----------------------------------------------------- | ------------------------------------------------------- |
| `SPARKLE_API_KEY`                                     | Sparkle, a test key                                     |
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | A LiveKit Cloud project                                 |
| `SPARKLE_BASE_URL`                                    | Optional: another Sparkle server, `/public/v1` included |

Speech to text, the language model and text to speech run on LiveKit Inference, which uses the LiveKit
key, so there are no other keys.

## Run

```sh
.venv/bin/python -m livekit.agents start agent.py --dev --log-format colored
```

With the LiveKit CLI installed, `lk agent dev` does the same and reloads on changes.

Open the Agent Console in your LiveKit Cloud project, connect, and bring up something the agent can't
know, such as "I think the river path closes at eight, but I'm not sure." A few seconds after Sparkle
detects the knowledge gap, in your words or in the agent's answer, the agent makes the offer.

## Files

| File              | Read it for                                                                |
| ----------------- | -------------------------------------------------------------------------- |
| `agent.py`        | `connect_sparkle`: the transcript event, and the reaction to a moment      |
| `sparkle_call.py` | The ordered queue of turns, and following the moments in the background    |

Keep these file names clear of `agents.py`, `api.py`, `rtc.py`, `protocol.py` and `plugins.py`.
`livekit` is a namespace package, so from the repository root Python would import those from this
folder instead of the real ones.
