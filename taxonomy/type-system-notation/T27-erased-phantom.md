# T27 · Phantom parameters and erasure

A **phantom parameter** is a type parameter for which the value stores no instance of the parameter type. It can still affect static compatibility. **Erasure** concerns which information is omitted from the runtime representation.

## Construct a tagged value

Let `Tagged[U]` store a value of type `R`. The constructor chooses `U` without a value of type `U` as an input.

```text
U is an admissible tag type
make[U] constructs Tagged[U] from a value of R
Γ ⊢ r : R
──────────────────────────────────────────────────────────  Phantom tag
Γ ⊢ make[U](r) : Tagged[U]
```

## Check tag compatibility

```text
Γ ⊢ x : Tagged[U]
the parameter requires Tagged[V]
assignment for Tagged requires equal tag arguments
U and V are distinct types
──────────────────────────────────────────────────────────  Reject a tag mismatch
the argument check rejects x
```

Under structural typing, an unused type argument may have no effect on compatibility. A member whose type depends on the tag can make it visible to the checker. Whether that member occupies storage is a separate question.

## Example of units on a number

Suppose a program counts both bytes and seconds. Both values store a number. Give the two quantities the types `Quantity[Bytes]` and `Quantity[Seconds]`. With a checked tag, a byte count fails at a parameter that requires seconds. Rust uses a zero-sized `PhantomData<U>` marker. In TypeScript a declared private field can make the unit affect compatibility without emitting a field. The class without that declaration accepts the mismatched unit.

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
time(new Quantity<"seconds">(3));
time(new Quantity<"bytes">(3)); // error[TS2345]

class Untagged<U> {
  constructor(readonly n: number) {}
}
const mixesUnits: Untagged<"seconds"> = new Untagged<"bytes">(3);
```

</details>

[Type System Notation](README.md)
