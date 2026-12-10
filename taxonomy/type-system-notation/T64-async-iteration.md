# T64 · Async iteration

A producer can deliver another item later or report that the sequence has ended. One pull must distinguish completion from the item itself.

```text
next : Cursor[A] → Async[Step[A]]       Step[A] = Item(A) + Done
────────────────────────────────────────────────────────────────
await next(cursor) yields either an item of type A or completion
```

`Async` stands for the language's asynchronous result. The two cases describe successful pulls. A failed operation can also report an error. The examples focus on yielded elements and normal completion. Some protocols carry a separate final return value. Python has a native async iterator protocol even though its language catalog has no T64 page.

## What does one asynchronous pull return?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Future-based pull interface | The future holds the asynchronous result. `None` marks the end of the stream. | [Scala 3 T12](../../plugin/skills/scala3/catalog/T12-effect-tracking.md) |
| Python | Native async iterator protocol | The generator yields integers. `async for` handles the end of iteration and exposes an `int` in the body. | [Python async iterators](https://docs.python.org/3/reference/datamodel.html#asynchronous-iterators) |
| Rust | Async pull method | Awaiting the method produces an `Option` of the associated item type. | [Rust T49](../../plugin/skills/rust/catalog/T49-associated-types.md) |
| Lean 4 | Task-returning pull interface | A task can produce an optional item. The interface explicitly supplies the pull operation. | [Lean 4 T12](../../plugin/skills/lean/catalog/T12-effect-tracking.md) |
| TypeScript | Native async generator | `for await` obtains a number from each yielded element. A generator declared to yield numbers rejects a text item. | [TypeScript T64](../../plugin/skills/typescript/catalog/T64-async-iteration.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.concurrent.Future
trait Cursor[A]:
  def next(): Future[Option[A]]
def first(c: Cursor[String]): Future[Option[String]] = c.next()
```

### Python

```python
from collections.abc import AsyncIterator

async def counts() -> AsyncIterator[int]:
    yield 1

async def total() -> int:
    result = 0
    async for n in counts():
        result += n
    return result
```

### Rust

```rust
trait Cursor {
    type Item;
    async fn next(&mut self) -> Option<Self::Item>;
}
async fn first<C: Cursor>(c: &mut C) -> Option<C::Item> { c.next().await }
```

### Lean 4

```lean
structure Cursor (α : Type) where
  next : Unit → Task (Option α)
def first (c : Cursor String) : Task (Option String) := c.next ()
```

### TypeScript

```typescript
async function* counts(): AsyncGenerator<number> { yield 1; }
async function total(): Promise<number> {
  let result = 0;
  for await (const n of counts()) result += n;
  return result;
}
async function* invalid(): AsyncGenerator<number> {
  yield "one"; // error[TS2322]
}
```

</details>

[Type System Notation](README.md)
