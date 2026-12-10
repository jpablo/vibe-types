# T16 · Compile-time computation

Compute three from one and two. The question is whether the compiler can use the result in a type or constant position.

```text
evalStatic(1 + 2) = 3
─────────────────────────
Vec[A, 1 + 2] ≡ Vec[A, 3]
```

`evalStatic` is evaluation in the phase that checks the declaration. A type-level calculation or an allowed constant expression can supply the index. A normal function with a broad result annotation provides a different guarantee.

## Can a computed value appear where a constant is required?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Compile-time integer operation | The type checker reduces the sum of two literal types to `3`. | [Scala 3 T16](../../plugin/skills/scala3/catalog/T16-compile-time-ops.md) |
| Python | Ordinary function result | The annotation `int` gives Pyright insufficient evidence for the literal result. | [Python T52](../../plugin/skills/python/catalog/T52-literal-types.md) |
| Rust | `const fn` | A constant call supplies an array length. | [Rust T16](../../plugin/skills/rust/catalog/T16-compile-time-ops.md) |
| Lean 4 | Definitional reduction | The kernel accepts the two vector types as definitionally equal. | [Lean 4 T16](../../plugin/skills/lean/catalog/T16-compile-time-ops.md) |
| TypeScript | Tuple calculation | A type-level tuple length reduces to `3`. Ordinary numeric addition has type `number`. | [TypeScript T41](../../plugin/skills/typescript/catalog/T41-match-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.compiletime.ops.int.+
val three: 1 + 2 = 3
```

### Python

```python
from typing import Literal

def add_one(n: int) -> int:
    return n + 1

three: Literal[3] = add_one(2)  # error[reportAssignmentType]
```

### Rust

```rust
const fn add_one(n: usize) -> usize { n + 1 }
const BYTES: [u8; add_one(2)] = [0; 3];
```

### Lean 4

```lean
def keep (v : Vector Nat (1 + 2)) : Vector Nat 3 := v
example : 1 + 2 = (3 : Nat) := rfl
```

### TypeScript

```typescript
type Three = [0, ...[0, 0]]["length"];
const fromType: Three = 3;
const fromValue: Three = 1 + 2; // error[TS2322]
```

</details>

[Type System Notation](README.md)
