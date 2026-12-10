# T64 · Async iteration

**Async iteration** delivers a sequence of values through asynchronous operations. A pull can suspend until the next step is ready. The protocol distinguishes a yielded item from normal completion.

## Start and await a pull

Let `next : Cursor[A] → Async[Step[A]]` be the pull operation. A normal `Step[A]` is either `Item(A)` or `Done`.

```text
Γ ⊢ c : Cursor[A]
Γ permits await
the cursor admits a pull in its current state
──────────────────────────────────────────────────────────  Awaited pull
Γ ⊢ await next(c) : Step[A]
```

An asynchronous failure can take a separate error path. A protocol can also put a final return value in `Done`.

## Use a step

```text
Γ ⊢ step : Step[A]
step is known to be Item(a) on this branch
──────────────────────────────────────────────────────────  Access an item
Γ ⊢ a : A in this branch
```

The completion case ends the loop without a yielded item. The language can handle the test as part of the loop syntax.

## Example of totaling asynchronous results

Suppose a producer supplies numbers as they become available and a consumer adds them. Python's `async for` and TypeScript's `for await` give the loop body the yielded number type. TypeScript can check `done` after a direct pull to distinguish a number from the generator's final text. A generator that yields text where it promises numbers fails. Rust's example needs exclusive access to the cursor while the pull is pending. Scala and Lean return asynchronous values the caller can sequence.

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
async function* counts(): AsyncGenerator<number, string, void> {
  yield 1;
  return "done";
}

async function firstLabel(): Promise<string> {
  const step = await counts().next();
  if (step.done) return step.value;
  const item: number = step.value;
  return String(item);
}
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

## Origins and further reading

Barbara Liskov, Alan Snyder, Russell Atkinson, and Craig Schaffert described iterators in CLU in 1977. A loop could request successive values while the iterator controlled how to obtain them. Asynchronous iteration keeps that separation and allows the next value to become available after a wait. [Abstraction Mechanisms in CLU](https://web.eecs.umich.edu/~weimerw/2011-6610/reading/liskov-clu-abstraction.pdf)

Yury Selivanov specified `async for` in Python 3.5 in 2015 and asynchronous generators in Python 3.6 in 2016. ECMAScript 2018 added its own asynchronous iterator protocol, `for await…of`, and asynchronous generators. These protocols specify how the caller waits for a yielded value or learns that iteration has finished. [PEP 492: Coroutines](https://peps.python.org/pep-0492/) · [PEP 525: Asynchronous Generators](https://peps.python.org/pep-0525/) · [ECMAScript 2018 specification](https://262.ecma-international.org/9.0/)

[Type System Notation](README.md)
