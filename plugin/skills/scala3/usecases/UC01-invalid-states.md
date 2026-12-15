# Preventing Invalid States

## The Constraint

Check external values once, then construct a type whose public operations preserve the invariant. An incomplete enum match produces warning E029 by default. Enable `-Werror` to reject it.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| Enums / ADTs / GADTs | Closed hierarchies support exhaustiveness checking | [-> T01](../catalog/T01-algebraic-data-types.md) |
| Opaque types | Distinct types over the same representation; prevents mixing | [-> T03](../catalog/T03-newtypes-opaque.md) |
| Union types | Express "one of these" without a common supertype | [-> T02](../catalog/T02-union-intersection.md) |
| Match types | Compute types from types; refine at the type level | [-> T41](../catalog/T41-match-types.md) |
| Erased definitions | Phantom values with zero runtime cost | [-> T27](../catalog/T27-erased-phantom.md) |
| Inline | Compile-time evaluation and branching | [-> T16](../catalog/T16-compile-time-ops.md) |

## Patterns

### 1 — ADT with exhaustive matching

Close off the state space with an `enum`. The compiler warns when a match omits a case. With `-Werror` it rejects the match.

```scala
enum PaymentStatus:
  case Pending
  case Charged(receiptId: String)
  case Refunded(reason: String)
  case Failed(error: String)

def nextAction(s: PaymentStatus): String = s match
  case PaymentStatus.Pending        => "charge the card"
  case PaymentStatus.Charged(id)    => s"send receipt $id"
  case PaymentStatus.Refunded(_)    => "close ticket"
  case PaymentStatus.Failed(err)    => s"alert ops: $err"
  // removing any branch is a compile warning (error under `-Werror`)
```

### 2 — Phantom types to track state

Encode a protocol's state machine in the type system so transitions that skip steps do not compile.

```scala
sealed trait DoorState
sealed trait Open   extends DoorState
sealed trait Closed extends DoorState
sealed trait Locked extends DoorState

class Door[S <: DoorState] private ():
  def close(using S =:= Open):    Door[Closed] = new Door()
  def lock(using S =:= Closed):   Door[Locked] = new Door()
  def unlock(using S =:= Locked): Door[Closed] = new Door()
  def open(using S =:= Closed):   Door[Open]   = new Door()

object Door:
  def apply(): Door[Closed] = new Door()

val d = Door()          // Door[Closed]
val ok = d.lock         // Closed -> Locked, compiles
// d.open.lock          // compile error — cannot lock an Open door
// d.lock.lock          // compile error — already Locked, not Closed
```

### 3 — Opaque types to prevent value mix-ups

Two IDs share the same runtime representation but are incompatible at compile time.

```scala
import scala.annotation.targetName

object ids:
  opaque type UserId  = Long
  opaque type OrderId = Long

  object UserId:
    def apply(v: Long): UserId = v
  object OrderId:
    def apply(v: Long): OrderId = v

  // Both extensions erase to `(Long): Long`, so they need distinct target
  // names to coexist in the same scope.
  extension (id: UserId)
    @targetName("userIdValue") def value: Long = id
  extension (id: OrderId)
    @targetName("orderIdValue") def value: Long = id

import ids.*

def lookupOrder(uid: UserId, oid: OrderId): String = ???

val u = UserId(1)
val o = OrderId(2)
lookupOrder(u, o)   // compiles
// lookupOrder(o, u) // compile error — OrderId ≠ UserId
```

### 4 — GADTs to refine types in pattern match branches

The compiler narrows the type parameter inside each branch, eliminating impossible cases.

```scala
enum Expr[A]:
  case IntLit(value: Int)          extends Expr[Int]
  case BoolLit(value: Boolean)     extends Expr[Boolean]
  case Add(a: Expr[Int], b: Expr[Int]) extends Expr[Int]
  case IfThenElse[T](
    cond: Expr[Boolean], thenE: Expr[T], elseE: Expr[T]
  ) extends Expr[T]

def eval[A](e: Expr[A]): A = e match
  case Expr.IntLit(v)              => v          // A =:= Int here
  case Expr.BoolLit(v)             => v          // A =:= Boolean here
  case Expr.Add(a, b)              => eval(a) + eval(b)
  case Expr.IfThenElse(c, t, f)    => if eval(c) then eval(t) else eval(f)
```

### 5 — Parse, don't validate

Instead of checking a condition and discarding the proof, return a refined type that carries the guarantee. A parser is a function from less-structured input to more-structured output — not just string parsing.

```scala
// Validation: checks and throws away the proof
def validateNonEmpty[A](xs: List[A]): Unit =
  if xs.isEmpty then throw IllegalArgumentException("empty list")

// Parsing: checks and preserves the proof in the return type
import cats.data.NonEmptyList

def parseNonEmpty[A](xs: List[A]): Either[String, NonEmptyList[A]] =
  NonEmptyList.fromList(xs).toRight("list cannot be empty")

// With opaque types — a smart constructor that parses
object domain:
  opaque type PortNumber = Int
  object PortNumber:
    def parse(n: Int): Either[String, PortNumber] =
      if n > 0 && n < 65536 then Right(n)
      else Left(s"invalid port: $n")

    extension (p: PortNumber) def value: Int = p

// Downstream code never needs to re-validate
import domain.*

def connect(port: PortNumber): Unit =
  println(s"Connecting to port ${port.value}")  // always valid
```

**Key insight:** functions returning `Unit` or throwing exceptions after checks are validation — they discard the information. Functions returning a refined type (`Either[E, A]`, `Option[A]`, an opaque type) are parsing — they preserve it. Prefer parsing.

See: [Parse, don't validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)

### 6 — Parse a job at the input boundary

The input adapter supplies optional fields. For JSON input, decode the field types first. [JSON codec example](UC19-serialization.md#1--derive-a-json-codec-with-a-validated-field)

The parser reports each invalid field and its cause. It checks independent fields separately, so one bad field does not hide another. A queued job owns a nonempty list of validated steps. A completed job has a result. The formatter accepts both states, while `firstStep` accepts only a queued job. Copy input sequences before returning to the caller.

```scala,run
//> using dep "org.typelevel::cats-core:2.13.0"
import cats.data.NonEmptyList
import cats.syntax.all.*

final case class FieldError(field: String, reason: String)
type Parsed[A] = Either[NonEmptyList[FieldError], A]

def invalid(field: String, reason: String): NonEmptyList[FieldError] =
  NonEmptyList.one(FieldError(field, reason))

object NonBlank:
  opaque type Text = String
  def parse(field: String, raw: String): Parsed[Text] =
    Either.cond(raw.exists(c => !c.isWhitespace), raw, invalid(field, "blank"))
  extension (text: Text) def value: String = text

import NonBlank.Text

final case class Fields(state: Option[String], steps: Option[scala.collection.Iterable[String]], result: Option[String])

enum Job:
  case Queued(steps: NonEmptyList[Text])
  case Done(result: Text)

object JobService:
  // parMapN and parTraverse keep the errors of each independent check.
  def parse(raw: Fields): Parsed[Job] = raw.state match
    case None => Left(invalid("state", "missing"))
    case Some("queued") =>
      val noResult = Either.cond(raw.result.isEmpty, (), invalid("result", "unexpected for queued"))
      val steps = for
        items <- raw.steps.toRight(invalid("steps", "missing"))
        nonempty <- NonEmptyList.fromList(items.iterator.toList).toRight(invalid("steps", "empty"))
        checked <- nonempty.zipWithIndex.parTraverse { case (step, index) =>
          NonBlank.parse(s"steps[$index]", step)
        }
      yield checked
      (noResult, steps).parMapN((_, checked) => Job.Queued(checked))
    case Some("done") =>
      val noSteps = Either.cond(raw.steps.isEmpty, (), invalid("steps", "unexpected for done"))
      val result = raw.result.toRight(invalid("result", "missing")).flatMap(NonBlank.parse("result", _))
      (noSteps, result).parMapN((_, checked) => Job.Done(checked))
    case Some(other) => Left(invalid("state", s"unknown value '$other'"))

  def firstStep(job: Job.Queued): Text = job.steps.head

  def render(job: Job): String = job match
    case queued: Job.Queued => "queued: " + firstStep(queued).value
    case Job.Done(result) => "done: " + result.value

  def serve(raw: Fields): Parsed[String] = parse(raw).map(render)

@main def jobExample(): Unit =
  val input = scala.collection.mutable.ArrayBuffer("fetch", "publish")
  val queued = Fields(Some("queued"), Some(input), None)
  val parsed = JobService.parse(queued)
  input.clear()
  assert(parsed.map(JobService.render) == Right("queued: fetch"))
  assert(JobService.serve(queued) == Left(invalid("steps", "empty")))
  val invalidJob = queued.copy(steps = Some(List(" ", "fetch", "")), result = Some("early"))
  assert(JobService.serve(invalidJob) == Left(NonEmptyList.of(
    FieldError("result", "unexpected for queued"),
    FieldError("steps[0]", "blank"),
    FieldError("steps[2]", "blank"))))
  val done = Fields(Some("done"), None, Some("artifact"))
  assert(JobService.serve(done) == Right("done: artifact"))
```

## Scala 2 Comparison

| Technique | Scala 2 | Scala 3 |
|---|---|---|
| Sealed hierarchies | `sealed trait` + `case class/object` — same idea, more boilerplate | `enum` — single construct, derives `ordinal`, `values` |
| Phantom types | Worked, but required `sealed trait` trees and dummy implicit evidence | Same encoding, but `erased` definitions ([-> T27](../catalog/T27-erased-phantom.md)) eliminate runtime overhead entirely |
| Preventing value mix-ups | Value classes (`extends AnyVal`) — limited, boxing pitfalls, no multi-field | Opaque types — composable, no boxing in monomorphic use; like any type, an opaque type over a primitive boxes when used as a type argument (e.g. `List[UserId]`), adding no overhead beyond the underlying type |
| GADTs | Supported but pattern matching often required casts; limited type inference | First-class GADT support in match; compiler refines types without casts |
| Exhaustiveness | Worked with `sealed`, but non-exhaustive match was a warning by default | Non-exhaustive match warns by default (error under `-Werror`) |

## When to Use Which Feature

**Start with an `enum` / ADT** when the set of states is small and fixed. This is the default tool — simple, exhaustive, well-understood.

**Reach for phantom types** when you need to enforce a *protocol* or *state machine* across method calls, not just pattern matching on a single value.

**Use opaque types** whenever two values share an underlying type but must not be interchanged (IDs, units of measure, domain primitives). They cost nothing at runtime.

**Use GADTs** when different branches of a data structure carry different type information and you want the compiler to propagate that information into match arms.

**Reserve match types and inline** for cases where the decision must happen entirely at compile time — e.g., selecting a return type based on an input type.
