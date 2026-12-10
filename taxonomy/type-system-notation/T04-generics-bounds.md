# T04 · Generic constraints

A function reads a name from a value and returns the original value. Its result should retain the caller's concrete type.

```text
Γ, A : Type, HasName(A), x : A ⊢ let label = name(x) in x : A
─────────────────────────────────────────────────────────────
Γ ⊢ readAndKeep : ∀ A. HasName(A) ⇒ A → A
```

`∀ A` means the function works for each admitted type. `⇒` introduces a required constraint. The constraint permits the name operation inside the function. The result still has type `A`.

## Which operations may a generic function use?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Upper bound | `A <: Named` makes `name` available and preserves the result type. | [Scala 3 T04](../../plugin/skills/scala3/catalog/T04-generics-bounds.md) |
| Python | Protocol bound | The type parameter retains the argument's type. An integer fails the bound. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Trait bound | The body can call the trait method on a borrowed receiver and return the owned value. | [Rust T04](../../plugin/skills/rust/catalog/T04-generics-bounds.md) |
| Lean 4 | Class parameter | An instance supplies the operation for the type chosen by the caller. | [Lean 4 T04](../../plugin/skills/lean/catalog/T04-generics-bounds.md) |
| TypeScript | Structural constraint | A value can have extra fields. The result retains the extra field. | [TypeScript T04](../../plugin/skills/typescript/catalog/T04-generics-bounds.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Named { def name: String }
def readAndKeep[A <: Named](x: A): A =
  val label: String = x.name
  x
```

### Python

```python
from typing import Protocol

class Named(Protocol):
    def name(self) -> str: ...

def read_and_keep[A: Named](x: A) -> A:
    _ = x.name()
    return x

read_and_keep(4)  # error[reportArgumentType]
```

### Rust

```rust
trait Named { fn name(&self) -> &str; }
fn read_and_keep<T: Named>(x: T) -> T {
    let _label = x.name();
    x
}
```

### Lean 4

```lean
class Named (α : Type) where
  name : α → String

def readAndKeep {α : Type} [Named α] (x : α) : α :=
  let _label := Named.name x
  x
```

### TypeScript

```typescript
function readAndKeep<T extends { name: string }>(x: T): T {
  const label: string = x.name;
  return x;
}
const id: number = readAndKeep({ name: "Ada", id: 2 }).id;
```

</details>

[Type System Notation](README.md)
