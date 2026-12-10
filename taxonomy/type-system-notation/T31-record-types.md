# T31 · Record types

An address has a text host and a numeric port. A client can read those fields if the construction or assignment has established the required shape.

```text
Γ ⊢ h : Text       Γ ⊢ p : Port
────────────────────────────────────
Γ ⊢ { host = h, port = p } : Address
```

This rule checks the required fields and their types. `Port` stands for the chosen numeric representation. A valid range for ports would require a separate constraint.

## What must a record constructor supply?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Case class | The constructor requires both named fields. | [Scala 3 T31](../../plugin/skills/scala3/catalog/T31-record-types.md) |
| Python | `TypedDict` | Pyright reports a missing required key on the assignment. | [Python T31](../../plugin/skills/python/catalog/T31-record-types.md) |
| Rust | Struct | A literal that omits `port` fails to initialize the struct. | [Rust T31](../../plugin/skills/rust/catalog/T31-record-types.md) |
| Lean 4 | Structure | The record literal supplies both fields and projection returns a natural number. | [Lean 4 T31](../../plugin/skills/lean/catalog/T31-record-types.md) |
| TypeScript | Structural object type | The assignment requires both properties. | [TypeScript T31](../../plugin/skills/typescript/catalog/T31-record-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
case class Address(host: String, port: Int)
val address = Address(host = "local", port = 80)
val port: Int = address.port
```

### Python

```python
from typing import TypedDict

class Address(TypedDict):
    host: str
    port: int

good: Address = {"host": "local", "port": 80}
bad: Address = {"host": "local"}  # error[reportAssignmentType]
```

### Rust

```rust
struct Address { host: String, port: u16 }
let address = Address { host: String::from("local") }; // error[E0063]
```

### Lean 4

```lean
structure Address where
  host : String
  port : Nat
def address : Address := { host := "local", port := 80 }
example : address.port = 80 := rfl
```

### TypeScript

```typescript
type Address = { host: string; port: number };
const good: Address = { host: "local", port: 80 };
const bad: Address = { host: "local" }; // error[TS2741]
```

</details>

[Type System Notation](README.md)
