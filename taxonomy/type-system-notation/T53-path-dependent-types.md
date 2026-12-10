# T53 · Path-dependent types

A **path-dependent type** selects a type member from a particular value. A language can require a stable path, such as a local binding or object name that always refers to the same value. Type members selected from different values can describe different types.

## Project a type and its value

```text
Γ ⊢ x : T
x is permitted as a path or value for type selection
x.Item is a type and x exposes value : x.Item
──────────────────────────────────────────────────────────  Value-dependent projection
Γ ⊢ x.value : x.Item
```

## Relate two selections

```text
Γ ⊢ x : T     Γ ⊢ y : T
Γ ⊢ v : y.Item
the checker establishes that y.Item is admissible at x.Item
──────────────────────────────────────────────────────────  Use at the selected type
v can satisfy a parameter of type x.Item
```

Knowing that `x` and `y` have type `T` does not establish the relation between their type members. See [T49](T49-associated-types.md) for type choices attached to an implementation.

## Example of boxes with different contents

Suppose one box contains a word and another contains a count. Both expose the same box interface. For a particular `b : Box`, reading the contents gives `b.Item`. An operation that expects the item type of `b` can accept `b.value`. It cannot accept the value from a separate abstract box without evidence that the item types are compatible. Scala and Lean can project from the box value. Generic boxes can carry the item choice as part of their static type.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Stable path | The result type names `b.Item`. Two stable objects can choose different members. | [Scala 3 T53](../../plugin/skills/scala3/catalog/T53-path-dependent-types.md) |
| Python | Generic box | The static parameter selects the result. Two `Box[int]` values have the same item type. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Associated type | `B::Item` belongs to the implementing type `B`. All values of that type share the selection. | [Rust T53](../../plugin/skills/rust/catalog/T53-path-dependent-types.md) |
| Lean 4 | Dependent projection | The item is a field of this particular value of `Box`. | [Lean 4 T53](../../plugin/skills/lean/catalog/T53-path-dependent-types.md) |
| TypeScript | Generic property projection | The result is selected from the static object type inferred for the argument. | [TypeScript T49](../../plugin/skills/typescript/catalog/T49-associated-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Box:
  type Item
  val value: Item
object Words extends Box:
  type Item = String
  val value = "go"
object Counts extends Box:
  type Item = Int
  val value = 3
def read(b: Box): b.Item = b.value
val word: String = read(Words)
val count: Int = read(Counts)
val bad: Int = read(Words) // error[E007]

def accept(b: Box)(item: b.Item): b.Item = item
def own(b: Box): b.Item = accept(b)(b.value)
def other(a: Box, b: Box): a.Item = accept(a)(b.value) // error[E007]
```

### Python

```python
from dataclasses import dataclass

@dataclass
class Box[A]:
    value: A

def read[A](b: Box[A]) -> A:
    return b.value

word: str = read(Box("go"))
```

### Rust

```rust
trait HasItem { type Item; fn value(&self) -> &Self::Item; }
fn read<B: HasItem>(b: &B) -> &B::Item { b.value() }
```

### Lean 4

```lean
structure Box where
  Item : Type
  value : Item
def read (b : Box) : b.Item := b.value
def wordBox : Box := ⟨String, "go"⟩
def word : String := read wordBox
```

### TypeScript

```typescript
function read<B extends { value: unknown }>(b: B): B["value"] { return b.value; }
const word: string = read({ value: "go" });
const count: number = read({ value: 3 });
```

</details>

## Origins and further reading

In 1989, Ole Lehrmann Madsen and Birger Møller-Pedersen described virtual classes from BETA. They let a class carry a type choice that subclasses can specialize. In 2003, Martin Odersky, Vincent Cremet, Christine Röckl, and Matthias Zenger presented νObj, a calculus of objects with dependent types that describes mechanisms in languages such as BETA and Scala. [BETA bibliography for Virtual Classes](https://beta.cs.au.dk/Papers/References.html) · [A Nominal Theory of Objects with Dependent Types](https://chara.epfl.ch/~odersky/papers/ecoop03.pdf)

Marianna Rapoport and Ondřej Lhoták extended the Dependent Object Types calculus in 2019 so that a type selection can use a path through several fields. This formalizes a feature of Scala that lets the same member name refer to different types on different values. [A Path to DOT](https://mrapoport.com/publ/pdot.pdf)

[Type System Notation](README.md)
