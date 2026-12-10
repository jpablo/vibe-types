# T43 · Experimental features and checker settings

A feature gate is a condition on the compilation environment. The Scala example opts into named type arguments. The other examples show how a release, channel, option, or library selection changes what the checker admits.

```text
E = (version, options, libraries)       enabled(E, feature)
─────────────────────────────────────────────────────────────────
E ; Γ ⊢ use(feature) : T     if its ordinary typing premises hold
```

Read `E ; Γ` as checking with both an environment and local assumptions. Enabling a feature admits its syntax or declarations. It does not establish the types of its arguments. These examples use the versions pinned by this repository.

## Which environment admits the construct?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Experimental named type arguments | Scala 3.8.4 with the verifier's `-experimental` flag and the language import accepts `B` before `A`. | [Scala 3 T43](../../plugin/skills/scala3/catalog/T43-experimental-preview.md) |
| Python | Versioned generic syntax | The project interpreter accepts the type parameter list introduced in Python 3.12. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Nightly-only gate | The stable project compiler rejects the crate-level feature request. | [Rust T34](../../plugin/skills/rust/catalog/T34-never-bottom.md) |
| Lean 4 | Elaborator option | With automatic implicit binding disabled, an undeclared type variable fails lookup. | [Lean 4 T38](../../plugin/skills/lean/catalog/T38-implicits-auto-bound.md) |
| TypeScript | Standard library selection | The project's ES2022 library rejects `Object.groupBy`. Selecting the ES2024 library supplies its declaration. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.language.experimental.namedTypeArguments
def keepSecond[A, B](first: A, second: B): B = second
val value: String = keepSecond[B = String, A = Int](1, "ok")
```

### Python

```python
def keep[A](x: A) -> A:
    return x

result: str = keep("ok")
```

### Rust

```rust
#![feature(never_type)] // error[E0554]
fn main() {
    let _values: Vec<!> = Vec::new();
}
```

### Lean 4

```lean
set_option autoImplicit false in
def keepValue (x : UndeclaredType) := x -- error: unknown identifier
```

### TypeScript

```typescript
const group = Object.groupBy; // error[TS2550]
```

</details>

[Type System Notation](README.md)
