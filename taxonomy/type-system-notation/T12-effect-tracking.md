# T12 · Effect tracking and capabilities

An **effect** is an action a computation can perform, such as writing a file. An **effect annotation** gives an upper bound on those actions. A **capability** is a value that supplies access to an operation. A **capture set** records the capabilities a value may retain.

## Call an operation through a capability

```text
Γ ⊢ c : C
C exposes op : A → B
Γ ⊢ x : A
──────────────────────────────────────────────────────────  Capability use
Γ ⊢ c.op(x) : B
```

The capability supplies the operation at that use site. The body can also use other operations available in its context.

## Check an effect bound

For a type system with effect sets, `Γ ⊢ e : T ! ε` means that `e` returns `T` and may perform effects in `ε`.

```text
Γ ⊢ e : T ! ε
every effect in ε is permitted by the context
──────────────────────────────────────────────────────────  Effect checking
the context admits the computation e
```

A result type `Result[E, T]` can carry a successful `T` or an error `E`. If a caller propagates the error, its own return type must also admit that outcome.

## Widen a capture bound and check its scope

A closure can retain capabilities that its body uses from the enclosing context. Write `T^K` for a type `T` with capture bound `K`. A bound `L` covers `K` if `L` permits every capture allowed by `K`. For explicit sets of capability names, `K ⊆ L` is sufficient.

```text
Γ ⊢ v : T^K       L covers K in Γ
─────────────────────────────────────────────  Widen a capture bound
Γ ⊢ v : T^L

Γ ⊢ v : T^K
L covers K at the boundary
the receiving scope admits T^L and permits retaining every capture in K
──────────────────────────────────────────────────────────────────────  Scope check
v may cross the scope boundary with type T^L
```

The scope check applies to capabilities reached through other captures and to those whose names the result type hides. A function with an empty capture set can use capabilities supplied when it is called.

## Require separate access

When a checker requires two uses to be separate, let `K` and `L` contain the capability identities that each use can reach, including through indirect captures. Two references to the same capability are aliases. Write `exclusive(K)` for the identities in `K` for which the first use has exclusive access, and define `exclusive(L)` in the same way for the second use.

```text
exclusive(K) ∩ L = ∅        K ∩ exclusive(L) = ∅
─────────────────────────────────────────────  Separation
the two uses satisfy the separation requirement
```

Two uses that only read can share a capability. A capability that one use can access exclusively must be outside the other use's reach.

## Example of writing a message

Suppose a function sends text to a destination provided by the caller. The destination can supply `write : Text → Unit` through a `Sink` or callback. Lean describes printing as an action of type `IO Unit`. A plain `Unit` result cannot stand for that action. Rust's writer can fail, so the example returns `io::Result<()>`. A caller may propagate that error with `?` when its signature admits it. A caller that returns only `()` fails the propagation check.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3.10.1 | Context parameter and capture checking | The caller supplies a `Sink` to `emit`. Capture checking can also track access retained by a callback. | [Scala 3 T12](../../plugin/skills/scala3/catalog/T12-effect-tracking.md) |
| Python | Callable argument | The writer's parameter type is checked at the call. | [Python T12](../../plugin/skills/python/catalog/T12-effect-tracking.md) |
| Rust | `Write` bound and `Result` | The writer grants access. The caller can propagate the I/O error only through a compatible return type. | [Rust T12](../../plugin/skills/rust/catalog/T12-effect-tracking.md) |
| Lean 4 | `IO` result | The body can call `IO.println`. A pure `Unit` annotation rejects the resulting `IO Unit` action. | [Lean 4 T12](../../plugin/skills/lean/catalog/T12-effect-tracking.md) |
| TypeScript | Structural capability | The body can call the supplied `write` member with a string. | [TypeScript T12](../../plugin/skills/typescript/catalog/T12-effect-tracking.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Sink { def write(s: String): Unit }
def emit(s: String)(using out: Sink): Unit = out.write(s)
def run(out: Sink): Unit = emit("ok")(using out)
```

### Python

```python
from collections.abc import Callable

def emit(out: Callable[[str], None], message: str) -> None:
    out(message)
    out(1)  # error[reportArgumentType]
```

### Rust

```rust
use std::io::{self, Write};
fn emit(out: &mut impl Write, text: &str) -> io::Result<()> {
    out.write_all(text.as_bytes())
}

fn forward(out: &mut impl Write) -> io::Result<()> {
    emit(out, "ok")?;
    Ok(())
}

fn no_error_result(out: &mut impl Write) {
    emit(out, "ok")?; // error[E0277]
}
```

### Lean 4

```lean
def emit (s : String) : IO Unit := IO.println s
def pureResult (s : String) : Unit := emit s -- error: type mismatch
```

### TypeScript

```typescript
type Sink = { write(message: string): void };
function emit(out: Sink, message: string): void { out.write(message); }
```

</details>

## Capture checking in Scala 3.10.1

Enable capture checking with `import scala.language.experimental.captureChecking`. A type `T^{c}` names the capability `c`. The type `T^` abbreviates `T^{any}`. Scala uses `any` as the top capability for a scope. It can cover captures without naming them. A local `any` can cover capabilities in the same scope or an enclosing scope. At a call, the compiler instantiates a parameter's bound with the captures from the argument. In the result of a function type, `T^` uses the enclosing scope's bound. [Scoped capabilities](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/scoped-capabilities.html)

The function type `A ->{c} B` names `c` in its capture set. An ordinary `A => B` is short for `A ->{any} B`. The type `A -> B` requires an empty capture set. [Function types](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/overview.html#function-types)

### Example of a callback that writes to a log

Suppose a helper opens a log, passes it to a callback, and closes it when the callback finishes. Inside the callback, a function called `write` retains the log. Its type names the capture in `() ->{log} Unit`. Assigning it to `action` uses the wider bound `() ->{any} Unit`. When the callback calls `action()`, it returns `Unit` and the scope check passes. Returning `action` itself fails the check because the function would retain the log beyond the callback.

<details>
<summary>Compiler examples for capture checking</summary>

```scala
import scala.language.experimental.captureChecking
import scala.caps.any
import java.io.PrintWriter

def withLog[A](use: PrintWriter^ => A): A =
  val log = PrintWriter("messages.log")
  try use(log)
  finally log.close()

def writeNow(): Unit = withLog { log =>
  val write: () ->{log} Unit = () => log.println("ready")
  val action: () ->{any} Unit = write
  action()
}
```

```scala,compile_fail
import scala.language.experimental.captureChecking
import scala.caps.any
import java.io.PrintWriter

def withLog[A](use: PrintWriter^ => A): A =
  val log = PrintWriter("messages.log")
  try use(log)
  finally log.close()

val writeLater = withLog { log => // error[E007]: A capture outlives its scope.
  val write: () ->{log} Unit = () => log.println("ready")
  val action: () ->{any} Unit = write
  action
}
```

</details>

## Separation checking in Scala 3.10.1

Add `import scala.language.experimental.separationChecking` to check for overlapping access to exclusive capabilities. The compiler tracks which capabilities each `any` hides. At a call, it checks those hidden captures against the captures of the other arguments. A parameter can explicitly name another parameter in its capture set to allow sharing. Values whose types extend `caps.SharedCapability` are exempt from separation checks. [Separation checking](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/separation-checking.html)

Scala writes `c.rd` for read-only access to a capability `c`. For a class `C` that extends `caps.Mutable`, a parameter of type `C` gives read-only access with the implicit capture set `{any.rd}`. A parameter of type `C^` permits exclusive access, including calls to `update` methods. [Stateful capabilities](https://docs.scala-lang.org/scala3/reference/experimental/capture-checking/mutability.html)

### Example of reading and updating counters

Suppose one operation sums the values of two counters and another adds the value of a source counter to a destination counter. In `sum(counter, counter)`, both uses reach the same counter and both exclusive subsets are empty. In `addFrom(counter, counter)`, the destination grants exclusive access to the counter that the source reads. The second separation premise fails because `K ∩ exclusive(L)` contains the counter. With distinct source and destination counters, Scala accepts `addFrom`. The aliasing call compiles with capture checking alone.

<details>
<summary>Compiler examples for separation checking</summary>

```scala
import scala.language.experimental.captureChecking
import scala.language.experimental.separationChecking
import scala.caps.Mutable

final class Counter(initial: Int) extends Mutable:
  private var value = initial
  def read: Int = value
  update def add(amount: Int): Unit = value += amount

def sum(left: Counter, right: Counter): Int = left.read + right.read

def addFrom(source: Counter, destination: Counter^): Unit =
  destination.add(source.read)

def readSame(): Int =
  val counter = Counter(2)
  sum(counter, counter)

def addToAnother(): Int =
  val source = Counter(2)
  val destination = Counter(3)
  addFrom(source, destination)
  destination.read
```

```scala,compile_fail
import scala.language.experimental.captureChecking
import scala.language.experimental.separationChecking
import scala.caps.Mutable

final class Counter(initial: Int) extends Mutable:
  private var value = initial
  def read: Int = value
  update def add(amount: Int): Unit = value += amount

def addFrom(source: Counter, destination: Counter^): Unit =
  destination.add(source.read)

def addToSelf(): Unit =
  val counter = Counter(2)
  addFrom(counter, counter) // error: Separation failure
```

</details>

## Origins and further reading

In a 1965 MIT report, Jack Dennis and Earl Van Horn described capabilities for a multiprogramming system. A capability gives a computation permission to operate on an object. [Programming Semantics for Multiprogrammed Computations](https://publications.csail.mit.edu/lcs/pubs/pdf/MIT-LCS-TR-023.pdf)

John Lucassen and David Gifford described a polymorphic effect system for FX in 1988. Its judgments separately track result types, possible effects, and regions of memory. An effect can describe operations such as reading or writing a region. [Polymorphic Effect Systems](https://research.ibm.com/publications/polymorphic-effect-systems)

In 2023, Aleksander Boruch-Gruszecki, Martin Odersky, Edward Lee, Ondřej Lhoták, and Jonathan Immanuel Brachthäuser described capture types and their use for effects in Scala. A program can require an explicit capability to perform an operation, and a capture type can record that a value retains access to a capability. [Capturing Types](https://cormack.uwaterloo.ca/~olhotak/pubs/toplas23.pdf)

[Type System Notation](README.md)
