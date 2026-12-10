# T23 · Transparent type aliases

A **transparent type alias** gives a type another spelling. A checker can expand the alias when it compares types. This applies to aliases with or without parameters.

## Expand an alias

```text
F[X] is a transparent alias for T
A is an admissible argument for X
──────────────────────────────────────────────────────────  Alias expansion
F[A] ≡ T with A substituted for X
```

Here `≡` is equality for type checking. It allows a value typed through the alias to be used through its expansion.

## Use the expanded type

```text
Γ ⊢ x : A
A ≡ B
Γ ⊢ f : B → R
──────────────────────────────────────────────────────────  Call through a type equality
Γ ⊢ f(x) : R
```

For a distinct domain type with its own construction rule, see [T03](T03-newtypes-opaque.md).

## Example of two names for text

Suppose a program stores user names and file names as strings and gives each a name in the source code. If `UserName` and `FileName` are transparent aliases for `Text`, a file name still satisfies a user-name parameter. A numeric `FileSize` value fails the same check because that alias expands to a number type.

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

type FileSize = number;
function fromSize(x: FileSize): number {
  return use(x); // error[TS2345]
}
```

</details>

## Origins and further reading

Robin Milner, Mads Tofte, and Robert Harper's 1990 definition of Standard ML gives type bindings that map an identifier to a type function, which may have no parameters. The name can abbreviate a type expression. The same language uses `datatype` to introduce a fresh type name with data constructors. [The Definition of Standard ML](https://smlfamily.github.io/sml90-defn.pdf)

Eric Traut proposed Python's dedicated `type` statement in 2022. Python 3.12 adopted it in 2023, with syntax for declaring the parameters of a generic alias alongside the name. For type checking, an alias and its expansion denote the same type. [PEP 695: Type Parameter Syntax](https://peps.python.org/pep-0695/) · [What's New in Python 3.12](https://docs.python.org/3/whatsnew/3.12.html#pep-695-type-parameter-syntax)

[Type System Notation](README.md)
