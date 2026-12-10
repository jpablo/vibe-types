# T30 · Proof automation

**Proof automation** searches for or constructs a proof for a stated goal. A **tactic** operates on that goal and the assumptions in scope. The resulting term must pass the proof check.

## Produce and check a proof

```text
G is a well-formed proposition in Γ
the tactic produces term p for goal G under Γ
the kernel verifies Γ ⊢ p : G
──────────────────────────────────────────────────────────  Close a goal
p proves G under Γ
```

A declaration that abstracts over its inputs and assumptions applies to every admitted input. A tactic can fail on a false goal or leave a true goal unsolved. A runtime assertion checks the values in one execution.

## Example of preserving an ordering

Suppose two counts are in increasing order and both increase by one. We want the order to hold after the increase. With `h : a ≤ b` in scope, Lean's `omega` proves `a + 1 ≤ b + 1` for natural numbers. Without `h`, the goal can fail, as it does for `a = 1` and `b = 0`. The other examples check the assumption and evaluate the assertion during a call.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Runtime assertion | `BigInt` avoids fixed-width overflow. `assert` tests the supplied values when called. | [Scala 3 T20](../../plugin/skills/scala3/catalog/T20-equality-safety.md) |
| Python | Runtime assertion | The annotation admits integers. The comparison runs on each call with the premise satisfied. | [Python T20](../../plugin/skills/python/catalog/T20-equality-safety.md) |
| Rust | Runtime assertion | Widening from `u16` to `u32` leaves room for the increment. | [Rust T20](../../plugin/skills/rust/catalog/T20-equality-safety.md) |
| Lean 4 | Arithmetic tactic | `omega` proves the implication for arbitrary natural numbers. The stronger claim without a supporting hypothesis fails. | [Lean 4 T30](../../plugin/skills/lean/catalog/T30-proof-automation.md) |
| TypeScript | Runtime test | The `bigint` comparison and the error branch are executable code. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def check(a: BigInt, b: BigInt): Unit =
  if a <= b then assert(a + 1 <= b + 1)
```

### Python

```python
def check(a: int, b: int) -> None:
    if a <= b:
        assert a + 1 <= b + 1
```

### Rust

```rust
fn check(a: u16, b: u16) {
    if a <= b { assert!(u32::from(a) + 1 <= u32::from(b) + 1); }
}
```

### Lean 4

```lean
import Std.Tactic
example (a b : Nat) (h : a ≤ b) : a + 1 ≤ b + 1 := by
  omega

example (a b : Nat) : a + 1 ≤ b + 1 := by
  omega -- error: omega could not prove

example (a : Nat) : a + 1 ≤ a := by
  omega -- error: omega could not prove
```

### TypeScript

```typescript
function check(a: bigint, b: bigint): void {
  if (a <= b && !(a + 1n <= b + 1n)) throw new Error("order");
}
```

</details>

## Origins and further reading

Michael Gordon, Robin Milner, and Christopher Wadsworth described Edinburgh LCF in 1979. A tactic used ML to turn a goal into subgoals and specify how their proofs combine. The trusted core controlled construction of theorem values, so tactic code had to produce results through the rules of the logic. [Edinburgh LCF](https://link.springer.com/book/10.1007/3-540-09724-4) · [Paulson's account of tactical theorem proving](https://www.cl.cam.ac.uk/~lp15/MLbook/PDF/chapter10.pdf)

In 2021, Leonardo de Moura and Sebastian Ullrich described Lean 4's extensible tactic system. A tactic can construct a proof term, and the kernel checks the resulting term. Automation therefore supplies evidence for the same judgment a hand-written term would have to satisfy. [The Lean 4 Theorem Prover and Programming Language](https://lean-lang.org/papers/lean4.pdf)

[Type System Notation](README.md)
