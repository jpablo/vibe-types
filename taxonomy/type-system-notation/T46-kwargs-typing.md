# T46 · Typed keyword arguments

A **keyword argument** identifies a parameter by name. A typed keyword schema specifies the required names, the additional names the caller may supply, and the value type for each.

## Check a known set of keywords

Let `Required` be the required names, `Allowed` the admitted names, and `FieldType(k)` the type for name `k`.

```text
f declares the keyword schema (Required, Allowed, FieldType)
Required ⊆ keys(args) ⊆ Allowed
each name occurs at most once
for each k in keys(args), Γ ⊢ args[k] : FieldType(k)
──────────────────────────────────────────────────────────  Keyword call
Γ admits f(**args)
```

For an unpacked value, the checker needs type information that establishes the required fields and types. An options object can describe a similar contract. In a nominal struct, a required field can hold an optional value while the constructor still requires the field.

## Example of configuring a connection

Suppose a connection always needs a host name and lets the caller omit the port. The schema for `connect` requires `host` and permits a numeric `port`. A call that omits the host, passes an unknown keyword, or gives the port as text fails. Python can unpack the required fields from a `TypedDict`. With TypeScript's `exactOptionalPropertyTypes`, omitting `port` passes and explicitly supplying `undefined` fails. The Rust literal supplies `None` for the port field.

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
options: Options = {"host": "local", "port": 81}
connect(**options)
connect(port=81)  # error[reportCallIssue]
connect(host="local", port="81")  # error[reportArgumentType]
connect(host="local", protocol="http")  # error[reportCallIssue]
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
connect({ host: "local", port: undefined }); // error[TS2379]
```

</details>

## Origins and further reading

Guy L. Steele Jr.'s 1984 Common Lisp reference describes `&key` parameters. A caller supplies their arguments by name, and a parameter can have a default. This is an early example of the calling convention. [Common Lisp: The Language](https://bitsavers.trailing-edge.com/pdf/dec/_Books/_Digital_Press/Steele_Common_Lisp_Reference_Manual_1984.pdf#page=73)

Franek Magiera's 2022 proposal used `Unpack` with `TypedDict` to specify which names and value types Python can accept through `**kwargs`. Python 3.12 adopted the proposal in 2023. The checker can use the same record of required and optional keys for a call and for an unpacked dictionary. [PEP 692: Using TypedDict for More Precise kwargs Typing](https://peps.python.org/pep-0692/)

[Type System Notation](README.md)
