# T54 · Functor, applicative, and monad operations

A **functor** maps a function over values in a type constructor. An **applicative** can embed an ordinary value and apply a function already wrapped in that constructor. A **monad** provides binding, which lets the next computation depend on the first result.

## Map and apply

Let `F` be a fixed unary type constructor.

```text
Γ ⊢ f : A → B
Γ ⊢ x : F[A]
F provides map
──────────────────────────────────────────────────────────  Mapping
Γ ⊢ map(f, x) : F[B]

Γ ⊢ ff : F[A → B]
Γ ⊢ x : F[A]
F provides applicative application
──────────────────────────────────────────────────────────  Applicative application
Γ ⊢ ap(ff, x) : F[B]
```

An applicative also supplies `pure : A → F[A]`.

## Bind a result

```text
Γ ⊢ x : F[A]
Γ ⊢ next : A → F[B]
F provides bind
──────────────────────────────────────────────────────────  Bind
Γ ⊢ bind(x, next) : F[B]
```

Mapping with the same `next` gives `F[F[B]]`. Binding gives one layer of `F`. These signatures check composition. Equations such as `map(id, x) = x` supply separate laws.

## Example of composing optional results

Suppose a calculation has a number only when an earlier step supplied it. Mapping can increment a present number. Applicative application gets a result from a present function and a present argument. Binding can test the incremented number and return absence, for example when the number is not positive. In Rust, mapping an option-producing function leaves nested options and fails an assignment that expects one layer. The bind operation gives a single option.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Option` methods | `map` changes the payload. `flatMap` can choose `None` after seeing the new value. | [Scala 3 T54](../../plugin/skills/scala3/catalog/T54-functor-applicative-monad.md) |
| Python | Optional union and functions | An explicit branch implements `bind` for this optional representation. | [Python T13](../../plugin/skills/python/catalog/T13-null-safety.md) |
| Rust | `Option` combinators | `and_then` flattens the optional result. Mapping a callback that returns `Option` leaves two layers. | [Rust T54](../../plugin/skills/rust/catalog/T54-functor-applicative-monad.md) |
| Lean 4 | Type class operations | The `Option` instances provide `pure`, applicative application, and bind. | [Lean 4 T54](../../plugin/skills/lean/catalog/T54-functor-applicative-monad.md) |
| TypeScript | Optional union and helper | `bind` propagates absence and permits the callback to return absence. | [TypeScript T54](../../plugin/skills/typescript/catalog/T54-functor-applicative-monad.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def next(x: Option[Int]): Option[Int] =
  x.map(_ + 1).flatMap(n => Option.when(n > 0)(n))
val good = next(Some(2))
```

### Python

```python
from collections.abc import Callable

def bind[A, B](x: A | None, f: Callable[[A], B | None]) -> B | None:
    return None if x is None else f(x)

def positive(n: int) -> int | None:
    return n if n > 0 else None

result = bind(2, positive)
```

### Rust

```rust
fn next(x: Option<i32>) -> Option<i32> {
    x.map(|n| n.saturating_add(1)).and_then(|n| (n > 0).then_some(n))
}
let nested = Some(2u32).map(|n| Some(n + 1));
let flat: Option<u32> = nested; // error[E0308]
let bound: Option<u32> = Some(2u32).and_then(|n| Some(n + 1));
```

### Lean 4

```lean
def inc : Option (Nat → Nat) := pure (· + 1)
def first : Option Nat := inc <*> some 2
def next := first >>= fun n => if n > 0 then some n else none
example : next = some 3 := rfl
example : (none : Option (Nat → Nat)) <*> some 2 = none := rfl
example : (some 0 >>= fun n : Nat => if n > 0 then some n else none) = none := rfl
```

### TypeScript

```typescript
function bind<A, B>(x: A | undefined, f: (a: A) => B | undefined): B | undefined {
  return x === undefined ? undefined : f(x);
}
const result = bind(2, n => n > 0 ? n : undefined);
```

</details>

## Origins and further reading

Samuel Eilenberg and Saunders Mac Lane defined functors in category theory in 1945. Eugenio Moggi used monads to model typed computations in 1989 and developed that account in 1991. Philip Wadler showed how to use monads to structure working Haskell programs in 1992. One of those operations sequences computations by passing an intermediate result to the next step. [General Theory of Natural Equivalences](https://zenodo.org/records/3928610) · [Computational Lambda-Calculus and Monads](https://www.cs.cmu.edu/~crary/819-f09/Moggi89.pdf) · [Notions of Computation and Monads](https://www.cs.cmu.edu/~crary/819-f09/Moggi91.pdf) · [The Essence of Functional Programming](https://homepages.inf.ed.ac.uk/wadler/topics/monads.html)

Conor McBride and Ross Paterson's 2008 paper describes the applicative interface in Haskell. It combines a function and its arguments inside an effect. This covers computations whose structure is fixed before the intermediate results become available. [Applicative Programming with Effects](https://www.staff.city.ac.uk/~ross/papers/Applicative.html)

[Type System Notation](README.md)
