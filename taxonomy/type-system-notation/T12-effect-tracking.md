# T12 · Effect tracking and capabilities

A function emits one message. Its signature can identify an effect or require an argument that supplies the write operation.

```text
Γ ⊢ out : Sink       Γ ⊢ msg : Text       Sink.write : Text → Unit
──────────────────────────────────────────────────────────────────
Γ ⊢ emit(out, msg) : Unit     with access to out.write

Γ ⊢ e : T ! ε       ε ⊆ allowed
──────────────────────────────────────────────────────────────────
e satisfies the caller's effect bound
```

A capability supplies an operation. In the second rule, `ε` is the set of effects that expression `e` may perform. The caller admits the expression if that set fits its effect bound. Lean's `IO` marks a broader class of actions. Passing a writer restricts that dependency. It establishes no general claim that the body is otherwise pure.

## Where does permission to write appear?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Context parameter | The caller supplies a `Sink` in the context before it can call `emit`. | [Scala 3 T12](../../plugin/skills/scala3/catalog/T12-effect-tracking.md) |
| Python | Callable argument | The writer's parameter type is checked at the call. | [Python T12](../../plugin/skills/python/catalog/T12-effect-tracking.md) |
| Rust | `Write` bound and `Result` | The writer grants access. The result type carries the possible I/O error. | [Rust T12](../../plugin/skills/rust/catalog/T12-effect-tracking.md) |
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

[Type System Notation](README.md)
