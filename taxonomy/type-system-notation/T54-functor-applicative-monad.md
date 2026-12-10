# T54 · Functor, applicative, and monad operations

Use an optional integer. Mapping changes a present value. Applicative application combines a wrapped function with an argument. Binding allows the first result to select the next optional computation.

```text
map  : (A → B) → F[A] → F[B]       pure : A → F[A]
ap   : F[A → B] → F[A] → F[B]
bind : F[A] → (A → F[B]) → F[B]
```

Here `F` is one fixed type constructor. In `bind`, the second argument can inspect an `A` and return an absent result. The signatures specify how the operations compose. The functor and monad laws require additional equations.

## Which composition can choose the next computation from a result?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Option` methods | `map` changes the payload. `flatMap` can choose `None` after seeing the new value. | [Scala 3 T54](../../plugin/skills/scala3/catalog/T54-functor-applicative-monad.md) |
| Python | Optional union and functions | An explicit branch implements `bind` for this optional representation. | [Python T13](../../plugin/skills/python/catalog/T13-null-safety.md) |
| Rust | `Option` combinators | `and_then` flattens the optional result. Mapping a callback that returns `Option` leaves two layers. | [Rust T54](../../plugin/skills/rust/catalog/T54-functor-applicative-monad.md) |
| Lean 4 | Type class operations | The `Option` instances provide `pure`, applicative application, and bind. | [Lean 4 T54](../../plugin/skills/lean/catalog/T54-functor-applicative-monad.md) |
| TypeScript | Optional union and helper | `bind` propagates absence and permits the callback to return absence. | [TypeScript T54](../../plugin/skills/typescript/catalog/T54-functor-applicative-monad.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def next(x: Option[Int]): Option[Int] =
  x.map(_ + 1).flatMap(n => Option.when(n > 0)(n))
val good = next(Some(2))
```

### Python

```python
from collections.abc import Callable

def bind[A, B](x: A | None, f: Callable[[A], B | None]) -> B | None:
    return None if x is None else f(x)

def positive(n: int) -> int | None:
    return n if n > 0 else None

result = bind(2, positive)
```

### Rust

```rust
fn next(x: Option<i32>) -> Option<i32> {
    x.map(|n| n.saturating_add(1)).and_then(|n| (n > 0).then_some(n))
}
let nested = Some(2u32).map(|n| Some(n + 1));
let flat: Option<u32> = nested; // error[E0308]
```

### Lean 4

```lean
def inc : Option (Nat → Nat) := pure (· + 1)
def first : Option Nat := inc <*> some 2
def next := first >>= fun n => if n > 0 then some n else none
example : next = some 3 := rfl
```

### TypeScript

```typescript
function bind<A, B>(x: A | undefined, f: (a: A) => B | undefined): B | undefined {
  return x === undefined ? undefined : f(x);
}
const result = bind(2, n => n > 0 ? n : undefined);
```

</details>

[Type System Notation](README.md)
