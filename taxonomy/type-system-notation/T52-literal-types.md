# T52 · Literal and singleton types

An operation requires the literal mode “read”. A plain string type includes other strings. A singleton or a dedicated constructor can narrow what callers may pass.

```text
Γ ⊢ mode : {"read"}       {"read"} <: Text
───────────────────────────────────────────────────────────────
readOnly(mode) satisfies a parameter of singleton type {"read"}
```

Braces here denote the type of a single literal value. A marker type can encode a single alternative without making the string itself a type. A value-indexed predicate can require a proof about the actual string.

## Can a parameter admit just one value?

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
```

</details>

[Type System Notation](README.md)
