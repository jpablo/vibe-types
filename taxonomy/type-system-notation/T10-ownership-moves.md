# T10 · Ownership and moves

**Ownership** assigns responsibility for an owned value to a binding or storage location. A **move** transfers the value out of its original place. Type checking must track the availability of that place as well as the type of the result.

## Move an argument

Let `Γ` record the available bindings and `Γ'` record their state after the call.

```text
x : A is available in Γ
f takes ownership of an argument of type A and returns B
the call passes x by value with move semantics
──────────────────────────────────────────────────────────  Move at a call
Γ ⊢ f(x) : B     Γ' marks x as moved

x is still marked as moved in Γ'
──────────────────────────────────────────────────────────  Use after a move
Γ' rejects a read of x
```

## Pass a copy or reference value

```text
x : A is available in Γ
f takes an argument of type A by value and returns B
the call may copy that value
──────────────────────────────────────────────────────────  Copy at a call
Γ ⊢ f(x) : B     x remains available
```

Copying a reference can leave two paths to the same object. Keeping the original binding available gives no guarantee of independent storage.

## Example of handing off a value

Suppose a caller gives a stored string to a function that returns the same string. The caller then tries to read both the result and the original binding. In Rust, `transfer` moves the owned `String`. The returned binding can be read and the original binding fails. Passing a `u32` copies it and both reads work. With an ordinary object reference, as in the TypeScript array call, both names remain usable and can refer to the same object.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Reference value | Both names still provide access to the same buffer. | [Scala 3 T32](../../plugin/skills/scala3/catalog/T32-immutability-markers.md) |
| Python | Object reference | Passing a list leaves the original name usable. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | Owned `String` | The returned string is usable. Reading the moved binding fails. | [Rust T10](../../plugin/skills/rust/catalog/T10-ownership-moves.md) |
| Lean 4 | Ordinary function parameter | Both uses of the input list type-check. | [Lean 4 T32](../../plugin/skills/lean/catalog/T32-immutability-markers.md) |
| TypeScript | Object reference | The returned array and the original variable both have a `length` property. | [TypeScript T32](../../plugin/skills/typescript/catalog/T32-immutability-markers.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.collection.mutable.ArrayBuffer
def transfer(x: ArrayBuffer[Int]): ArrayBuffer[Int] = x
val first = ArrayBuffer(1)
val second = transfer(first)
val sizes = (first.size, second.size)
```

### Python

```python
def transfer(x: list[int]) -> list[int]:
    return x

first = [1]
second = transfer(first)
sizes = len(first), len(second)
```

### Rust

```rust
fn transfer(x: String) -> String { x }
let first = String::from("ready");
let second = transfer(first);
let _size = second.len();
let _old = first.len(); // error[E0382]

fn copy_value(x: u32) -> u32 { x }
let count = 3_u32;
let _both = (copy_value(count), count);
```

### Lean 4

```lean
def transfer (x : List Nat) := x
def sizes (first : List Nat) :=
  let second := transfer first
  (first.length, second.length)
```

### TypeScript

```typescript
function transfer(x: number[]): number[] { return x; }
const first = [1];
const second = transfer(first);
const sizes = [first.length, second.length];
```

</details>

## Origins and further reading

In 1998, David Clarke, John Potter, and James Noble used ownership types to control which parts of an object-based program could hold aliases to other objects. In Cyclone, Nikhil Swamy and colleagues described unique pointers in 2006. A pointer could transfer access to a resource, and the checker then withheld access through the old name. [Ownership Types for Flexible Alias Protection](https://www.cs.cornell.edu/courses/cs711/2005fa/papers/cpn-oopsla98.pdf) · [Safe Manual Memory Management in Cyclone](https://www.cs.umd.edu/~mwh/papers/cyc-mm-scp.pdf)

Rust 1.0 shipped its ownership model in 2015. Moving a non-`Copy` value transfers ownership and makes the old binding unavailable for that value. In 2018, Ralf Jung, Jacques-Henri Jourdan, Robbert Krebbers, and Derek Dreyer gave a formal account of core Rust and verified safety conditions for library abstractions. [Rust 1.0 announcement](https://blog.rust-lang.org/2015/05/15/Rust-1.0/) · [RustBelt](https://jhjourdan.mketjh.fr/pdf/jourdan2018rustbelt.pdf)

[Type System Notation](README.md)
