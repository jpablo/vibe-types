# T62 · Mapped types

Derive a patch that can omit any field of a configuration. A supplied field must retain its original value type. Test a text host and a numeric port.

```text
for each k ∈ keys(Config):   Patch(Config)[k] = optional field of type Config[k]
────────────────────────────────────────────────────────────────────────────────
{port = n} fits Patch(Config) if n fits Config[port]
```

The mapping ranges over the source keys. Making a field optional concerns presence. A separately declared patch can enforce the same example but must be updated when the source schema changes.

## Does a patch follow the fields of its source record?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Separate patch record | Optional field values admit a port-only update. The author repeats the field types. | [Scala 3 T31](../../plugin/skills/scala3/catalog/T31-record-types.md) |
| Python | Non-total `TypedDict` | Keys may be absent. Pyright checks the declared type of a supplied port. | [Python T31](../../plugin/skills/python/catalog/T31-record-types.md) |
| Rust | Separate struct with `Option` fields | `Default` fills omitted fields with `None` in the update literal. | [Rust T31](../../plugin/skills/rust/catalog/T31-record-types.md) |
| Lean 4 | Separate structure with defaults | The record literal sets the port and uses `none` for the host. | [Lean 4 T31](../../plugin/skills/lean/catalog/T31-record-types.md) |
| TypeScript | Key mapping | `typeof defaults` supplies the source record. `keyof` gives its keys. Indexing with `K` obtains the value type at that key. | [TypeScript T62](../../plugin/skills/typescript/catalog/T62-mapped-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
case class Config(host: String, port: Int)
case class Patch(host: Option[String] = None, port: Option[Int] = None)
val update = Patch(port = Some(81))
```

### Python

```python
from typing import TypedDict

class Config(TypedDict):
    host: str
    port: int

class Patch(TypedDict, total=False):
    host: str
    port: int

good: Patch = {"port": 81}
bad: Patch = {"port": "81"}  # error[reportAssignmentType]
```

### Rust

```rust
struct Config { host: String, port: u16 }
#[derive(Default)]
struct Patch { host: Option<String>, port: Option<u16> }
let update = Patch { port: Some(81), ..Patch::default() };
```

### Lean 4

```lean
structure Config where
  host : String
  port : Nat
structure Patch where
  host : Option String := none
  port : Option Nat := none
def update : Patch := { port := some 81 }
```

### TypeScript

```typescript
const defaults = { host: "local", port: 80 };
type Config = typeof defaults;
type Patch<T> = { [K in keyof T]?: T[K] };
const good: Patch<Config> = { port: 81 };
const bad: Patch<Config> = { port: "81" }; // error[TS2322]
```

</details>

[Type System Notation](README.md)
