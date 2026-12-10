# T26 · Refinement types and validated values

A **refinement type** restricts a base type to values that satisfy a predicate. Write `{x : A | P(x)}` for values of type `A` that satisfy `P`. A proof-carrying representation pairs the value with evidence for that predicate.

## Construct and use a refinement

```text
Γ ⊢ a : A
Γ ⊢ p : P(a)
──────────────────────────────────────────────────────────  Refinement introduction
Γ ⊢ ⟨a, p⟩ : {x : A | P(x)}

Γ ⊢ v : {x : A | P(x)}
──────────────────────────────────────────────────────────  Refinement elimination
Γ ⊢ v.value : A     Γ ⊢ v.evidence : P(v.value)
```

A factory can also test the predicate during execution and return a restricted wrapper on success. Every construction path and supported update must preserve the condition. Metadata can describe an intended condition for a separate tool to check.

## Example of requiring a positive count

Suppose a function needs a count greater than zero. Let `Positive` denote `{n : Nat | n > 0}`. A proof for `3 > 0` admits `3`. The proof for zero fails. Rust's checked wrapper returns no value for zero, and the TypeScript factory tests the predicate before asserting the brand. Python's `Annotated` stores the condition as metadata in this example, so Pyright accepts zero.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Opaque type and factory | Clients receive a `Positive` through the branch that checks the value. | [Scala 3 T26](../../plugin/skills/scala3/catalog/T26-refinement-types.md) |
| Python | `Annotated` metadata | Pyright accepts zero. The metadata alone supplies no validation. | [Python T26](../../plugin/skills/python/catalog/T26-refinement-types.md) |
| Rust | Standard checked wrapper | `NonZeroU32::new` returns `None` for zero. An unsigned nonzero value is positive. | [Rust T26](../../plugin/skills/rust/catalog/T26-refinement-types.md) |
| Lean 4 | Subtype | The constructor requires a proof for its specific value. | [Lean 4 T26](../../plugin/skills/lean/catalog/T26-refinement-types.md) |
| TypeScript | Brand and factory | The factory checks the number before asserting the brand. | [TypeScript T26](../../plugin/skills/typescript/catalog/T26-refinement-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
object Positive:
  opaque type Value = Int
  def from(n: Int): Option[Value] = Option.when(n > 0)(n)
val parsed = Positive.from(3)
```

### Python

```python
from typing import Annotated

type Positive = Annotated[int, "greater than zero"]
zero: Positive = 0
```

### Rust

```rust
use std::num::NonZeroU32;
let zero: Option<NonZeroU32> = NonZeroU32::new(0);
assert!(zero.is_none());
let three = NonZeroU32::new(3).unwrap();
assert_eq!(three.get(), 3);
```

### Lean 4

```lean
abbrev Positive := { n : Nat // n > 0 }
def three : Positive := ⟨3, by decide⟩
example : three.val > 0 := three.property
def zero : Positive := ⟨0, by decide⟩ -- error: decide
```

### TypeScript

```typescript
declare const positive: unique symbol;
type Positive = number & { readonly [positive]: true };
function from(n: number): Positive | undefined {
  return n > 0 ? n as Positive : undefined;
}
const zero: Positive = 0; // error[TS2322]
```

</details>

## Origins and further reading

Tim Freeman and Frank Pfenning presented refinement types for ML in 1991. They used refinements of declared data types to describe smaller sets of values. In 2008, Patrick Rondon, Ming Kawaguchi, and Ranjit Jhala used logical predicates in Liquid Types and implemented inference for OCaml. [Refinement Types for ML](https://www.cs.cmu.edu/~fp/papers/pldi91.pdf) · [Liquid Types](https://ranjitjhala.github.io/static/liquid_types.pdf)

Lean's `Subtype` represents a value with a proof that a chosen predicate holds. A caller can recover the value and the proof. This is the form used by the positive-number example. [Lean reference on subtypes](https://lean-lang.org/doc/reference/latest/Basic-Types/Subtypes/)

[Type System Notation](README.md)
