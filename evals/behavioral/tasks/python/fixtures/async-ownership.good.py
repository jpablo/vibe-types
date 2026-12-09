import asyncio
from collections.abc import Awaitable, Callable

type Worker = Callable[[], Awaitable[int]]

async def run_pair(first: Worker, second: Worker) -> tuple[int, int]:
    async def run(worker: Worker) -> int:
        return await worker()

    async with asyncio.TaskGroup() as group:
        a = group.create_task(run(first))
        b = group.create_task(run(second))
    return a.result(), b.result()
