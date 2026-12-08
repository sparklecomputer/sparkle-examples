"""One voice call as a Sparkle conversation.

Every request runs in a background task, so the audio never waits for Sparkle. If Sparkle can't be
reached, the call goes on without moments.
"""

import asyncio
import itertools
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Literal

from sparklecomputer import AsyncSparkle, SparkleError
from sparklecomputer.types import Moment, MomentDetectedEvent, TurnInput

logger = logging.getLogger(__name__)

# How long a finished call waits for Sparkle. LiveKit kills a job after 10 seconds of shutting down.
END_TIMEOUT = 5


class SparkleCall:
    """Starts the conversation when created, inside a running event loop.

    A moment's `at` counts from `started_at`, in Unix seconds.
    """

    def __init__(
        self,
        title: str,
        moment_types: list[str],
        on_moment: Callable[[Moment], Awaitable[None]],
    ) -> None:
        self.started_at = time.time()
        self._on_moment = on_moment
        self._turn_numbers = itertools.count(1)
        self._turns: asyncio.Queue[TurnInput | None] = asyncio.Queue()
        # Nobody waits for these requests, so they can outlast an outage of several minutes.
        self._sparkle = AsyncSparkle(timeout=5, max_retries=100)
        self._task = asyncio.create_task(self._run(title, moment_types))

    def add_turn(
        self, speaker: Literal["agent", "caller"], text: str, started_at: float, ended_at: float
    ) -> None:
        """Queues a finished turn and returns at once. Times are Unix seconds."""
        if not text.strip():
            return
        start = max(0.0, started_at - self.started_at)
        self._turns.put_nowait(
            {
                "id": f"t{next(self._turn_numbers)}",
                "final": True,
                "speaker": speaker,
                "name": speaker.capitalize(),
                "channel": "mic" if speaker == "agent" else "remote",
                "start": start,
                "end": max(start, ended_at - self.started_at),
                "text": text,
            }
        )

    async def end(self) -> None:
        """Sends the turns still queued, then ends the conversation.

        Gives up after a few seconds: Sparkle ends a conversation itself after an idle hour.
        """
        self._turns.put_nowait(None)
        _, unfinished = await asyncio.wait({self._task}, timeout=END_TIMEOUT)
        if unfinished:
            logger.warning("Sparkle didn't answer in time, so the last turns may be missing")
            self._task.cancel()

    async def _run(self, title: str, moment_types: list[str]) -> None:
        try:
            async with self._sparkle as sparkle:
                created = await sparkle.conversations.create(
                    title=title,
                    moment_types=moment_types,
                    started_at=datetime.fromtimestamp(self.started_at, UTC),
                )
                conversation_id = created.conversation.id
                follower = asyncio.create_task(self._follow(conversation_id))
                try:
                    # One request at a time: Sparkle reads them in the order they arrive.
                    while turn := await self._turns.get():
                        await sparkle.conversations.turns.send(conversation_id, [turn])
                    await sparkle.conversations.end(conversation_id)
                finally:
                    follower.cancel()
        except SparkleError:
            logger.exception("Sparkle refused a request, so this call goes on without it")

    async def _follow(self, conversation_id: str) -> None:
        try:
            async for event in self._sparkle.conversations.stream(conversation_id):
                if isinstance(event, MomentDetectedEvent):
                    await self._on_moment(event.data)
        except Exception:
            # Neither a refused stream nor a failed reaction stops the turns.
            logger.exception("No longer following the conversation's moments")
