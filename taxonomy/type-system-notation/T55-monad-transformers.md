# T55 · Monad transformers and effect order

A **monad transformer** adds a layer of computation to an existing monad. A stack can combine operations such as changing state and reporting failure. The order of the layers determines how the runner exposes the result. Let `S` be the state type, `E` the error type, and `A` the success type.

## Put state inside the success result

```text
Γ ⊢ p : StateT S (Result E) A
Γ ⊢ s : S
──────────────────────────────────────────────────────────  Run state over failure
Γ ⊢ run(p, s) : Result[E, (A, S)]
```

The success case carries the value and final state. The error case carries an `E`.

## Put state outside the result

```text
Γ ⊢ p : ExceptT E (State S) A
Γ ⊢ s : S
──────────────────────────────────────────────────────────  Run failure over state
Γ ⊢ run(p, s) : (Result[E, A], S)
```

The outer pair supplies the final state for either outcome. These signatures describe returned data. External writes have separate semantics.

## Example of an update followed by failure

Suppose a procedure changes a counter and then stops with an error. Its caller wants to know whether it can read the updated counter. The Lean computations set the state to `7` and fail with `"stop"`. State over failure returns only the error. Failure over state returns `(error "stop", 7)`. The Scala library in the example puts state first in the success pair. Its error alternative has no state slot.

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
val failed: Fail[(Int, String)] = advance.run(-1)
val wrong: (Int, String) = advance.run(-1) // error[E007]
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
example : keep.run.run 0 = (.error "stop", 7) := rfl
```

### TypeScript

```typescript
type Result<A> = { ok: true; value: A } | { ok: false; error: string };
function failAfterSet(): [Result<string>, number] {
  return [{ ok: false, error: "stop" }, 7];
}
```

</details>

## Origins and further reading

In 1995, Sheng Liang, Paul Hudak, and Mark P. Jones presented a modular interpreter built from monad transformers. They implemented it in Gofer, a dialect of Haskell. Each transformer adds operations for one effect to a base monad. Their examples show that reordering layers can change the behavior of the resulting interpreter. [Monad Transformers and Modular Interpreters](https://web.cecs.pdx.edu/~mpj/pubs/modinterp.html)

Lean's documentation uses `StateT` and `ExceptT` to show how the order of state and exceptions changes the result type. In one order, the state remains available after an error. In the other, the error replaces the entire result that would have carried the state. [Ordering Monad Transformers in Lean](https://lean-lang.org/functional_programming_in_lean/Monad-Transformers/Ordering-Monad-Transformers/)

[Type System Notation](README.md)
