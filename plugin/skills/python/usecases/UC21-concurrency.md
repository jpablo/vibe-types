# Concurrency (via asyncio Typing)

## The constraint

Asynchronous functions and coroutines must be annotated with the correct return types so the checker can verify that `await` is used on awaitables, coroutine return values are handled correctly, and sync/async boundaries are not accidentally crossed.

## Feature toolkit

| Feature | Role | Link |
|---|---|---|
| Effect tracking | `async def` marks a function as a coroutine; checker enforces `await` usage | [T12](../catalog/T12-effect-tracking.md) |
| Generics / TypeVar | Parameterize async utilities over return types | [T04](../catalog/T04-generics-bounds.md) |
| Callable typing | Type async callbacks and higher-order async functions | [T22](../catalog/T22-callable-typing.md) |

## Patterns

### A — Basic async function annotation

Annotate async functions with their return type; the checker verifies `await` usage.

```python
import asyncio

async def fetch_data(url: str) -> str:
    await asyncio.sleep(0.1)  # simulate network
    return f"data from {url}"

async def main() -> None:
    result = await fetch_data("https://example.com")  # OK — str
    print(result)
    # result = fetch_data("https://example.com")       # error: missing await; type is Coroutine, not str
```

### B — Awaitable and Coroutine type annotations

Use `collections.abc.Awaitable` and `collections.abc.Coroutine` for typing async parameters.

```python
from collections.abc import Awaitable, Coroutine

async def run_task(task: Awaitable[int]) -> int:
    return await task

async def run_coro(task: Coroutine[None, None, int]) -> int:
    return await task

async def producer() -> int:
    return 42

async def main() -> None:
    result = await run_task(producer())  # OK — Coroutine[Any, Any, int] is Awaitable[int]
    result2 = await run_coro(producer())  # OK — explicit Coroutine annotation
    print(result, result2)
```

### C — Async callback typing

A callback that you only await can return any `Awaitable[T]`. Retry only a named transient error, and only a call that is safe to repeat. Put a time limit on each attempt.

```python
import asyncio
from collections.abc import Callable, Awaitable

class TransientError(Exception):
    """The service reports a temporary failure. A repeat of the same call is safe."""

async def retry(
    func: Callable[[], Awaitable[str]],  # must be idempotent: a repeat has no extra effect
    attempts: int = 3,
    timeout: float = 5.0,
) -> str:
    for _ in range(attempts - 1):
        try:
            async with asyncio.timeout(timeout):  # a limit on each attempt
                return await func()
        except TransientError:
            pass  # retry only this named error; each other error propagates
    async with asyncio.timeout(timeout):
        return await func()  # the last attempt propagates each error

async def fetch() -> str:
    return "data"

async def main() -> None:
    result = await retry(fetch)           # OK
    print(result)
    # await retry(lambda: "not async")    # error: str is not Awaitable[str]
```

A task group schedules a coroutine. If an API accepts a broader factory that can also return a future, await its result inside an `async def` and schedule that coroutine. If the API only accepts coroutine factories, annotate the factory with `Callable[[], Coroutine[None, None, T]]` and pass its result directly to `create_task`.

```python,run
import asyncio
from collections.abc import Awaitable, Callable

async def collect[T](workers: list[Callable[[], Awaitable[T]]]) -> list[T]:
    async def run(worker: Callable[[], Awaitable[T]]) -> T:
        return await worker()

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(run(worker)) for worker in workers]
    return [task.result() for task in tasks]

async def check() -> None:
    async def count() -> int:
        return 3

    ready: asyncio.Future[int] = asyncio.get_running_loop().create_future()
    ready.set_result(5)
    assert await collect([count, lambda: ready]) == [3, 5]

asyncio.run(check())
```

### D — AsyncIterator and AsyncGenerator

Type async iteration with `AsyncIterator` and `AsyncGenerator`.

```python
from collections.abc import AsyncIterator

async def count_up(limit: int) -> AsyncIterator[int]:
    for i in range(limit):
        yield i

async def main() -> None:
    async for n in count_up(5):
        print(n)  # 0, 1, 2, 3, 4
```

### E — Own concurrent tasks through failure

`asyncio.TaskGroup` cancels its remaining tasks on a child failure and waits for their cleanup before it raises an exception group. With ordinary `gather`, the caller must manage a sibling that is still running after another task fails. The events make the order observable without a timer.

```python,run
import asyncio

async def compare(grouped: bool) -> None:
    started, cleaned = asyncio.Event(), asyncio.Event()

    async def sibling() -> None:
        try:
            started.set()
            await asyncio.Event().wait()
        finally:
            cleaned.set()

    async def fail() -> None:
        await started.wait()
        raise ValueError("job failed")

    if grouped:
        try:
            async with asyncio.TaskGroup() as group:
                group.create_task(sibling())
                group.create_task(fail())
        except* ValueError:
            assert cleaned.is_set()
    else:
        task = asyncio.create_task(sibling())
        try:
            await asyncio.gather(task, fail())
        except ValueError:
            assert not task.done() and not cleaned.is_set()
        finally:
            task.cancel()
            (outcome,) = await asyncio.gather(task, return_exceptions=True)
            if isinstance(outcome, BaseException) and not isinstance(outcome, asyncio.CancelledError):
                raise outcome  # a cleanup failure is also an outcome
    assert cleaned.is_set()

asyncio.run(compare(grouped=True))
asyncio.run(compare(grouped=False))
```

## Tradeoffs

| Approach | Strength | Weakness |
|---|---|---|
| **async def + return type** | Checker enforces `await`; return type visible to callers | Must propagate `async` through entire call chain |
| **Awaitable[T] parameter** | Accepts any awaitable (coroutines, futures, tasks) | Less specific than a concrete async callable type |
| **Callable[..., Awaitable[T]]** | Types async callbacks precisely | Verbose; no built-in `AsyncCallable` shorthand |
| **AsyncIterator / AsyncGenerator** | Types async iteration fully | Requires async-for at the call site; cannot be used in sync contexts |

## When to use which feature

- **Annotate all async functions** with explicit return types — this is the single most impactful practice for async code.
- **Use `Awaitable[T]`** for parameters that accept any awaitable — coroutines, `asyncio.Task`, `asyncio.Future`.
- **Use `Callable[..., Awaitable[T]]`** for callbacks that are awaited directly. Adapt them to coroutines at a task group boundary.
- **Use `AsyncIterator[T]`** when yielding values asynchronously — streaming responses, paginated APIs, event sources.

## When to use it

Use type-annotated async when:

- Your function performs I/O — network requests, database queries, file operations.
- You need to coordinate multiple concurrent operations without blocking the event loop.
- Callers need to know whether to `await` the result.

## Antipatterns

### A — Forgetting to await coroutines

Creating a coroutine without awaiting or scheduling it silently drops work.

```python
# expect-error
async def send_email(user: str) -> None:
    pass

# ❌ Antipattern: coroutine created but never run
async def notify(user: str) -> None:
    await send_email(user)

async def process_order(order_id: str) -> None:
    notify("alice@example.com")
    # coroutine object is created then discarded

# ✅ Fix: await or schedule
async def process_order_fixed(order_id: str) -> None:
    await notify("alice@example.com")  # The caller waits for completion.
```

### B — Awaiting in loops instead of batching

Sequential awaits in a loop negate the benefit of async I/O.

```python
import asyncio

async def fetch_url(url: str) -> str:
    await asyncio.sleep(0.1)
    return url

# ❌ Antipattern: sequential awaits
async def fetch_all_slow(urls: list[str]) -> list[str]:
    results: list[str] = []
    for url in urls:
        results.append(await fetch_url(url))
    return results

# ✅ Fix: a task group with a limit on concurrent fetches
async def fetch_all_fast(urls: list[str], limit: int = 10) -> list[str]:
    gate = asyncio.Semaphore(limit)

    async def fetch_one(url: str) -> str:
        async with gate:
            return await fetch_url(url)

    # A failure cancels the other fetches. The ExceptionGroup holds each error that is not a cancellation.
    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(fetch_one(u)) for u in urls]
    return [task.result() for task in tasks]
```

### C — Sync blocking in async context

Using blocking calls in async functions stalls the event loop.

❌ Antipattern: blocking call in async

```python
import asyncio

async def load_file(path: str) -> bytes:
    await asyncio.sleep(0)  # useless await
    with open(path) as f:
        return f.read().encode()  # blocks event loop!
```

✅ Fix: async file I/O

```python
import aiofiles

async def load_file(path: str) -> bytes:
    async with aiofiles.open(path, "rb") as f:
        return await f.read()
```

### D — Overusing Callable type erasure

A callback annotated as returning a string must return a string immediately. Pyright rejects an async function here because calling it returns a coroutine.

```python
# expect-error
from collections.abc import Callable, Awaitable
from typing import TypeVar

T = TypeVar("T")

# A synchronous hook requires an immediate result.
def run_hook(hook: Callable[[], str]) -> str:
    return hook()

async def my_async_hook() -> str:
    return "done"

result = run_hook(my_async_hook)  # error[reportArgumentType]: the callback returns a coroutine

# ✅ Fix: separate sync/async hooks
def run_sync_hook(hook: Callable[[], T]) -> T:
    return hook()

async def run_async_hook(hook: Callable[[], Awaitable[T]]) -> T:
    return await hook()
```

## Anti-usecases

### A — Wrapping CPU-bound work in async

```python
import asyncio

# Bad: CPU work doesn't benefit from async
async def sum_squares_async(n: int) -> int:
    await asyncio.sleep(0)  # pointless async for CPU work
    return sum(i*i for i in range(n))

# Good: plain function
def sum_squares(n: int) -> int:
    return sum(i*i for i in range(n))
```

### B — Callback hell instead of async/await

Callbacks obscure types and error handling.

❌ Antipattern: nested callbacks

```python ignore
def fetch_user(id: int, callback: Callable[[str], None]) -> None:
    loop = asyncio.get_event_loop()
    async def inner():
        data = await fetch_user_api(id)
        callback(data)
    loop.create_task(inner())

fetch_user(123, lambda name: fetch_orders(name, lambda orders: print(orders)))
```

✅ Better: async/await with clear types

```python ignore
async def fetch_user(id: int) -> str:
    return await fetch_user_api(id)

async def fetch_orders(name: str) -> list[Order]:
    return await fetch_orders_api(name)

async def main() -> None:
    name = await fetch_user(123)
    orders = await fetch_orders(name)
    print(orders)
```

### C — Synchronous retry loops instead of async retry

Blocking retry blocks the event loop for all tasks.

❌ Antipattern: sync blocking retry

```python ignore
def fetch_with_retry(url: str) -> str:
    for attempt in range(3):
        try:
            time.sleep(2**attempt)  # blocks everything!
            return http.get(url)
        except TimeoutError:
            continue
    raise RuntimeError("failed")
```

✅ Better: async retry

```python ignore
async def fetch_with_retry(url: str) -> str:
    for attempt in range(3):
        try:
            await asyncio.sleep(2**attempt)  # non-blocking
            return await http_get(url)
        except TimeoutError:
            continue
    raise RuntimeError("failed")
```

## Source anchors

- [PEP 484 — Coroutines and awaitables](https://peps.python.org/pep-0484/#coroutines-and-awaitables)
- [PEP 525 — Asynchronous generators](https://peps.python.org/pep-0525/)
- [typing module — Awaitable, Coroutine, AsyncIterator](https://docs.python.org/3/library/typing.html#typing.Awaitable)
- [mypy — Async/await](https://mypy.readthedocs.io/en/stable/more_types.html#async-and-await)
