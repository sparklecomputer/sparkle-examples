# Sparkle with FastAPI

A backend that sits between your UI and Sparkle, so the API key stays on the server. With Sparkle's
Python SDK, `sparklecomputer`, it creates a conversation, sends its turns, relays its event stream,
receives signed webhooks and ends the conversation.

**The routes have no user authentication.** Anyone who can reach them can start conversations on your
key and read the moments of any conversation whose id they know. In a real app, check the user, and
that the conversation is theirs, before sending turns, relaying a stream or ending it.

## Setup

You need Python 3.11 or later; this was tested on 3.12. There are no third-party keys.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -e .
cp .env.example .env
```

Put your test key in `.env` as `SPARKLE_API_KEY`. To call another server, set `SPARKLE_BASE_URL` too,
`/public/v1` included.

## Run

```sh
.venv/bin/uvicorn main:app --port 8000
```

Create a conversation, and use the `id` it returns in place of `cnv_...` below:

```sh
curl localhost:8000/conversations -H 'Content-Type: application/json' -d '{"title": "Renewal call"}'
```

Follow its events in a second terminal:

```sh
curl -N localhost:8000/conversations/cnv_.../events
```

Send a turn, then end the conversation:

```sh
curl localhost:8000/conversations/cnv_.../turns -H 'Content-Type: application/json' -d '[{
  "id": "t1", "final": true, "speaker": "dana", "name": "Dana", "channel": "remote",
  "start": 1.0, "end": 3.4, "text": "I will send the signed contract on Friday."
}]'
curl -X POST localhost:8000/conversations/cnv_.../end
```

The stream should print a `request.do`, then `conversation.ended`, and stop. In a browser, close the
stream on that last event, or `EventSource` reconnects:

```js
const events = new EventSource(`/conversations/${id}/events`);
events.addEventListener("moment.detected", (e) => console.log(JSON.parse(e.data).data.kind));
events.addEventListener("conversation.ended", () => events.close());
```

## Receive webhooks

You need the [Sparkle CLI](https://github.com/sparklecomputer/sparkle-cli), logged in with the same test
key. It brings your test events to localhost, with no tunnel.

1. Put the signing secret `sparkle secret` prints in `.env` as `SPARKLE_WEBHOOK_SECRET`, and restart the
   server.
2. Forward your events to it:

   ```sh
   sparkle listen --forward-to localhost:8000/webhooks/sparkle
   ```

3. Run a conversation as above. The server logs each moment it receives.

In production, add your public URL under **Webhooks** in the dashboard and use that endpoint's secret.

Everything is in `main.py`.
