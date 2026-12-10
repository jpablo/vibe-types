# T17 · Macros and metaprogramming

A **macro** accepts syntax and expands it to new syntax. **Metaprogramming** can also generate code by other means. The expansion must check in its context.

## Expand syntax and check the result

```text
macro m accepts input syntax s
expanding m(s) produces expression e
the expansion preserves bindings according to its scope rules
Γ ⊢ e : A
──────────────────────────────────────────────────────────  Checked expansion
Γ ⊢ m(s) : A
```

Expansion can introduce fresh names so the generated bindings do not capture names from the input. An ordinary function wrapper instead changes the computation by calling a supplied function at runtime. Its signature checks the inputs and results available to the wrapper.

## Example of making a pair

Suppose a caller needs two copies of a result and wants to evaluate the input only once. A macro can generate `let x = e in (x, x)` with a fresh `x`. If `e : A` and both uses of `x` are permitted, the expansion has type `A × A`. A generated pair of naturals fails a check that requires a natural and a string. In Rust, using a non-copyable owned value twice would fail because the first component moves it. See [T10](T10-ownership-moves.md).

A wrapper can get the same pair shape by calling the supplied function once and using its result twice. Python and TypeScript check that result through the wrapper's callable type.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Inline expansion | A transparent inline definition builds the pair at the call site. | [Scala 3 T17](../../plugin/skills/scala3/catalog/T17-macros-metaprogramming.md) |
| Python | Typed decorator | The decorator builds a wrapper when Python defines the function. Its signature retains the payload type. | [Python T17](../../plugin/skills/python/catalog/T17-macros-metaprogramming.md) |
| Rust | Declarative macro | The compiler type-checks the expression produced by `pair!`. | [Rust T17](../../plugin/skills/rust/catalog/T17-macros-metaprogramming.md) |
| Lean 4 | Syntax macro | The macro builds a `let` expression. Checking it against `Nat × String` fails. | [Lean 4 T17](../../plugin/skills/lean/catalog/T17-macros-metaprogramming.md) |
| TypeScript | Wrapper factory | The factory returns a typed wrapper. The generated JavaScript calls the wrapped function once for each input. | [TypeScript T17](../../plugin/skills/typescript/catalog/T17-macros-metaprogramming.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
transparent inline def pair(inline n: Int): (Int, Int) =
  val x = n
  (x, x)
val result: (Int, Int) = pair(3)
```

### Python

```python
from collections.abc import Callable

def paired[A, B](f: Callable[[A], B]) -> Callable[[A], tuple[B, B]]:
    def wrapper(arg: A) -> tuple[B, B]:
        value = f(arg)
        return value, value
    return wrapper

@paired
def size(text: str) -> int:
    return len(text)

result: tuple[int, int] = size("ready")
```

### Rust

```rust
macro_rules! pair {
    ($e:expr) => {{ let x = $e; (x, x) }};
}
let result: (u32, u32) = pair!(3);
let x = 4_u32;
let uses_caller_x: (u32, u32) = pair!(x + 1);
```

### Lean 4

```lean
macro "makePair " e:term : term => `(let x := $e; (x, x))
def result : Nat × Nat := makePair (3 : Nat)
def wrong : Nat × String := makePair (3 : Nat) -- error: type mismatch
```

### TypeScript

```typescript
function paired<A, B>(f: (arg: A) => B): (arg: A) => [B, B] {
  return arg => {
    const value = f(arg);
    return [value, value];
  };
}
const size = paired((text: string) => text.length);
const result: [number, number] = size("ready");
const wrong: [string, string] = size("ready"); // error[TS2322]
```

</details>

## Origins and further reading

Timothy Hart documented Lisp macros in an MIT memo in 1963. In 1986, Eugene Kohlbecker, Daniel Friedman, Matthias Felleisen, and Bruce Duba presented hygienic macro expansion for Scheme. Hygiene keeps a name introduced by expansion from accidentally capturing a name at the use site. [Macro Definitions for Lisp](https://dspace.mit.edu/bitstream/handle/1721.1/6111/AIM-057.pdf) · [Hygienic Macro Expansion](https://prl.khoury.northeastern.edu/img/kffd-tr-1986.pdf)

In 2020, Sebastian Ullrich and Leonardo de Moura described a hygienic macro system for Lean 4. It applies to notation and tactics as well as term syntax. The expansion yields syntax that Lean can then elaborate and check. [Beyond Notations](https://arxiv.org/abs/2001.10490)

[Type System Notation](README.md)
