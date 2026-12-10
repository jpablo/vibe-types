# T05 · Type classes and capability evidence

A generic caller wants text for a value. The required operation can come from a separate instance, a method on the value, or an explicit argument.

```text
renderFor(A) : A → Text       Γ ⊢ x : A
───────────────────────────────────────
Γ ⊢ renderFor(A)(x) : Text
```

`renderFor(A)` stands for evidence that a renderer exists. Instance search, method selection, and passing a function are three ways to obtain it. The last two do not perform a search for a separate instance.

## Who supplies the rendering operation?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Type class and `given` | The compiler supplies the `Render[Int]` argument at the call. | [Scala 3 T05](../../plugin/skills/scala3/catalog/T05-type-classes.md) |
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

[Type System Notation](README.md)
