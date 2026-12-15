# Error Handling

## The Constraint

Represent failures in a result type or declare the capabilities required to throw them. Callers can still ignore a result or discard a caught exception. Choose between checked exceptions, error ADTs, union-type channels, and capability-based tracking.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| CanThrow capabilities | Lightweight checked exceptions via capability parameters | [-> T12](../catalog/T12-effect-tracking.md) |
| Enums / ADTs | Closed error hierarchies with exhaustive matching | [-> T01](../catalog/T01-algebraic-data-types.md) |
| Union types | Ad-hoc error channels without a common supertype | [-> T02](../catalog/T02-union-intersection.md) |
| Context functions | Propagate error-handling capabilities implicitly through call chains | [-> T42](../catalog/T42-context-functions.md) |
| Capture checking | Track which capabilities a function captures — including error effects | [-> T12](../catalog/T12-effect-tracking.md) |

## Patterns

### 1 — CanThrow for lightweight checked exceptions

Scala 3 experimental feature: methods declare thrown exceptions as capability requirements. Callers must provide the capability or handle the exception.

```scala
import language.experimental.saferExceptions

class ValidationError(msg: String) extends Exception(msg)
class NetworkError(msg: String)    extends Exception(msg)

def validate(input: String)(using CanThrow[ValidationError]): String =
  if input.isEmpty then throw ValidationError("empty input")
  else input.trim

def fetch(url: String)(using CanThrow[NetworkError]): String =
  if !url.startsWith("http") then throw NetworkError(s"bad url: $url")
  else s"content of $url"

def process(url: String)(using CanThrow[ValidationError], CanThrow[NetworkError]): String =
  val clean = validate(url)
  fetch(clean)

// Caller must handle both:
@main def run() =
  try
    val result = process("http://example.com")
    println(result)
  catch
    case e: ValidationError => println(s"Validation: ${e.getMessage}")
    case e: NetworkError    => println(s"Network: ${e.getMessage}")

// Or pass responsibility for NetworkError to the caller.
// Return a ValidationError as a value.
def processOrPropagate(url: String)(using CanThrow[NetworkError]): Either[ValidationError, String] =
  try Right(process(url))
  catch case e: ValidationError => Left(e)
```

If the caller neither catches nor propagates `NetworkError`, the call lacks a capability.

```scala,compile_fail
import language.experimental.saferExceptions
class NetworkError extends Exception
def process()(using CanThrow[NetworkError]): Unit = throw new NetworkError
def caller(): Unit = process()  // error[E172]: missing CanThrow[NetworkError]
```

### 2 — Error ADT with exhaustive matching

Model errors as an `enum`. An incomplete match receives warning E029. Enable `-Werror` to make it a build error.

```scala
enum AppError:
  case NotFound(id: String)
  case Unauthorized(user: String)
  case RateLimited(retryAfter: Int)

case class Result[+A](value: Either[AppError, A]):
  def map[B](f: A => B): Result[B] = Result(value.map(f))
  def flatMap[B](f: A => Result[B]): Result[B] = Result(value.flatMap(a => f(a).value))

def lookup(id: String): Result[String] =
  if id == "42" then Result(Right("found it"))
  else Result(Left(AppError.NotFound(id)))

def handle(r: Result[String]): String = r.value match
  case Right(v)                        => v
  case Left(AppError.NotFound(id))     => s"$id not found"
  case Left(AppError.Unauthorized(u))  => s"$u denied"
  case Left(AppError.RateLimited(sec)) => s"retry in ${sec}s"
  // removing any branch is a compile warning (error under `-Werror`)
```

### 3 — Union type error channels

Combine unrelated error types without a common base class using union types.

```scala
case class ParseError(msg: String)
case class IoError(path: String, cause: String)
case class Timeout(ms: Long)

type Fallible[A] = A | ParseError | IoError | Timeout

def readConfig(path: String): Fallible[Map[String, String]] =
  if !path.endsWith(".conf") then ParseError(s"not a .conf file: $path")
  else if path.contains("missing") then IoError(path, "file not found")
  else Map("key" -> "value")

def useConfig(path: String): String =
  readConfig(path) match
    case m: Map[?, ?]    => s"loaded ${m.size} keys"
    case ParseError(msg) => s"parse error: $msg"
    case IoError(p, c)   => s"IO error on $p: $c"
    case Timeout(ms)     => s"timed out after ${ms}ms"
```

### 4 — Capability-based error tracking with capture checking

Track error-handling capabilities in function types so the compiler knows which effects flow through a computation.

```scala
import language.experimental.captureChecking
import scala.util.control.NonFatal

trait Logger:
  def log(msg: String): Unit

trait ErrorHandler:
  def handle(e: Throwable): Unit

// The returned closure's type captures its dependencies.
// The failure stays in the result, so the caller cannot mistake it for a success.
def riskyOp(using l: Logger^, h: ErrorHandler^): () ->{l, h} Either[Throwable, String] =
  () =>
    l.log("starting risky operation")
    try
      Right("success")
    catch
      case NonFatal(e) =>
        h.handle(e)
        Left(e)

// A pure function captures nothing:
def pureCompute(x: Int): Int = x * 2   // no capabilities needed
```

### 5 — Model the outcome of a remote write

A remote write can succeed, fail, or lose its reply. A lost reply does not prove that the write failed. A retry can then apply the write two times. Give each case its own outcome:

- `Applied` and `Rejected(reason)` come from replies that the service contract documents.
- `Unknown(requestId)` comes from a timeout after the send.
- `Unrecognized(status, raw)` keeps the raw data of any other reply.

Retry `Unknown` only when the receiver checks the request ID. Otherwise, query the status, or keep the outcome for reconciliation. Put a limit on the retries, because a retry can also lose its reply.

```scala,run
import java.util.concurrent.TimeoutException

final case class RequestId(value: String)
final case class Reply(status: Int, body: String)

enum WriteOutcome:
  case Applied
  case Rejected(reason: String)
  case Unknown(requestId: RequestId)
  case Unrecognized(status: Int, raw: String)

// These cases match the documented replies of version 2 of the orders service.
def classify(reply: Reply): WriteOutcome = reply.status match
  case 200 | 201 => WriteOutcome.Applied
  case 409 | 422 => WriteOutcome.Rejected(reply.body)
  case other     => WriteOutcome.Unrecognized(other, reply.body)

// The boundary sends the request. A timeout after the send means the write possibly occurred.
def write(id: RequestId, send: RequestId => Reply): WriteOutcome =
  try classify(send(id))
  catch case _: TimeoutException => WriteOutcome.Unknown(id)

// What the receiver documents for a repeated request ID.
enum Contract:
  case DeduplicatesRequestId, StatusQuery, NoGuarantee

enum Next:
  case Done
  case Retry(requestId: RequestId)
  case QueryStatus(requestId: RequestId)
  case Reconcile(outcome: WriteOutcome)

def next(outcome: WriteOutcome, contract: Contract): Next = outcome match
  case WriteOutcome.Applied | WriteOutcome.Rejected(_) => Next.Done
  case WriteOutcome.Unknown(id) => contract match
    case Contract.DeduplicatesRequestId => Next.Retry(id)
    case Contract.StatusQuery           => Next.QueryStatus(id)
    case Contract.NoGuarantee           => Next.Reconcile(outcome)
  case WriteOutcome.Unrecognized(_, _) => Next.Reconcile(outcome)

@main def outcomeExample(): Unit =
  val id = RequestId("order-17")
  val lost = write(id, _ => throw TimeoutException("no reply after send"))
  assert(lost == WriteOutcome.Unknown(id))
  assert(next(lost, Contract.DeduplicatesRequestId) == Next.Retry(id))
  assert(next(lost, Contract.StatusQuery) == Next.QueryStatus(id))
  assert(next(lost, Contract.NoGuarantee) == Next.Reconcile(lost))
  assert(write(id, _ => Reply(201, "")) == WriteOutcome.Applied)
  assert(write(id, _ => Reply(409, "duplicate order")) == WriteOutcome.Rejected("duplicate order"))
  val odd = write(id, _ => Reply(500, "<html>error</html>"))
  assert(odd == WriteOutcome.Unrecognized(500, "<html>error</html>"))
  assert(next(odd, Contract.DeduplicatesRequestId) == Next.Reconcile(odd))
```

## Scala 2 Comparison

| Technique | Scala 2 | Scala 3 |
|---|---|---|
| Checked exceptions | Not available; Java checked exceptions erased by Scala's type system | `CanThrow` capabilities — opt-in checked exceptions without Java's verbosity |
| Error ADTs | `sealed trait` + `case class`; same pattern, more boilerplate | `enum` — concise, with `ordinal` and `values` for free |
| Union-typed errors | Not expressible; required `Either` nesting or `Coproduct` from Shapeless | `A \| E1 \| E2` — direct, flat, no wrapper types |
| Capability tracking | Not available; manual discipline or effect libraries (ZIO, Cats Effect) | Capture checking tracks capabilities in types; compiler-enforced |
| Exhaustiveness on errors | Worked with `sealed`, but warnings were easy to suppress | `enum` closes the set of alternatives. Use `-Werror` for enforcement. |

## When to Use Which Feature

**Use `CanThrow`** when you want lightweight checked exceptions without the ceremony of wrapping everything in `Either`. Best for applications where exceptions are the natural error model but you want the compiler to verify they are caught. Note: this is still experimental.

**Use error ADTs** when errors are a core part of your domain model — each variant carries meaningful data, and callers must handle every case. This is the most common and portable approach.

**Use union types** when errors come from different libraries or domains with no shared base class and you want to avoid wrapper types. Union types compose naturally: just add `| NewError` to the return type.

**Use capture checking** in systems where tracking which side effects a function may perform is as important as tracking its error modes. This is the most advanced option and is experimental.

**Combine approaches**: use ADTs for your domain errors, union types at API boundaries where multiple domains meet, and `CanThrow` for infrastructure exceptions that should not pollute domain types.
