# T12 · Effect tracking and capabilities

An **effect** is an action a computation can perform, such as writing a file. An **effect type** records actions the checker must account for. A **capability** is a value that supplies access to an operation. A result type can separately describe success and failure.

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

## Example of writing a message

Suppose a function sends text to a destination provided by the caller. The destination can supply `write : Text → Unit` through a `Sink` or callback. Lean describes printing as an action of type `IO Unit`. A plain `Unit` result cannot stand for that action. Rust's writer can fail, so the example returns `io::Result<()>`. A caller may propagate that error with `?` when its signature admits it. A caller that returns only `()` fails the propagation check.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Context parameter | The caller supplies a `Sink` in the context before it can call `emit`. | [Scala 3 T12](../../plugin/skills/scala3/catalog/T12-effect-tracking.md) |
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

## Origins and further reading

In a 1965 MIT report, Jack Dennis and Earl Van Horn described capabilities for a multiprogramming system. A capability gives a computation permission to operate on an object. [Programming Semantics for Multiprogrammed Computations](https://publications.csail.mit.edu/lcs/pubs/pdf/MIT-LCS-TR-023.pdf)

John Lucassen and David Gifford described a polymorphic effect system for FX in 1988. Its judgments separately track result types, possible effects, and regions of memory. An effect can describe operations such as reading or writing a region. [Polymorphic Effect Systems](https://research.ibm.com/publications/polymorphic-effect-systems)

In 2023, Aleksander Boruch-Gruszecki, Martin Odersky, Edward Lee, Ondřej Lhoták, and Jonathan Immanuel Brachthäuser described capture types and their use for effects in Scala. A program can require an explicit capability to perform an operation, and a capture type can record that a value retains access to a capability. This adds information to the parameter-based approach in the example. [Capturing Types](https://cormack.uwaterloo.ca/~olhotak/pubs/toplas23.pdf)

[Type System Notation](README.md)
