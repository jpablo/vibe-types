# T36 · Trait objects and dynamic dispatch

A **trait object** makes methods available through an interface while hiding the concrete implementation type. With **dynamic dispatch**, a call selects the implementation associated with the object at runtime.

## Hide the concrete type

An existential package can model a value and an operation that accepts that value's type.

```text
Γ ⊢ v : A
Γ ⊢ opA : A → B
──────────────────────────────────────────────────────────  Pack a value and operation
Γ ⊢ pack(A, v, opA) : ∃ X. (X × (X → B))
```

The package exposes the common result type `B` and keeps the selected type `X` abstract. A language can represent the operation with methods, a closure, or a pointer with metadata.

## Call through the interface

```text
Γ ⊢ p : ∃ X. (X × (X → B))
opening p gives a fresh X, v : X, and opX : X → B
──────────────────────────────────────────────────────────  Call the stored operation
Γ ⊢ open p as (X, v, opX) in opX(v) : B
```

The caller has the operations in the interface. To form a trait object, the language can also place restrictions on the methods that the object must support. See [T59](T59-existential-types.md) for the scope of the hidden type.

## Example of displaying different kinds of items

Suppose a list contains numbers and words and a display needs a text label for each item. Pack each value with a renderer for its own type. The list can expose just the `Render` interface. Rust then dispatches `text` on the concrete item. Its separate `Convert` trait cannot form a trait object because the example's generic method must be callable through that object.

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
let n = 1_u32;
let word = String::from("go");
let _labels = labels(&[&n, &word]);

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

## Origins and further reading

Ole-Johan Dahl, Bjørn Myhrhaug, and Kristen Nygaard documented virtual procedures in the 1968 report for Simula 67. A subclass could supply the procedure that a call on an object would use. This is an early use of dynamic dispatch through a statically known interface. [Simula publication history](https://www.mn.uio.no/ifi/english/about/ole-johan-dahl/bibliography/) · [Simula Common Base Language](https://softwarepreservation.computerhistory.org/ALGOL/manual/Simula-CommonBaseLanguage.pdf)

Rust already had trait objects when RFC 2113 proposed `dyn Trait` in 2017. Rust 1.27 stabilized that syntax in 2018. A trait object pointer carries the information needed to dispatch through a table of methods for the concrete type. [Rust RFC 2113: Dyn trait syntax](https://rust-lang.github.io/rfcs/2113-dyn-trait-syntax.html) · [Rust 1.27 release announcement](https://blog.rust-lang.org/2018/06/21/Rust-1.27/) · [Rust reference on trait objects](https://doc.rust-lang.org/reference/types/trait-object.html)

[Type System Notation](README.md)
