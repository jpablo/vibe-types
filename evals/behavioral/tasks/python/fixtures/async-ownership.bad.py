import asyncio
from typing import Any

async def run_pair(first: Any, second: Any) -> tuple[int, int]:
    a, b = await asyncio.gather(first(), second())
    return a, b
