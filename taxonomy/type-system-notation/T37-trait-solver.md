# T37 · Trait and instance resolution

A collection can render its contents if its elements can render themselves. Solving the collection obligation can create a smaller obligation for the element type.

```text
known(Render, A)       instance: Render(A) ⇒ Render(List[A])
────────────────────────────────────────────────────────────
resolve(Render, List[A]) succeeds
```

`resolve` searches for applicable evidence. It must solve the premises of the selected instance. A program can also compose renderers explicitly or require a method on each element.

## How does the checker solve a nested obligation?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Recursive given search | The list instance requires an element instance. Search finds both for `List[Int]`. | [Scala 3 T37](../../plugin/skills/scala3/catalog/T37-trait-solver.md) |
| Python | Explicit composition | The caller passes the element operation when building the list renderer. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Conditional blanket implementation | The vector implementation needs `T: Render`. A vector of `Missing` fails this obligation. | [Rust T37](../../plugin/skills/rust/catalog/T37-trait-solver.md) |
| Lean 4 | Recursive instance synthesis | Synthesis for `List Nat` uses the list instance and then the `Nat` instance. | [Lean 4 T37](../../plugin/skills/lean/catalog/T37-trait-solver.md) |
| TypeScript | Member constraint | The mapper checks the required operation on every element type. | [TypeScript T04](../../plugin/skills/typescript/catalog/T04-generics-bounds.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Render[A] { def text(x: A): String }
given Render[Int] with
  def text(x: Int) = x.toString
given [A](using r: Render[A]): Render[List[A]] with
  def text(xs: List[A]) = xs.map(r.text).mkString(",")
val result = summon[Render[List[Int]]].text(List(1))
```

### Python

```python
from collections.abc import Callable

def render_list[A](xs: list[A], render: Callable[[A], str]) -> str:
    return ",".join(render(x) for x in xs)

result = render_list([1, 2], str)
```

### Rust

```rust
trait Render { fn text(&self) -> String; }
impl Render for u32 { fn text(&self) -> String { self.to_string() } }
impl<T: Render> Render for Vec<T> {
    fn text(&self) -> String {
        self.iter().map(Render::text).collect::<Vec<_>>().join(",")
    }
}
let result = vec![1u32].text();
struct Missing;
fn require_render<T: Render>(_: &T) {}
require_render(&vec![Missing]); // error[E0277]
```

### Lean 4

```lean
class Render (α : Type) where
  text : α → String
instance : Render Nat where text := toString
instance [Render α] : Render (List α) where
  text xs := String.intercalate "," (xs.map Render.text)
#guard Render.text [1, 2] == "1,2"
```

### TypeScript

```typescript
function renderList<T extends { text(): string }>(xs: T[]): string {
  return xs.map(x => x.text()).join(",");
}
renderList([{ text: () => "1" }]);
```

</details>

[Type System Notation](README.md)
