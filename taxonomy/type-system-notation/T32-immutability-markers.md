# T32 · Immutability markers

An **immutability marker** can restrict replacement of a binding or field, or restrict changes to the value it exposes. Access rules for these operations can differ.

## Replace a value at a place

```text
p is a place of type A
Γ ⊢ new : A
the current access rules permit replacing p
──────────────────────────────────────────────────────────  Assignment
Γ ⊢ p := new is a valid write
```

A fixed binding or read-only field fails the replacement premise.

## Modify a value through a place

```text
Γ ⊢ p : T
T exposes a mutating operation op with argument type A
Γ ⊢ a : A
the current access rules permit op through p
──────────────────────────────────────────────────────────  Mutation through a binding
Γ admits p.op(a)
```

A read-only view can omit mutating operations. With persistent data, an update can construct a new value with a changed component.

## Example of adding an account entry

Suppose an account keeps a collection of entries. Adding one entry and replacing the complete collection are separate operations. In TypeScript a read-only `entries` field can contain a mutable array and permit `push`. If the field instead exposes a read-only array, `push` is unavailable through that view. Rust's `Vec::push` requires mutable access, which the example's binding lacks. Lean creates an account with new entries through record update.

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

type ReadOnlyView = { readonly entries: readonly number[] };
function inspect(a: ReadOnlyView): number {
  a.entries.push(1); // error[TS2339]
  return a.entries.length;
}
```

</details>

## Origins and further reading

The ANSI C committee added the `const` type qualifier in 1989. Qualifying a pointer's target type with `const` restricts writes through that pointer. The committee rationale distinguishes that restriction from making the pointer itself unassignable. [C89 rationale on type qualifiers](https://www.open-std.org/jtc1/sc22/WG14/www/C89Rationale.pdf#page=58)

TypeScript 2.0 added `readonly` properties in 2016. A caller using a read-only view cannot assign to those properties through that view. This is the distinction in the example between restricting writes at a particular access and freezing the entire object. [TypeScript 2.0 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-0.html#read-only-properties-and-index-signatures)

[Type System Notation](README.md)
