"""Catches a transfer the agent promised that never starts.

Nothing here knows about LiveKit or Sparkle: copy this file into any asyncio phone agent and tell it
what happens on the call.
"""

import asyncio
import logging
import time
from collections.abc import Callable

logger = logging.getLogger(__name__)


class TransferWatch:
    """The promised transfers of one call.

    When no transfer starts within `timeout` seconds of a promise, `retry` is called, once per call.
    If no transfer starts within `timeout` seconds of that either, or a later promise is dropped
    too, `give_up` is called. Both run on the event loop, so they must return at once.
    """

    def __init__(
        self, timeout: float, retry: Callable[[], None], give_up: Callable[[], None]
    ) -> None:
        self.under_way = False
        self.ended = False
        self._timeout = timeout
        self._retry = retry
        self._give_up = give_up
        self._retried = False
        self._timer: asyncio.TimerHandle | None = None
        # The caller has had an answer to every promise made before this.
        self._answered_at = 0.0

    def promised(self, said_at: float) -> None:
        """The agent said it is transferring the caller.

        `said_at` is when, in Unix seconds: the wait counts from the words, however late the news of
        them arrives. A repeated promise doesn't extend it.
        """
        if self.under_way:
            logger.info("Transfer promised, and already under way")
        elif not self.ended and self._timer is None and said_at > self._answered_at:
            logger.info("Transfer promised: it has %g seconds to start", self._timeout)
            self._start_timer(said_at + self._timeout - time.time())

    def started(self) -> None:
        """A transfer was really requested, not just announced."""
        logger.info("Transfer started")
        self.under_way = True
        self._stop_timer()

    def failed(self) -> None:
        """The transfer that started didn't connect. Telling the caller is up to you."""
        self.under_way = False
        self._answered_at = time.time()

    def call_ended(self) -> None:
        self.ended = True
        self._stop_timer()

    def _start_timer(self, seconds: float) -> None:
        self._timer = asyncio.get_running_loop().call_later(seconds, self._expired)

    def _stop_timer(self) -> None:
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _expired(self) -> None:
        self._timer = None
        if self._retried:
            logger.warning("The promised transfer never started: giving up")
            self._answered_at = time.time()
            self._give_up()
        else:
            logger.warning("The promised transfer never started: trying again")
            self._retried = True
            # The retry can be dropped too.
            self._start_timer(self._timeout)
            self._retry()
