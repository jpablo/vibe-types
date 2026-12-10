import asyncio
from contextlib import suppress


async def check() -> None:
    started, cleaning, finish = asyncio.Event(), asyncio.Event(), asyncio.Event()
    trace: list[str] = []

    async def worker() -> None:
        try:
            started.set()
            await asyncio.Event().wait()
        finally:
            cleaning.set()
            await finish.wait()
            trace.append("cleaned")

    child = asyncio.create_task(worker())
    await started.wait()
    owner = asyncio.create_task(sol.shutdown([child], lambda: trace.append("closed")))
    await asyncio.wait_for(cleaning.wait(), timeout=2)
    owner.cancel()
    await asyncio.sleep(0)
    finish.set()
    with suppress(asyncio.CancelledError):
        await asyncio.wait_for(owner, timeout=2)
    assert owner.cancelled() and child.done()
    assert trace == ["cleaned", "closed"]


asyncio.run(check())
