# T25 · Coherence and orphan rules

A formatter maps a type to a text operation. A language can restrict which implementations may be declared, choose evidence at a call site, or ask the caller to select the operation explicitly.

```text
orphanCheck(M, i)       for every existing j, i and j are disjoint
──────────────────────────────────────────────────────────────────
M may add implementation i to the coherent set
```

In the Rust rule, `M` is the declaring crate and `i` is the proposed implementation. The orphan check considers ownership of the trait or input types and the position of uncovered parameters. Two implementations overlap if their heads can apply to the same inputs under their bounds. Lexical selection and instance priority can instead decide which behavior a particular call observes.

## Can two parties choose different implementations?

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

[Type System Notation](README.md)
