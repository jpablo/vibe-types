# T39 · Notation, attributes, and compiler directives

**Notation** gives source text a meaning through syntax expansion. An **attribute** marks a declaration and can require the checker to enforce a property. A **compiler option** can change a rule over a larger scope, such as a file or project.

## Expand notation

```text
the current scope defines notation n
expand(n) yields expression e
Γ ⊢ e : A
──────────────────────────────────────────────────────────  Notation
Γ ⊢ n : A
```

## Check a marked declaration

```text
declaration d has attribute a
a requires property P of d or its uses
the checker establishes P at the applicable use or declaration
──────────────────────────────────────────────────────────  Attribute check
the annotated declaration or use passes this check
```

An option sets the rules that apply to every declaration or expression within its scope. See [T43](T43-experimental-preview.md) for checks on the compiler environment.

## Example of notation and compiler instructions

Suppose a program needs a short expression for doubling a natural number. Lean's local notation `twiceNat(3)` expands to addition with `3` in both positions. The ordinary addition types apply after expansion.

If a wrapper must share a field's representation, Rust's `repr(transparent)` checks the representation conditions. The single-field wrapper passes and the pair of two `u32` fields fails. A compiler option can instead affect how the checker handles a possibly empty array. With TypeScript's `noUncheckedIndexedAccess`, the function that reads the first string needs a fallback when no element is present.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `@tailrec` | The compiler verifies that the recursive call is in tail position. | [Scala 3 T39](../../plugin/skills/scala3/catalog/T39-notation-attributes.md) |
| Python | `@final` | Pyright reports a subclass of a class declared final. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | Representation attribute | `repr(transparent)` rejects a wrapper containing two nonzero-sized data fields. | [Rust T03](../../plugin/skills/rust/catalog/T03-newtypes-opaque.md) |
| Lean 4 | Local notation | The notation expands to a natural-number addition, checked by the ordinary rules. | [Lean 4 T39](../../plugin/skills/lean/catalog/T39-notation-attributes.md) |
| TypeScript | Compiler option | With the project's `noUncheckedIndexedAccess`, array lookup may return `undefined`. | [TypeScript T13](../../plugin/skills/typescript/catalog/T13-null-safety.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.annotation.tailrec
@tailrec def count(n: Int, acc: Int): Int =
  if n <= 0 then acc else count(n - 1, acc + 1)
```

### Python

```python
from typing import final

@final
class Token: pass

class Child(Token):  # error[reportGeneralTypeIssues]
    pass
```

### Rust

```rust
#[repr(transparent)]
struct Id(u32);

#[repr(transparent)]
struct Pair(u32, u32); // error[E0690]
```

### Lean 4

```lean
local notation "twiceNat(" n ")" => Nat.add n n
example : twiceNat(3) = 6 := rfl
```

### TypeScript

```typescript
function head(xs: string[]): string {
  return xs[0]; // error[TS2322]
}
function headOr(xs: string[], fallback: string): string {
  return xs[0] ?? fallback;
}
```

</details>

[Type System Notation](README.md)
