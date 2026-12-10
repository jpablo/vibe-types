# T28 · Termination checking

A countdown can recurse on the predecessor of a positive number. Compare that call with a call on the same input. The examples check the definitions without running a nonterminating function.

```text
measure(next) < measure(current)       < is well-founded
────────────────────────────────────────────────────────────
the recursive call on next satisfies the decrease obligation
```

A well-founded order has no infinite descending chain. Lean checks structural recursion or a supplied decreasing measure for an ordinary recursive definition. Checking the argument and result types alone permits recursion on an unchanged argument.

## Must a recursive call make progress?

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
def count : Nat → Nat
  | 0 => 0
  | n + 1 => count n
def stuck (n : Nat) : Nat := stuck n -- error: fail to show termination
```

### TypeScript

```typescript
function repeat(n: number): number { return repeat(n); }
```

</details>

[Type System Notation](README.md)
