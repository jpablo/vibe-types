# T20 · Equality constraints

An expression compares a user ID with an order ID. The language may require evidence for the operand pair, report disjoint types, or allow a general equality operation.

```text
Γ ⊢ x : A       Γ ⊢ y : B       comparable(A, B)
────────────────────────────────────────────────
Γ ⊢ equal(x, y) : Bool
```

`comparable` names the language's admission rule for the chosen equality operator. A comparison that type-checks can still be false. A method that accepts arbitrary objects supplies little evidence about domain meaning.

## Can the two operands be compared?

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
let bad = UserId(1) == OrderId(1); // error[E0308]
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

[Type System Notation](README.md)
