# T41 · Match types and type-level cases

A **match type** computes a type by selecting a case from its input type. Each case has a pattern and a result expression. The result can refer to variables that the pattern binds.

## Reduce a selected case

```text
type operation F has case P ↦ R
the matching rules select P for input X
matching P with X binds the pattern variables
──────────────────────────────────────────────────────────  Case reduction
F(X) ≡ R with the matched types substituted for the variables
```

With ordered cases, selection can require ruling out earlier patterns. An abstract input can leave the case undecided. A fallback case can give a result when none of the preceding patterns match.

## Example of recovering an element type

Suppose a container operation needs the type of the elements that it returns. Give `Elem` a case `List[A] ↦ A`. For `List[String]`, the case binds `A` to `String`. An arbitrary `X` gives insufficient evidence that `Elem[X]` is `String`. In TypeScript the array pattern binds the element type, has a fallback of `never` for a non-array, and distributes over a union when the checked type is a bare type parameter. The Rust example uses the element type chosen by an implementation. Lean matches on explicit codes.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Match type | With `List[String]` known, the matching case reduces to `String`. | [Scala 3 T41](../../plugin/skills/scala3/catalog/T41-match-types.md) |
| Python | Generic signature | Matching `list[A]` during call inference determines the result type of `head`. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Associated type | The `Vec<T>` implementation supplies `Elem = T`. | [Rust T49](../../plugin/skills/rust/catalog/T49-associated-types.md) |
| Lean 4 | Match on a type code | Cases of a declared index compute the associated result type. | [Lean 4 T41](../../plugin/skills/lean/catalog/T41-match-types.md) |
| TypeScript | Conditional type and `infer` | The array pattern binds its element type and returns it. | [TypeScript T41](../../plugin/skills/typescript/catalog/T41-match-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
type Elem[X] = X match
  case List[a] => a
val value: Elem[List[String]] = "ready"
def assumeString[X](x: Elem[X]): String = x // error[E007]
```

### Python

```python
def head[A](xs: list[A]) -> A:
    return xs[0]

text: str = head(["ready"])
```

### Rust

```rust
trait Container { type Elem; }
impl<T> Container for Vec<T> { type Elem = T; }
let text: <Vec<String> as Container>::Elem = String::from("ready");
```

### Lean 4

```lean
inductive Code where
  | texts
  | counts
def Elem : Code → Type
  | .texts => String
  | .counts => Nat
def text : Elem .texts := "ready"
```

### TypeScript

```typescript
type Elem<X> = X extends readonly (infer A)[] ? A : never;
const text: Elem<string[]> = "ready";
const bad: Elem<string[]> = 3; // error[TS2322]
const choice: Elem<string[] | number[]> = 3;
const notArray: Elem<number> = "ready"; // error[TS2322]
```

</details>

## Origins and further reading

In 2014, Richard Eisenberg, Dimitrios Vytiniotis, Simon Peyton Jones, and Stephanie Weirich presented closed type families for Haskell. Their equations test type patterns in order, so an equation can supply a default when the earlier patterns do not apply. [Closed Type Families with Overlapping Equations](https://simon.peytonjones.org/assets/pdfs/closed-type-families.pdf)

TypeScript 2.8 added conditional types in 2018. A conditional can select a result type using an assignability test, and `infer` can bind a type from the tested shape. This is how the TypeScript example extracts an element type. [TypeScript 2.8 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-8.html)

In 2022, Olivier Blanvillain, Jonathan Immanuel Brachthäuser, Maxime Kjaer, and Martin Odersky presented the formal design of Scala 3 match types. A match type selects among type-level patterns, with rules that account for subtyping when deciding if a case applies or can be skipped. [Type-Level Programming with Match Types](https://popl22.sigplan.org/details/POPL-2022-popl-research-papers/37/Type-Level-Programming-with-Match-Types)

[Type System Notation](README.md)
