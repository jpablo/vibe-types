# T45 · Parameter specifications and variadic types

A wrapper forwards arguments to a callable. The argument sequence can include different types. For Python, a parameter specification can also preserve keyword conventions, while a type-variable tuple describes a sequence of types.

```text
f : (P) → R       args match P
──────────────────────────────
forward(f, args) : R
```

`P` stands for the complete parameter list. A variadic generic can preserve an arbitrary arity. A fixed pair of generic parameters covers only calls with two arguments.

## Does forwarding preserve the full argument list?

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

[Type System Notation](README.md)
