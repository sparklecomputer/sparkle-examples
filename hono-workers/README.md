# Sparkle + Hono on Cloudflare Workers

A Worker that creates conversations, sends turns, relays the event stream and verifies webhooks,
leaving slow work to `waitUntil`. It is all in `src/index.ts`.

## Setup

You need Node 22.12 or later, pnpm and a test key from the Sparkle dashboard.

```bash
pnpm install
cp .dev.vars.example .dev.vars
```

Set `SPARKLE_API_KEY` in `.dev.vars`. To use a local API, set `SPARKLE_BASE_URL` too.

## Run

```bash
pnpm dev
```

Create a conversation and note its `id`:

```bash
curl localhost:8787/conversations \
  -H "Content-Type: application/json" \
  -d '{"title": "Rollout call"}'
```

Follow its stream in one terminal, with the `id` in place of `cnv_...`:

```bash
curl -N localhost:8787/conversations/cnv_.../stream
```

Send a turn from another, then end the conversation:

```bash
curl localhost:8787/conversations/cnv_.../turns \
  -H "Content-Type: application/json" \
  -d '{"turns": [{"id": "t1", "final": true, "speaker": "maya", "name": "Maya", "channel": "mic",
       "start": 0, "end": 3, "text": "I will send you a rollout plan by Thursday."}]}'

curl -X POST localhost:8787/conversations/cnv_.../end
```

Maya's promise should arrive on the stream as a `request.do` moment, followed by
`conversation.ended`.

### Webhooks

You need the [Sparkle CLI](https://github.com/sparklecomputer/sparkle-cli), logged in with the same test
key. Put the signing secret `sparkle secret` prints in `.dev.vars` as `SPARKLE_WEBHOOK_SECRET`, restart
the Worker, and forward your test events to it:

```bash
sparkle listen --forward-to localhost:8787/webhooks/sparkle
```

Once the Worker is deployed, add `https://<your-host>/webhooks/sparkle` under **Webhooks** in the
dashboard and use that endpoint's secret.

## Deploy

Read the next section first.

```bash
pnpm run deploy
pnpm wrangler secret put SPARKLE_API_KEY
pnpm wrangler secret put SPARKLE_WEBHOOK_SECRET
```

## Before you ship

The conversation routes don't check who is calling. A real app must check that the signed-in user
may use the conversation before it relays a stream, sends turns or ends it, and before it mints an
audio session if you add one. Otherwise anyone with the Worker's URL can read transcripts and spend
your minutes.
