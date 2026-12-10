# T44 · Changed and removed features

A migration can replace a formerly accepted form or add a stronger checking condition. Compare the old contract with a form admitted by the repository's current toolchain.

```text
Scala 2:   List[T] forSome { type T }   denotes ∃ A. List[A]
Scala 3:   List[?]                      denotes ∃ A. List[A]
────────────────────────────────────────────────────────────
xs : ∃ A. List[A] ⊢ size(xs) : Int
```

In this example, `∃ A` hides the list's element type. Reading its size works under both forms. The compiler examples exercise the current environment. Each row identifies the old syntax, import, or checking rule involved.

## How does a language change affect a declaration?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Existential wildcard | Scala 3 drops Scala 2's `forSome` syntax. A wildcard suffices for a list whose element type is hidden. | [Scala 3 T44](../../plugin/skills/scala3/catalog/T44-changed-dropped.md) |
| Python | Moved abstract base classes | Use `collections.abc.Mapping` after removal of the old alias from `collections`. | [Python 3.10 changes](https://docs.python.org/3/whatsnew/3.10.html#removed) |
| Rust | Trait-object syntax | The project edition requires `dyn` in a trait object type. A bare trait in that position fails. | [Rust T36](../../plugin/skills/rust/catalog/T36-trait-objects.md) |
| Lean 4 | Tactic block syntax | A Lean 4 `by` block can express a proof previously written with Lean 3's `begin … end` syntax. | [Lean 4 T30](../../plugin/skills/lean/catalog/T30-proof-automation.md) |
| TypeScript | Unknown catch variables | With the strict option introduced in TypeScript 4.4, narrow the caught value before reading `message`. | [TypeScript T47](../../plugin/skills/typescript/catalog/T47-gradual-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def size(xs: List[?]): Int = xs.size
val length = size(List(1, 2))
```

### Python

```python
from collections.abc import Mapping

def count(xs: Mapping[str, int]) -> int:
    return len(xs)
```

### Rust

```rust
trait Render { fn render(&self) -> String; }
fn current(x: &dyn Render) -> String { x.render() }
fn old(x: &Render) -> String { x.render() } // error[E0782]
```

### Lean 4

```lean
example (n : Nat) : n = n := by
  rfl
```

### TypeScript

```typescript
function message(): string {
  try { throw new Error("failed"); }
  catch (e) { return e instanceof Error ? e.message : "unknown"; }
}
```

</details>

[Type System Notation](README.md)
