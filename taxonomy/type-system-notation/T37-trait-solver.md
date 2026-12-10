# T37 · Trait and instance resolution

**Instance resolution** finds evidence for a type-class or trait obligation. A conditional instance can supply that evidence if the checker also resolves the obligations in its premises.

## Apply a conditional instance

Let `resolve(Γ, G)` ask for evidence of goal `G` in context `Γ`. A substitution `σ` replaces the type variables of an instance with the types found by matching.

```text
Γ contains instance i with premises P₁, …, Pₙ and conclusion Q
substitution σ makes Q match goal G
resolve(Γ, σ(Pⱼ)) supplies evidence for every premise Pⱼ
the resolution rules select i
──────────────────────────────────────────────────────────  Solve an obligation
resolve(Γ, G) supplies evidence from i and the premise evidence
```

The language's rules determine candidate visibility, matching, and selection. See [T25](T25-coherence-orphan.md) for conflicts and priorities. When an API instead accepts an operation as an explicit argument or a member of the input, the checker verifies that operation where it is used.

## Example of rendering a list

Suppose a display prints a list by rendering its items and joining the resulting text. A list renderer therefore needs a renderer for its element type. With `Render[A] ⇒ Render[List[A]]`, a goal for `List[List[Nat]]` creates obligations first for `List[Nat]` and then for `Nat`. A missing element renderer leaves the list obligation unsolved. The examples that pass a function directly or require a `text` method provide the element operation through that interface.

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
#guard Render.text [[1, 2], [3]] == "1,2,3"
#synth Render (List Bool) -- error: failed to synthesize
```

### TypeScript

```typescript
function renderList<T extends { text(): string }>(xs: T[]): string {
  return xs.map(x => x.text()).join(",");
}
renderList([{ text: () => "1" }]);
```

</details>

## Origins and further reading

Mark P. Jones gave general rules for resolving the constraints of qualified types in 1992. In a Haskell-style instance declaration, selecting an instance can produce further obligations. For example, support for a list operation can depend on support for the element type. [A Theory of Qualified Types](https://web.cecs.pdx.edu/~mpj/pubs/esop92.html)

Daniel Selsam, Sebastian Ullrich, and Leonardo de Moura presented tabled type class resolution for Lean 4 in 2020. The search records subgoals and their answers so it can reuse work when several candidates need the same evidence. This improves the behavior of search on nested and repeated obligations. [Tabled Typeclass Resolution](https://arxiv.org/abs/2001.04301)

[Type System Notation](README.md)
