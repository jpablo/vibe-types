# T27 · Phantom parameters and erasure

Attach a unit to a numeric quantity. The tag appears in the parameter type even when the representation stores only a number. Erasure and representation depend on the language.

```text
Bytes ≠ Seconds       Γ ⊢ x : Quantity[Bytes]
──────────────────────────────────────────────────────────────────────
x is inadmissible at Quantity[Seconds] when the tags are distinguished
```

The check uses the unit parameter. A phantom parameter need not store an instance of the unit. With structural types the tag must affect the visible type relation or the two applications can become interchangeable.

## Can a unit tag prevent a mix-up without a stored tag?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Phantom type parameter | Distinct marker traits distinguish two applications of the same class. | [Scala 3 T27](../../plugin/skills/scala3/catalog/T27-erased-phantom.md) |
| Python | Generic wrapper | A typed signature distinguishes the tags while the instance stores its numeric value. | [Python T27](../../plugin/skills/python/catalog/T27-erased-phantom.md) |
| Rust | `PhantomData<U>` | The marker occupies zero bytes and lets the compiler distinguish the unit types. | [Rust T27](../../plugin/skills/rust/catalog/T27-erased-phantom.md) |
| Lean 4 | Type parameter | The structure has one data field. Distinct tag types give different quantity types. | [Lean 4 T27](../../plugin/skills/lean/catalog/T27-erased-phantom.md) |
| TypeScript | Type-only field | The declared field connects the generic parameter to structural comparison and emits no field. | [TypeScript T27](../../plugin/skills/typescript/catalog/T27-erased-phantom.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
sealed trait Bytes
sealed trait Seconds
case class Quantity[U](n: Int)
def time(x: Quantity[Seconds]): Int = x.n
val bad = time(Quantity[Bytes](3)) // error[E007]
```

### Python

```python
class Bytes: pass
class Seconds: pass

class Quantity[U]:
    def __init__(self, n: int) -> None:
        self.n = n

def time(x: Quantity[Seconds]) -> int:
    return x.n

time(Quantity[Bytes](3))  # error[reportArgumentType]
```

### Rust

```rust
use std::marker::PhantomData;
struct Bytes;
struct Seconds;
struct Quantity<U>(u32, PhantomData<U>);
fn time(x: Quantity<Seconds>) -> u32 { x.0 }
let _bad = time(Quantity::<Bytes>(3, PhantomData)); // error[E0308]
```

### Lean 4

```lean
structure Quantity (unit : Type) where
  value : Nat
def time (x : Quantity Bool) := x.value
def bad (x : Quantity Nat) := time x -- error: application type mismatch
```

### TypeScript

```typescript
class Quantity<U> {
  declare private readonly unit: U;
  constructor(readonly n: number) {}
}
function time(x: Quantity<"seconds">): number { return x.n; }
time(new Quantity<"bytes">(3)); // error[TS2345]
```

</details>

[Type System Notation](README.md)
