# T49 · Associated types

A source can fix the type of item it yields. A generic reader should preserve that type in its return signature.

```text
Γ ⊢ s : S       S implements Source       Item(S) = A
─────────────────────────────────────────────────────
Γ ⊢ read(s) : A
```

`Item(S)` projects a type chosen by the implementation. An ordinary generic interface can also carry the element type as a parameter. In that encoding the reader must connect the parameter to its result.

## Who selects the item type of a source?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Abstract type member | The return type selects the member of the specific input. | [Scala 3 T49](../../plugin/skills/scala3/catalog/T49-associated-types.md) |
| Python | Generic protocol | The reader's type parameter connects the protocol result to its own return type. | [Python T49](../../plugin/skills/python/catalog/T49-associated-types.md) |
| Rust | Associated type | The implementation fixes the result to `u32`. The caller cannot select `String` for the same source. | [Rust T49](../../plugin/skills/rust/catalog/T49-associated-types.md) |
| Lean 4 | Dependent structure field | The source stores an item type and a value of that type. | [Lean 4 T49](../../plugin/skills/lean/catalog/T49-associated-types.md) |
| TypeScript | Indexed access type | Projecting a field from the concrete source preserves its result type. | [TypeScript T49](../../plugin/skills/typescript/catalog/T49-associated-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Source:
  type Item
  def read: Item
def first(s: Source): s.Item = s.read
object Counts extends Source:
  type Item = Int
  def read = 3
val n: Int = first(Counts)
```

### Python

```python
from typing import Protocol

class Source[A](Protocol):
    def read(self) -> A: ...

def first[A](s: Source[A]) -> A:
    return s.read()
```

### Rust

```rust
trait Source { type Item; fn read(&self) -> Self::Item; }
struct Counts;
impl Source for Counts { type Item = u32; fn read(&self) -> u32 { 3 } }
fn first<S: Source>(s: &S) -> S::Item { s.read() }
let n: u32 = first(&Counts);
let bad: String = first(&Counts); // error[E0308]
```

### Lean 4

```lean
structure Source where
  Item : Type
  value : Item
def first (s : Source) : s.Item := s.value
def counts : Source := ⟨Nat, 3⟩
example : first counts = (3 : Nat) := rfl
```

### TypeScript

```typescript
type Item<S extends { value: unknown }> = S["value"];
function first<S extends { value: unknown }>(s: S): Item<S> { return s.value; }
const n: number = first({ value: 3 });
```

</details>

[Type System Notation](README.md)
