# T11 · Borrowing and mutability

Keep one writable handle live, obtain another handle to the same storage, and write through both. This checks a restriction on aliases, beyond the type of the stored value.

```text
p is an initialized, writable place of type A
no live loan conflicts with an exclusive borrow of p
────────────────────────────────────────────────────
borrowMut(p) may produce an exclusive reference to A
```

A loan is permission to access a place for a limited time. A second exclusive loan of the same place conflicts while the first remains live. Two names for a mutable object can instead refer to the same storage without a loan check.

## May a second writer overlap the first?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Mutable object aliases | Both aliases can write the same field. | [Scala 3 T32](../../plugin/skills/scala3/catalog/T32-immutability-markers.md) |
| Python | Mutable object aliases | Pyright checks the element types of both writes and permits the aliasing. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | Exclusive borrows | The later use of `a` keeps its loan live when `b` is requested. | [Rust T11](../../plugin/skills/rust/catalog/T11-borrowing-mutability.md) |
| Lean 4 | `IO.Ref` | Both handles can write to the same reference within `IO`. | [Lean 4 T12](../../plugin/skills/lean/catalog/T12-effect-tracking.md) |
| TypeScript | Mutable object aliases | Both writes pass because the field permits assignment of numbers. | [TypeScript T32](../../plugin/skills/typescript/catalog/T32-immutability-markers.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
class Cell(var value: Int)
def write(c: Cell): Unit =
  val a = c
  val b = c
  a.value = 1
  b.value = 2
```

### Python

```python
def write(c: list[int]) -> None:
    a = c
    b = c
    a.append(1)
    b.append(2)
```

### Rust

```rust
let mut cell = 0;
let a = &mut cell;
let b = &mut cell; // error[E0499]
*a = 1;
*b = 2;
```

### Lean 4

```lean
def write (c : IO.Ref Nat) : IO Unit := do
  let a := c
  let b := c
  a.set 1
  b.set 2
```

### TypeScript

```typescript
function write(c: { value: number }): void {
  const a = c;
  const b = c;
  a.value = 1;
  b.value = 2;
}
```

</details>

[Type System Notation](README.md)
