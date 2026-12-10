# T18 · Conversions and coercions

A function expects a length wrapper. Start with an integer and compare an explicit construction with a conversion that the language can insert.

```text
Γ ⊢ n : Int       convert : Int → Length
─────────────────────────────────────────────────
Γ ⊢ use(convert(n)) : R     when use : Length → R
```

The explicit conversion is an ordinary call. An implicit coercion also requires a language rule that selects it in this context. Sharing a numeric representation alone supplies no such rule.

## Does the call insert a conversion?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Conversion` instance | With implicit conversions enabled, the expected type triggers the in-scope conversion. | [Scala 3 T18](../../plugin/skills/scala3/catalog/T18-conversions-coercions.md) |
| Python | Dataclass constructor | The caller constructs the length explicitly. Pyright rejects a bare integer. | [Python T18](../../plugin/skills/python/catalog/T18-conversions-coercions.md) |
| Rust | `From` implementation | The caller requests `.into()`. A bare `u32` fails the parameter check. | [Rust T18](../../plugin/skills/rust/catalog/T18-conversions-coercions.md) |
| Lean 4 | `Coe` instance | The expected `Length` type lets the elaborator insert the coercion. | [Lean 4 T18](../../plugin/skills/lean/catalog/T18-conversions-coercions.md) |
| TypeScript | Explicit construction | Wrapping the number gives the required object shape. | [TypeScript T18](../../plugin/skills/typescript/catalog/T18-conversions-coercions.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.language.implicitConversions
case class Length(value: Int)
given Conversion[Int, Length] = n => Length(n)
def use(x: Length): Int = x.value
val result = use(3)
```

### Python

```python
from dataclasses import dataclass

@dataclass
class Length:
    value: int

def use(x: Length) -> int:
    return x.value

use(Length(3))
use(3)  # error[reportArgumentType]
```

### Rust

```rust
struct Length(u32);
impl From<u32> for Length {
    fn from(n: u32) -> Self { Length(n) }
}
fn use_length(_: Length) {}
use_length(3u32.into());
use_length(3u32); // error[E0308]
```

### Lean 4

```lean
structure Length where
  value : Nat
instance : Coe Nat Length where coe := Length.mk
def useLength (x : Length) := x.value
def fromNat (n : Nat) := useLength n
```

### TypeScript

```typescript
type Length = { value: number };
function use(x: Length): number { return x.value; }
use({ value: 3 });
use(3); // error[TS2345]
```

</details>

[Type System Notation](README.md)
