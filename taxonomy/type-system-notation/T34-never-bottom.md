# T34 · Bottom and unreachable cases

A function accepts an input with no values. It can meet any result type by eliminating that input. Divergence and exceptions can also give an expression a bottom type in some languages.

```text
Γ ⊢ impossible : ⊥
─────────────────────────────
Γ ⊢ eliminate(impossible) : A
```

`⊥` is an empty type. There are no constructors to handle. The rule says nothing about whether a function that throws or loops will produce a value.

## How can an impossible branch produce any result type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Nothing` | The subtype relationship permits `x` at any required result type. | [Scala 3 T34](../../plugin/skills/scala3/catalog/T34-never-bottom.md) |
| Python | `Never` | Pyright accepts a `Never` value as a string result. | [Python T34](../../plugin/skills/python/catalog/T34-never-bottom.md) |
| Rust | `Infallible` | An empty `match` handles every possible value of this enum. | [Rust T34](../../plugin/skills/rust/catalog/T34-never-bottom.md) |
| Lean 4 | `False.elim` | A proof of `False` eliminates into an arbitrary result type. | [Lean 4 T34](../../plugin/skills/lean/catalog/T34-never-bottom.md) |
| TypeScript | `never` | A `never` parameter can supply any result. An ordinary string cannot be its argument. | [TypeScript T34](../../plugin/skills/typescript/catalog/T34-never-bottom.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def eliminate[A](x: Nothing): A = x
```

### Python

```python
from typing import Never

def eliminate(x: Never) -> str:
    return x
```

### Rust

```rust
use std::convert::Infallible;
fn eliminate<T>(x: Infallible) -> T { match x {} }
```

### Lean 4

```lean
def eliminate {α : Type} (h : False) : α := False.elim h
```

### TypeScript

```typescript
function eliminate<A>(x: never): A { return x; }
eliminate<string>("ready"); // error[TS2345]
```

</details>

[Type System Notation](README.md)
