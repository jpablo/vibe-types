# T25 · Coherence and orphan rules

**Coherence** governs which implementation declarations can coexist. An **orphan rule** limits which module or crate can declare an implementation. A separate check for **overlap** considers whether two declarations can apply to the same inputs. Instance selection determines which available declaration supplies evidence for a particular call.

## Check an implementation declaration

```text
the declaring module passes the orphan check for implementation i
no existing implementation overlaps i under the coherence rules
──────────────────────────────────────────────────────────  Coherent declaration
the module may add i to the implementation set
```

In Rust, the orphan check admits a local trait. For a foreign trait, it can admit a local type in the inputs, subject to restrictions on uncovered parameters. Such a parameter appears outside a covering type constructor under the orphan rules. The overlap check considers applications of both implementation heads under their bounds.

## Select an instance for a call

```text
the call requires evidence of C[A]
lookup finds candidates that apply to C[A]
the language's selection rules choose a unique candidate
──────────────────────────────────────────────────────────  Evidence at a call
the selected candidate supplies C[A]
```

Some systems use scope or priority to select among candidates. An ordinary argument can also let the caller select an operation directly.

## Example of choosing a formatter

Suppose a program wants a display format for byte sequences. Rust rejects implementing the foreign `Display` trait for the foreign type `Vec<u8>`. A local wrapper can implement it. A separate declaration for `Tag` on `u32` fails because the blanket implementation of `Tag` already applies to that type.

If a call instead searches for a formatter for integers, two equally eligible Scala givens prevent selection. The Lean example picks a higher-priority instance. A caller that passes the formatting function directly can choose between the two behaviors.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Given search | Two equally applicable givens in the same scope make this request ambiguous. | [Scala 3 T25](../../plugin/skills/scala3/catalog/T25-coherence-orphan.md) |
| Python | Explicit operation | Two formatters can coexist. The argument at the call site selects one. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Orphan and overlap checks | This crate owns neither `Display` nor `Vec<u8>`. Its local `Tag` trait also rejects two implementations that both apply to `u32`. | [Rust T25](../../plugin/skills/rust/catalog/T25-coherence-orphan.md) |
| Lean 4 | Instance priority | Two instances may exist. Synthesis selects the higher-priority one here. | [Lean 4 T25](../../plugin/skills/lean/catalog/T25-coherence-orphan.md) |
| TypeScript | Explicit operation | Two functions with the same signature can produce different results. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Label[A]
given first: Label[Int] = new Label[Int] {}
given second: Label[Int] = new Label[Int] {}
val choice = summon[Label[Int]] // error[E172]
```

### Python

```python
from collections.abc import Callable

def render(n: int, label: Callable[[int], str]) -> str:
    return label(n)

first = render(3, str)
second = render(3, hex)
```

### Rust

```rust
use std::fmt;
impl fmt::Display for Vec<u8> { // error[E0117]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.len())
    }
}
struct Bytes(Vec<u8>);
impl fmt::Display for Bytes {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0.len())
    }
}

trait Tag {}
impl<T> Tag for T {}
impl Tag for u32 {} // error[E0119]
```

### Lean 4

```lean
class Label (α : Type) where
  text : α → String
instance (priority := 10) : Label Nat where text := fun _ => "low"
instance (priority := 100) : Label Nat where text := fun _ => "high"
#guard Label.text (3 : Nat) == "high"
```

### TypeScript

```typescript
type Label = (n: number) => string;
function render(n: number, label: Label): string { return label(n); }
const a = render(3, String);
const b = render(3, n => n.toString(16));
```

</details>

## Origins and further reading

In 1993, Mark P. Jones studied coherence for qualified types, including Haskell-style type classes. His report asks when different valid typing derivations have the same meaning. For example, a change in how a checker infers evidence should preserve the behavior of a call. [Coherence for Qualified Types](https://web.cecs.pdx.edu/~mpj/pubs/coherence.html)

Rust RFC 1023 revised Rust's coherence rules in 2015. Its orphan rules restrict where a crate can declare a trait implementation. This lets independent crates add implementations while limiting conflicts when a library adds new ones. [Rust RFC 1023: Rebalancing coherence](https://rust-lang.github.io/rfcs/1023-rebalancing-coherence.html)

[Type System Notation](README.md)
