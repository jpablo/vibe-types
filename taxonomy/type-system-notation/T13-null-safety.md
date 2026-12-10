# T13 · Null safety and optional values

An **optional type** represents an available value or its absence. In an option type, `Some` carries a value and `None` is the absent case. A nullable union represents absence with a distinguished value such as `null` or `None`. Null safety checks that a value is present before an operation requires it.

## Construct an optional value

```text
Γ ⊢ a : A
──────────────────────────────────────────────────────────  Present value
Γ ⊢ Some(a) : Option[A]

A is the expected element type
──────────────────────────────────────────────────────────  Absent value
Γ ⊢ None : Option[A]
```

A nullable union admits a value of `A` directly. An option with a separate constructor wraps the value with `Some`.

## Check both cases

```text
Γ ⊢ x : Option[A]
Γ ⊢ fallback : R
Γ, a : A ⊢ present(a) : R
──────────────────────────────────────────────────────────  Option elimination
Γ ⊢ match x { None → fallback | Some(a) → present(a) } : R
```

Only the present branch introduces `a : A`. Both branches must meet the result requirement. For narrowing a nullable union by a test, see [T14](T14-type-narrowing.md).

## Example of a label with a fallback

Suppose a program displays a label supplied by a caller. If the caller supplies no label, the program displays `"unknown"`. Use the present string in one branch and the default in the other. Returning the unchecked optional value at type `Text` fails because the caller can supply the absent case.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Option[String]` | `getOrElse` supplies the value for `None`. | [Scala 3 T13](../../plugin/skills/scala3/catalog/T13-null-safety.md) |
| Python | `str \| None` | An identity check narrows the present branch to `str`. Returning the untested value fails. | [Python T13](../../plugin/skills/python/catalog/T13-null-safety.md) |
| Rust | `Option<&str>` | `unwrap_or` returns text for either variant. | [Rust T13](../../plugin/skills/rust/catalog/T13-null-safety.md) |
| Lean 4 | `Option String` | Both constructors supply a `String` result through the match. | [Lean 4 T13](../../plugin/skills/lean/catalog/T13-null-safety.md) |
| TypeScript | Nullable union | The fallback expression is a string. Returning the untested input fails under `strictNullChecks`. | [TypeScript T13](../../plugin/skills/typescript/catalog/T13-null-safety.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def label(x: Option[String]): String = x.getOrElse("unknown")
val missing: String = label(None)
```

### Python

```python
def label(x: str | None) -> str:
    return "unknown" if x is None else x

def unchecked(x: str | None) -> str:
    return x  # error[reportReturnType]
```

### Rust

```rust
fn label(x: Option<&str>) -> &str { x.unwrap_or("unknown") }
let _missing = label(None);
```

### Lean 4

```lean
def label : Option String → String
  | none => "unknown"
  | some s => s
example : label none = "unknown" := rfl
```

### TypeScript

```typescript
function label(x: string | null): string { return x ?? "unknown"; }
function unchecked(x: string | null): string {
  return x; // error[TS2322]
}
```

</details>

[Type System Notation](README.md)
