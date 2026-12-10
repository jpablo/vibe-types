# T50 · Thread transfer and sharing

**Thread transfer** hands ownership of a value to another thread. **Thread sharing** allows access to the same value through a shared reference. A type system can check these requirements independently.

## Check moving and sharing

Rust names the transfer bound `Send` and the shared-access bound `Sync`.

```text
Γ ⊢ value : T
T implements Send
──────────────────────────────────────────────────────────  Transfer bound
value satisfies the thread transfer requirement

T implements Sync
──────────────────────────────────────────────────────────  Sharing bound
a shared reference to T implements Send
```

In Rust, `T: Sync` holds exactly when `&T: Send`. A thread API can separately require that captured references stay valid for the entire task. A scoped task can use borrows whose owners outlive the scope.

## Example of passing a counter to a worker

Suppose a worker can either take a counter or access a reference to the caller's counter. Rust can transfer an owned `Cell<u8>`. Its shared reference fails the transfer requirement because `Cell<u8>` is not `Sync`. An `Rc<u8>` also fails `Send` because its reference count is non-atomic.

A worker that borrows a numeric value has a separate lifetime check. Rust's unscoped `thread::spawn` requires a `'static` closure, while the scoped example can borrow the number. The other examples check the task's callable type or the shape of a message.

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
transferable::<std::rc::Rc<u8>>(); // error[E0277]

fn scoped(value: &u32) {
    std::thread::scope(|scope| {
        let _task = scope.spawn(move || *value);
    });
}

fn unscoped(value: &u32) {
    let _task = std::thread::spawn(move || *value); // error[E0521]
}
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

## Origins and further reading

In 2012, Colin Gordon, Matthew Parkinson, Jared Parsons, Aleks Bromfield, and Joe Duffy described a prototype C# extension for safe parallelism. Unique access lets a computation transfer an object to another thread, while immutability lets threads safely share references. [Uniqueness and Reference Immutability for Safe Parallelism](https://www.microsoft.com/en-us/research/publication/uniqueness-and-reference-immutability-for-safe-parallelism/)

In 2014, Rust RFCs 19 and 458 gave rules for inferring safety traits and for the relation between `Send` and `Sync`. A shared reference `&T` can cross a thread boundary when `T` is `Sync`. Ownership transfer checks `Send` on the owned type, which explains why the cell on this page can pass one check and fail the other. [Rust RFC 19: Opt-in built-in traits](https://rust-lang.github.io/rfcs/0019-opt-in-builtin-traits.html) · [Rust RFC 458: Send improvements](https://rust-lang.github.io/rfcs/0458-send-improvements.html)

[Type System Notation](README.md)
