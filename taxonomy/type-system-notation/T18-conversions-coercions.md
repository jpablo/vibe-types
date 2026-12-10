# T18 · Conversions and coercions

A **conversion** takes a value at one type and produces a value at another. An explicit conversion names the operation in the program. An implicit **coercion** is inserted by the checker at an allowed use site.

## Check an explicit conversion

```text
Γ ⊢ e : A
Γ ⊢ convert : A → B
Γ ⊢ use : B → R
──────────────────────────────────────────────────────────  Explicit conversion
Γ ⊢ use(convert(e)) : R
```

## Insert a coercion

```text
Γ ⊢ e : A
use expects B at this argument and returns R
the call is an allowed coercion site
the language's rules select c : A → B in Γ
──────────────────────────────────────────────────────────  Inserted conversion
Γ ⊢ use(e) : R     the checked call uses c(e)
```

If the supplied type fails the direct argument check, the call also needs an applicable coercion or an explicit conversion.

## Example of passing a length

Suppose a function accepts a length, and a caller has a numeric measurement. The interface represents the measurement with a wrapper type called `Length`. Scala and Lean can insert the declared conversion in the call. Rust's `From<u32>` implementation lets the caller request the wrapper with `.into()`. The bare number fails. Rust separately allows an automatic dereference coercion when a text function that needs `&str` receives an `&String`.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Conversion` instance | With implicit conversions enabled, the expected type triggers the in-scope conversion. | [Scala 3 T18](../../plugin/skills/scala3/catalog/T18-conversions-coercions.md) |
| Python | Dataclass constructor | The caller constructs the length explicitly. Pyright rejects a bare integer. | [Python T18](../../plugin/skills/python/catalog/T18-conversions-coercions.md) |
| Rust | `From` and dereference coercion | `.into()` constructs the length. A bare `u32` fails. The call to `use_text` accepts `&String` through a coercion. | [Rust T18](../../plugin/skills/rust/catalog/T18-conversions-coercions.md) |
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

fn use_text(_: &str) {}
let message = String::from("ready");
use_text(&message);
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
