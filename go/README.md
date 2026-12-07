# Sparkle with Go

Two commands that use [`sparkle-go`](https://github.com/sparklecomputer/sparkle-go):

- `live` creates a conversation, sends a fictional call turn by turn, prints each moment as it arrives
  on the event stream, and exits when the conversation has ended.
- `webhook` receives the same events as signed webhooks.

## Setup

You need Go 1.24 or later.

```sh
cp .env.example .env
```

Put your test key in `.env` as `SPARKLE_API_KEY`. To call another server, set `SPARKLE_BASE_URL` too,
`/public/v1` included.

The commands below load `.env` through `sh`, so they work the same in bash, zsh and fish.

## Stream a call

```sh
sh -c 'set -a; . ./.env; go run ./live'
```

The call plays in real time, so it takes about 30 seconds. Expect a `knowledge_gap`, a `decision` and
a `request.do`.

## Receive webhooks

You need the [Sparkle CLI](https://github.com/sparklecomputer/sparkle-cli), logged in with the same test
key. It brings your test events to localhost, with no tunnel.

1. Put the signing secret `sparkle secret` prints in `.env` as `SPARKLE_WEBHOOK_SECRET`.
2. Start the receiver:

   ```sh
   sh -c 'set -a; . ./.env; go run ./webhook'
   ```

3. Forward your events to it from another terminal:

   ```sh
   sparkle listen --forward-to localhost:3000/sparkle
   ```

4. Run `live` in a third.

In production, add your public URL under **Webhooks** in the dashboard and use that endpoint's secret.

## Files

| File              | Read it for                                             |
| ----------------- | ------------------------------------------------------- |
| `live/main.go`    | The flow: create, send turns, print moments, end        |
| `webhook/main.go` | The receiver: verification and dropping repeated events |
