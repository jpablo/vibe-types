# T55 · Monad transformers and effect order

Combine a state update with a possible error. The order of the two effects changes which data the caller can recover after a failure.

```text
StateT S (Result E) A   ≅   S → Result[E, (A, S)]
ExceptT E (State S) A   ≅   S → (Result[E, A], S)
```

`≅` indicates the shape exposed by running the computation. On the first line, only success carries the state. On the second, the outer pair contains a state for either outcome. These shapes describe returned data. They do not reverse external side effects.

## Is the final state available after failure?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Cats `StateT` | Running this transformer returns an `Either`. `Left` carries just the error. Cats places the updated state first in its success pair. | [Scala 3 T55](../../plugin/skills/scala3/catalog/T55-monad-transformers.md) |
| Python | Explicit result shape | An error string carries no final state. A success pair carries text and the updated state. | [Python T12](../../plugin/skills/python/catalog/T12-effect-tracking.md) |
| Rust | `Result` around the pair | The error variant has no state slot. This models one layer order directly. | [Rust T55](../../plugin/skills/rust/catalog/T55-monad-transformers.md) |
| Lean 4 | `StateT` and `ExceptT` | Running each stack exposes the difference even when both computations fail. | [Lean 4 T55](../../plugin/skills/lean/catalog/T55-monad-transformers.md) |
| TypeScript | Explicit result union | Putting the state outside the union preserves it with an error. | [TypeScript T01](../../plugin/skills/typescript/catalog/T01-algebraic-data-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import cats.data.StateT
import cats.implicits.*
type Fail[A] = Either[String, A]
val advance: StateT[Fail, Int, String] = StateT[Fail, Int, String] { n =>
  if n < 0 then Left("negative") else Right((n + 1, "ok"))
}
val result: Fail[(Int, String)] = advance.run(1)
```

### Python

```python
def advance(n: int) -> tuple[str, int] | str:
    if n < 0:
        return "negative"
    return "ok", n + 1
```

### Rust

```rust
fn advance(n: i16) -> Result<(&'static str, i32), &'static str> {
    if n < 0 { Err("negative") } else { Ok(("ok", i32::from(n) + 1)) }
}
```

### Lean 4

```lean
def lose : StateT Nat (Except String) Unit := do
  set 7
  throw "stop"
def keep : ExceptT String (StateM Nat) Unit := do
  set 7
  throw "stop"
example : lose.run 0 = .error "stop" := rfl
example : (keep.run.run 0).2 = 7 := rfl
```

### TypeScript

```typescript
type Result<A> = { ok: true; value: A } | { ok: false; error: string };
function failAfterSet(): [Result<string>, number] {
  return [{ ok: false, error: "stop" }, 7];
}
```

</details>

[Type System Notation](README.md)
