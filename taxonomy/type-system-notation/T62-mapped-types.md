# T62 · Mapped types

A **mapped type** computes a record's members by applying a rule to a set of keys. That rule can use the source field type and can change whether a field is required or optional.

## Map the input fields

Let `Transform(k, A)` specify the field type and presence requirement for a key `k` with source field type `A`.

```text
T has a known set of keys K
for each k in K, T[k] gives the source field type
──────────────────────────────────────────────────────────  Map fields
Mapped[T] has field specification Transform(k, T[k]) for each k in K
```

A literal checked against the result must supply the required fields and satisfy the resulting type for each supplied field. A separate declaration needs to repeat any fields it wants to expose. See [T31](T31-record-types.md) for extra fields in structural assignments.

## Example of a partial update

Suppose a configuration has a host name and a port. An update can change either field and leave the other alone. Map each field of `Config` to an optional field of the same value type in `Patch[Config]`. An empty patch passes. A supplied `port` can be `81` and cannot be `"81"`. With the project's `exactOptionalPropertyTypes` setting, a supplied `undefined` also fails the value check. Adding a field to the source type adds its optional form to the mapped patch.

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
const empty: Patch<Config> = {};
const unknownField: Patch<Config> = { tls: true }; // error[TS2353]
const undefinedPort: Patch<Config> = { port: undefined }; // error[TS2375]
type Extended = Config & { tls: boolean };
const fromNewField: Patch<Extended> = { tls: true };
```

</details>

## Origins and further reading

Anders Hejlsberg's 2016 implementation of mapped types let TypeScript construct a record type by iterating over a set of property keys. TypeScript 2.1 shipped mapped types with `keyof` and indexed access types. Together, those features let a mapping read each source field's type while defining the new field. [Mapped types implementation](https://github.com/microsoft/TypeScript/pull/12114) · [TypeScript 2.1 release announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-2-1-2/)

The release notes use `Partial` and `Readonly` to show how one transformation can apply to any source record. The partial update on this page applies the same rule as `Partial`. [TypeScript 2.1 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-1.html#mapped-types)

[Type System Notation](README.md)
