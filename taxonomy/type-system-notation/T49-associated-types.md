# T49 · Associated types

An **associated type** is a type member of an interface. A selected implementation fixes its value. A generic signature can refer to that choice before it knows which implementation a caller will use.

## Check the implementation

```text
C declares an associated type Item and read with result Item
the selected implementation for S chooses Item = A
A meets the bounds on Item
the implementation of read returns A
──────────────────────────────────────────────────────────  Implementation
S implements C with Item = A
```

## Project an associated type

```text
Γ ⊢ s : S
the selected C implementation exposes read with result Item(S)
that implementation establishes Item(S) = A
──────────────────────────────────────────────────────────  Projection through a call
Γ ⊢ read(s) : A
```

The projection refers to the type chosen by the implementation. A language can also relate a result to a type member on a particular value. See [T53](T53-path-dependent-types.md).

## Example of reading an item from a source

Suppose a generic reader asks a source for its next item. Some sources produce counts and others could produce text. For the count source, the Rust implementation fixes `Item = u32` and its method must return that type. An implementation that returns `String` fails, as does a client that expects a string from the count source. Scala and Lean project a type from a particular source value. The Python example carries the item type as a protocol parameter. TypeScript projects the type of a property.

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

struct Wrong;
impl Source for Wrong {
    type Item = u32;
    fn read(&self) -> String { String::new() } // error[E0053]
}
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

## Origins and further reading

Ronald Garcia and colleagues identified associated types as a feature for generic programming in a 2003 comparison of several languages, including C++. A generic description of an iterator, for example, can refer to its element type. In 2005, Manuel Chakravarty, Gabriele Keller, and Simon Peyton Jones proposed associated type synonyms in Haskell class instances. [A Comparative Study of Language Support for Generic Programming](https://www.cs.tufts.edu/~nr/cs257/archive/ronald-garcia/comparing_generic_programming03.pdf) · [Associated Type Synonyms](https://www.microsoft.com/en-us/research/wp-content/uploads/2005/01/at-syns.pdf)

Rust RFC 195 proposed associated items on traits in 2014. An implementation can fix an associated type and the trait can refer to it in method signatures. This is how the example ties the type of an item to the source that produces it. [Rust RFC 195: Associated items](https://rust-lang.github.io/rfcs/0195-associated-items.html)

[Type System Notation](README.md)
