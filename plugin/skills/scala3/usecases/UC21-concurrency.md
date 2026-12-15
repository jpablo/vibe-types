# Concurrency (via Libraries)

## The Constraint

A scope ties child tasks to an owner. Shared state still needs synchronization. Two fibers can lose updates to an ordinary `var`. A `Ref.update` operation makes the entire change atomic. Separate `get` and `set` calls can still lose an update.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| Effect tracking | Library effect types (`IO`, `ZIO`, `Task`) encode side effects in the type signature | [-> T12](../catalog/T12-effect-tracking.md) |
| Type classes | `Concurrent`, `Async`, `Temporal` hierarchies constrain which effects a function may use | [-> T05](../catalog/T05-type-classes.md) |
| Context functions | Thread capabilities (scopes, runtimes) implicitly through call chains | [-> T42](../catalog/T42-context-functions.md) |
| Opaque types | Zero-cost wrappers for fiber IDs, refs, and scoped tokens | [-> T03](../catalog/T03-newtypes-opaque.md) |

## Patterns

### 1 — ZIO effect types for typed concurrency

ZIO encodes the environment, error channel, and success type. Concurrent combinators are type-safe.

```scala
import zio.*

// ZIO[R, E, A]: needs environment R, may fail with E, succeeds with A
val fetchUser: ZIO[Any, Throwable, String] = ZIO.attempt("Alice")
val fetchOrder: ZIO[Any, Throwable, Int]   = ZIO.attempt(42)

// Run in parallel — types compose:
val both: ZIO[Any, Throwable, (String, Int)] =
  fetchUser.zipPar(fetchOrder)

// Fibers are typed:
val forked: ZIO[Any, Nothing, Fiber[Throwable, String]] =
  fetchUser.fork

// Structured concurrency with scoped fibers:
val scoped: Task[String] =
  ZIO.scoped {
    for
      fiber <- fetchUser.forkScoped
      result <- fiber.join
    yield result
  }
```

### 2 — Keep a resource open until child cleanup finishes

Place both tasks inside `Resource.use`. If one task fails, `parTupled` cancels its sibling and waits for the sibling's finalizer. The outer resource then closes. A child started elsewhere needs its own lifetime management.

This example uses `Deferred` to hold cleanup open and `Ref.update` to record events. It checks the order without sleeps. The timed waits make a missing signal visible.

Cats Effect sends an error from an `onCancel` finalizer only to `reportFailure`. The owner does not see that error. Thus the worker completes a `Deferred` with `cleanup.attempt`, and the owner reads it. The owner returns the peer result and the cleanup outcome together.

```scala,run
//> using dep "org.typelevel::cats-effect:3.7.0"
import cats.effect.*
import cats.effect.implicits.*
import cats.syntax.all.*
import java.io.{BufferedWriter, StringWriter}
import scala.concurrent.duration.*

object OwnerExample extends IOApp.Simple:
  def run: IO[Unit] =
    val failure = new IllegalStateException("peer failed")
    val output = new StringWriter()
    for
      started <- Deferred[IO, Unit]
      cleaning <- Deferred[IO, Unit]
      finish <- Deferred[IO, Unit]
      cleanupOutcome <- Deferred[IO, Either[Throwable, Unit]]
      events <- Ref.of[IO, List[String]](Nil)
      resource = Resource.make(IO(new BufferedWriter(output))) { writer =>
        IO(writer.close()) *> events.update(_ :+ "closed")
      }
      owner = resource.use { writer =>
        val cleanup = finish.get.timeout(5.seconds) *>
          IO(writer.write("cleanup")) *> events.update(_ :+ "cleaned")
        val worker = (started.complete(()) *> IO.never[Unit]).onCancel {
          cleaning.complete(()) *> cleanup.attempt.flatMap(cleanupOutcome.complete).void
        }
        val peer = started.get *> IO.raiseError[Unit](failure)
        (worker, peer).parTupled.void.attempt.product(cleanupOutcome.tryGet)
      }
      _ <- owner.background.use { join =>
        for
          _ <- cleaning.get.timeout(5.seconds)
          before <- events.get
          _ <- IO(assert(before.isEmpty))
          _ <- finish.complete(())
          (peerResult, cleanupResult) <- join.flatMap(_.embedNever).timeout(5.seconds)
          _ <- IO(assert(peerResult == Left(failure) && cleanupResult == Some(Right(()))))
        yield ()
      }
      after <- events.get
      _ <- IO(assert(after == List("cleaned", "closed") && output.toString == "cleanup"))
    yield ()

```

For shared counters, keep the read and write in the same operation.

```scala,run
//> using dep "org.typelevel::cats-effect:3.7.0"
import cats.effect.*
import cats.syntax.all.*

object CounterExample extends IOApp.Simple:
  def run: IO[Unit] =
    for
      count <- Ref.of[IO, Int](0)
      _ <- (count.update(_ + 1), count.update(_ + 1)).parTupled
      value <- count.get
      _ <- IO(assert(value == 2))
    yield ()
```

### 3 — Akka Typed actors for message-typed concurrency

Akka Typed actors accept only messages matching their declared protocol type.

```scala ignore
import akka.actor.typed.*
import akka.actor.typed.scaladsl.*

enum Command:
  case Greet(name: String, replyTo: ActorRef[Greeting])
  case Stop

case class Greeting(message: String)

val greeter: Behavior[Command] = Behaviors.receive { (ctx, msg) =>
  msg match
    case Command.Greet(name, replyTo) =>
      replyTo ! Greeting(s"Hello, $name!")
      Behaviors.same
    case Command.Stop =>
      Behaviors.stopped
}
// Given an ActorRef[Command], sending it a String is a type error.
```

### 4 — Ox for structured concurrency with scoped threads

Ox uses Scala 3 context functions and scoped values for structured concurrency on JDK 21+ virtual threads.

```scala ignore
import ox.*

// Structured scope — all forks must complete before the scope exits:
val result: (String, Int) = supervised {
  val f1 = fork(fetchName())
  val f2 = fork(fetchAge())
  (f1.join(), f2.join())
}

def fetchName(): String = "Alice"
def fetchAge(): Int = 30

// raceSuccess returns the first successful result and cancels the other tasks:
val fastest: String = supervised {
  raceSuccess(
    () => { Thread.sleep(100); "slow" },
    () => "fast"
  )
}
```

## Scala 2 Comparison

| Technique | Scala 2 | Scala 3 |
|---|---|---|
| Effect types | ZIO and Cats Effect worked on 2.12/2.13; same pattern | Same libraries target Scala 3; context functions simplify capability passing |
| Akka Typed | Available from Akka 2.6 on Scala 2 | Same API; `enum` makes protocol definitions cleaner |
| Structured concurrency | Library-only (ZIO scopes, Cats Resource) | Ox leverages Scala 3 context functions + JDK 21 virtual threads |
| Thread safety markers | No built-in Send/Sync; convention-based | Still no built-in markers; capture checking (experimental) may add compiler-tracked capabilities |

## When to Use Which Feature

**Use ZIO** when you want a batteries-included effect system with typed errors, layers for dependency injection, and built-in concurrency primitives. Best for applications that fully commit to the ZIO ecosystem.

**Use Cats Effect** when you want to write polymorphic code that abstracts over the effect type. Ideal for libraries and teams already using the Typelevel stack.

**Use Akka Typed** for actor-based systems where concurrency is modeled as typed message passing between long-lived entities.

**Use Ox** for straightforward structured concurrency on virtual threads without the overhead of a full effect system. Best for applications on JDK 21+ that prefer imperative style with safety guarantees.
