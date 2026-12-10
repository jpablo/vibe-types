# T22 · Callable types and signatures

A caller promises to give a callback text and to receive a number. A function that requires a numeric argument cannot satisfy that promise.

```text
Γ ⊢ callback : Text → Number       Γ ⊢ arg : Text
─────────────────────────────────────────────────
Γ ⊢ callback(arg) : Number
```

The signature constrains input and output separately. The examples pass ordinary functions through a higher-order parameter. Rust's bound also admits closures of the specified call kind.

## Does the callback accept the argument the caller will pass?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Function type | The callback must accept a `String` and return an `Int`. | [Scala 3 T22](../../plugin/skills/scala3/catalog/T22-callable-typing.md) |
| Python | `Callable` | The annotation specifies the positional argument and result. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | `Fn` bound | The callback receives a borrowed string and produces a `usize`. | [Rust T22](../../plugin/skills/rust/catalog/T22-callable-typing.md) |
| Lean 4 | Function arrow | `String.length` has the required domain and codomain. | [Lean 4 T22](../../plugin/skills/lean/catalog/T22-callable-typing.md) |
| TypeScript | Function type | The numeric callback is rejected under the project's strict settings. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def run(f: String => Int): Int = f("abc")
val length = run(_.length)
val bad = run((n: Int) => n + 1) // error[E007]
```

### Python

```python
from collections.abc import Callable

def run(f: Callable[[str], int]) -> int:
    return f("abc")

def increment(n: int) -> int:
    return n + 1

length = run(len)
bad = run(increment)  # error[reportArgumentType]
```

### Rust

```rust
fn run(f: impl Fn(&str) -> usize) -> usize { f("abc") }
let length = run(str::len);
```

### Lean 4

```lean
def runCallback (f : String → Nat) : Nat := f "abc"
example : runCallback String.length = 3 := rfl
```

### TypeScript

```typescript
function run(f: (s: string) => number): number { return f("abc"); }
const lengthOfText = run(s => s.length);
const bad = run((n: number) => n + 1); // error[TS2345]
```

</details>

[Type System Notation](README.md)
