# T11 · Borrowing and mutability

A **borrow** grants temporary access to a storage location without moving its value. A **place** is a location such as a variable or a field. A **loan** records access to a place for a limited time. The checker considers whether two places overlap and whether their access periods overlap.

## Check shared and exclusive loans

```text
p is an initialized place of type A
no live exclusive loan overlaps p
──────────────────────────────────────────────────────────  Shared borrow
borrowShared(p) can produce a shared reference to A

p is an initialized, writable place of type A
no live loan overlaps p
──────────────────────────────────────────────────────────  Exclusive borrow
borrowMut(p) can produce an exclusive reference to A
```

These rules describe fresh loans from an owned place. A reborrow through an existing exclusive reference uses that reference as its source. See [T48](T48-lifetimes.md) for lifetime constraints.

## Example of two writes to one location

Suppose a function plans to write to one cell through two references. It takes the second reference before it finishes using the first. The second exclusive loan fails because both loans would cover the same location at the same time. A shared loan of the cell would also fail during the exclusive loan. In the Rust examples, a new exclusive loan after the last use of the first reference passes. Two simultaneous loans of distinct fields pass because their places do not overlap. Ordinary mutable object aliases permit both writes without these loan checks.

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

let mut value = 0;
let first = &mut value;
*first = 1;
let next = &mut value;
*next = 2;

struct Pair { left: i32, right: i32 }
let mut pair = Pair { left: 0, right: 0 };
let left = &mut pair.left;
let right = &mut pair.right;
*left = 1;
*right = 2;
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

## Origins and further reading

Cyclone supported temporary aliases to unique pointers. The 2006 account by Nikhil Swamy, Michael Hicks, Greg Morrisett, Dan Grossman, and Trevor Jim explains how the checker limits when such an alias can be used. This let a program pass a pointer to a function for temporary use while keeping the resource under unique ownership. [Safe Manual Memory Management in Cyclone](https://www.cs.umd.edu/~mwh/papers/cyc-mm-scp.pdf)

Rust uses shared and mutable references with different permissions. In 2019, Aaron Weiss and colleagues gave rules for borrowing in an analysis of core Rust. The rules use information about where references came from to check whether a borrow conflicts with an access. [Oxide: The Essence of Rust](https://arxiv.org/abs/1903.00982)

[Type System Notation](README.md)
