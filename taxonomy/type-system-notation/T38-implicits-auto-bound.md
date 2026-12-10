# T38 · Implicit parameters and arguments

An **implicit argument** can be omitted by the caller and supplied by the checker. Type argument inference solves type constraints. Evidence search selects a value that meets an obligation. An implicit binder declares a parameter whose argument the caller can omit.

## Infer a type argument

```text
Γ ⊢ f : ∀ A. A → R[A]
Γ ⊢ x : S
the constraints of the call select A = T and admit S at T
──────────────────────────────────────────────────────────  Inference and application
Γ ⊢ f(x) : R[T]
```

The binder `∀ A` declares the type parameter. Both the argument and the expected result can guide inference.

## Supply an evidence argument

```text
the instantiated call requires evidence C[A]
the supplied arguments meet their parameter types
search in Γ selects d : C[A]
──────────────────────────────────────────────────────────  Implicit evidence argument
the checked call supplies d at the evidence parameter
```

A language can also introduce an implicit binder from a free type variable in the declaration. That check happens at the definition.

## Example of omitting arguments

Suppose a function returns the value it receives. A call with a string can omit the type argument and keep a string result. In Lean, `autoImplicit` lets the definition introduce its own binder from the free type variable `α`. Disabling the option makes the undeclared variable fail lookup.

A function that chooses the smaller of two values also needs a way to compare them. In Scala, passing two tokens selects the type argument `Token`. The call fails because it still needs an `Ordering[Token]` instance.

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

set_option autoImplicit false in
def noBinder (x : α) := x -- error: unknown identifier
```

### TypeScript

```typescript
function keep<T>(x: T): T { return x; }
const result: string = keep("ready");
```

</details>

## Origins and further reading

Luis Damas and Robin Milner proved in 1982 that the ML type discipline they studied admits inference of principal type schemes. In a separate line of work, Randy Pollack described implicit syntax in 1990 for the LEGO proof system. The checker reconstructs omitted arguments from the available typing information. [Principal Type-Schemes for Functional Programs](https://steshaw.org/hm/milner-damas.pdf) · [LEGO bibliography entry for Implicit Syntax](https://www.dcs.ed.ac.uk/home/lego/html/papers.html)

Scala's implicit evidence search, described by Bruno C. d. S. Oliveira, Adriaan Moors, and Martin Odersky in 2010, supplies an argument that is a value. Lean 4 also has automatic implicit parameters. That feature introduces a binder in the declaration itself before a call can infer an argument for it. [Type Classes as Objects and Implicits](https://i.cs.hku.hk/~bruno/papers/TypeClasses.pdf) · [Lean reference on declaration signatures](https://lean-lang.org/doc/reference/latest/Definitions/Headers-and-Signatures/)

[Type System Notation](README.md)
