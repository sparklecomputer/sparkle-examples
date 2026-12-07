# Sparkle with Pipecat

A voice agent that answers the phone for a fictional bike shop. What the caller and the agent say goes
to Sparkle as turns. When someone needs a fact nobody on the call has, Sparkle sends a `knowledge_gap`
and the agent offers to put the caller through to a person, once per call.

It uses Sparkle's Python SDK, `sparklecomputer`. Turns are sent from a background task, one request at a
time, so the audio never waits for Sparkle and the order is kept. If Sparkle can't be reached, the call
goes on without moments.

The example stops at the offer: connect your own transfer where the caller accepts it.

## Setup

You need Python 3.11 or later; this was tested on 3.12 with Pipecat 1.18.0.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -e .
cp .env.example .env
```

Fill in `.env`:

| Variable           | For                                                                      |
| ------------------ | ------------------------------------------------------------------------ |
| `SPARKLE_API_KEY`  | Sparkle, a test key                                                      |
| `DEEPGRAM_API_KEY` | Deepgram, for speech to text and text to speech                          |
| `OPENAI_API_KEY`   | OpenAI, for the language model                                           |
| `SPARKLE_BASE_URL` | Optional: another Sparkle server, `/public/v1` included                  |

## Run

```sh
.venv/bin/python bot.py -t webrtc
```

Open http://localhost:7860/client, connect, and bring up something the agent can't know, such as "I think
the river path closes at eight, but I'm not sure." A few seconds after Sparkle detects the knowledge
gap, in your words or in the agent's answer, the agent makes the offer.

## Files

| File              | Read it for                                                               |
| ----------------- | ------------------------------------------------------------------------- |
| `bot.py`          | `connect_sparkle`: the transcript events, and the reaction to a moment    |
| `sparkle_call.py` | The ordered queue of turns, and following the moments in the background    |
