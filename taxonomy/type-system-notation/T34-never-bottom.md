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

## Check a distinguished absence value

A language can use a particular value such as `null` to represent absence. Let `N` be the type of that value. In a subtyping model, `null` is permitted when the required type admits `N`.

```text
Γ ⊢ null : N       N <: A
──────────────────────────────────────────────────────────  Admit an absence value
Γ ⊢ null : A
```

Since `N` has an inhabitant, using this rule requires a type that admits that inhabitant. The bottom rule applies to a type with no ordinary values. [T13 · Null safety and optional values](T13-null-safety.md)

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

## Bottom and explicit nulls in Scala 3.10.1

Suppose a function reads a message and throws an exception when the message is unavailable. Scala gives the `throw` expression type `Nothing`, so it can occupy a branch that requires `String`. With the default compiler settings, `null` has type `Null` and can also be assigned to `String` through the subtype rule for reference types. Assigning `null` to `Nothing` fails with `E007`. [Scala unified types](https://docs.scala-lang.org/tour/unified-types.html)

Turn on experimental explicit nulls with `-Yexplicit-nulls`. `String | Null` still accepts `null`. Both `String` and `Nothing` reject that assignment with `E007`. The `throw` branch still satisfies `String`. [Explicit nulls](https://docs.scala-lang.org/scala3/reference/experimental/explicit-nulls.html)

<details>
<summary>Compiler examples for bottom and null</summary>

```scala
def read(ready: Boolean): String =
  if ready then "ready" else throw new IllegalStateException("missing")

val missing: String = null
```

```scala
//> using option "-Yexplicit-nulls"

val nullable: String | Null = null
val missing: String = null // error[E007]
val impossible: Nothing = null // error[E007]
```

</details>

## Origins and further reading

Per Martin-Löf's 1975 presentation of intuitionistic type theory uses an empty type to represent falsehood. Its elimination rule lets a term of the empty type establish any result type, because there are no constructors to consider. [An Intuitionistic Theory of Types: Predicative Part](https://archive-pml.github.io/martin-lof/pdfs/An-Intuitionistic-Theory-of-Types-Predicative-Part-1975.pdf)

The 2004 Scala overview describes an uninhabited type below all other types, then called `All`. Scala now calls it `Nothing`. TypeScript 2.0 added `never` in 2016 for cases such as a function that cannot return normally. Its narrowing rules also let a program use `never` to check that no cases remain. [An Overview of the Scala Programming Language](https://zenger.org/papers/tr_scala.pdf) · [Scala unified types](https://docs.scala-lang.org/tutorials/tour/unified-types.html) · [TypeScript 2.0 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-0.html#the-never-type)

[Type System Notation](README.md)
