# T36 · Trait objects and dynamic dispatch

Store a collection of values that share a rendering operation. The caller can invoke the operation without naming each concrete implementation.

```text
Γ ⊢ v : A       renderA : A → Text
───────────────────────────────────────────
pack(A, v, renderA) : ∃ X. (X × (X → Text))
```

`∃ X` hides the concrete type. The package keeps enough information to call its renderer. Objects, protocol values, and closures can expose this operation with different representations.

## Can one collection call an operation on different implementations?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Trait reference | A list of the trait type can invoke each object's implementation. | [Scala 3 T36](../../plugin/skills/scala3/catalog/T36-trait-objects.md) |
| Python | Protocol values | Separate classes with the required method can share a list type. | [Python T36](../../plugin/skills/python/catalog/T36-trait-objects.md) |
| Rust | `dyn` trait object | The object can dispatch `text`. A trait with a generic method callable on its receiver fails the dyn-compatibility check. | [Rust T36](../../plugin/skills/rust/catalog/T36-trait-objects.md) |
| Lean 4 | Packed renderer | A closure captures its concrete value before entering the homogeneous list. | [Lean 4 T36](../../plugin/skills/lean/catalog/T36-trait-objects.md) |
| TypeScript | Structural interface | The array calls each object's method through a common interface. | [TypeScript T36](../../plugin/skills/typescript/catalog/T36-trait-objects.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Render { def text: String }
case class Number(n: Int) extends Render { def text = n.toString }
case class Word(s: String) extends Render { def text = s }
val labels = List[Render](Number(1), Word("go")).map(_.text)
```

### Python

```python
from typing import Protocol

class Render(Protocol):
    def text(self) -> str: ...

class Word:
    def text(self) -> str: return "go"

class Number:
    def text(self) -> str: return "1"

labels = [x.text() for x in list[Render]([Word(), Number()])]
```

### Rust

```rust
trait Render { fn text(&self) -> String; }
impl Render for u32 { fn text(&self) -> String { self.to_string() } }
impl Render for String { fn text(&self) -> String { self.clone() } }
fn labels(xs: &[&dyn Render]) -> Vec<String> {
    xs.iter().map(|x| x.text()).collect()
}
trait Convert { fn convert<T>(&self, value: T) -> T; }
fn unsupported(_: &dyn Convert) {} // error[E0038]
```

### Lean 4

```lean
structure Render where
  text : Unit → String
def pack {α : Type} (x : α) (f : α → String) : Render := ⟨fun _ => f x⟩
def labels := [pack (1 : Nat) toString, pack "go" id] |>.map (fun r => r.text ())
```

### TypeScript

```typescript
interface Render { text(): string }
const values: Render[] = [{ text: () => "go" }, { text: () => String(1) }];
const labels = values.map(x => x.text());
```

</details>

[Type System Notation](README.md)
