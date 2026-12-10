# T29 · Propositions as types

If two values are equal, a proof can transport a fact from one to the other. A boolean equality test can instead control a runtime branch.

```text
Γ ⊢ h : x = y       Γ ⊢ p : P(x)
────────────────────────────────
Γ ⊢ transport(h, p) : P(y)
```

`P` is a family of propositions indexed by a value. `transport` substitutes equals. Some languages provide evidence for equality of types. An ordinary boolean carries a truth value and a static checker need not replay a mathematical proof from it.

## What can a caller do with evidence of equality?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Type equality evidence | `A =:= B` transports a value of type `A` to `B`. The witness refers to types. | [Scala 3 T58](../../plugin/skills/scala3/catalog/T58-witness-evidence.md) |
| Python | Boolean result | The signature accepts a boolean of either value. It cannot require a proof of a particular equality. | [Python T20](../../plugin/skills/python/catalog/T20-equality-safety.md) |
| Rust | Boolean comparison | `PartialEq` returns `bool`. Either branch supplies a label. | [Rust T20](../../plugin/skills/rust/catalog/T20-equality-safety.md) |
| Lean 4 | Equality proposition | Rewriting with `h` changes the proof index. Reflexivity cannot prove equality of distinct natural numbers. | [Lean 4 T29](../../plugin/skills/lean/catalog/T29-propositions-as-types.md) |
| TypeScript | Control-flow refinement | The equality test permits a literal type in its true branch. The function returns an ordinary boolean. | [TypeScript T14](../../plugin/skills/typescript/catalog/T14-type-narrowing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def convert[A, B](x: A)(using eq: A =:= B): B = eq(x)
val same: String = convert[String, String]("ok")
```

### Python

```python
def label(equal: bool) -> str:
    return "same" if equal else "different"

answer = label(2 == 2)
```

### Rust

```rust
fn label<T: PartialEq>(x: T, y: T) -> &'static str {
    if x == y { "same" } else { "different" }
}
```

### Lean 4

```lean
def transportFact (P : Nat → Prop) (x y : Nat)
    (h : x = y) (p : P x) : P y := h ▸ p

example : (1 : Nat) = 2 := rfl -- error: type mismatch
```

### TypeScript

```typescript
function isReady(x: "ready" | "busy"): boolean {
  if (x === "ready") {
    const ready: "ready" = x;
    return true;
  }
  return false;
}
```

</details>

[Type System Notation](README.md)
