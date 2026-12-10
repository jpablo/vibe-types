# T31 · Record types

A **record type** gives names and types to fields. Its declaration determines which fields construction must supply and which types a field access returns.

## Construct a record

```text
T declares fields kᵢ : Aᵢ
the construction supplies each required field by a value or an allowed default
each supplied value has the declared field type
the construction satisfies the field and visibility rules of T
──────────────────────────────────────────────────────────  Record construction
Γ admits the constructed record at T
```

## Read a field

```text
Γ ⊢ x : T
T exposes a required field k : A
──────────────────────────────────────────────────────────  Projection
Γ ⊢ x.k : A
```

In a structural system, an existing record can supply all required fields and also have extra fields. A fresh literal can be subject to a separate excess property check. See [T07](T07-structural-typing.md).

## Example of a network address

Suppose a connection needs a host name and a port number. Declare `Address` with required fields `host : Text` and `port : Port`. A literal that omits the port fails the construction check. A valid address exposes its port at the declared numeric type. A restriction on the valid port range would require a separate check. In TypeScript, a variable with an extra `label` can pass where a fresh literal that names it fails.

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
let valid = Address { host: String::from("local"), port: 80 };
let _port = valid.port;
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
const named = { host: "local", port: 80, label: "server" };
const fromVariable: Address = named;
const excess: Address = { host: "local", port: 80, label: "server" }; // error[TS2353]
```

</details>

## Origins and further reading

Tony Hoare described a proposal for record handling in ALGOL 60 in 1965. Records group named fields in a data structure. Niklaus Wirth's 1971 Pascal report specified record types with declared field names and types. These declarations let a checker assign a type to each field selection. [Record Handling](https://archive.computerhistory.org/resources/text/algol/ACM_Algol_bulletin/1061032/p39-hoare.pdf) · [The Programming Language Pascal](https://doi.org/10.1007/BF00264291)

Jukka Lehtosalo's `TypedDict` proposal became part of Python 3.8 in 2019. It lets a type checker associate different value types with specified dictionary keys. This gives a dictionary a record-like shape for static checking. [PEP 589: TypedDict](https://peps.python.org/pep-0589/)

[Type System Notation](README.md)
