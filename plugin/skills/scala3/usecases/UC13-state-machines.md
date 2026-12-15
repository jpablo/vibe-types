# Protocol State Machines

## 1. The Constraint

**Enforce valid call ordering and protocol compliance at compile time.**
A builder must be called in a prescribed sequence; a network channel must follow a handshake protocol; a resource must be acquired before use and released after.
Violations should be type errors, not runtime exceptions.

## 2. Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| GADTs | Encode protocol steps as type-indexed constructors; the compiler tracks which step you are in. | [-> T01](../catalog/T01-algebraic-data-types.md) |
| Phantom types via Opaque | Lightweight state tags with zero runtime cost; states exist only in the type system. | [-> T03](../catalog/T03-newtypes-opaque.md) |
| Dependent function types | Return types that depend on the current protocol state, threading state through operations. | [-> T53](../catalog/T53-path-dependent-types.md) |
| Context functions | Supply a capability as an implicit argument to a block. | [-> T42](../catalog/T42-context-functions.md) |
| Erased definitions | Remove state-tag evidence at runtime so protocol enforcement is truly zero-overhead. | [-> T27](../catalog/T27-erased-phantom.md) |

## 3. Patterns

### Pattern A: Store the current builder state

Keep the constructor private. Each stage stores the values it needs. Reusing an earlier builder starts an independent branch.

```scala,run
final case class Person(name: String, age: Int)
final class PersonBuilder[S] private (private val state: S)

object PersonBuilder:
  case object Empty
  final case class Named(name: String)
  def apply(): PersonBuilder[Empty.type] = new PersonBuilder(Empty)
  extension (b: PersonBuilder[Empty.type])
    def setName(name: String): PersonBuilder[Named] = new PersonBuilder(Named(name))
  extension (b: PersonBuilder[Named])
    def setAge(age: Int): PersonBuilder[Person] = new PersonBuilder(Person(b.state.name, age))
  extension (b: PersonBuilder[Person])
    def build: Person = b.state

@main def personExample(): Unit =
  val base = PersonBuilder()
  val ada = base.setName("Ada")
  val grace = base.setName("Grace").setAge(42)
  assert(ada.setAge(36).build == Person("Ada", 36))
  assert(grace.build == Person("Grace", 42))
```

### Pattern B: Require the current state for each transition

Each operation specifies its input and output state. The session accepts only an operation whose input matches its current state.

```scala,run
enum State:
  case Disconnected, Connected, Authenticated

enum Protocol[S <: State, Next <: State]:
  case Connect(host: String) extends Protocol[State.Disconnected.type, State.Connected.type]
  case Auth(token: String) extends Protocol[State.Connected.type, State.Authenticated.type]
  case Query(sql: String) extends Protocol[State.Authenticated.type, State.Authenticated.type]
  case Disconnect() extends Protocol[State.Authenticated.type, State.Disconnected.type]

final class Session[S <: State] private (val history: Vector[String]):
  def step[N <: State](op: Protocol[S, N]): Session[N] =
    val event = op match
      case Protocol.Connect(host) => "connect " + host
      case Protocol.Auth(_) => "authenticate"
      case Protocol.Query(sql) => "query " + sql
      case Protocol.Disconnect() => "disconnect"
    new Session(history :+ event)

object Session:
  def disconnected: Session[State.Disconnected.type] = new Session(Vector.empty)

@main def sessionExample(): Unit =
  val start = Session.disconnected
  val ready = start.step(Protocol.Connect("db")).step(Protocol.Auth("token"))
  val end = ready.step(Protocol.Query("select 1")).step(Protocol.Disconnect())
  assert(end.history == Vector("connect db", "authenticate", "query select 1", "disconnect"))
```

This immutable model permits reuse of an old session value. A live socket also needs an owner that controls aliases and closes it.

A caller can keep an old handle. Give the owner a generation number. Check the number in each operation. Each operation increments the number and returns a new handle. An old handle then gets `Left(StaleHandle)`, and the owner state does not change.

```scala,run
final case class StaleHandle(handleGeneration: Long, currentGeneration: Long)

// The channel owns the generation number and the sent data. Callers get only handles.
final class Channel private ():
  private var generation = 0L
  private var sent = Vector.empty[String]

  // Each operation checks the generation of the handle, then issues a new handle.
  private def send(handleGeneration: Long, data: String): Either[StaleHandle, Channel.Handle] =
    synchronized {
      if handleGeneration != generation then Left(StaleHandle(handleGeneration, generation))
      else
        sent = sent :+ data
        generation += 1
        Right(Channel.Handle(this, generation))
    }

  private def messages: Vector[String] = synchronized(sent)

object Channel:
  def open(): Handle = Handle(new Channel(), 0L)

  // A handle records the generation in which the owner issued it.
  final class Handle private[Channel] (owner: Channel, generation: Long):
    def send(data: String): Either[StaleHandle, Handle] = owner.send(generation, data)
    def messages: Vector[String] = owner.messages

@main def staleHandleExample(): Unit =
  val first = Channel.open()
  val second = first.send("one").toOption.get
  assert(first.send("again") == Left(StaleHandle(0, 1)))
  val third = second.send("two").toOption.get
  assert(third.messages == Vector("one", "two"))
```

When callers use `Conn.closed().listen().accept()`, put the empty parameter list on each operation. The return type determines which method is available next. This in-memory example records the data sent through the established connection.

```scala,run
object Conn:
  def closed(): Closed = new Closed()
  final class Closed private[Conn] ():
    def listen(): Listening = new Listening()
  final class Listening private[Conn] ():
    def accept(): Established = new Established()
  final class Established private[Conn] ():
    private var sent = Vector.empty[String]
    def send(data: String): Unit = sent = sent :+ data
    def messages: Vector[String] = sent

@main def connectionExample(): Unit =
  val conn = Conn.closed().listen().accept()
  conn.send("one")
  conn.send("two")
  assert(conn.messages == Vector("one", "two"))
```

### Pattern C: Dependent Types for Session-Typed Channels

Model send/receive operations whose types depend on the protocol position. A dependent function type lets `next` return a channel in a state determined by the current step.

```scala
// A channel is parameterized by the current protocol step S, available as a value.
trait Channel[S]:
  val proto: S

trait Send[A]:
  type After

trait Recv[A]:
  type After

object Session:
  type Step1 = Send[String] { type After = Step2 }
  type Step2 = Recv[Int]    { type After = Done  }
  type Done  = Unit

  // `ch.proto.After` is a path-dependent type read through the value `ch`:
  // the next channel's state is computed from the current protocol step.
  // The bounds allow `send` only when the step is a `Send`, `recv` only on a `Recv`.
  def send[A](ch: Channel[? <: Send[A]], msg: A): Channel[ch.proto.After] = ???
  def recv[A](ch: Channel[? <: Recv[A]]): (A, Channel[ch.proto.After])    = ???

// The type of the channel after each operation is computed from the protocol,
// preventing out-of-order send/recv at compile time.
```

### Pattern D: Own and close the connection used by the callback

A context function supplies a connection inside a callback. An ordinary closure can retain it. `Using.resource` closes the same reader on return or exception. A delayed read then fails with `IOException`.

```scala,run
import java.io.{BufferedReader, IOException, StringReader}
import scala.util.{Try, Using}

final class DbConnection private (reader: BufferedReader):
  def read(): Option[String] = Option(reader.readLine())

object DbConnection:
  def withDb[A](data: String)(body: DbConnection ?=> A): A =
    Using.resource(new BufferedReader(new StringReader(data))) { reader =>
      body(using new DbConnection(reader))
    }

@main def connectionExample(): Unit =
  assert(DbConnection.withDb("row")(summon[DbConnection].read()).contains("row"))
  val later = DbConnection.withDb("row") { () => summon[DbConnection].read() }
  assert(Try(later()).failed.toOption.exists(_.isInstanceOf[IOException]))
```

## 4. Scala 2 Comparison

| Technique | Scala 2 | Scala 3 |
|---|---|---|
| Phantom state tags | Sealed trait hierarchy with `Nothing`-inhabited types; needed a class per state, no guarantee of erasure. | Opaque types: zero-cost, no classes generated. Erased definitions also available. |
| GADT protocols | GADTs worked in Scala 2 `match`, but exhaustiveness checking was weaker and type inference inside GADT branches was fragile. | Full GADT support with sound exhaustiveness. Enum syntax makes protocol ADTs concise. |
| Dependent types | Path-dependent types via `val`/`type` members, requiring object-style encodings. No dependent *function* types. | Dependent function types (`(x: X) => x.T`) are first-class, simplifying session-type encodings. |
| Scoped capabilities | Implicit parameters for capability tokens, but no context-function syntax and no erasure. | Context functions (`T ?=> U`) supply a capability implicitly. A resource manager controls its lifetime. |

## 5. When to Use Which Feature

| If you need... | Prefer |
|---|---|
| A builder with ordered fields | **Immutable typed stages** (Pattern A). Each stage stores its fields. |
| A complex protocol with branching or loops | **GADT** (Pattern B). Each constructor is a step; the compiler checks exhaustiveness. |
| Return types that depend on the current state | **Dependent function types** (Pattern C). Let the protocol compute the next channel type. |
| Closing a resource after a callback | **Using.resource** (Pattern D). Use capture checking if callers must also be unable to retain a reference. |
| Absolute zero-overhead state tracking | Combine **opaque types** with **erased definitions** so tags and evidence exist only at compile time. |
