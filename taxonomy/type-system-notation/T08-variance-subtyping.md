# T08 · Variance and subtyping

Suppose a cat meets the contract for an animal. A reader that produces a cat can supply an animal. A mutable slot also accepts writes, so this substitution needs a different check.

```text
Cat <: Animal       Reader is covariant
───────────────────────────────────────
Reader[Cat] <: Reader[Animal]
```

`S <: T` permits a value of type `S` where `T` is required. Covariance preserves this direction. A function parameter reverses it. Each example tests an output position or its closest language-specific counterpart.

## Can a reader return a more specific value?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Declared covariance | `+A` permits widening the reader. A cell that also accepts writes is invariant in this declaration. | [Scala 3 T08](../../plugin/skills/scala3/catalog/T08-variance-subtyping.md) |
| Python | Inferred variance | Pyright infers covariance for the protocol's result type. | [Python T08](../../plugin/skills/python/catalog/T08-variance-subtyping.md) |
| Rust | Lifetime subtyping | A shared reference to a longer-lived value can supply a shorter borrow. The outlives bound gives the ordering. | [Rust T08](../../plugin/skills/rust/catalog/T08-variance-subtyping.md) |
| Lean 4 | Explicit projection | Mapping the projection over an `Option Cat` constructs an `Option Animal`. | [Lean 4 T18](../../plugin/skills/lean/catalog/T18-conversions-coercions.md) |
| TypeScript | Structural result types | A function returning a larger record can supply one returning just the animal fields. | [TypeScript T08](../../plugin/skills/typescript/catalog/T08-variance-subtyping.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Animal
class Cat extends Animal
trait Reader[+A] { def get: A }
def widen(x: Reader[Cat]): Reader[Animal] = x

trait Cell[A] { def get: A; def put(x: A): Unit }
def bad(x: Cell[Cat]): Cell[Animal] = x // error[E007]
```

### Python

```python
from typing import Protocol

class Animal: pass
class Cat(Animal): pass

class Reader[A](Protocol):
    def get(self) -> A: ...

def widen(x: Reader[Cat]) -> Reader[Animal]:
    return x
```

### Rust

```rust
fn shorten<'long, 'short>(x: &'long str) -> &'short str
where
    'long: 'short,
{
    x
}
```

### Lean 4

```lean
structure Animal where
  name : String
structure Cat extends Animal where
  lives : Nat
def widen (x : Option Cat) : Option Animal :=
  x.map Cat.toAnimal
```

### TypeScript

```typescript
type Animal = { name: string };
type Cat = Animal & { lives: number };
declare const readCat: () => Cat;
const readAnimal: () => Animal = readCat;
```

</details>

[Type System Notation](README.md)
