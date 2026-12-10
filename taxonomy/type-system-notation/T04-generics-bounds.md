# T04 · Generic constraints

A **generic constraint** restricts the types that can be arguments to a generic declaration. It also gives the body facts about each admitted type. Those facts can come from a nominal interface, a structural member check, or supplied evidence.

## Check a generic declaration and call

Write `C(A)` for an obligation on type `A`. Write `R[A]` for the result type at that choice of `A`. Check the body for arbitrary `A` under the assumption that `C(A)` holds.

```text
Γ, A : Type, C(A), x : A ⊢ body : R[A]
──────────────────────────────────────────────────────────  Generic definition
Γ admits the declaration at ∀ A. C(A) ⇒ A → R[A]

Γ ⊢ f : ∀ A. C(A) ⇒ A → R[A]
Γ ⊢ value : S     the call establishes C(S)
──────────────────────────────────────────────────────────  Instantiation and call
Γ ⊢ f(value) : R[S]
```

Here `∀ A` introduces the type parameter and `⇒` attaches an obligation to its use. A result type that mentions `A` can retain information from the caller's more specific type.

## Example of a name reader

Suppose a function reads the name from a record and returns the same record. Some callers supply records that also have an ID. Give `readAndKeep` the bound `HasName(A)` and result type `A`. The bound lets the body read a text name. The type parameter lets the caller read the ID from the returned record. A record with only an ID fails the bound. Declaring the result as `Named` would expose only the name interface.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Upper bound | `A <: Named` makes `name` available and preserves the result type. | [Scala 3 T04](../../plugin/skills/scala3/catalog/T04-generics-bounds.md) |
| Python | Protocol bound | The type parameter retains the argument's type. An integer fails the bound. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Trait bound | The body can call the trait method on a borrowed receiver and return the owned value. | [Rust T04](../../plugin/skills/rust/catalog/T04-generics-bounds.md) |
| Lean 4 | Class parameter | An instance supplies the operation for the type chosen by the caller. | [Lean 4 T04](../../plugin/skills/lean/catalog/T04-generics-bounds.md) |
| TypeScript | Structural constraint | The result retains the extra field. A record with only an ID fails the constraint. | [TypeScript T04](../../plugin/skills/typescript/catalog/T04-generics-bounds.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Named { def name: String }
def readAndKeep[A <: Named](x: A): A =
  val label: String = x.name
  x
```

### Python

```python
from typing import Protocol

class Named(Protocol):
    def name(self) -> str: ...

def read_and_keep[A: Named](x: A) -> A:
    _ = x.name()
    return x

read_and_keep(4)  # error[reportArgumentType]
```

### Rust

```rust
trait Named { fn name(&self) -> &str; }
fn read_and_keep<T: Named>(x: T) -> T {
    let _label = x.name();
    x
}
```

### Lean 4

```lean
class Named (α : Type) where
  name : α → String

def readAndKeep {α : Type} [Named α] (x : α) : α :=
  let _label := Named.name x
  x
```

### TypeScript

```typescript
function readAndKeep<T extends { name: string }>(x: T): T {
  const label: string = x.name;
  return x;
}
const id: number = readAndKeep({ name: "Ada", id: 2 }).id;
readAndKeep({ id: 2 }); // error[TS2353]
```

</details>

## Origins and further reading

In 1985, Luca Cardelli and Peter Wegner used bounded quantification in the Fun calculus. An upper bound supplies the properties that a generic implementation can use for every admissible type argument. This is the role of the bound on the generic function on this page. [On Understanding Types, Data Abstraction, and Polymorphism](https://lucacardelli.name/Papers/OnUnderstanding.A4.pdf)

In 1989, Peter Canning, William Cook, Walter Hill, Walter Olthoff, and John Mitchell presented F-bounded quantification for object-oriented typing. An F-bound can refer to its own type parameter. This lets a requirement such as comparability depend on the concrete type being compared. [F-Bounded Polymorphism for Object-Oriented Programming](https://www.cs.utexas.edu/~wcook/papers/FBound89/CookFBound89.pdf)

[Type System Notation](README.md)
