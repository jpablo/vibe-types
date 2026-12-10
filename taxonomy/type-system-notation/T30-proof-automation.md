# T30 · Proof automation

Assume that one natural number is at most another. Adding one to both should preserve the ordering. A proof-producing tactic can discharge this whole obligation. An assertion checks a particular execution.

```text
a b : Nat       h : a ≤ b       tactic(goal, h) produces p
─────────────────────────────────────────────────────────────
accept the declaration if the kernel checks p : a + 1 ≤ b + 1
```

The goal is the proposition below the assumptions. The kernel checks the proof term produced by automation. In the other examples, an assertion remains an instruction to evaluate when the function runs.

## Who checks a claim over all admitted inputs?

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

[Type System Notation](README.md)
