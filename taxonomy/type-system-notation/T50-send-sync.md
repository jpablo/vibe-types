# T50 · Thread transfer and sharing

Moving a value to another thread and sharing a reference across threads need different guarantees. A caller may need to prove either one before starting work.

```text
T : Send  ⇒  ownership of T may cross a thread boundary
T : Sync  ⇔  a shared reference to T is Send                 (Rust)
```

The notation names Rust's two marker traits. The other examples show what their task or message APIs check. Sending a message with a restricted shape and checking a shared-memory reference are different operations.

## Who checks that a value may cross a thread boundary?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Runnable closure | The closure can capture a mutable buffer. Its type has no thread-sharing bound on the capture. | [Scala 3 T32](../../plugin/skills/scala3/catalog/T32-immutability-markers.md) |
| Python | Thread target | Pyright accepts a thread target that captures a list. The signature does not check exclusive access to the list. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | `Send` and `Sync` | `Cell<u8>` can move to another thread but fails the shared-reference requirement. | [Rust T50](../../plugin/skills/rust/catalog/T50-send-sync.md) |
| Lean 4 | Task with a captured array | The spawned computation reads an immutable array. The caller supplies no `Send` or `Sync` instance. | [Lean 4 T12](../../plugin/skills/lean/catalog/T12-effect-tracking.md) |
| TypeScript | Typed message boundary | The application port admits a numeric payload. The host defines which values it can transfer at runtime. | [TypeScript T31](../../plugin/skills/typescript/catalog/T31-record-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.collection.mutable.ArrayBuffer
def task(xs: ArrayBuffer[Int]): Runnable =
  () => { xs += 1; () }
```

### Python

```python
from threading import Thread

def task(xs: list[int]) -> Thread:
    def add() -> None:
        xs.append(1)
    return Thread(target=add)
```

### Rust

```rust
use std::cell::Cell;
fn transferable<T: Send>() {}
fn shareable<T: Sync>() {}
transferable::<Cell<u8>>();
shareable::<Cell<u8>>(); // error[E0277]
```

### Lean 4

```lean
def sizeTask (xs : Array Nat) : Task Nat :=
  Task.spawn fun _ => xs.size
```

### TypeScript

```typescript
type Port = { postMessage(x: { count: number }): void };
function publish(port: Port): void {
  port.postMessage({ count: 3 });
  port.postMessage({ count: "three" }); // error[TS2322]
}
```

</details>

[Type System Notation](README.md)
