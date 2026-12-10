# T59 · Existential types

Store a value together with a function that can render it. A caller can invoke the supplied function without learning which type the producer chose.

```text
Γ ⊢ x : A       Γ ⊢ f : A → Text
─────────────────────────────────────
pack(A, x, f) : ∃ X. (X × (X → Text))
```

The producer chooses `A`. After opening the package, the consumer receives a fresh abstract type `X`, a value of that type, and its matching function. The shared `X` permits `f(x)`. It gives no general conversion from `X` to a particular concrete type.

## Which operations survive hiding the concrete type?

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
