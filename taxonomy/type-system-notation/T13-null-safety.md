# T13 · Null safety and optional values

A lookup can return some text or report absence. A consumer must select a branch or supply a value for the absent case before it can promise a text result.

```text
Γ ⊢ x : Option[Text]     Γ ⊢ fallback : Text
────────────────────────────────────────────────────
Γ ⊢ match x { None → fallback | Some(s) → s } : Text
```

Only the present branch introduces `s : Text`. A nullable union can express the same choice. The examples use an explicit option or the project's strict null checks.

## When can a caller use an optional value?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `Option[String]` | `getOrElse` supplies the value for `None`. | [Scala 3 T13](../../plugin/skills/scala3/catalog/T13-null-safety.md) |
| Python | `str \| None` | An identity check narrows the present branch to `str`. | [Python T13](../../plugin/skills/python/catalog/T13-null-safety.md) |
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
