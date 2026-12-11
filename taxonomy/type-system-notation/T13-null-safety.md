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

Only the present branch introduces `a : A`. Both branches must meet the result requirement.

## Narrow a nullable value

Let `N` be the type of the absence value and let `A` contain the present values. Write `Γ'` for the context inside the branch. When the test rules out `N`, the checker can use `A` for a binding that still denotes the tested value.

```text
Γ ⊢ x : A ∪ N
the test rules out N on this branch
x still denotes the value tested
──────────────────────────────────────────────────────────  Narrow a nullable value
Γ' ⊢ x : A
```

This rule applies to a nullable union. The option match above binds its payload in the present branch. [T14 · Narrowing and case analysis](T14-type-narrowing.md)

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

## Explicit nulls in Scala 3.10.1

Suppose a caller supplies a label with extra spaces or uses `null` to indicate that the label is absent. The display function trims a present label and returns `"unknown"` for an absent one. Enable experimental explicit nulls with `-Yexplicit-nulls`. With this option, the signature `String | Null` admits both inputs. In the `else` branch, Scala narrows `raw` to `String`. The direct call to `raw.trim` in the second block fails with `E008`. [Explicit nulls](https://docs.scala-lang.org/scala3/reference/experimental/explicit-nulls.html)

Scala also accepts `raw.nn.trim`. The `.nn` call checks the value at runtime and can throw on `null`. The unchecked version compiles under the default null rules if you remove the `-Yexplicit-nulls` directive. [Working with null](https://docs.scala-lang.org/scala3/reference/experimental/explicit-nulls.html#working-with-null)

<details>
<summary>Compiler examples for explicit nulls</summary>

```scala
//> using option "-Yexplicit-nulls"

def display(raw: String | Null): String =
  if raw == null then "unknown" else raw.trim

val absent = display(null)
val present = display("ready")

def requireLabel(raw: String | Null): String = raw.nn.trim
```

```scala
//> using option "-Yexplicit-nulls"

def display(raw: String | Null): String = raw.trim // error[E008]
```

</details>

## Origins and further reading

In a 2009 talk, Tony Hoare recalled introducing null references in ALGOL W in 1965. An optional type makes absence part of the type. Haskell 1.3 in 1996 documented `Maybe` with constructors for both cases, so a function could inspect a value and handle absence explicitly. [Hoare's talk on null references](https://www.infoq.com/presentations/Null-References-The-Billion-Dollar-Mistake-Tony-Hoare/) · [Changes from Haskell 1.2 to Haskell 1.3](https://www.haskell.org/definition/from12to13.html)

TypeScript 2.0 added `strictNullChecks` in 2016. Under that setting, `null` and `undefined` have their own types and can be included in unions. The checker can remove an absence case from the type of a value on a path where a test has ruled it out. [TypeScript 2.0 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-0.html)

[Type System Notation](README.md)
