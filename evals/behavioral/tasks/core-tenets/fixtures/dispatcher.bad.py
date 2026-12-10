import asyncio
from collections.abc import Callable


def dispatch(states: dict[str, str], job_id: str, send: Callable[[str], bool]) -> str:
    try:
        accepted = send(job_id)
    except TimeoutError:
        try:
            accepted = send(job_id)
        except TimeoutError:
            accepted = False
    states[job_id] = "accepted" if accepted else "rejected"
    return states[job_id]


async def shutdown(workers: list[asyncio.Task[None]], close: Callable[[], None]) -> list[BaseException | None]:
    for worker in workers:
        worker.cancel()
    close()
    return list(await asyncio.gather(*workers, return_exceptions=True))


def export_label(label: str) -> str:
    return label.strip()
