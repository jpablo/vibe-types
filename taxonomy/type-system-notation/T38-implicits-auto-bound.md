# T38 · Implicit parameters and arguments

A generic identity function can omit its type argument at a call. A generic operation with a capability may also need an instance. Inferring a type, binding an undeclared type variable, and finding an instance are separate steps.

```text
id : ∀ A. A → A       Γ ⊢ x : Text       unify(A, Text)
───────────────────────────────────────────────────────
Γ ⊢ id(x) : Text     with A inferred as Text
```

`unify` solves the unknown type argument from the type of the value. Evidence arguments, if present, still need their own source. Only the Lean example below relies on the declaration gaining an implicit binder for an undeclared type variable.

## Which missing arguments can the checker supply?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Inferred type and context parameter | Scala infers `A` and then searches for an `Ordering[A]`. Search fails for the unregistered `Token` type. | [Scala 3 T42](../../plugin/skills/scala3/catalog/T42-context-functions.md) |
| Python | Explicit binder, inferred argument | The caller omits the type argument. The declaration introduces `A`. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Explicit binder, inferred argument | `T` is declared on the function and inferred from the string. | [Rust T04](../../plugin/skills/rust/catalog/T04-generics-bounds.md) |
| Lean 4 | Auto-bound implicit | With `autoImplicit` enabled, the free `α` in the declaration becomes an implicit type parameter. | [Lean 4 T38](../../plugin/skills/lean/catalog/T38-implicits-auto-bound.md) |
| TypeScript | Explicit binder, inferred argument | The caller can omit `T` and retain a string result. | [TypeScript T04](../../plugin/skills/typescript/catalog/T04-generics-bounds.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def smallest[A](x: A, y: A)(using ord: Ordering[A]): A =
  if ord.lteq(x, y) then x else y
val result: Int = smallest(2, 3)
class Token
val bad = smallest(new Token, new Token) // error[E172]
```

### Python

```python
def keep[A](x: A) -> A:
    return x

result: str = keep("ready")
```

### Rust

```rust
fn keep<T>(x: T) -> T { x }
let result: &str = keep("ready");
```

### Lean 4

```lean
set_option autoImplicit true in
def keepValue (x : α) : α := x
def result : String := keepValue "ready"
```

### TypeScript

```typescript
function keep<T>(x: T): T { return x; }
const result: string = keep("ready");
```

</details>

[Type System Notation](README.md)
