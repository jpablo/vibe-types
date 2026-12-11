# Functor, Applicative, and Monad

> **Since:** For-comprehensions documented in 2004. Cats 2.6.1 was the first release for stable Scala 3.

## What it is

Functor, Applicative, and Monad form the core abstraction hierarchy for working with values in a computational context (`F[_]`). A **Functor** provides `map` to transform the value inside a context without changing the context's shape. An **Applicative** extends Functor with `pure` (lifting a plain value into the context) and `ap` (applying a function inside a context to a value inside a context). A **Monad** extends Applicative with `flatMap` (sequencing computations where each step can depend on the previous result).

Scala's standard library has limited built-in support — `Option`, `List`, `Either`, and `Future` all provide `map` and `flatMap` methods, and for-comprehensions desugar directly to `flatMap`/`map`/`withFilter` chains. However, there is no `Functor`, `Applicative`, or `Monad` trait in the stdlib. The **cats** library provides the full hierarchy with lawful type-class instances, enabling generic programming over any monadic effect.

## What constraint it enforces

**Code written against `Functor[F]`, `Applicative[F]`, or `Monad[F]` bounds can only use the operations provided by that abstraction level, ensuring the minimum capability required is declared and that implementations satisfy the associated laws (identity, composition, associativity).**

## Minimal snippet

```scala
import cats.Monad
import cats.syntax.all.*

def combine[F[_]: Monad](fa: F[Int], fb: F[Int]): F[Int] =
  for
    a <- fa
    b <- fb
  yield a + b

// Works with any Monad: Option, List, Either, IO, ...
val optResult = combine(Option(1), Option(2))       // Some(3)
val listResult = combine(List(1, 2), List(10, 20))  // List(11, 21, 12, 22)
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **For-comprehensions** | `for { a <- fa; b <- fb } yield expr` desugars to `fa.flatMap(a => fb.map(b => expr))`. This is Scala's do-notation equivalent. |
| **Type classes / givens** [-> T05](T05-type-classes.md) | `Functor`, `Applicative`, `Monad` are type classes provided via `given` instances. `[F[_]: Monad]` is a context bound requiring evidence. |
| **Type lambdas** [-> T04](T04-generics-bounds.md) | When `F` has more than one type parameter (e.g., `Either[E, A]`), a type lambda `[A] =>> Either[E, A]` adapts it to the `F[_]` shape required by Monad. |
| **Monad transformers** [-> T55](T55-monad-transformers.md) | `EitherT`, `OptionT`, `StateT` stack monadic effects, each requiring the underlying `F` to be a Monad. |
| **Tagless final** [-> T56](T56-tagless-final.md) | Algebras parameterized by `F[_]: Monad` can be interpreted with different effect types, separating description from execution. |
| **Higher-kinded types** | Scala 3 supports higher-kinded type parameters (`F[_]`) natively, which is essential for expressing Functor/Monad abstractions. |

## Gotchas and limitations

1. **No stdlib Monad trait.** Scala's standard library does not define `Functor`, `Applicative`, or `Monad` as traits. You must use cats (or a similar library) for the type-class hierarchy. The stdlib only provides the concrete methods (`map`, `flatMap`) on individual types.

2. **For-comprehension limitations.** For-comprehensions require `flatMap`, `map`, and optionally `withFilter` as concrete methods. They do not dispatch through a type-class instance — they call the methods directly on the object. To use for-comprehensions with a cats `Monad` instance, import `cats.syntax.flatMap.*` and `cats.syntax.functor.*`.

3. **Applicative vs Monad.** `Applicative` allows independent computations; `Monad` implies sequencing. Using `Monad` when `Applicative` suffices over-constrains your code — combining independent values with `(fa, fb).mapN(_ + _)` needs only an `Applicative[F]` bound. Actual *parallel* execution is a further step and a different type class: `(ioA, ioB).parMapN(...)` is tuple syntax (there is no `IO.parMapN`) and it requires `Parallel`/`NonEmptyParallel`, not `Applicative` — an `Applicative` bound alone fails with "No given instance of type `cats.NonEmptyParallel[F]`".

4. **Law compliance is not enforced by the compiler.** Nothing prevents you from writing a `Monad` instance that violates associativity or left/right identity. Use `cats.laws` and discipline tests to verify law compliance.

5. **Future is lawful but not referentially transparent.** cats-core does ship (and law-test) a `Monad[Future]`, given an `ExecutionContext`. The real problem is that `Future(x)` starts running the moment it is constructed, so substitution breaks: replacing two occurrences of a `Future(...)` expression with a single `val` changes behaviour, because the `val` runs once and shares its result. Use cats-effect `IO` for a lazy, referentially transparent alternative.

## Beginner mental model

Think of `F[_]` as a **container or context**: `Option` is a context that might be empty, `List` is a context with multiple values, `IO` is a context of deferred side effects. **Functor** lets you reach inside and transform the value (`map`). **Applicative** lets you combine multiple independent containers. **Monad** lets you chain steps where each step depends on the previous result (`flatMap`). For-comprehensions are syntactic sugar that makes monadic chaining read like imperative code.

## Example A -- Generic validation with Applicative

```scala
import cats.data.ValidatedNel
import cats.syntax.all.*

type V[A] = ValidatedNel[String, A]

val name: V[String] = "name must not be empty".invalidNel
val age: V[Int] = "age must be positive".invalidNel

val person = (name, age).mapN((n, a) => s"$n is $a")
// Invalid(NonEmptyList("name must not be empty", "age must be positive"))
// Both errors accumulate — Applicative, not Monad
// (a Monad would short-circuit on the first failure and report only one)
```

## Example B -- Effect-polymorphic service

```scala
import cats.Monad
import cats.syntax.all.*

trait UserRepo[F[_]]:
  def find(id: Long): F[Option[String]]

def greetUser[F[_]: Monad](repo: UserRepo[F], id: Long): F[String] =
  repo.find(id).map:
    case Some(name) => s"Hello, $name"
    case None       => "User not found"
```

## For-comprehensions (Scala's do-notation)

Scala's `for`-comprehensions desugar to `flatMap`/`map`/`withFilter` chains. This is the primary way to write monadic code in Scala — it makes sequential, dependent computations read like imperative code.

```scala
def findUser(id: Long): Option[String] = Some("alice")
def getEmail(user: String): Option[String] = Some(s"$user@example.com")
def sendWelcome(email: String): Option[Unit] = Some(())
val id = 1L

// This for-comprehension:
for
  user  <- findUser(id)
  email <- getEmail(user)
  _     <- sendWelcome(email)
yield email

// Desugars to:
findUser(id).flatMap(user =>
  getEmail(user).flatMap(email =>
    sendWelcome(email).map(_ => email)
  )
)
```

**Key desugaring rules:**
- `<-` bindings → `flatMap` (except the last, which uses `map`)
- `if` guards → `withFilter`
- `=` bindings → value definitions inside the chain
- `yield` → the `map` expression for the final value

For-comprehensions work with **any type** that has `flatMap` and `map` methods — not just collections. `Option`, `Either`, `Future`, and `IO` all define them concretely, so they work as-is. An abstract `F[_]: Monad` has no such methods of its own: it works only once `cats.syntax.all.*` is imported to supply them as extension methods (see gotcha 2).

```scala
case class Order(total: Double)
case class Payment(amount: Double)
case class Receipt(id: String)

def findOrder(orderId: String): Either[Error, Order] = Right(Order(42.0))
def chargeCard(total: Double): Either[Error, Payment] = Right(Payment(total))
def generateReceipt(order: Order, payment: Payment): Either[Error, Receipt] =
  Right(Receipt("r-1"))

// Error handling reads like imperative code
def processOrder(orderId: String): Either[Error, Receipt] =
  for
    order   <- findOrder(orderId)
    payment <- chargeCard(order.total)
    receipt <- generateReceipt(order, payment)
  yield receipt
```

## Use-case cross-references

- [-> UC01](../usecases/UC01-invalid-states.md) -- Applicative validation accumulates errors without short-circuiting, preventing partial state.
- [-> UC09](../usecases/UC09-builder-config.md) -- Monadic chaining in for-comprehensions builds complex configurations step by step.
- [-> UC11](../usecases/UC11-effect-tracking.md) -- Monad constraints on `F[_]` track which effects a computation requires.
- [-> UC13](../usecases/UC13-state-machines.md) -- State monad encodes state transitions as pure monadic computations.

## Release history

The 2004 Scala overview already describes for-comprehensions translated to methods including `map` and `flatMap`. Cats 1.0.0 (2017) was a stability milestone for the library type classes in these examples. Cats 2.6.1 (2021) was the first Cats release published for stable Scala 3. [Odersky et al., Scala overview (2004)](https://zenger.org/papers/tr_scala.pdf) [Cats 1.0.0 announcement](https://typelevel.org/blog/cats-1.0.0.html) [Cats 2.6.1 release notes](https://github.com/typelevel/cats/releases/tag/v2.6.1)

## Source anchors

- [cats Monad documentation](https://typelevel.org/cats/typeclasses/monad.html)
- [cats Functor documentation](https://typelevel.org/cats/typeclasses/functor.html)
- [cats Applicative documentation](https://typelevel.org/cats/typeclasses/applicative.html)
- Scala 3 reference: "Contextual Abstractions — Context Bounds"
