# T40 · Type lambdas and higher-kinded parameters

A **type lambda** binds a parameter in a type-level expression. Applying the lambda produces a type by substituting the argument for that parameter. A **higher-kinded parameter** can take a type constructor as its argument.

## Form and apply a type lambda

```text
under X : Type, T is a type
──────────────────────────────────────────────────────────  Type lambda
(λ X. T) : Type → Type

F = (λ X. T)
A : Type
──────────────────────────────────────────────────────────  Type lambda application
F(A) ≡ T with A substituted for X
```

## Pass a constructor as an argument

```text
H expects a constructor of kind Type → Type
F has kind Type → Type
──────────────────────────────────────────────────────────  Higher-kinded argument
F meets the constructor requirement for H[F]
```

The argument must itself accept a type. A generic alias can express the specialization even in a language that restricts where a constructor can be passed.

## Example of fixing the error type

Suppose a group of operations reports errors as text and can succeed with different types of values. Fix the error type with `λ A. Result[Text, A]`. The remaining argument selects the success type. Scala's `AtInt` accepts the lambda and applies it at `Int`. A plain `Int` fails as an argument to `AtInt` because it has no type parameter to fill. Python and Rust name the specialization and then apply it to a concrete success type.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Type lambda | `AtInt` applies a unary constructor to `Int`. A fully applied type has the wrong kind. | [Scala 3 T40](../../plugin/skills/scala3/catalog/T40-type-lambdas.md) |
| Python | Generic alias | A named alias specializes the two alternatives. It can be applied at a concrete element type. | [Python T23](../../plugin/skills/python/catalog/T23-type-aliases.md) |
| Rust | Generic alias | `TextResult<T>` fixes the error argument of the standard `Result` type. | [Rust T23](../../plugin/skills/rust/catalog/T23-type-aliases.md) |
| Lean 4 | Type-level function | The lambda is an argument to a function on unary constructors. | [Lean 4 T40](../../plugin/skills/lean/catalog/T40-type-lambdas.md) |
| TypeScript | Generic alias | The alias specializes the shape at a supplied success type. | [TypeScript T23](../../plugin/skills/typescript/catalog/T23-type-aliases.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
type AtInt[F[_]] = F[Int]
type ResultAtInt = AtInt[[A] =>> Either[String, A]]
val good: ResultAtInt = Right(3)
type Bad = AtInt[Int] // error: kind
```

### Python

```python
from typing import Literal

type Result[A] = tuple[Literal["ok"], A] | tuple[Literal["error"], str]
value: Result[int] = ("ok", 3)
```

### Rust

```rust
type TextResult<T> = Result<T, String>;
let result: TextResult<u32> = Ok(3);
let error: TextResult<u32> = Err(String::from("missing"));
let wrong: TextResult<u32> = Err(3); // error[E0308]
```

### Lean 4

```lean
def atNat (F : Type → Type) : Type := F Nat
abbrev TextResult := atNat (fun A => Except String A)
def good : TextResult := .ok 3
```

### TypeScript

```typescript
type Result<A> = { ok: true; value: A } | { ok: false; error: string };
const good: Result<number> = { ok: true, value: 3 };
```

</details>

## Origins and further reading

Jean-Yves Girard's 1972 System Fω includes abstraction and application at the type level. In 1993, Mark P. Jones showed how type constructor classes support higher-order polymorphism in Gofer, a Haskell dialect. An instance of `Functor`, for example, can take a constructor that still needs a type argument. [Girard's 1972 thesis](https://www.cs.cmu.edu/~kw/scans/girard72thesis.pdf) · [A System of Constructor Classes](https://web.cecs.pdx.edu/~mpj/pubs/fpca93.html)

Scala 3 introduced direct syntax for type lambdas in 2021. A programmer can explicitly supply a function from types to types, such as the constructor on this page that fixes the error type and leaves the result type open. [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) · [Scala 3 type lambdas](https://docs.scala-lang.org/scala3/reference/new-types/type-lambdas.html)

[Type System Notation](README.md)
