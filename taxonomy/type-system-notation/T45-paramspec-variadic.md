# T45 · Parameter specifications and variadic types

A **parameter specification** describes a callable's call shape. It can preserve positional and keyword conventions as well as the argument types. A **variadic type parameter** ranges over an ordered sequence of types of variable length.

## Forward a parameter list

Let `P` describe the callable's parameters and `R` its result type.

```text
Γ ⊢ f : Callable[P, R]
the supplied positional and keyword arguments form a valid call for P
the wrapper forwards those arguments to f
──────────────────────────────────────────────────────────  Forwarded call
Γ ⊢ forward(f, args, kwargs) : R
```

## Preserve a sequence of types

```text
Γ ⊢ x₁ : A₁     …     Γ ⊢ xₙ : Aₙ
the variadic parameter receives the sequence (A₁, …, Aₙ)
──────────────────────────────────────────────────────────  Variadic packing
Γ ⊢ packed(x₁, …, xₙ) : Tuple[A₁, …, Aₙ]
```

A tuple can describe the positional types in a rest argument list. A fixed-arity wrapper specifies the arguments for one arity.

## Example of forwarding a text operation

Suppose a wrapper calls a function that takes a string and a count of characters to keep. In the Python example, `cut` requires the count as a keyword named `n` of type `int`. Omitting it or supplying text fails the forwarded call. A correct call preserves the string result. A separate tuple function preserves both the string type and the integer type in order. TypeScript uses a rest-argument tuple, and the Scala, Rust, and Lean wrappers specify two arguments directly.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Fixed arity | Two type parameters preserve the two input types of this wrapper. | [Scala 3 T22](../../plugin/skills/scala3/catalog/T22-callable-typing.md) |
| Python | `ParamSpec` and `TypeVarTuple` | The wrapper forwards both argument lists. A separate tuple function preserves positional element types. | [Python T45](../../plugin/skills/python/catalog/T45-paramspec-variadic.md) |
| Rust | Fixed `Fn` bound | The Rust declaration chooses the arity and preserves each argument type. | [Rust T22](../../plugin/skills/rust/catalog/T22-callable-typing.md) |
| Lean 4 | Curried arguments | Two arrows preserve these two argument types and their result. | [Lean 4 T22](../../plugin/skills/lean/catalog/T22-callable-typing.md) |
| TypeScript | Variadic tuple | The same tuple parameter types the rest parameter and the forwarded call. | [TypeScript T45](../../plugin/skills/typescript/catalog/T45-paramspec-variadic.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def forward[A, B, R](f: (A, B) => R)(a: A, b: B): R = f(a, b)
val result = forward((s: String, n: Int) => s.take(n))("abc", 2)
```

### Python

```python
from collections.abc import Callable

def forward[R, **P](f: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
    return f(*args, **kwargs)

def packed[*Ts](*values: *Ts) -> tuple[*Ts]:
    return values

def cut(s: str, *, n: int) -> str:
    return s[:n]

text = forward(cut, "abc", n=2)
missing = forward(cut, "abc")  # error[reportCallIssue]
wrong_type = forward(cut, "abc", n="two")  # error[reportArgumentType]
values: tuple[str, int] = packed("abc", 2)
```

### Rust

```rust
fn forward<A, B, R>(f: impl FnOnce(A, B) -> R, a: A, b: B) -> R {
    f(a, b)
}
let n = forward(|s: &str, n: usize| s.len() + n, "hi", 2);
```

### Lean 4

```lean
def forwardTwo {α β γ : Type} (f : α → β → γ) (a : α) (b : β) : γ := f a b
example : forwardTwo Nat.add 1 2 = 3 := rfl
```

### TypeScript

```typescript
function forward<A extends unknown[], R>(f: (...a: A) => R, ...a: A): R {
  return f(...a);
}
const cut = (s: string, n: number) => s.slice(0, n);
forward(cut, "abc", 2);
forward(cut, "abc", "two"); // error[TS2345]
```

</details>

## Origins and further reading

Douglas Gregor and Jaakko Järvi proposed wording for variadic templates in C++ in 2007. A parameter pack can stand for a sequence of template arguments. TypeScript 4.0 added variadic tuple types in 2020, which let a generic function describe parts of a tuple of call arguments. [C++ variadic template proposal, N2242](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2007/n2242.pdf) · [TypeScript 4.0 release announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-4-0/)

Mark Mendoza proposed `ParamSpec`, adopted in Python 3.10 in 2021, to preserve a callable's parameters across a wrapper. Mendoza, Matthew Rahtz, Pradeep Kumar Srinivasan, and Vincent Siles proposed `TypeVarTuple`, adopted in Python 3.11 in 2022, to express a sequence of individual types. The former preserves the callable's argument rules. The latter describes the ordered types of tuple elements. [PEP 612: Parameter Specification Variables](https://peps.python.org/pep-0612/) · [PEP 646: Variadic Generics](https://peps.python.org/pep-0646/)

[Type System Notation](README.md)
