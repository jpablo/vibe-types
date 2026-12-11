# T43 · Experimental features and checker settings

A **feature gate** controls whether a compiler admits a language construct. The **compiler environment** determines the version, channel, imports, options, and library declarations used during checking.

## Admit a language feature

Let `E` describe the environment. Read `E ; Γ` as checking under that environment and the local assumptions in `Γ`.

```text
the version and channel in E support feature F
E satisfies the enabling conditions for F
the ordinary typing rules check e at T with F available
──────────────────────────────────────────────────────────  Use a gated feature
E ; Γ ⊢ e : T
```

## Select library declarations

```text
E selects a library that declares operation f : A → B
E ; Γ ⊢ x : A
──────────────────────────────────────────────────────────  Library operation
E ; Γ ⊢ f(x) : B
```

A declaration gives the checker a signature. The runtime must also provide the operation if the program executes it.

## Example of checking a call with a selected setup

Suppose a caller wants to identify generic arguments by name so it can pass them in a different order. In Scala 3.10.1, either the package-level `scala.language.experimental.namedTypeArguments` import or the compiler option `-language:experimental.namedTypeArguments` enables named type arguments. Selecting `A = Int` still requires an integer as the first value argument. A string in that position fails the ordinary check.

A program that groups objects by a key also needs the appropriate library declaration. Under the configured ES2022 library, TypeScript rejects `Object.groupBy`. With the ES2024 library the declaration is available.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3.10.1 | Experimental named type arguments | The feature import lets the call supply `B` before `A`. | [Scala 3 T43](../../plugin/skills/scala3/catalog/T43-experimental-preview.md) |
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
val wrong = keepSecond[B = String, A = Int]("one", "ok") // error[E007]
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

## Origins and further reading

In 2014, Aaron Turon and Niko Matsakis described Rust's plan to use separate nightly, beta, and stable releases. RFC 507 set out how release channels and feature gates restrict the use of unstable language features. A programmer can try an unstable feature on nightly, while stable code depends on features that have passed stabilization. [Stability as a Deliverable](https://blog.rust-lang.org/2014/10/30/Stability/) · [Rust RFC 507: Release channels](https://rust-lang.github.io/rfcs/0507-release-channels.html)

A language release, a compiler setting, and a library selection can each change what the checker can see. Python 3.12 in 2023 added the type parameter syntax proposed by Eric Traut. Scala 3 documents named type arguments as experimental. TypeScript's `lib` option selects declarations for the intended run-time environment. [PEP 695: Type Parameter Syntax](https://peps.python.org/pep-0695/) · [Scala 3 experimental named type arguments](https://docs.scala-lang.org/scala3/reference/experimental/named-typeargs.html) · [TypeScript lib option](https://www.typescriptlang.org/tsconfig/lib.html)

[Type System Notation](README.md)
