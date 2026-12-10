# T24 · Shared pointers and interior mutability

Two handles can name the same mutable cell. A runtime borrowing API can admit shared ownership while checking that at most one exclusive loan is active.

```text
shares(a, b, cell)       liveExclusive(cell) = true
───────────────────────────────────────────────────
tryBorrowMut(b) returns failure
```

`shares` means that both handles reach the same cell. The conclusion is a runtime result of a checked borrow. An ordinary mutable reference can share storage without exposing this loan operation.

## What happens when two handles write to one cell?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Mutable cell object | Two bindings can update one field. The class has no loan check. | [Scala 3 T32](../../plugin/skills/scala3/catalog/T32-immutability-markers.md) |
| Python | List reference | The two names refer to one list. The update is visible through either name. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | `Rc<RefCell<T>>` | `Rc::clone` shares the cell. `try_borrow_mut` returns an error while the first guard is live. | [Rust T24](../../plugin/skills/rust/catalog/T24-smart-pointers.md) |
| Lean 4 | `IO.Ref` | The `IO` action writes through one handle and reads through the other. | [Lean 4 T12](../../plugin/skills/lean/catalog/T12-effect-tracking.md) |
| TypeScript | Mutable record | The type checker permits a write through one variable and a read through the other. | [TypeScript T32](../../plugin/skills/typescript/catalog/T32-immutability-markers.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
class Cell(var value: Int)
def run(): Int =
  val a = Cell(0)
  val b = a
  b.value = 3
  a.value
```

### Python

```python
def run() -> int:
    a = [0]
    b = a
    b[0] = 3
    return a[0]
```

### Rust

```rust
use std::cell::RefCell;
use std::rc::Rc;

let a = Rc::new(RefCell::new(0));
let b = Rc::clone(&a);
let guard = a.borrow_mut();
assert!(b.try_borrow_mut().is_err());
drop(guard);
assert!(b.try_borrow_mut().is_ok());
```

### Lean 4

```lean
def runCell : IO Nat := do
  let a ← IO.mkRef 0
  let b := a
  b.set 3
  a.get
```

### TypeScript

```typescript
function run(): number {
  const a = { value: 0 };
  const b = a;
  b.value = 3;
  return a.value;
}
```

</details>

[Type System Notation](README.md)
