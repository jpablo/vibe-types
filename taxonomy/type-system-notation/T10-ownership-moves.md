# T10 · Ownership and moves

Pass a handle to an identity function, keep the returned handle, then read the original binding. The return type alone does not tell the caller whether the original binding is still usable.

```text
Γ, h : Handle ⊢ transfer(h) : Handle ⊣ Γ              (move)
Γ, h : Handle ⊢ transfer(h) : Handle ⊣ Γ, h : Handle  (reuse)
```

The output context after `⊣` lists the input bindings that remain usable. The move rule concerns a by-value call with an owned, non-copyable input. Sharing an ordinary object reference allows both bindings to survive.

## Can the caller use a binding after handing it over?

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

[Type System Notation](README.md)
