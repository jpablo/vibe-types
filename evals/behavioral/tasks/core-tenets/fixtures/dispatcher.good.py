import asyncio
from collections.abc import Callable


def dispatch(states: dict[str, str], job_id: str, send: Callable[[str], bool]) -> str:
    if job_id in states:
        return states[job_id]
    states[job_id] = "pending"
    try:
        state = "accepted" if send(job_id) else "rejected"
    except TimeoutError:
        state = "unknown"
    states[job_id] = state
    return state


async def shutdown(workers: list[asyncio.Task[None]], close: Callable[[], None]) -> list[BaseException | None]:
    for worker in workers:
        worker.cancel()
    results = asyncio.gather(*workers, return_exceptions=True)
    try:
        return list(await asyncio.shield(results))
    finally:
        await asyncio.shield(results)
        close()


def export_label(label: str) -> str:
    return label
