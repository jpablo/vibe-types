# T02 · Union and intersection types

A union `A ∪ B` accepts a value of type `A` or `B`, including a value that satisfies both types. An intersection `A ∩ B` requires the same value to satisfy both types.

## Form and use a union

Either side supplies an introduction rule. At a use site with only the union type, handling the alternatives requires a test or pattern that covers all inputs and gives each branch the corresponding type.

```text
Γ ⊢ x : A                       Γ ⊢ x : B
─────────────────────           ─────────────────────
Γ ⊢ x : A ∪ B                   Γ ⊢ x : A ∪ B

Γ ⊢ x : A ∪ B
for every input, the test selects a branch whose type the input satisfies
Γ, x : A ⊢ eA : R      Γ, x : B ⊢ eB : R
──────────────────────────────────────────────────────────  Union elimination
Γ ⊢ select(x, eA, eB) : R
```

The two branches need a common result type `R`. The test may choose either applicable branch for a value that satisfies both. A tagged sum supplies the choice through an explicit constructor.

## Form and use an intersection

```text
Γ ⊢ x : A     Γ ⊢ x : B         Γ ⊢ x : A ∩ B
─────────────────────────       ─────────────────────
Γ ⊢ x : A ∩ B                   Γ ⊢ x : A and Γ ⊢ x : B
```

Both premises refer to `x`. With a separate `a : A` and `b : B`, a pair carries the two values. To use an intersection, the caller must supply one value with both capabilities.

## What must the caller supply for each operation?

Suppose `Named` provides a name and `Timed` provides a timestamp. The `describe` operation can return text using either member, so its input is `Named ∪ Timed`. The `label` operation returns both members, so its input is `Named ∩ Timed`. A value with only a name works for `describe` and fails the second premise for `label`. A timestamp-only value also shows why the body of `describe` must check before reading the name.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `\|` and `&` | A pattern match selects a member for `describe`. The intersection lets `label` read both members directly. | [Scala 3 T02](../../plugin/skills/scala3/catalog/T02-union-intersection.md) |
| Python | Union and composite protocol | `describe` accepts either protocol. Pyright checks that an argument to `label` has both methods. | [Python T02](../../plugin/skills/python/catalog/T02-union-intersection.md) |
| Rust | Tagged enum and trait bounds | The caller picks a variant for `describe`. The two bounds on `label` apply to the same receiver. | [Rust T02](../../plugin/skills/rust/catalog/T02-union-intersection.md) |
| Lean 4 | `Sum` and structure inheritance | The caller selects a side of the sum for `describe`. The `Entry` structure supplies both fields for `label`. | [Lean 4 T02](../../plugin/skills/lean/catalog/T02-union-intersection.md) |
| TypeScript | `\|` and `&` | A name-only object passes the union check and fails the intersection check. Reading `name` on an untested union also fails. | [TypeScript T02](../../plugin/skills/typescript/catalog/T02-union-intersection.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Named { def name: String }
trait Timed { def time: Long }

def describe(x: Named | Timed): String = x match
  case n: Named => n.name
  case t: Timed => t.time.toString

def label(x: Named & Timed): (String, Long) = (x.name, x.time)
```

### Python

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class Named(Protocol):
    def name(self) -> str: ...

class Timed(Protocol):
    def time(self) -> int: ...

class Entry(Named, Timed, Protocol):
    pass

def describe(x: Named | Timed) -> str:
    if isinstance(x, Named):
        return x.name()
    return str(x.time())

def label(x: Entry) -> tuple[str, int]:
    return x.name(), x.time()
```

### Rust

```rust
trait Named { fn name(&self) -> &str; }
trait Timed { fn time(&self) -> u64; }

enum View<'a> {
    Named(&'a dyn Named),
    Timed(&'a dyn Timed),
}

fn describe(x: View<'_>) -> String {
    match x {
        View::Named(n) => n.name().to_owned(),
        View::Timed(t) => t.time().to_string(),
    }
}

fn label<T: Named + Timed>(x: &T) -> (&str, u64) {
    (x.name(), x.time())
}
```

### Lean 4

```lean
structure Named where
  name : String
structure Timed where
  time : Nat
structure Entry extends Named, Timed

def describe : Sum Named Timed → String
  | .inl n => n.name
  | .inr t => toString t.time

def label (x : Entry) := (x.name, x.time)
def start : Entry := { name := "start", time := 0 }
#guard describe (.inl start.toNamed) == "start"
#guard describe (.inr start.toTimed) == "0"
#guard label start == ("start", 0)
```

### TypeScript

```typescript
type Named = { name: string };
type Timed = { time: number };

function describe(x: Named | Timed): string {
  return "name" in x ? x.name : String(x.time);
}
function label(x: Named & Timed): [string, number] {
  return [x.name, x.time];
}

const namedOnly = { name: "start" };
const both = { name: "start", time: 0 };
describe(namedOnly);
describe({ time: 0 });
describe(both);
label(both);
label(namedOnly); // error[TS2345]

function unchecked(x: Named | Timed): string {
  return x.name; // error[TS2339]
}
```

</details>

## Origins and further reading

In 1978, Mario Coppo and Mariangiola Dezani-Ciancaglini described an early intersection type assignment for the lambda calculus. In 1995, Franco Barbanera, Dezani-Ciancaglini, and Ugo de'Liguoro published rules for both intersections and unions in a lambda calculus. These papers study how to assign types to terms. [A New Type Assignment for λ-Terms](https://link.springer.com/article/10.1007/BF02011875) · [Intersection and Union Types: Syntax and Semantics](https://iris.unito.it/handle/2318/102182)

TypeScript added unions in version 1.4 and intersections in version 1.6, both in 2015. In the examples on this page, the union lets the caller supply either shape and the intersection requires one object with both sets of members. [TypeScript 1.4 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-1-4.html) · [TypeScript 1.6 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-1-6.html)

[Type System Notation](README.md)
