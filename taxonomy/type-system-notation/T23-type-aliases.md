# T23 · Transparent type aliases

Give text two names, `UserName` and `FileName`. A transparent alias lets a caller pass a value from either name to the same function.

```text
UserName ≡ Text       FileName ≡ Text
─────────────────────────────────────
UserName ≡ FileName
```

`≡` means equality after expanding these aliases. The checker retains the underlying operations. Use the separate newtype rule when the names must denote incompatible domain values.

## Does changing an alias name create a new type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `type` alias | Both aliases expand to `String`. | [Scala 3 T23](../../plugin/skills/scala3/catalog/T23-type-aliases.md) |
| Python | `type` statement | Pyright accepts a file name at the user-name parameter. | [Python T23](../../plugin/skills/python/catalog/T23-type-aliases.md) |
| Rust | `type` alias | Passing the owned string through either name preserves its move behavior. | [Rust T23](../../plugin/skills/rust/catalog/T23-type-aliases.md) |
| Lean 4 | `abbrev` | The elaborator unfolds both abbreviations to `String`. | [Lean 4 T23](../../plugin/skills/lean/catalog/T23-type-aliases.md) |
| TypeScript | `type` alias | Structural assignability permits the assignment. | [TypeScript T23](../../plugin/skills/typescript/catalog/T23-type-aliases.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
type UserName = String
type FileName = String
def use(x: UserName): Int = x.length
def fromFile(x: FileName): Int = use(x)
```

### Python

```python
type UserName = str
type FileName = str

def use(x: UserName) -> int:
    return len(x)

def from_file(x: FileName) -> int:
    return use(x)
```

### Rust

```rust
type UserName = String;
type FileName = String;
fn use_name(x: UserName) -> usize { x.len() }
fn from_file(x: FileName) -> usize { use_name(x) }
```

### Lean 4

```lean
abbrev UserName := String
abbrev FileName := String
def useName (x : UserName) := x.length
def fromFile (x : FileName) := useName x
example : UserName = FileName := rfl
```

### TypeScript

```typescript
type UserName = string;
type FileName = string;
function use(x: UserName): number { return x.length; }
function fromFile(x: FileName): number { return use(x); }
```

</details>

[Type System Notation](README.md)
