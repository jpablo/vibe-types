# T52 · Literal and singleton types

A **singleton type** has exactly one possible value. A **literal type** can name that value in a type annotation. The checker can preserve the singleton type of an expression or widen it to a more general type.

## Check and widen a literal

Write `Lit[ℓ]` for the singleton type of literal `ℓ`.

```text
the expression is the literal ℓ
the checker retains the singleton type at this occurrence
──────────────────────────────────────────────────────────  Literal typing
Γ ⊢ ℓ : Lit[ℓ]

Γ ⊢ x : Lit[ℓ]
Lit[ℓ] <: A
──────────────────────────────────────────────────────────  Widening
Γ may use x at A
```

A value known only at the wider type needs additional evidence to satisfy the singleton type. Alternative encodings can require a marker constructor or a proof that the supplied value equals the literal.

## Example of a read-only mode

Suppose an operation takes a mode and accepts only the read mode. Give its parameter type `Lit["read"]`. The literal `"read"` passes and `"write"` fails. A mutable TypeScript variable can widen to `string` even if its initializer is `"read"`. The constant in the example retains the literal type. Rust instead takes a `Read` marker, and Lean checks a proof that the input string equals `"read"`.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Literal type | The `"write"` literal fails to satisfy the required `"read"` type. | [Scala 3 T52](../../plugin/skills/scala3/catalog/T52-literal-types.md) |
| Python | `Literal` | Pyright rejects the other literal at the call. | [Python T52](../../plugin/skills/python/catalog/T52-literal-types.md) |
| Rust | Unit struct | The API requires the marker `Read`. A raw string is a different type. | [Rust T52](../../plugin/skills/rust/catalog/T52-literal-types.md) |
| Lean 4 | Subtype with equality | The value is a string with a proof that it equals the required literal. | [Lean 4 T52](../../plugin/skills/lean/catalog/T52-literal-types.md) |
| TypeScript | String literal type | A parameter can require the literal directly. | [TypeScript T52](../../plugin/skills/typescript/catalog/T52-literal-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def readOnly(mode: "read"): Unit = ()
val good = readOnly("read")
val bad = readOnly("write") // error[E007]
```

### Python

```python
from typing import Literal

def read_only(mode: Literal["read"]) -> None:
    pass

read_only("read")
read_only("write")  # error[reportArgumentType]
```

### Rust

```rust
struct Read;
fn read_only(_: Read) {}
read_only(Read);
read_only("read"); // error[E0308]
```

### Lean 4

```lean
abbrev ReadMode := { s : String // s = "read" }
def readOnly (_ : ReadMode) : Unit := ()
def good := readOnly ⟨"read", rfl⟩
```

### TypeScript

```typescript
function readOnly(mode: "read"): void {}
readOnly("read");
readOnly("write"); // error[TS2345]
const fixed = "read";
readOnly(fixed);
let widened = "read";
readOnly(widened); // error[TS2345]
```

</details>

## Origins and further reading

TypeScript 1.8 added string literal types in 2016. A function's parameter type could then name the exact strings that the function accepts. Scala 2.13 added literal types through SIP-23 in 2019, extending Scala's singleton type syntax to literal values. [TypeScript 1.8 release announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-1-8-2/) · [SIP-23: Literal-based singleton types](https://docs.scala-lang.org/sips/42.type.html) · [Scala 2.13 release announcement](https://www.scala-lang.org/news/2.13.0/)

In 2019, Python 3.8 added `Literal` through a proposal by Michael Lee, Ivan Levkivskyi, and Jukka Lehtosalo. The checker can use a value in a type annotation, such as the one that restricts the mode on this page. [PEP 586: Literal Types](https://peps.python.org/pep-0586/)

[Type System Notation](README.md)
