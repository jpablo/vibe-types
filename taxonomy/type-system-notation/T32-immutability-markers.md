# T32 · Immutability markers

An account holds a collection. Fixing its binding, making a field read-only, and using an immutable collection constrain different operations.

```text
writeAllowed(place)       Γ ⊢ new : typeOf(place)
─────────────────────────────────────────────────
Γ ⊢ place := new is a valid write
```

The first premise depends on the place being written. Replacing a field and modifying a mutable object reached through the field can have different permissions.

## Does a fixed binding also freeze its contents?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `val` field | The reference stays fixed. The buffer still supports appending. | [Scala 3 T32](../../plugin/skills/scala3/catalog/T32-immutability-markers.md) |
| Python | `Final` binding | The list can grow. Pyright rejects rebinding the final name. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | Immutable binding | `push` needs a mutable borrow. The binding in this example does not permit it. | [Rust T32](../../plugin/skills/rust/catalog/T32-immutability-markers.md) |
| Lean 4 | Persistent value | Record update returns a new account. The argument remains usable with its original entries. | [Lean 4 T32](../../plugin/skills/lean/catalog/T32-immutability-markers.md) |
| TypeScript | Read-only property | Pushing to the array is permitted. Assigning a new array to the property fails. | [TypeScript T32](../../plugin/skills/typescript/catalog/T32-immutability-markers.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.collection.mutable.ArrayBuffer
class Account(val entries: ArrayBuffer[Int])
def add(a: Account): Unit =
  a.entries += 1
  ()
```

### Python

```python
from typing import Final

entries: Final[list[int]] = []
entries.append(1)
entries = [2]  # error[reportGeneralTypeIssues]
```

### Rust

```rust
let entries = vec![1u32];
entries.push(2); // error[E0596]
```

### Lean 4

```lean
structure Account where
  entries : List Nat
def add (a : Account) : Account := { a with entries := 1 :: a.entries }
example : (add ⟨[]⟩).entries = [1] := rfl
```

### TypeScript

```typescript
type Account = { readonly entries: number[] };
function add(a: Account): void {
  a.entries.push(1);
  a.entries = []; // error[TS2540]
}
```

</details>

[Type System Notation](README.md)
