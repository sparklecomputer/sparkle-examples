import asyncio
import time
from collections.abc import Callable

from transfer_watch import TransferWatch

TIMEOUT = 0.02


def run(call: Callable[[TransferWatch], None], retry_starts: bool = False) -> list[str]:
    """What the watch did about `call`, once every timer has had time to run out."""
    done: list[str] = []

    async def play() -> None:
        def retry() -> None:
            done.append("retry")
            if retry_starts:
                watch.started()

        watch = TransferWatch(TIMEOUT, retry, lambda: done.append("give up"))
        call(watch)
        await asyncio.sleep(TIMEOUT * 10)

    asyncio.run(play())
    return done


def test_transfer_starts_in_time() -> None:
    def call(watch: TransferWatch) -> None:
        watch.promised(time.time())
        watch.started()

    assert run(call) == []


def test_transfer_already_started_when_the_promise_arrives() -> None:
    def call(watch: TransferWatch) -> None:
        watch.started()
        watch.promised(time.time())

    assert run(call) == []


def test_transfer_never_starts() -> None:
    def call(watch: TransferWatch) -> None:
        watch.promised(time.time())

    assert run(call) == ["retry", "give up"]


def test_retry_starts_the_transfer() -> None:
    def call(watch: TransferWatch) -> None:
        watch.promised(time.time())

    assert run(call, retry_starts=True) == ["retry"]


def test_caller_hangs_up_first() -> None:
    def call(watch: TransferWatch) -> None:
        watch.promised(time.time())
        watch.call_ended()
        # News of a promise can still arrive after the call.
        watch.promised(time.time())

    assert run(call) == []


def test_second_promise_neither_extends_the_wait_nor_starts_another() -> None:
    async def play() -> list[str]:
        done: list[str] = []
        watch = TransferWatch(60, lambda: done.append("retry"), lambda: done.append("give up"))
        now = time.time()
        # The first promise is out of time; the second alone would have a minute left.
        watch.promised(now - 60)
        watch.promised(now)
        await asyncio.sleep(0.02)
        watch.call_ended()
        return done

    assert asyncio.run(play()) == ["retry"]


def test_promise_made_before_a_failed_transfer_is_settled() -> None:
    def call(watch: TransferWatch) -> None:
        said_at = time.time() - TIMEOUT
        watch.started()
        watch.failed()
        watch.promised(said_at)

    assert run(call) == []


def test_promise_made_after_a_failed_transfer_is_watched() -> None:
    def call(watch: TransferWatch) -> None:
        watch.started()
        watch.failed()
        watch.promised(time.time() + TIMEOUT)

    assert run(call) == ["retry", "give up"]
