# T16 · Compile-time computation

**Compile-time computation** evaluates an expression during checking or compilation. When a language allows computation in a type, the evaluator can establish that a computed index is equal to another index.

## Compute an index

Let `evalStatic` describe evaluation permitted in a constant position. Let `F` take a value index of the required type.

```text
the constant-expression rules admit e at the index type of F
evalStatic(e) = k
──────────────────────────────────────────────────────────  Computed index
F[e] ≡ F[k]
```

Here `≡` means equality that the checker uses without an extra conversion or proof. The rule requires both that the expression be admitted in the index position and that the evaluator can establish the value.

## Example of computing an exact size

Suppose a fixed buffer needs one header slot and two data slots. Its size can be written as a calculation if the checker can establish `1 + 2 = 3` at the type. Lean reduces the vector length. Rust accepts an appropriate `const fn` call and rejects the same calculation through an ordinary function in that position. The TypeScript example computes an exact tuple length in a type. A value expression with type `number` fails a check that requires the literal type `3`.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Compile-time integer operation | The type checker reduces the sum of two literal types to `3`. | [Scala 3 T16](../../plugin/skills/scala3/catalog/T16-compile-time-ops.md) |
| Python | Ordinary function result | The annotation `int` gives Pyright insufficient evidence for the literal result. | [Python T52](../../plugin/skills/python/catalog/T52-literal-types.md) |
| Rust | `const fn` | The `const fn` call supplies an array length. The ordinary function call fails in the same position. | [Rust T16](../../plugin/skills/rust/catalog/T16-compile-time-ops.md) |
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

fn runtime_add_one(n: usize) -> usize { n + 1 }
const BAD: [u8; runtime_add_one(2)] = [0; 3]; // error[E0015]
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
