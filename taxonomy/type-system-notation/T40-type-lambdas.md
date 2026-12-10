# T40 · Type lambdas and higher-kinded parameters

Fix the error type of a two-argument result constructor to text. The remaining input is the success type. A higher-kinded parameter can accept that unary constructor.

```text
F = λ A. Result[Text, A]       T : Type
───────────────────────────────────────
F(T) ≡ Result[Text, T]
```

`λ A` binds a type parameter and leaves a constructor that takes one type. Naming a unary alias can express the specialization even when a language cannot pass that alias as a general higher-kinded argument.

## Can a caller pass a partially applied type constructor?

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

[Type System Notation](README.md)
