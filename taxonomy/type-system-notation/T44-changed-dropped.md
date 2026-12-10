# T44 · Changed and removed features

A **language migration** adapts code to new syntax, declarations, or checking rules. To preserve a caller's operation, identify the part of the old interface that the caller uses. Then check whether the new interface still supplies it.

## Preserve an operation when syntax changes

Different forms can express the same type relationship. For an input that hides a type argument, a client can perform an operation that works uniformly for that hidden type.

```text
Γ ⊢ x : ∃ A. F[A]
op : F[A] → R is available for every admitted A
R is independent of the hidden A
──────────────────────────────────────────────────────────  Operation on a hidden type
Γ admits opening x and applying op to obtain R
```

## Establish a stronger premise after a change

A new checker rule can give an input a broader type than the operation needs. Establish the more precise type at the use site.

```text
under the new rules, Γ ⊢ x : S
a test in this branch establishes that x can be used as T
T exposes member k : A
──────────────────────────────────────────────────────────  Checked access
Γ ⊢ x.k : A in this branch
```

## Example of adapting clients to new rules

Suppose a program counts the entries in a list without knowing their element type. Scala 2 can hide the type with `List[T] forSome { type T }`. Scala 3 uses `List[?]` for this case. Both let the caller read the size. In Rust, a rendering function uses `&dyn Render` to call through a trait object. The project edition rejects a bare trait in that type position.

A handler that displays a caught error also needs a usable type for the error. Under the strict catch-variable option, TypeScript starts with `unknown`. The handler can test for `Error` before reading `message`. Direct access fails.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Existential wildcard | Scala 3 drops Scala 2's `forSome` syntax. A wildcard suffices for a list whose element type is hidden. | [Scala 3 T44](../../plugin/skills/scala3/catalog/T44-changed-dropped.md) |
| Python | Moved abstract base classes | Use `collections.abc.Mapping` after removal of the old alias from `collections`. | [Python 3.10 changes](https://docs.python.org/3/whatsnew/3.10.html#removed) |
| Rust | Trait-object syntax | The project edition requires `dyn` in a trait object type. A bare trait in that position fails. | [Rust T36](../../plugin/skills/rust/catalog/T36-trait-objects.md) |
| Lean 4 | Tactic block syntax | A Lean 4 `by` block can express a proof previously written with Lean 3's `begin … end` syntax. | [Lean 4 T30](../../plugin/skills/lean/catalog/T30-proof-automation.md) |
| TypeScript | Unknown catch variables | With the strict option introduced in TypeScript 4.4, narrow the caught value before reading `message`. | [TypeScript T47](../../plugin/skills/typescript/catalog/T47-gradual-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def size(xs: List[?]): Int = xs.size
val length = size(List(1, 2))
```

### Python

```python
from collections.abc import Mapping

def count(xs: Mapping[str, int]) -> int:
    return len(xs)
```

### Rust

```rust
trait Render { fn render(&self) -> String; }
fn current(x: &dyn Render) -> String { x.render() }
fn old(x: &Render) -> String { x.render() } // error[E0782]
```

### Lean 4

```lean
example (n : Nat) : n = n := by
  rfl
```

### TypeScript

```typescript
function message(): string {
  try { throw new Error("failed"); }
  catch (e) { return e instanceof Error ? e.message : "unknown"; }
}
function unchecked(): string {
  try { throw new Error("failed"); }
  catch (e) {
    return e.message; // error[TS18046]
  }
}
```

</details>

## Origins and further reading

Several of the migrations in this example took effect in 2021. Scala 3.0 dropped `forSome` syntax and kept wildcard forms for suitable cases. Python 3.10 removed aliases in `collections` for abstract base classes, after deprecation, leaving their definitions in `collections.abc`. Rust's 2021 edition made omission of `dyn` from a trait object type an error. [Scala 3 on existential types](https://docs.scala-lang.org/scala3/reference/dropped-features/existential-types.html) · [Python 3.10 removals](https://docs.python.org/3/whatsnew/3.10.html#removed) · [Rust 2021 warnings promoted to errors](https://doc.rust-lang.org/edition-guide/rust-2021/warnings-promoted-to-error.html)

The 2017 paper on Lean 3 tactics documents `begin … end` blocks. Lean 4 uses `by` followed by an indented sequence for the same kind of tactic proof. In TypeScript 4.4 in 2021, `useUnknownInCatchVariables` changed the default type of a caught value to `unknown` when the option is active. A caller can regain the needed type by testing the value. [A Metaprogramming Framework for Formal Verification](https://lean-lang.org/papers/tactic.pdf) · [Lean 4 reference on running tactics](https://lean-lang.org/doc/reference/latest/Tactic-Proofs/Running-Tactics/) · [TypeScript 4.4 release announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-4-4/)

[Type System Notation](README.md)
