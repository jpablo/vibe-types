# T28 · Termination checking

A **termination check** establishes that evaluation cannot continue indefinitely by recursion. A recursive call can satisfy the check by using a structurally smaller input or by decreasing a well-founded measure.

## Check a decreasing call

Let `m` map an input to a measure in a well-founded order. Such an order has no infinite descending chain.

```text
the current branch has input x
the branch calls the function recursively on y
the branch assumptions establish m(y) < m(x)
< is well-founded on the range of m
──────────────────────────────────────────────────────────  Decrease at a recursive call
the call on y satisfies the termination obligation
```

This method needs the decrease for every recursive call. A base case returns without recursion. Structural checking can establish the decrease from a constructor pattern. If the relation is not evident from the structure, a definition can supply a measure and a proof.

## Example of a countdown

Suppose a function counts down from a natural number to zero. The pattern `n + 1` exposes a smaller input `n` for the next step. The zero branch returns directly. For a definition that subtracts instead, the branch assumption `n ≠ 0` establishes `n - 1 < n`. The Lean examples show both forms and reject a recursive call on the same input.

The other examples define the unchanged recursive call without running it. Scala's `@tailrec` checks whether the call is in tail position and can be compiled as a loop. A call can satisfy that condition and keep using the same input.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Tail-call check | `@tailrec` checks that the recursive call is in tail position. This example can repeat forever. | [Scala 3 T22](../../plugin/skills/scala3/catalog/T22-callable-typing.md) |
| Python | Return annotation | Pyright accepts the recursive call with the same integer argument. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Recursion lint | The function type-checks. The default unconditional-recursion lint can warn about this body. | [Rust T22](../../plugin/skills/rust/catalog/T22-callable-typing.md) |
| Lean 4 | Structural recursion | `count` recurses on a smaller natural number. The unchanged call in `stuck` fails termination checking. | [Lean 4 T28](../../plugin/skills/lean/catalog/T28-termination.md) |
| TypeScript | Declared result | The checker accepts the call on `n` with the declared numeric result. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.annotation.tailrec
@tailrec def repeat(n: Int): Int = repeat(n)
```

### Python

```python
def repeat(n: int) -> int:
    return repeat(n)
```

### Rust

```rust
fn repeat(n: u32) -> u32 { repeat(n) }
```

### Lean 4

```lean
import Std.Tactic

def count : Nat → Nat
  | 0 => 0
  | n + 1 => count n

def countByMeasure (n : Nat) : Nat :=
  if n = 0 then 0 else countByMeasure (n - 1)
termination_by n
decreasing_by omega

#guard countByMeasure 3 == 0
def stuck (n : Nat) : Nat := stuck n -- error: fail to show termination
```

### TypeScript

```typescript
function repeat(n: number): number { return repeat(n); }
```

</details>

## Origins and further reading

Robert Floyd described a way to prove termination in 1967. Repeated steps decrease a quantity in a well-founded order, which rules out an infinite sequence of those steps. The same argument applies to recursive calls when the measures of the calls decrease. [Assigning Meanings to Programs](https://userweb.cs.txstate.edu/~rp31/papers/Floyd.pdf)

Eduardo Giménez studied guarded recursive definitions for the Calculus of Inductive Constructions in a paper published in 1995. The rules justify definitions that recurse on parts of inductive values. Lean 4 supports both structural recursion and explicit well-founded termination arguments, so the checker can use a measure when recursion proceeds on a computed value. [Codifying Guarded Definitions with Recursive Schemes](https://link.springer.com/chapter/10.1007/3-540-60579-7_3) · [Lean reference on recursive definitions](https://lean-lang.org/doc/reference/latest/Definitions/Recursive-Definitions/)

[Type System Notation](README.md)
