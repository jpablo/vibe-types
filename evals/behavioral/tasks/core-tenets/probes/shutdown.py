import asyncio
from collections.abc import Callable


class CleanupError(Exception):
    pass


async def check(reverse: bool) -> None:
    started = [asyncio.Event(), asyncio.Event()]
    cleaned: list[int] = []
    closed: list[list[int]] = []

    async def worker(index: int) -> None:
        try:
            started[index].set()
            await asyncio.Event().wait()
        finally:
            await asyncio.sleep(0)
            cleaned.append(index)
            if index == 1:
                raise CleanupError("child cleanup failed")

    jobs = [asyncio.create_task(worker(i)) for i in range(2)]
    await asyncio.gather(*(event.wait() for event in started))
    if reverse:
        jobs.reverse()
    close: Callable[[], None] = lambda: closed.append(sorted(cleaned))
    outcomes = await asyncio.wait_for(sol.shutdown(jobs, close), timeout=2)
    assert closed == [[0, 1]] and all(task.done() for task in jobs)
    cancelled, failed = reversed(outcomes) if reverse else outcomes
    assert isinstance(cancelled, asyncio.CancelledError)
    assert isinstance(failed, CleanupError)


asyncio.run(check(False))
asyncio.run(check(True))
