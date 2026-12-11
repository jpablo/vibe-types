# Variance & Subtyping Rules

> **Since:** Declaration-site variance documented in 2004. Scala 3.0 added enums.

## What it is

Variance annotations declare how the subtyping relationship of a type constructor relates to the subtyping relationship of its type arguments. **Covariance** (`+A`) means `F[B] <: F[A]` when `B <: A` -- the container varies *with* its element. **Contravariance** (`-A`) means `F[A] <: F[B]` when `B <: A` -- the container varies *against* its element. **Invariance** (plain `A`) means `F[A]` and `F[B]` are unrelated even when `A <: B`. Scala has the most explicit variance system among mainstream languages: every type parameter on a class or trait can be annotated, and the compiler enforces that the annotation is sound by checking every occurrence in covariant, contravariant, or invariant position.

## What constraint it lets you express

**Variance annotations let you declare and enforce substitutability rules for generic types at compile time.** A `List[+A]` guarantees that `List[Cat]` can be used wherever `List[Animal]` is expected (Liskov substitution). A `Function1[-A, +B]` guarantees that a function accepting `Animal` can substitute for one accepting `Cat` (contravariant input), while its result substitutes covariantly. The compiler rejects definitions that would violate these guarantees -- such as adding a covariant type parameter in a method argument position -- preventing unsound casts at the source.

## Minimal snippet

**Covariance:**

```scala
trait Animal { def name: String }
case class Cat(name: String) extends Animal
case class Dog(name: String) extends Animal

enum Opt[+A]:
  case Some(value: A)
  case None

val catOpt: Opt[Cat] = Opt.Some(Cat("Felix"))
val animalOpt: Opt[Animal] = catOpt  // OK: Opt[Cat] <: Opt[Animal]
```

**Contravariance:**

```scala
trait Animal { def name: String }
case class Cat(name: String) extends Animal

trait Printer[-A]:
  def print(value: A): Unit

val animalPrinter: Printer[Animal] = a => println(a.name)
val catPrinter: Printer[Cat] = animalPrinter  // OK: Printer[Animal] <: Printer[Cat]
// A printer that can print any animal can certainly print cats
```

**Invariance (mutable references must be invariant):**

```scala
trait Animal { def name: String }
case class Cat(name: String) extends Animal
case class Dog(name: String) extends Animal

class MutRef[A](var value: A)

val catRef: MutRef[Cat] = MutRef(Cat("Felix"))
// val animalRef: MutRef[Animal] = catRef  // error: MutRef is invariant in A
// If allowed, animalRef.value = Dog("Rex") would corrupt catRef
```

**Variance in method signatures (lower bound for covariant output):**

```scala
trait Animal { def name: String }
case class Cat(name: String) extends Animal
case class Dog(name: String) extends Animal

enum MyList[+A]:
  case Cons(head: A, tail: MyList[A])
  case Nil

  def prepend[B >: A](elem: B): MyList[B] =
    Cons(elem, this)

val cats: MyList[Cat] = MyList.Cons(Cat("Felix"), MyList.Nil)
val animals: MyList[Animal] = cats.prepend(Dog("Rex"))  // MyList[Animal]
```

**Function variance (`Function1[-A, +B]`):**

```scala
trait Animal { def name: String }
case class Cat(name: String) extends Animal

val f: Cat => Animal = (c: Cat) => c
val g: Animal => Cat = ???

// Function1 is contravariant in input, covariant in output:
val h: Animal => Animal = f  // error[E007]: Cat => Animal is not Animal => Animal
val i: Cat => Animal = g     // OK: Animal => Cat <: Cat => Animal
```

## Interaction with other features

| Feature | How it composes |
|---|---|
| **Enums / ADTs** [-> T01](T01-algebraic-data-types.md) | Enum type parameters carry variance: `enum Option[+A]`. Cases inherit the parent's variance. A case with a contravariant field (e.g., a callback) must declare its own type parameter and an explicit `extends`: `case Node[A](..., f: A => Boolean) extends Tree[A]` -- which is exactly the fix the compiler suggests. |
| **Opaque types** [-> T03](T03-newtypes-opaque.md) | An opaque type may carry variance annotations, but they are checked against the **right-hand side**, exactly as for a class. `opaque type IArray[+T] = Array[T]` is rejected (`covariant type parameter T occurs in invariant position in Array[T]`), and adding declared bounds does not relax the check. The stdlib definition is `opaque type IArray[+T] = Array[? <: T]` -- the wildcard is what makes the representation covariance-compatible. |
| **Generics & bounds** [-> T04](T04-generics-bounds.md) | Lower bounds (`B >: A`) are the standard escape hatch for using a covariant type parameter in contravariant position (e.g., method arguments in covariant containers). |
| **Type lambdas** [-> T40](T40-type-lambdas.md) | Type lambda parameters cannot carry variance annotations. Variance can only be declared on named type definitions (`type`, `trait`, `class`). |
| **Given instances** [-> T05](T05-type-classes.md) | Type-class instances for covariant types must be careful: `given Ordering[List[A]]` with covariant `List[+A]` requires that the instance handle the widened type correctly. |
| **Union / intersection types** [-> T02](T02-union-intersection.md) | Covariant type constructors distribute over intersections: `List[A & B] <: List[A] & List[B]`. Contravariant constructors distribute over unions. |

## Gotchas and limitations

1. **Covariant type in contravariant position.** The most common variance error: using `+A` as a method parameter type. The fix is a lower-bounded type parameter: `def add[B >: A](x: B)`. This is required for covariant collections to have `append`/`prepend` methods.
2. **Mutable fields force invariance.** A `var x: A` reads (covariant) and writes (contravariant) `A`, so `A` must be invariant. Use `val` for covariant types, or encapsulate mutation behind a private API.
3. **Java arrays are covariant (unsoundly).** Scala's `Array[A]` is invariant, unlike Java's `T[]` which is covariant. This is a deliberate soundness fix, but it means `Array[Cat]` cannot be passed where `Array[Animal]` is expected.
4. **Type parameter vs. type member variance.** Abstract type members cannot carry variance annotations directly -- `type +T` is a syntax error (`[E095] Syntax Error: =, >:, or <: expected`). Nor is variance inferred for them: a type member is invariant, so `Box { type T = Cat }` is *not* a `Box { type T = Animal }`. Any subtyping between refinements comes from the declared **bounds** instead: `Box { type T <: Cat } <: Box { type T <: Animal }`.
5. **Opaque types do not grant "phantom variance."** `opaque type F[+A] = G[A]` where `G` is invariant does **not** compile: the compiler checks the variance annotation against the underlying right-hand side inside the defining scope, not against the declared bounds. Declaring bounds on the opaque type changes nothing. To expose an invariant carrier covariantly, the representation must itself be variance-compatible -- e.g. `opaque type IArray[+T] = Array[? <: T]`, where the wildcard absorbs `Array`'s invariance.
6. **Contravariant types and `Nothing`.** Since `Nothing` is the bottom type, a `Printer[Nothing]` is the top of the `Printer` hierarchy (contravariance reverses the subtyping). This can be counterintuitive.

## Beginner mental model

Think of variance as answering: **"If I have a box of cats, can I use it where a box of animals is expected?"**

- **Covariant (`+A`):** Yes, a box of cats is a box of animals. Works for read-only containers (you only take things out).
- **Contravariant (`-A`):** The reverse -- a handler of animals is a handler of cats. Works for write-only/consumer types (you only put things in).
- **Invariant (`A`):** Neither -- a mutable box of cats is not a mutable box of animals, because someone could put a dog in.

The Liskov Substitution Principle is the formal justification: if `Cat <: Animal`, then any code expecting an `Animal` must work correctly when given a `Cat`. Variance annotations tell the compiler which type constructors preserve this substitutability and in which direction.

## Common type-checker errors

Note: variance errors carry **no** `[Exxx]` error id -- their header is a bare
`-- Error: <file>:<line>:<col>`. (`E093` is `ExtendFinalClass`, unrelated.)

```
-- Error: Box.scala:2:10 ---
  trait Box[+A]:
    def set(value: A): Unit
                   ^
  covariant type A occurs in contravariant position in type A of parameter value

  Fix: use a lower-bounded type parameter:
    def set[B >: A](value: B): Unit
```

```
-- [E007] Type Mismatch Error ---
  val ref: MutRef[Animal] = MutRef[Cat](Cat("Felix"))
                            ^^^^^^^^^^^^^^^^^^^^^^^^
  Found:    MutRef[Cat]
  Required: MutRef[Animal]

  Fix: MutRef must be invariant because it is mutable. Use an immutable
  wrapper if you need covariance.
```

```
-- Error: Tree.scala:3:43 ---
  enum Tree[+A]:
    case Leaf(value: A)
    case Node(left: Tree[A], right: Tree[A], f: A => Boolean)
                                                ^^^^^^^^^^^^
  covariant type A occurs in contravariant position in type A => Boolean of value f
  enum case Node requires explicit declaration of type A to resolve this issue.
  See an example at https://docs.scala-lang.org/scala3/reference/enums/adts.html#parameter-variance-of-enums

  Fix: give the case its own type parameter and an explicit extends clause,
  as the compiler suggests:
    case Node[A](left: Tree[A], right: Tree[A], f: A => Boolean) extends Tree[A]
```

## Use-case cross-references

- [UC02](../usecases/UC02-domain-modeling.md) Covariant domain hierarchies for sum types and sealed traits
- [UC19](../usecases/UC19-serialization.md) Contravariant type classes for serialization / formatting
- [UC17](../usecases/UC17-variance.md) Designing variance-correct collection APIs
- [UC17](../usecases/UC17-variance.md) Using variance to prevent invalid state transitions in typed state machines

## Release history

The 2004 Scala overview already documented declaration-site variance, with `+` and `-` checked against the positions where parameters occur. Scala 3.0 (2021) kept these rules and applied them to the parameters of its new enum declarations. [Odersky et al., Scala overview (2004)](https://zenger.org/papers/tr_scala.pdf) [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on variance of enum parameters](https://docs.scala-lang.org/scala3/reference/enums/adts.html)

## Source anchors

- [Scala 3 Reference: Variance](https://docs.scala-lang.org/scala3/reference/overview.html)
- [Scala 3 Book: Variance](https://docs.scala-lang.org/scala3/book/types-variance.html)
- [Scala API: Function1[-T1, +R]](https://www.scala-lang.org/api/3.x/scala/Function1.html)
