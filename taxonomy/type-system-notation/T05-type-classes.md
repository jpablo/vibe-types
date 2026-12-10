# T05 · Type classes and capability evidence

A **type class** specifies operations or facts associated with a type. An **instance** provides the evidence required at a particular type. In a language with instance search, a call can leave the evidence argument for the checker to supply.

## Supply and apply evidence

Let `C[A]` require an operation `op : A → B`. An instance `d : C[A]` supplies this operation at `A`.

```text
Γ ⊢ x : A     Γ ⊢ d : C[A]
C[A] provides op : A → B
──────────────────────────────────────────────────────────  Explicit evidence
Γ ⊢ d.op(x) : B
```

## Resolve an omitted argument

```text
f requires x : A and evidence of C[A] and returns B
Γ ⊢ x : A
instance search in Γ selects d : C[A]
──────────────────────────────────────────────────────────  Implicit evidence argument
Γ ⊢ f(x) : B     the checked call supplies d
```

Search uses the language's scope and selection rules. An omitted evidence argument fails when there is no applicable instance or the applicable candidates remain ambiguous. See [T37](T37-trait-solver.md) for conditional instances.

## Example of rendering a value

Suppose a display function needs text for the value it receives. It can use a rendering instance, a method on the value, or a renderer passed by the caller. In the instance-based examples, `Render[A]` supplies `text : A → Text`. An integer instance supports `show(3)`. The Scala call on a boolean fails because it has no matching instance. In the explicit encoding the caller can pass a renderer even when the value has no rendering method.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Type class and `given` | The compiler supplies `Render[Int]` at the first call and finds no `Render[Boolean]` at the second. | [Scala 3 T05](../../plugin/skills/scala3/catalog/T05-type-classes.md) |
| Python | Protocol | The object supplies `text`. Pyright rejects a plain integer. | [Python T05](../../plugin/skills/python/catalog/T05-type-classes.md) |
| Rust | Trait implementation | The `Render` implementation for `u32` supplies the method. | [Rust T05](../../plugin/skills/rust/catalog/T05-type-classes.md) |
| Lean 4 | Type class instance | Instance synthesis selects the renderer for `Nat`. | [Lean 4 T05](../../plugin/skills/lean/catalog/T05-type-classes.md) |
| TypeScript | Explicit renderer | The caller supplies a function with the required input and result types. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Render[A] { def text(x: A): String }
given Render[Int] with
  def text(x: Int): String = x.toString

def show[A](x: A)(using r: Render[A]): String = r.text(x)
val shown = show(3)
val missing = show(true) // error[E172]
```

### Python

```python
from typing import Protocol

class Renderable(Protocol):
    def text(self) -> str: ...

def show(x: Renderable) -> str:
    return x.text()

show(3)  # error[reportArgumentType]
```

### Rust

```rust
trait Render { fn text(&self) -> String; }
impl Render for u32 {
    fn text(&self) -> String { self.to_string() }
}
fn show<T: Render>(x: &T) -> String { x.text() }
let _shown = show(&3u32);
```

### Lean 4

```lean
class Render (α : Type) where
  text : α → String
instance : Render Nat where
  text := toString
def showValue {α : Type} [Render α] (x : α) := Render.text x
#guard showValue (3 : Nat) == "3"
```

### TypeScript

```typescript
function show<T>(x: T, render: (value: T) => string): string {
  return render(x);
}
const shown = show(3, n => n.toString());
```

</details>

## Origins and further reading

Philip Wadler and Stephen Blott introduced type classes at POPL in 1989. They used classes to give overloaded operations such as multiplication and equality a common type. Haskell 1.0 used type classes in 1990. Its instances provided the operations for each type. [How to Make Ad-Hoc Polymorphism Less Ad Hoc](https://homepages.inf.ed.ac.uk/wadler/topics/type-classes.html) · [A History of Haskell](https://www.scs.stanford.edu/~dbg/readings/haskell-history.pdf)

In 2010, Bruno C. d. S. Oliveira, Adriaan Moors, and Martin Odersky explained how Scala represents a type class instance as an object that the compiler can pass as an implicit argument. Scala 3's `given` and `using` are the forms used for that evidence on this page. [Type Classes as Objects and Implicits](https://i.cs.hku.hk/~bruno/papers/TypeClasses.pdf)

[Type System Notation](README.md)
