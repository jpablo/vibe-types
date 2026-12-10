# T17 · Macros and metaprogramming

Generate a pair that contains a value twice. The generated expression must satisfy the same pair type as a handwritten expression. Other implementations can construct the pair at a normal function call.

```text
expand(pair(e)) = let x = e in (x, x)       Γ ⊢ e : A
─────────────────────────────────────────────────────
Γ ⊢ expand(pair(e)) : A × A     when x may be reused
```

`expand` produces code. `A × A` is the type of a pair. Binding the input once prevents repeated evaluation. Rust's example uses a copyable integer so both uses are valid.

## When does generated code acquire its type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Inline expansion | A transparent inline definition builds the pair at the call site. | [Scala 3 T17](../../plugin/skills/scala3/catalog/T17-macros-metaprogramming.md) |
| Python | Typed decorator | The decorator builds a wrapper when Python defines the function. Its signature retains the payload type. | [Python T17](../../plugin/skills/python/catalog/T17-macros-metaprogramming.md) |
| Rust | Declarative macro | The compiler type-checks the expression produced by `pair!`. | [Rust T17](../../plugin/skills/rust/catalog/T17-macros-metaprogramming.md) |
| Lean 4 | Syntax macro | The macro builds a `let` expression. Elaboration checks the result against `Nat × Nat`. | [Lean 4 T17](../../plugin/skills/lean/catalog/T17-macros-metaprogramming.md) |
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
```

### Lean 4

```lean
macro "makePair " e:term : term => `(let x := $e; (x, x))
def result : Nat × Nat := makePair (3 : Nat)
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

[Type System Notation](README.md)
