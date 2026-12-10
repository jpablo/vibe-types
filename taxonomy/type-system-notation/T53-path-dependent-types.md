# T53 · Path-dependent types

A box carries an abstract item type. A client returns the value selected by this particular box. An implementation-wide associated type and a value-dependent member select at different levels.

```text
Γ ⊢ b : Box       b.Item : Type       b.value : b.Item
──────────────────────────────────────────────────────
Γ ⊢ read(b) : b.Item
```

The path `b` identifies the value whose member is selected. Knowing that two boxes implement the same interface does not establish equality of their hidden item types. A generic box can instead record the item type in its own static type.

## Can two instances of one interface select different types?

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

[Type System Notation](README.md)
