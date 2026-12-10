# T47 · Gradual typing

All five languages can infer the type of a local variable initialized with a string literal. The T47 support marks in the matrix answer a separate question. Can an explicitly unchecked value pass directly to a function that requires text?

```text
Γ ⊢ f : A → B       Γ ⊢ x : S       assignable(S, A)
─────────────────────────────────────────────────────
Γ ⊢ f(x) : B
```

Read `assignable(S, A)` as “the checker accepts a value of type `S` where the parameter requires `A`.” Let `useText : Text → Unit`. All five checkers accept `useText("ready")`. Each rejects a direct call with a value known to have an integer type in these examples.

Write `?` for an explicitly unchecked type. Python's `Any` and TypeScript's `any` both admit `assignable(?, Text)`. A value with either type can hold an integer when the call runs. Passing the argument performs no runtime text check. [Python typing specification](https://typing.python.org/en/latest/spec/concepts.html#the-assignable-to-or-consistent-subtyping-relation) · [TypeScript type compatibility](https://www.typescriptlang.org/docs/handbook/type-compatibility.html#any-unknown-object-void-undefined-null-and-never-assignability)

## Pass a value whose concrete type is unknown

| Language | Direct call to `useText(x)` | How to obtain a checked text argument | Reference |
|---|---|---|---|
| Scala 3 | Rejected for `x: Any`. | A `case s: String` pattern gives the branch a `String`. | [Scala pattern matching](https://docs.scala-lang.org/tour/pattern-matching.html) |
| Python | Pyright in strict mode accepts `x: Any` and rejects `x: object`. | Narrow an `object` with `isinstance(x, str)`. | [Python T47](../../plugin/skills/python/catalog/T47-gradual-typing.md) |
| Rust | Rejected for `x: &dyn Any`. | `downcast_ref::<String>()` returns `Option<&String>`. The `Some` branch can pass the string to a parameter of type `&str`. | [Rust Any](https://doc.rust-lang.org/std/any/trait.Any.html#method.downcast_ref) |
| Lean 4 | Rejected for `x : Dynamic`. | With a `TypeName String` instance, `Dynamic.get? String x` returns `Option String`. The `some` branch can use the string. | [Lean Dynamic](https://github.com/leanprover/lean4/blob/v4.31.0/src/Init/Dynamic.lean) |
| TypeScript | `tsc --strict` accepts `x: any` and rejects `x: unknown`. | Narrow an `unknown` with `typeof x === "string"`. | [TypeScript T47](../../plugin/skills/typescript/catalog/T47-gradual-typing.md) |

<details>
<summary>Compiler examples</summary>

Each example includes a call that passes after a type check and a direct call that fails. Python and TypeScript also include the direct call that passes with an explicit unchecked type.

### Scala 3

```scala
def useText(s: String): Unit = ()

def checked(x: Any): Unit = x match
  case s: String => useText(s)
  case _ => ()

def direct(x: Any): Unit = useText(x) // error[E007]
```

### Python

```python
from typing import Any

def use_text(s: str) -> None:
    pass

def check(unchecked: Any, x: object) -> None:
    use_text(unchecked)
    if isinstance(x, str):
        use_text(x)
    use_text(x)  # error[reportArgumentType]
```

### Rust

```rust
use std::any::Any;

fn use_text(_: &str) {}

fn check(x: &dyn Any) {
    if let Some(text) = x.downcast_ref::<String>() {
        use_text(text);
    }
    use_text(x); // error[E0308]
}
```

### Lean 4

```lean
import Init.Dynamic

deriving instance TypeName for String

def useText (_ : String) : Unit := ()

def checked (x : Dynamic) : Unit :=
  match Dynamic.get? String x with
  | some s => useText s
  | none => ()

def direct (x : Dynamic) : Unit := useText x -- error: application type mismatch
```

### TypeScript

```typescript
function useText(s: string): void {}

function check(unchecked: any, x: unknown): void {
  useText(unchecked);
  if (typeof x === "string") {
    useText(x);
  }
  useText(x); // error[TS2345]
}
```

</details>

[Type System Notation](README.md)
