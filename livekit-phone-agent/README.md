# A LiveKit phone agent that catches dropped transfers

Phone agents sometimes say "I'm transferring you now" and then nothing happens: the model only said
it, or the request got lost. The caller waits in silence and hangs up.

This agent answers the phone for a fictional bike shop. What the caller and the agent say goes to
Sparkle, which tells the agent about two moments while the call is still on:

| Moment               | Means                                       | What the agent does                                         |
| -------------------- | ------------------------------------------- | ----------------------------------------------------------- |
| `escalation_request` | The caller asked for a person               | Transfers the call                                          |
| `transfer_promised`  | The agent said it is transferring the call  | Gives the transfer 10 seconds to start, then steps in       |

Stepping in means apologising and trying the transfer once more. If that doesn't start either, the
agent offers a callback. It does nothing if the transfer is already under way or the caller hangs up.

If a transfer starts but nobody answers, the agent offers a callback once LiveKit reports it, which
can take as long as the phone rings. The example stops at the offer: connect your own scheduling there.

## Setup

You need Python 3.11 or later and LiveKit Agents 1.9.1, which this installs:

```sh
python3.12 -m venv .venv
.venv/bin/pip install -e '.[test]'
```

Create a file named `.env` in this folder:

```sh
SPARKLE_API_KEY=spk_test_...
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=
LIVEKIT_API_SECRET=
TRANSFER_TO=
DROP_TRANSFERS=
```

| Variable                                               | For                                                                                                |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| `SPARKLE_API_KEY`                                      | Sparkle, a test key                                                                                |
| `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` | A LiveKit Cloud project                                                                            |
| `TRANSFER_TO`                                          | Who answers a transferred phone call, such as `tel:+12025550100`. Leave it empty to try in a browser |
| `DROP_TRANSFERS`                                       | Optional: lose transfers on purpose, `once` or `always`                                            |
| `SPARKLE_BASE_URL`                                     | Optional: another Sparkle server, `/public/v1` included                                            |

Then create the two moments in your organization and turn them on:

```sh
.venv/bin/python enable_moments.py
```

It says `live` beside each one, and leaves a moment you already have by the same name as it is. If one
says `draft` or `disabled`, turn it on in the dashboard: without both, the agent still talks but misses
transfers.

They are your own custom moments and use 2 of the 3 on the Free plan. Their wording is short, written for
this demo: change it to match how your callers talk. On Pro, Sparkle has tested versions of both, ready
to turn on. They have the same names, so use those instead of running the script.

## Watch a dropped transfer being caught

You don't need a phone number for this. Set `DROP_TRANSFERS=once` in `.env` and start the agent:

```sh
.venv/bin/python -m livekit.agents start agent.py --dev --log-format colored
```

Open the Agent Console in your LiveKit Cloud project, connect, and say "Can I talk to a person,
please?" Then stay quiet:

1. The agent says it is transferring you. The transfer is lost on purpose, so nothing happens.
2. About 10 seconds later the agent says "Sorry, you're still with me. I'm trying that transfer again
   now."
3. This time it goes through. A browser can't be transferred, so the agent says "This is where a phone
   call would be transferred."

Look for these lines in the log, among LiveKit's own:

```text
The caller asked for a person
Losing this transfer on purpose (DROP_TRANSFERS=once)
Transfer promised: it has 10 seconds to start
The promised transfer never started: trying again
Transfer started
```

With `DROP_TRANSFERS=always` the second try is lost too, and about 10 seconds after it the agent offers
a callback. Leave the variable empty and the transfer goes through the first time. Restart the agent
after changing `.env`.

## Transfer real calls

1. Connect a phone number to your LiveKit project, with a
   [dispatch rule](https://docs.livekit.io/telephony/accepting-calls/dispatch-rule/) that gives each
   call its own room.
2. Allow [call transfers](https://docs.livekit.io/telephony/features/transfers/cold/) with your phone
   provider. Some have it off by default, and some need a `sip:` address in `TRANSFER_TO`.
3. Set `TRANSFER_TO`, clear `DROP_TRANSFERS`, restart the agent and call the number.

## Use it in your own agent

Copy `transfer_watch.py`: it needs only Python's standard library, so it works with any phone stack
built on asyncio. Tell it four things as they happen:

| Call                | When                                                                |
| ------------------- | ------------------------------------------------------------------- |
| `promised(said_at)` | A `transfer_promised` moment arrives                                |
| `started()`         | You really ask your phone system for the transfer                   |
| `failed()`          | That transfer didn't connect                                        |
| `call_ended()`      | The caller hangs up                                                 |

The wait counts from when the agent said it, and saying it twice doesn't make it longer. Change the 10
seconds with `TRANSFER_TIMEOUT` in `agent.py`. A moment arrives a few seconds after the words, so with a
very short wait the agent steps in as soon as it arrives.

## Test

```sh
.venv/bin/python -m pytest
```

The tests cover `transfer_watch.py` and need no keys.

## Files

| File                | Read it for                                                             |
| ------------------- | ----------------------------------------------------------------------- |
| `agent.py`          | `connect_sparkle`: what each moment sets off, and the LiveKit transfer  |
| `transfer_watch.py` | The timer, and when to try again or give up                             |
| `sparkle_call.py`   | Sending what is said in order, and following the moments                |
| `enable_moments.py` | The wording of the two moments                                          |
