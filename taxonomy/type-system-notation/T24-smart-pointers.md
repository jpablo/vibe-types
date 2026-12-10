# T24 · Shared pointers and interior mutability

A **shared pointer** lets multiple owners keep one allocation alive. **Interior mutability** allows access to change the contents through a shared handle when the contents' API permits it. That API can enforce borrowing rules during execution.

## Share ownership

```text
a is a live shared owner of allocation p
its pointer type supports cloning the owner
──────────────────────────────────────────────────────────  Clone the owner
b = clone(a) is another live owner of p
```

Dropping one of these two owners leaves the allocation available through the other.

## Check a loan at runtime

```text
b reaches place p
p has no conflicting active loans
──────────────────────────────────────────────────────────  Acquire an exclusive guard
tryBorrowMut(b) succeeds and creates a guard for p

b reaches place p
an active loan overlaps the requested exclusive access
──────────────────────────────────────────────────────────  Reject a conflict
tryBorrowMut(b) returns failure
```

A shared guard requires that no exclusive guard overlap the requested access. Releasing a guard ends its loan. See [T11](T11-borrowing-mutability.md) for static borrowing checks.

## Example of sharing a mutable cell

Suppose two handles refer to the same counter. One caller tries to update it while the other still holds access. In Rust, `Rc::clone` gives a second owner of the same `RefCell`. While an exclusive guard is active, a second borrow request fails. A shared guard also prevents an exclusive borrow. After the guards are released, a write through one handle is visible through the other. The ordinary mutable aliases in the other examples can share the counter without a guard check.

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
assert!(b.try_borrow().is_err());
drop(guard);

let reader = b.borrow();
assert!(a.try_borrow_mut().is_err());
drop(reader);

*b.borrow_mut() = 3;
assert_eq!(*a.borrow(), 3);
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

## Origins and further reading

George Collins described an early reference-counting algorithm in 1960. It allowed lists to share storage and reclaimed cells as their last references disappeared. A shared pointer such as Rust's `Rc` uses a count to make the corresponding decision for an allocation. [Collins's paper in Origins of Garbage Collection](https://groups.seas.harvard.edu/courses/cs252/2016fa/16.pdf#page=2)

Rust's standard library also has `RefCell`, which checks borrowing rules at run time. In 2018, Ralf Jung and colleagues verified safety properties of both `Rc` and `RefCell` in RustBelt. The two mechanisms compose in the example, where pointers share ownership and the cell controls when mutation can occur. [RustBelt](https://jhjourdan.mketjh.fr/pdf/jourdan2018rustbelt.pdf)

[Type System Notation](README.md)
