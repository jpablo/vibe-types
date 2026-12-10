# T34 · Bottom and unreachable cases

A **bottom type** has no ordinary values and can satisfy any expected type in a subtyping model. An **empty type** has no inhabitants. A language can also allow elimination of a particular empty datatype by an explicit rule.

## Eliminate an empty input

```text
Γ ⊢ impossible : Empty
Empty has no constructors
A is an admissible result type
──────────────────────────────────────────────────────────  Empty elimination
Γ ⊢ match impossible {} : A
```

## Check a nonreturning expression

```text
Γ ⊢ e : ⊥
the language admits ⊥ in a position requiring A
──────────────────────────────────────────────────────────  Bottom expression
e may occupy that position
```

Some languages assign a bottom type to expressions that throw or diverge. This use is valid because such an expression does not return an ordinary value.

## Example of handling an impossible input

Suppose a type rules out every value that could reach an error branch. An eliminator can give that branch the result type the surrounding code requires. Rust uses an empty match on `Infallible`. Lean uses `False.elim`. Passing ordinary text to a TypeScript parameter of type `never` fails because the call cannot supply an empty input.

A separate Rust function returns a number when data is available and panics otherwise. The panic path has type `!` and can occupy the numeric result position without returning a number.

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

fn stop() -> ! { panic!("unavailable") }
fn read(ready: bool) -> u32 {
    if ready { 3 } else { stop() }
}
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
