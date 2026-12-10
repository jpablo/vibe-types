# T59 · Existential types

An **existential type** hides a type chosen by the producer. Write `∃ X. T[X]` for a package containing a value of type `T[X]` for some choice of `X`. The consumer uses the relationships described by `T` under an abstract `X`.

## Construct the package

```text
A is an admissible witness type
Γ ⊢ v : T[A]
──────────────────────────────────────────────────────────  Existential introduction
Γ ⊢ pack(A, v) : ∃ X. T[X]
```

## Open the package

```text
Γ ⊢ p : ∃ X. T[X]
X is a fresh abstract type for this opening
Γ, X : Type, v : T[X] ⊢ body : R
R is well-formed outside the scope of X
──────────────────────────────────────────────────────────  Existential elimination
Γ ⊢ open p as (X, v) in body : R
```

The result can leave the scope of the opening if its type is independent of the hidden choice. Opening two packages gives two abstract types. A relation between them requires separate evidence.

## Example of carrying a value and its renderer

Suppose a display receives items of different kinds. Each item comes with a function that can render it as text. Package them at type `∃ X. (X × (X → Text))`. Opening one package supplies a value and a renderer that share `X`, so the caller can apply the renderer and return text. It cannot assume that the value is a natural number or pass it to a renderer from another abstract package. A closure can expose only the render operation and keep the matching value and function captured.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Abstract type member | The value and the operation refer to the same member of `Packed`. | [Scala 3 T59](../../plugin/skills/scala3/catalog/T59-existential-types.md) |
| Python | Closure encoding | A generic producer checks that the function matches the value. The published callable hides the parameter type. | [Python T59](../../plugin/skills/python/catalog/T59-existential-types.md) |
| Rust | Trait object | A constructor hides the concrete type behind its `Display` operation. | [Rust T59](../../plugin/skills/rust/catalog/T59-existential-types.md) |
| Lean 4 | Dependent package | The record stores the type and two fields that use it. The consumer can apply the operation to its matching value. | [Lean 4 T59](../../plugin/skills/lean/catalog/T59-existential-types.md) |
| TypeScript | Closure encoding | The factory exposes only `render`. Each object can capture a different value type. | [TypeScript T59](../../plugin/skills/typescript/catalog/T59-existential-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Packed:
  type A
  val value: A
  def show(x: A): String
def render(p: Packed): String = p.show(p.value)
def mixed(a: Packed, b: Packed): String =
  a.show(b.value) // error[E007]
```

### Python

```python
from collections.abc import Callable

def pack[A](x: A, show: Callable[[A], str]) -> Callable[[], str]:
    return lambda: show(x)

items = [pack(3, str), pack("go", str.upper)]
labels = [item() for item in items]
```

### Rust

```rust
use std::fmt::Display;
fn pack<T: Display + 'static>(x: T) -> Box<dyn Display> { Box::new(x) }
let items = vec![pack(3u32), pack("go")];
let labels: Vec<String> = items.iter().map(|x| x.to_string()).collect();
```

### Lean 4

```lean
structure Packed where
  A : Type
  value : A
  toText : A → String
def render (p : Packed) := p.toText p.value
def sample : Packed := ⟨Nat, 3, toString⟩
#guard render sample == "3"
def cannotAssumeNat (p : Packed) : Nat := p.value -- error: type mismatch
```

### TypeScript

```typescript
type Packed = { render(): string };
function pack<A>(x: A, show: (a: A) => string): Packed {
  return { render: () => show(x) };
}
const items = [pack(3, String), pack("go", s => s.toUpperCase())];
const labels = items.map(p => p.render());
```

</details>

[Type System Notation](README.md)
