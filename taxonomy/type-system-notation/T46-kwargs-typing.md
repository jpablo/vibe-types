# T46 · Typed keyword arguments

A connection needs a text host. A numeric port is optional. A keyword schema specifies which arguments may be omitted and the expected type of each supplied value.

```text
required = {host}       allowed = {host, port}
required ⊆ keys(args) ⊆ allowed       each supplied value has its field type
────────────────────────────────────────────────────────────────────────────
connect(**args) satisfies this keyword schema
```

The rule describes a call with known keyword names. Record values and named parameters give related checks. In a structural object system, extra-field checks can depend on whether the argument is a fresh literal.

## Which names and value types must the caller supply?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Named parameters and default | The caller may omit the port or supply it by name. | [Scala 3 T22](../../plugin/skills/scala3/catalog/T22-callable-typing.md) |
| Python | `Unpack[TypedDict]` | Pyright checks keyword names and requires `host`. | [Python T46](../../plugin/skills/python/catalog/T46-kwargs-typing.md) |
| Rust | Struct argument | `Option` models an absent value. The literal still explicitly supplies the `port` field. | [Rust T31](../../plugin/skills/rust/catalog/T31-record-types.md) |
| Lean 4 | Named arguments and default | The parameter name selects the argument, and `80` supplies the default. | [Lean 4 T22](../../plugin/skills/lean/catalog/T22-callable-typing.md) |
| TypeScript | Object parameter | A fresh object literal must include `host`. The port property is optional. | [TypeScript T31](../../plugin/skills/typescript/catalog/T31-record-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def connect(host: String, port: Int = 80): String = s"$host:$port"
val local = connect(host = "local")
val custom = connect(port = 81, host = "local")
```

### Python

```python
from typing import NotRequired, TypedDict, Unpack

class Options(TypedDict):
    host: str
    port: NotRequired[int]

def connect(**options: Unpack[Options]) -> str:
    return options["host"]

connect(host="local")
connect(port=81)  # error[reportCallIssue]
```

### Rust

```rust
struct Options { host: String, port: Option<u16> }
fn connect(x: Options) -> String { x.host }
let local = connect(Options { host: String::from("local"), port: None });
```

### Lean 4

```lean
def connect (host : String) (port : Nat := 80) := (host, port)
example : connect (host := "local") = ("local", 80) := rfl
```

### TypeScript

```typescript
type Options = { host: string; port?: number };
function connect(x: Options): string { return x.host; }
connect({ host: "local" });
connect({ port: 81 }); // error[TS2345]
```

</details>

[Type System Notation](README.md)
