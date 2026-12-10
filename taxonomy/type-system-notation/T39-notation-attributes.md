# T39 · Notation, attributes, and compiler directives

A directive can ask a checker to validate an additional condition. A notation declaration can instead change how syntax is expanded. Its expansion still has to type-check.

```text
elaborate(d) succeeds       attribute a requires P(d)
──────────────────────────────────────────────────────
accept d bearing a only if the check for P(d) succeeds
```

`d` is the annotated declaration and `P` is the condition selected by the directive. Read each row with its named condition. A compiler setting may apply to a complete file or project.

## What changes when a declaration carries a directive?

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
```

</details>

[Type System Notation](README.md)
