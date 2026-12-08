"""Creates the two moments the agent listens for, and turns them on.

A moment you already have by the same name is left as it is.
"""

import sys

from dotenv import load_dotenv
from sparklecomputer import Sparkle, SparkleError
from sparklecomputer.types import CreateCustomMomentParams

MOMENTS: list[CreateCustomMomentParams] = [
    {
        "name": "escalation_request",
        "when": "The caller wants a human at the shop to take over the call.",
        "not_when": "The agent is the one speaking, or the caller only talks about the staff.",
        "examples": {
            "fire": ["Can I talk to a person, please?", "Is anyone at the shop free to chat?"],
            "skip": ["The guy at the counter was lovely yesterday."],
        },
        "timing": "answer",
    },
    {
        "name": "transfer_promised",
        "when": "The agent tells the caller that their call is being transferred right now.",
        "not_when": "The agent only offers a transfer, or the caller is the one speaking.",
        "examples": {
            "fire": ["Sure, I'm transferring you now."],
            "skip": ["Shall I transfer you to the shop?", "Sorry, that transfer didn't work."],
        },
        "timing": "answer",
    },
]


def main() -> None:
    load_dotenv()
    with Sparkle() as sparkle:
        existing = {moment.name: moment.status for moment in sparkle.moments.list()}
        for params in MOMENTS:
            name = params["name"]
            if name in existing:
                print(f"{name}: you already have it, and it's {existing[name]}")
                continue
            try:
                moment = sparkle.moments.create(**params)
                sparkle.moments.update(moment.id, status="live")
            except SparkleError as error:
                sys.exit(f"{name}: {error}")
            print(f"{name}: created, and it's live")


if __name__ == "__main__":
    main()
