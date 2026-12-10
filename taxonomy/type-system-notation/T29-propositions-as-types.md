# T29 · Propositions as types

In a system with **propositions as types**, a proposition is a type and a term of that type is a proof. Equality can supply evidence for replacing one value with another in a proposition.

## Construct equality evidence

```text
Γ ⊢ x : A
──────────────────────────────────────────────────────────  Reflexivity
Γ ⊢ refl : x = x
```

Reflexivity also works when the two endpoints are equal under the checker’s rules for definitional equality.

## Use equality evidence

Let `P` be a family of propositions indexed by values of type `A`.

```text
Γ ⊢ x : A     Γ ⊢ y : A
Γ ⊢ h : x = y
Γ ⊢ p : P(x)
──────────────────────────────────────────────────────────  Equality elimination
Γ ⊢ transport(h, p) : P(y)
```

Transport supplies a proof of the same property with the new index. A Boolean test supplies a result that can guide a branch. Its type alone does not prove an equality.

## Example of transferring a fact about a number

Suppose one part of a program knows that a count of three is positive. Another part refers to the same count by a variable. If `h : 3 = y`, the proof of `3 > 0` can give a proof of `y > 0`. The Lean example also rejects reflexivity for `1 = 2`. Scala's `A =:= B` works at the level of types and permits converting an `A` value to an equal type `B`. The other examples use comparisons to choose a branch or return a Boolean.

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
val unequal: Int = convert[String, Int]("ok") // error[E172]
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

example (y : Nat) (h : 3 = y) : y > 0 :=
  transportFact (fun n => n > 0) 3 y h (by decide)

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

## Origins and further reading

Haskell Curry's 1934 work on combinatory logic gave an early correspondence between types and formulas. William Howard connected derivations in intuitionistic logic with typed terms in notes circulated in 1969 and published in 1980. Under the correspondence, an implication is a function type and a proof is a term of the corresponding type. [Functionality in Combinatory Logic](https://pmc.ncbi.nlm.nih.gov/articles/PMC1076489/) · [The Formulae-as-Types Notion of Construction](https://www.cs.cmu.edu/~crary/819-f09/Howard80.pdf)

Nicolaas de Bruijn described Automath in 1970 as a language for checking formal mathematics. Modern systems such as Lean also check proofs as terms. In the equality example, the checked term certifies the equation and gives the caller permission to rewrite with it. [The Mathematical Language Automath](https://pure.tue.nl/ws/portalfiles/portal/1988576/597597.pdf) · [The Lean 4 Theorem Prover and Programming Language](https://lean-lang.org/papers/lean4.pdf)

[Type System Notation](README.md)
