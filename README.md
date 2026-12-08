# Sparkle examples

Examples for [Sparkle](https://www.sparkle.ai): send a live transcript, get a typed event the moment
something happens in the conversation, such as a decision, a request or a knowledge gap.

Each folder stands alone. Pick one and follow its README.

| Folder                                        | Stack                                           | Calls Sparkle with     |
| --------------------------------------------- | ----------------------------------------------- | ---------------------- |
| [`nextjs`](nextjs/)                           | Next.js App Router                              | `@sparklecomputer/sdk` |
| [`hono-workers`](hono-workers/)               | Hono on Cloudflare Workers                      | `@sparklecomputer/sdk` |
| [`fastapi`](fastapi/)                         | Python, FastAPI                                 | `sparklecomputer`      |
| [`pipecat`](pipecat/)                         | Python, Pipecat voice agent                     | `sparklecomputer`      |
| [`livekit`](livekit/)                         | Python, LiveKit voice agent                     | `sparklecomputer`      |
| [`livekit-phone-agent`](livekit-phone-agent/) | Python, LiveKit agent that transfers phone calls | `sparklecomputer`      |
| [`go`](go/)                                   | Go, net/http                                    | `sparkle-go`           |
| [`curl`](curl/)                               | Shell, curl and jq                              | HTTP                   |

## What each one shows

|                        | nextjs | hono-workers | fastapi | pipecat | livekit | livekit-phone-agent | go  | curl |
| ---------------------- | ------ | ------------ | ------- | ------- | ------- | ------------------- | --- | ---- |
| Send turns             | yes    | yes          | yes     | yes     | yes     | yes                 | yes | yes  |
| Stream moments         | yes    | yes          | yes     | yes     | yes     | yes                 | yes | yes  |
| Verify webhooks        | yes    | yes          | yes     |         |         |                     | yes |      |
| Custom moments         | yes    |              |         |         |         | yes                 |     | yes  |
| Microphone capture     | yes    |              |         |         |         |                     |     |      |
| React to a moment live |        |              |         | yes     | yes     | yes                 |     |      |

## Before you start

Create an API key in the Sparkle dashboard. Use a `spk_test_…` key while you build: test keys are
never billed. Keep keys on your server, never in a page or an app you ship.

## License

[MIT](LICENSE)
