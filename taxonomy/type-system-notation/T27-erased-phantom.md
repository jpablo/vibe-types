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

## Require erased evidence

Evidence is a value that lets the checker establish a condition. A function can require evidence as an erased argument. The checker verifies the evidence type at the call. Code generation omits the argument.

```text
f accepts data of type R and erased evidence of type P, and returns A
Γ ⊢ r : R       Γ ⊢ p : P
p satisfies the language's requirements for an erased argument
──────────────────────────────────────────────────────────  Erased argument
Γ ⊢ f(r, p) : A
```

Code that runs cannot read an erased parameter. A checker can require a pure argument so that omitting its evaluation drops no effects.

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

## Erased evidence in Scala 3.10.1

Suppose a program reads counts given in time units. Each quantity stores an integer. Evidence of type `IsDuration[U]` tells the compiler that the unit `U` is valid for this operation. The program supplies `SecondsAreDuration` as evidence for seconds. The generated `readDuration` method takes the quantity alone.

Enable experimental erased definitions with the package-level import shown below or with `-language:experimental.erasedDefinitions`. Scala accepts the reference to `SecondsAreDuration` as a pure argument. The call to `issueEvidence()` has the right type and fails the purity check with `E217`. Returning an erased parameter as an ordinary result also fails. [Erased definitions](https://docs.scala-lang.org/scala3/reference/experimental/erased-defs.html)

<details>
<summary>Compiler examples for erased evidence</summary>

```scala
import scala.language.experimental.erasedDefinitions

sealed trait Seconds
final case class Quantity[U](value: Int)
trait IsDuration[U]
object SecondsAreDuration extends IsDuration[Seconds]

def readDuration[U](q: Quantity[U])(erased evidence: IsDuration[U]): Int =
  q.value

val duration = readDuration(Quantity[Seconds](3))(SecondsAreDuration)
```

```scala
import scala.language.experimental.erasedDefinitions

sealed trait Seconds
final case class Quantity[U](value: Int)
trait IsDuration[U]
object SecondsAreDuration extends IsDuration[Seconds]

def readDuration[U](q: Quantity[U])(erased evidence: IsDuration[U]): Int =
  q.value

def issueEvidence(): IsDuration[Seconds] =
  println("checked")
  SecondsAreDuration

val duration = readDuration(Quantity[Seconds](3))(issueEvidence()) // error[E217]
```

```scala
import scala.language.experimental.erasedDefinitions

trait IsDuration[U]
def leak[U](erased evidence: IsDuration[U]): IsDuration[U] = evidence // error: parameter evidence is declared as `erased`, but is in fact used
```

</details>

## Origins and further reading

In 1999, Daan Leijen and Erik Meijer used phantom types in Haskell/DB to check the structure of database queries from Haskell. A type parameter can carry information about a query without adding data to its representation. In 2006, Matthew Fluet and Riccardo Pucella showed how phantom parameters can encode a subtyping hierarchy in Standard ML. [Domain-Specific Embedded Compilers](https://www.usenix.org/legacy/events/dsl99/full_papers/leijen/leijen_html/) · [Phantom Types and Subtyping](https://www.cambridge.org/core/journals/journal-of-functional-programming/article/phantom-types-and-subtyping/08E1C18BA8C61F0EDF70EFD4051604E5)

Rust RFC 738 proposed `PhantomData` in 2014. It lets the checker account for a type or lifetime that has no stored field value. A phantom marker can also affect variance and other static checks. [Rust RFC 738: Variance](https://rust-lang.github.io/rfcs/0738-variance.html)

[Type System Notation](README.md)
