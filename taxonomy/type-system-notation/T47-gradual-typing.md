# T47 · Gradual typing

**Gradual typing** lets static types coexist with types that permit unchecked operations. Write `?` for an explicitly unchecked type. A broad checked type still requires evidence before the checker can use it at a more precise type.

## Check an argument

```text
Γ ⊢ f : A → B
Γ ⊢ x : S
the language's assignability rule admits S at A
──────────────────────────────────────────────────────────  Call
Γ ⊢ f(x) : B
```

In the unchecked case, a checker can admit `S = ?` at `A`. That check then provides no evidence that the runtime value has type `A`. Python's `Any` and TypeScript's `any` can have this behavior. [Python typing specification](https://typing.python.org/en/latest/spec/concepts.html#the-assignable-to-or-consistent-subtyping-relation) · [TypeScript type compatibility](https://www.typescriptlang.org/docs/handbook/type-compatibility.html#any-unknown-object-void-undefined-null-and-never-assignability)

## Check or extract a more precise value

```text
Γ ⊢ f : A → B
Γ ⊢ x : S
a successful test or extraction provides y : A from x
──────────────────────────────────────────────────────────  Checked argument
Γ ⊢ f(y) : B in the successful branch
```

## Example of passing a value to a text function

Suppose a text function receives values from an input whose type is not yet known. The function `useText : Text → Unit` accepts a string and rejects an argument known to be an integer. Python and TypeScript admit the direct call from `Any` or `any` without checking at runtime that the argument is text. A broader checked value needs a test or extraction. The examples use narrowing with Python's `object`, TypeScript's `unknown`, and Scala's `Any`, and extraction with Rust's `dyn Any` and Lean's `Dynamic`. Outside the successful branch, the direct call fails.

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

check(3, "ready")
use_text(3)  # error[reportArgumentType]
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

useText("ready");
useText(3); // error[TS2345]

function check(unchecked: any, x: unknown): void {
  useText(unchecked);
  if (typeof x === "string") {
    useText(x);
  }
  useText(x); // error[TS2345]
}
```

</details>

## Origins and further reading

In 1991, Robert Cartwright and Mike Fagan presented soft typing, which uses static inference to analyze code written for a dynamically typed language. Jeremy Siek and Walid Taha presented gradual typing for a functional calculus in 2006. Their calculus lets annotations vary in precision and uses run-time checks where statically typed code receives dynamic values. [Soft Typing and its retrospective](https://www.cs.rice.edu/CS/PLT/Publications/Java/sigplan39-4.pdf) · [Gradual Typing for Functional Languages](https://jsiek.github.io/home/siek06gradual.pdf)

Python's 2015 type hint proposal defined `Any` to support gradual adoption of static checks. TypeScript 3.0 added `unknown` in 2018. It admits any input value and requires a check before a type-specific operation, as in the text example. [PEP 484: Type Hints](https://peps.python.org/pep-0484/) · [TypeScript 3.0 release announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-3-0/)

[Type System Notation](README.md)
