# Sparkle + Next.js

A page that starts a conversation, feeds it a scripted call or your microphone, and shows the moments
as Sparkle detects them. The API key stays on the server.

## Setup

You need Node 22.18 or later, pnpm and a test key from the Sparkle dashboard.

```bash
pnpm install
cp .env.example .env.local
```

Set `SPARKLE_API_KEY` in `.env.local`. To use a local API, set `SPARKLE_BASE_URL` too.

## Run

```bash
pnpm dev
```

Open http://localhost:3000 and play the scripted call. It takes about 35 seconds, then ends the
conversation.

### Webhooks

You need the [Sparkle CLI](https://github.com/sparklecomputer/sparkle-cli), logged in with the same test
key. Put the signing secret `sparkle secret` prints in `.env.local` as `SPARKLE_WEBHOOK_SECRET`, restart
the app, and forward your test events to it:

```bash
sparkle listen --forward-to localhost:3000/api/webhooks/sparkle
```

Play the scripted call again, and its moments print in the app's terminal. In production, add your public
URL under **Webhooks** in the dashboard and use that endpoint's secret.

### A custom moment

```bash
pnpm custom-moment
```

This tries a `customer_deadline` moment on the scripted call and, if it fires on the right turn and
no other, saves it as a draft. A draft runs on no conversation. To turn it on for your organization's
conversations, call `sparkle.moments.update(id, { status: "live" })`. Names are unique in an
organization, so a second run can't save it again.

## Which file to read

| File                                         | For                                                  |
| -------------------------------------------- | ---------------------------------------------------- |
| `app/actions.ts`                             | Creating a conversation, sending turns and ending it |
| `app/api/conversations/[id]/stream/route.ts` | Relaying the event stream to the browser             |
| `app/api/webhooks/sparkle/route.ts`          | Verifying a webhook                                  |
| `app/api/audio-session/route.ts`             | Minting an audio session for the microphone          |
| `app/page.tsx`                               | Reading the stream and recording with `recordAudio`  |
| `scripts/custom-moment.ts`                   | Evaluating and creating a custom moment              |
| `lib/call.ts`                                | The scripted call, which is fictional                |

## Before you ship

The server actions and routes here don't check who is calling. A real app must check that the
signed-in user may use the conversation before it relays a stream, mints an audio session, sends
turns or ends it. Otherwise anyone who can reach the app can read transcripts and spend your minutes.
