# T26 · Refinement types and validated values

A client needs a number greater than zero. A refinement carries the predicate in the type. An API can also check the predicate in a factory and restrict construction.

```text
Γ ⊢ n : Nat       Γ ⊢ p : n > 0
───────────────────────────────
Γ ⊢ ⟨n, p⟩ : {x : Nat | x > 0}
```

`p` is evidence for the predicate on this value. A checked wrapper centralizes the test. An annotation consisting only of metadata requires a consumer that interprets that metadata.

## What admits a number to the positive subtype?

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
```

### Lean 4

```lean
abbrev Positive := { n : Nat // n > 0 }
def three : Positive := ⟨3, by decide⟩
example : three.val > 0 := three.property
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

[Type System Notation](README.md)
