# T08 · Variance and subtyping

**Subtyping** describes when a value of one type can satisfy an expected type. Write `S <: T` when `S` is a subtype of `T`. **Variance** describes how the relation between type arguments affects the relation between applications of a type constructor.

## Substitute an expression or a function

```text
Γ ⊢ e : S      S <: T
──────────────────────  Subsumption
Γ ⊢ e : T

S <: T         R <: U
──────────────────────  Function subtyping
(T → R) <: (S → U)
```

A replacement function must accept every input the caller can give and return a result the caller can use. [Subtyping lecture notes](https://www.cs.cmu.edu/~fp/courses/15814-f25/lectures/12-subtyping.pdf#page=4)

## Compare two applications of a generic type

For the same constructor `F`, use the variance of the parameter to check the substitution from `F[S]` to `F[T]`.

| Variance | Relation required between the arguments |
|---|---|
| Covariant | `S <: T` |
| Contravariant | `T <: S` |
| Invariant | `S ≡ T` |

`S ≡ T` means that the two arguments are equal as types.

## Determine the position of a parameter

Start with a positive position at the outside of a member signature. A function result keeps the position. Each function parameter reverses it. In a nested generic type, a covariant parameter keeps the position, a contravariant parameter reverses it, and an invariant parameter requires invariance.

A reader with `get : Unit → A` uses `A` in a positive position. A writer with `put : A → Unit` uses it in a negative position. A cell supplies both operations and must preserve both requirements. A feed with `subscribe : (A → Unit) → Unit` puts `A` inside two function parameters. Function subtyping reverses the direction twice. Reflexivity supplies `Unit <: Unit` in both steps.

```text
S <: T       Unit <: Unit
──────────────────────────
(T → Unit) <: (S → Unit)      Unit <: Unit
──────────────────────────────────────────────────
((S → Unit) → Unit) <: ((T → Unit) → Unit)
```

Scala checks declared variance against the positions in the declaration. Python checkers infer variance for the type parameter syntax used below. [Scala variance rules](https://docs.scala-lang.org/scala3/book/types-variance.html) · [Python variance inference](https://typing.python.org/en/latest/spec/generics.html#variance-inference)

## Example of reading and writing animal records

An animal shelter keeps records for cats and dogs. A reader returns an animal, a writer accepts one, and a cell can do both. Treat `Cat` as a subtype of `Animal`. A caller that expects a function `Cat → Animal` can use `Animal → Cat`. The function can accept the cat and the caller can use the returned cat as an animal.

A cat reader can serve as an animal reader. A writer that handles all animals can serve as a cat writer. An animal feed listener can also handle everything a cat feed sends.

If a caller could use a `Cell[Cat]` as a `Cell[Animal]`, it could store a dog and then read it as a cat through the original handle. In the other direction, the cell might already contain a dog. Both substitutions fail for an invariant cell. The Rust examples use lifetime subtyping to compare reference types and function pointers.

| Language | Mechanism | Result in these examples | Reference |
|---|---|---|---|
| Scala 3 | Declared variance | `+A` allows the reader and feed to widen. `-A` allows the animal writer to serve as a cat writer. The cell rejects both directions. | [Scala 3 T08](../../plugin/skills/scala3/catalog/T08-variance-subtyping.md) |
| Python | Inferred variance | Pyright infers each protocol's variance from its operations. It accepts the reader and writer substitutions and rejects widening the cell. | [Python T08](../../plugin/skills/python/catalog/T08-variance-subtyping.md) |
| Rust | Lifetime subtyping | If `'long: 'short`, both shared and mutable references can shorten their borrow lifetime. A function pointer reverses that relation for its argument. In `&'loan mut T`, changing the referent type `T` requires an invariant check. | [Rust T08](../../plugin/skills/rust/catalog/T08-variance-subtyping.md) · [Rust Reference](https://doc.rust-lang.org/reference/subtyping.html#variance) |
| Lean 4 | Explicit adapters | `Cat.toAnimal` lets the adapters convert the result or argument. Assigning the original reader directly fails for these types. | [Lean 4 T18](../../plugin/skills/lean/catalog/T18-conversions-coercions.md) |
| TypeScript | Structural assignability | Under `strictFunctionTypes`, a function-valued property checks its input contravariantly. A method parameter allows either direction for related types. The property form rejects widening the cell in this example. | [TypeScript T08](../../plugin/skills/typescript/catalog/T08-variance-subtyping.md) · [strictFunctionTypes](https://www.typescriptlang.org/tsconfig/strictFunctionTypes.html) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Animal
class Cat extends Animal

trait Reader[+A] { def get: A }
trait Writer[-A] { def put(value: A): Unit }
trait Cell[A] extends Reader[A] with Writer[A]
trait Feed[+A] { def subscribe(handle: A => Unit): Unit }

def widenReader(x: Reader[Cat]): Reader[Animal] = x
def adaptWriter(x: Writer[Animal]): Writer[Cat] = x
def widenFeed(x: Feed[Cat]): Feed[Animal] = x

def wrongWriter(x: Writer[Cat]): Writer[Animal] = x // error[E007]
def widenCell(x: Cell[Cat]): Cell[Animal] = x // error[E007]
def narrowCell(x: Cell[Animal]): Cell[Cat] = x // error[E007]
```

### Python

```python
from typing import Protocol


class Animal:
    pass


class Cat(Animal):
    pass


class Reader[A](Protocol):
    def get(self) -> A: ...


class Writer[A](Protocol):
    def put(self, value: A) -> None: ...


class Cell[A](Reader[A], Writer[A], Protocol):
    pass


def widen_reader(x: Reader[Cat]) -> Reader[Animal]:
    return x


def adapt_writer(x: Writer[Animal]) -> Writer[Cat]:
    return x


def wrong_writer(x: Writer[Cat]) -> Writer[Animal]:
    return x  # error[reportReturnType]


def widen_cell(x: Cell[Cat]) -> Cell[Animal]:
    return x  # error[reportReturnType]
```

### Rust

```rust
fn shorten<'long: 'short, 'short>(x: &'long str) -> &'short str {
    x
}

fn adapt_writer<'long: 'short, 'short>(f: fn(&'short str)) -> fn(&'long str) {
    f
}

fn shorten_loan<'long: 'short, 'short, T>(slot: &'long mut T) -> &'short mut T {
    slot
}

fn shorten_referent<'loan, 'long: 'short, 'short>(
    slot: &'loan mut &'long str,
) -> &'loan mut &'short str {
    slot // error: lifetime may not live long enough
}
```

### Lean 4

```lean
structure Animal where
  name : String

structure Cat extends Animal where
  lives : Nat

def adaptReader (read : Unit → Cat) : Unit → Animal :=
  fun u => (read u).toAnimal

def adaptWriter (write : Animal → Unit) : Cat → Unit :=
  fun c => write c.toAnimal

def assignReader (read : Unit → Cat) : Unit → Animal :=
  read -- error: type mismatch
```

### TypeScript

```typescript
type Animal = { name: string };
type Cat = Animal & { lives: number };
type Reader<A> = { get: () => A };
type Writer<A> = { put: (value: A) => void };
type Cell<A> = Reader<A> & Writer<A>;
type MethodWriter<A> = { put(value: A): void };

declare const catReader: Reader<Cat>;
declare const animalWriter: Writer<Animal>;
declare const catWriter: Writer<Cat>;
declare const catCell: Cell<Cat>;
declare const catMethodWriter: MethodWriter<Cat>;

const animalReader: Reader<Animal> = catReader;
const acceptsCats: Writer<Cat> = animalWriter;
const acceptsAnimals: Writer<Animal> = catWriter; // error[TS2322]
const animalCell: Cell<Animal> = catCell; // error[TS2322]
const methodAcceptsAnimals: MethodWriter<Animal> = catMethodWriter;
methodAcceptsAnimals.put({ name: "Milo" });
```

</details>

## Origins and further reading

Luca Cardelli's 1984 model of subtyping gives a function rule in which the argument and result types vary in opposite directions. The 1988 journal version shows how type structure determines which substitutions are safe. Martin Odersky and colleagues described Scala's declaration-site variance annotations in 2004, including how the compiler checks the positions of a type parameter. [A Semantics of Multiple Inheritance](https://lucacardelli.name/Papers/Inheritance.A4.pdf) · [An Overview of the Scala Programming Language](https://zenger.org/papers/tr_scala.pdf)

In 2017, TypeScript 2.6 added `strictFunctionTypes`. It checks parameters of function types contravariantly under that setting and retains bivariant checking for parameters of methods. This distinction accounts for the different checks on function properties and methods in the TypeScript example. [TypeScript 2.6 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-6.html)

[Type System Notation](README.md)
