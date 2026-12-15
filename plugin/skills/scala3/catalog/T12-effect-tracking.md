# Capture Checking, `CanThrow`, and Pure Functions

> **Status** Experimental. The examples use Scala 3.10.1 and the language imports shown.

## What it is

Capture checking records which capabilities a value can retain. A capability gives access to an operation or resource, such as writing to an open file. A *capture set* is the part of a type that records this access. Enable the checks with `import scala.language.experimental.captureChecking`.

## Capture sets and `any`

`T^{c, d}` describes a value of type `T` that may retain the capabilities `c` and `d`. A value with a smaller capture set can be used where a larger set is allowed. The compiler also follows indirect captures. If `c` itself retains `d`, the compiler can account for access to `d` through `c`. [Capture sets and subtyping](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/basics.html#subtyping-and-subcapturing)

`any` is the top capability for its scope. `T^` is short for `T^{any}` and allows captures without listing them by name. The meaning of `any` depends on its position in a type. For example, a parameter capture set can stand for capabilities supplied by the caller. A local capture set can cover capabilities from the same scope or an enclosing one. The compiler rejects a value if its capture set would let a capability escape its scope. [Scoped capabilities](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/scoped-capabilities.html)

| Function type | What the function can retain |
| --- | --- |
| `A -> B` | No tracked capabilities. Scala calls this a pure function type, but it can still use untracked global effects. |
| `A ->{c, d} B` | The named capabilities `c` and `d`. |
| `A => B` | Unspecified captures. This is short for `A ->{any} B`. |

A function with an empty capture set can still use a capability that it receives as an argument. [Function types](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/overview.html#function-types)

In a function result type, `T^` uses the enclosing scope's `any`. A result type of `T^{fresh}` gives each call its own capture bound. [Function result capture sets](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/scoped-capabilities.html#parameter-and-result-anys-in-function-types)

### Example of writing to an open file

Suppose a helper opens a log file, passes its stream to a callback, and closes the stream when the callback finishes. Inside the callback, a function called `write` writes one byte. Its capture set names the stream. Assigning that function to `action` widens the set to `{any}`. The callback calls `action` and returns `Unit`, which carries no reference to the stream.

```scala
import scala.language.experimental.captureChecking
import scala.caps.any
import java.io.FileOutputStream

def usingLogFile[A](use: FileOutputStream^ => A): A =
  val logFile = FileOutputStream("log")
  try use(logFile)
  finally logFile.close()

def writeNow(): Unit = usingLogFile { file =>
  val write: () ->{file} Unit = () => file.write(65)
  val action: () ->{any} Unit = write
  action()
}
```

Return `action` itself and the caller would receive a function that could try to write to the closed stream. The compiler rejects the callback even with the capture widened to `any`.

```scala,compile_fail
import scala.language.experimental.captureChecking
import scala.caps.any
import java.io.FileOutputStream

def usingLogFile[A](use: FileOutputStream^ => A): A =
  val logFile = FileOutputStream("log")
  try use(logFile)
  finally logFile.close()

val delayed = usingLogFile { file => // error[E007]: A capture outlives the callback.
  val write: () ->{file} Unit = () => file.write(65)
  val action: () ->{any} Unit = write
  action
}
```

## Separation checking

Enable separation checking with `import scala.language.experimental.separationChecking` in addition to capture checking. It checks for conflicting access through *aliases*, which are different references to the same capability. The compiler tracks the set hidden by each `any`, including the `any` that `^` and `=>` imply. When one `any` hides an exclusive capability, the compiler restricts access through other visible references and checks for overlap with other hidden sets. It follows indirect captures as well. [Separation checking](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/separation-checking.html)

For a class `C` that extends `caps.Mutable`, use `C` for read-only access and `C^` for access that permits updates. An `update` method requires exclusive access to its receiver. For a mutable capability `x`, the checker uses `x.rd` for read-only access. Exclusive access to `x` conflicts with either kind of access to the same capability. Two read-only aliases can coexist. Capabilities that extend `caps.SharedCapability` are exempt from separation checks. [Stateful capabilities](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/mutability.html)

At a method call, the compiler checks that a parameter's `any` hides capabilities that are separate from the capabilities used by the other arguments. A parameter's capture set can explicitly name another parameter to allow sharing. When a method returns `T^`, its hidden exclusive capabilities must also be separate from those the caller can still use. A `consume` parameter lets the method take over access from the caller. [Rules for calls and results](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/separation-checking.html#checking-applications)

### Example of updating a counter

Suppose a factory creates a mutable counter. We store the result in `original`, then assign it to `current` with the wider type `Counter^`. This hides `original` under the capture set of `current`. The compiler accepts an increment and a read through `current`.

```scala
import scala.language.experimental.captureChecking
import scala.language.experimental.separationChecking
import scala.caps.Mutable

final class Counter(initial: Int) extends Mutable:
  private var count = initial
  def read: Int = count
  update def increment(): Unit = count += 1

object Counter:
  def create(initial: Int): Counter^ = new Counter(initial)

def nextCount(): Int =
  val original = Counter.create(0)
  val current: Counter^ = original
  current.increment()
  current.read
```

Read through `original` while `current` is in scope and the compiler reports a separation failure. With only the capture-checking import, that last read compiles.

```scala,compile_fail
import scala.language.experimental.captureChecking
import scala.language.experimental.separationChecking
import scala.caps.Mutable

final class Counter(initial: Int) extends Mutable:
  private var count = initial
  def read: Int = count
  update def increment(): Unit = count += 1

object Counter:
  def create(initial: Int): Counter^ = new Counter(initial)

def nextCount(): Int =
  val original = Counter.create(0)
  val current: Counter^ = original
  current.increment()
  original.read // error: Separation failure
```

## Checked exceptions

With `scala.language.experimental.saferExceptions`, throwing a checked exception of type `E` requires a `CanThrow[E]` capability. A method result type `R throws E` adds an erased `using CanThrow[E]` parameter. A `try` expression supplies the capability in its body for exceptions handled by a simple typed `catch` clause. Capture checking also checks that this capability stays within the `try` body. [Checked exceptions](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/checked-exceptions.html)

### Example of a checked exception handler

Suppose a calculation throws `LimitExceeded` for inputs at or above a limit. The handler returns the exception in a `Left`, so the caller sees the failure. The `try` body supplies the capability that the calculation needs when `map` calls it.

```scala
import scala.language.experimental.captureChecking
import scala.language.experimental.saferExceptions

class LimitExceeded extends Exception

def square(x: Double): Double throws LimitExceeded =
  if x < 1e9 then x * x else throw LimitExceeded()

def sumSquares(xs: List[Double]): Either[LimitExceeded, Double] =
  try Right(xs.map(square).sum)
  catch case e: LimitExceeded => Left(e)
```

If the `try` body returns a function that calls `square` later, the function would retain the exception capability after leaving the handler. With both imports, the compiler reports that the capability is outside the function's allowed capture set.

```scala,compile_fail
import scala.language.experimental.captureChecking
import scala.language.experimental.saferExceptions

class LimitExceeded extends Exception

def square(x: Double): Double throws LimitExceeded =
  if x < 1e9 then x * x else throw LimitExceeded()

def delayed(): () => Either[LimitExceeded, Double] =
  try () => Right(square(1e9)) // error[E223]: The function cannot retain the local CanThrow capability.
  catch case e: LimitExceeded => () => Left(e)
```

## Gotchas and limitations

- A reference to a method can become a function value that captures its receiver. Accessing a lazy val can also require the capabilities used by its initializer.
- In type position `->` and `?->` denote pure functions and pure context functions. They remain identifiers in term position, as in `Map("x" -> 1)`.
- `A -> B` excludes only tracked capabilities. Capture checking tracks capability values, such as the `FileOutputStream^` parameter above. A function of type `Int -> Int` can still call `println`, read the clock, or write a global `var`. These are not capability values.
- Importing `unsafeExceptions.canThrowAny` provides a general exception capability and bypasses safer-exception checks. [Safer exceptions](https://docs.scala-lang.org/scala3/reference/experimental/canthrow.html)

## Recommended libraries

| Library | Role | Link |
|---|---|---|
| **cats-effect** | IO monad with fiber-based concurrency, resource safety, and cancellation | [typelevel.org/cats-effect](https://typelevel.org/cats-effect/) |
| **zio** | ZIO effect type with built-in dependency injection, typed errors, and structured concurrency | [zio.dev](https://zio.dev/) |
| **ox** | Structured concurrency for direct-style Scala 3 on virtual threads | [github.com/softwaremill/ox](https://github.com/softwaremill/ox) |

## Related techniques and use cases

- `throws E1 | E2` uses a union of exception types. [T02 · Union and intersection types](T02-union-intersection.md)
- `CanThrow` is erased at runtime. [T27 · Erased and phantom types](T27-erased-phantom.md)
- Safer exceptions track which checked exceptions code can throw. [UC08 · Error handling](../usecases/UC08-error-handling.md)
- Explicit nulls track where values can be null. [UC16 · Nullability](../usecases/UC16-nullability.md)
- Capture checking can track access to capabilities for I/O and mutation. [UC11 · Effect tracking](../usecases/UC11-effect-tracking.md)

## Release history

Scala 3.1 (2021) added experimental safer exceptions with `CanThrow` capabilities. Scala 3.2.2 (2023) shipped the experimental `captureChecking` and `pureFunctions` imports. Scala 3.8 (2026) added experimental separation checking and adapted the standard library for capture checking. [Scala 3.1.0 release notes](https://github.com/scala/scala3/releases/tag/3.1.0) [Scala 3.2.2 feature declarations](https://github.com/scala/scala3/blob/3.2.2/library/src/scala/runtime/stdLibPatches/language.scala) [Scala 3.8 announcement](https://www.scala-lang.org/news/3.8/)
