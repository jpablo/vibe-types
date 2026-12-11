# T20 · Equality constraints

An **equality constraint** limits which operand types can be compared. The operator can require an implementation for an ordered pair of types. Some checkers instead admit a general operator and report pairs whose types cannot overlap.

## Check an equality operation

```text
Γ ⊢ x : A
Γ ⊢ y : B
operator resolution provides equality evidence for (A, B)
──────────────────────────────────────────────────────────  Admitted comparison
Γ ⊢ x == y : Bool
```

An implementation for `(A, A)` supplies the same-type comparison. Comparing `(A, B)` requires evidence for that pair when the language supports such implementations. The result of evaluating the operator is a Boolean. An equality proposition has separate proof rules. See [T29](T29-propositions-as-types.md).

## Check a pattern

A pattern can identify a constructor of a sum. The checker checks the constructor against the input type and checks each field pattern against the declared type of that field.

```text
Γ ⊢ x : D
K is a constructor of D
each field pattern is valid for its field type
──────────────────────────────────────────────────────────  Admit a constructor pattern
K(patterns) can be used to match x
```

A pattern that names an ordinary value can have a separate rule that requires equality evidence. An exhaustiveness check considers all possible input values. [T01 · Algebraic data types](T01-algebraic-data-types.md)

## Example of comparing identifiers

Suppose a service compares identifiers to see whether two records refer to the same user. It also stores order identifiers. A comparison of two `UserId` values has an implementation in the examples. The comparison with `OrderId` fails in Scala, Rust, and Lean. Rust supplies a separate implementation for comparison with a legacy user ID, so that operand pair passes. Python admits the call through its general `object` parameters. TypeScript reports the comparison of disjoint string literals.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Strict equality | Two separately derived `CanEqual` instances permit same-type equality. The cross-type comparison fails. | [Scala 3 T20](../../plugin/skills/scala3/catalog/T20-equality-safety.md) |
| Python | General equality operation | A function taking two `object` parameters can compare them even when callers pass different types. | [Python T20](../../plugin/skills/python/catalog/T20-equality-safety.md) |
| Rust | `PartialEq<Rhs>` | Deriving equality for `UserId` supplies the same-type implementation. The other operand fails. | [Rust T20](../../plugin/skills/rust/catalog/T20-equality-safety.md) |
| Lean 4 | Boolean equality | `BEq` for `UserId` expects another `UserId`. | [Lean 4 T20](../../plugin/skills/lean/catalog/T20-equality-safety.md) |
| TypeScript | Overlap check | The compiler reports that the two distinct string literals have no overlap. | [TypeScript T52](../../plugin/skills/typescript/catalog/T52-literal-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.language.strictEquality
case class UserId(n: Int) derives CanEqual
case class OrderId(n: Int) derives CanEqual
val good = UserId(1) == UserId(1)
val bad = UserId(1) == OrderId(1) // error[E172]
```

### Python

```python
def equal(left: object, right: object) -> bool:
    return left == right

mixed = equal("1", 1)
```

### Rust

```rust
#[derive(PartialEq)]
struct UserId(u32);
struct OrderId(u32);
let good = UserId(1) == UserId(1);
let bad = UserId(1) == OrderId(1); // error[E0277]

struct LegacyUserId(u32);
impl PartialEq<LegacyUserId> for UserId {
    fn eq(&self, other: &LegacyUserId) -> bool { self.0 == other.0 }
}
let compatible = UserId(1) == LegacyUserId(1);
```

### Lean 4

```lean
structure UserId where
  n : Nat
  deriving BEq
structure OrderId where
  n : Nat
def good (x : UserId) := x == x
def bad (x : UserId) (y : OrderId) := BEq.beq x y -- error: application type mismatch
```

### TypeScript

```typescript
function same(left: "user", right: "order"): boolean {
  return left === right; // error[TS2367]
}
```

</details>

## Enum patterns in Scala 3.10.1

Suppose a file can be in read mode or write mode. A function can choose a label by matching the two cases of `Mode`. With `strictEquality` enabled, Scala accepts a parameterless enum case when the selector type is the enum type or a supertype. Such a pattern needs no `CanEqual` instance. This rule became standard in Scala 3.10. Enable strict equality through the import shown below or with `-language:strictEquality`. The old `-language:experimental.strictEqualityPatternMatching` option produces a deprecation warning. [SIP-67](https://docs.scala-lang.org/sips/67.html) · [Scala 3.10 release](https://www.scala-lang.org/news/3.10/)

The second block compares a `Mode` with `Mode.Read` using `==` and matches it against an ordinary value declared as `Mode`. Both uses still require `CanEqual` and fail with `E172`. [Multiversal equality](https://docs.scala-lang.org/scala3/reference/contextual/multiversal-equality.html)

<details>
<summary>Compiler examples for enum patterns and equality</summary>

```scala
import scala.language.strictEquality
enum Mode:
  case Read, Write

def label(mode: Mode): String = mode match
  case Mode.Read => "read"
  case Mode.Write => "write"
```

```scala
import scala.language.strictEquality
enum Mode:
  case Read, Write

def isRead(mode: Mode): Boolean = mode == Mode.Read // error[E172]

val defaultMode: Mode = Mode.Read
def isDefault(mode: Mode): Boolean = mode match
  case `defaultMode` => true // error[E172]
  case _ => false
```

</details>

## Origins and further reading

Standard ML restricts polymorphic equality to types that admit equality. Robin Milner, Mads Tofte, and Robert Harper specified equality type variables in the 1990 definition. Philip Wadler and Stephen Blott's 1989 type class paper cites this design and generalizes it to other overloaded operations. Haskell's `Eq` is a class of types with equality operations. [The Definition of Standard ML](https://smlfamily.github.io/sml90-defn.pdf) · [How to Make Ad-Hoc Polymorphism Less Ad Hoc](https://homepages.inf.ed.ac.uk/wadler/topics/type-classes.html)

Scala 3, released in 2021, checks comparisons using `CanEqual`. Its evidence refers to the pair of operand types. With strict equality enabled, that lets the checker require evidence for the specific comparison. [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) · [Scala 3 multiversal equality](https://docs.scala-lang.org/scala3/reference/contextual/multiversal-equality.html)

[Type System Notation](README.md)
