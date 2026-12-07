# Sparkle with curl

Shell scripts that call Sparkle's HTTP API: send a fictional call, read the moments in it, and test a
custom moment.

## Setup

You need `curl` 7.76 or later, `jq` and `uuidgen`.

```sh
cp .env.example .env
```

Put your test key in `.env` as `SPARKLE_API_KEY`. To call another server, set `SPARKLE_BASE_URL` too,
`/public/v1` included. The scripts run in `sh` and read `.env` themselves, so it doesn't matter which
shell you start them from.

## Run

```sh
./run.sh
```

This runs every script once. Expect a `knowledge_gap`, a `request.do` and a `decision`, then the
evaluation of `pricing_objection`. The last step saves `pricing_objection` in your organization as a
draft.

To watch moments arrive, create a conversation:

```sh
./create-conversation.sh
```

Stream it in one terminal, with the id it printed in place of `cnv_123`:

```sh
./stream.sh cnv_123
```

Send the turns and end it in another:

```sh
./send-turns.sh cnv_123
./end-conversation.sh cnv_123
```

## Files

| File                     | Read it for                                                       |
| ------------------------ | ----------------------------------------------------------------- |
| `lib.sh`                 | The headers every request needs, and error handling               |
| `create-conversation.sh` | Creating a conversation                                           |
| `send-turns.sh`          | Sending the turns in `turns.json`                                 |
| `stream.sh`              | Following the event stream until the conversation has ended       |
| `list-moments.sh`        | Listing a conversation's moments                                  |
| `end-conversation.sh`    | Ending a conversation, which lets go the moments still waiting    |
| `evaluate-moment.sh`     | Testing the custom moment in `moment.json` before saving it       |
| `create-moment.sh`       | Saving it as a draft                                              |
| `run.sh`                 | The whole flow                                                    |
