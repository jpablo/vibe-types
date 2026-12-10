# T22 · Callable types and signatures

A **callable type** describes the permitted forms of a call and the type of its result. A higher-order function can use a callable type to specify what it needs from a callback.

## Apply a callable

```text
Γ ⊢ f : A → B
Γ ⊢ arg : A
──────────────────────────────────────────────────────────  Call
Γ ⊢ f(arg) : B
```

A signature can include argument names, optional parameters, or other restrictions on a call. For whole parameter lists, see [T45](T45-paramspec-variadic.md).

## Check a replacement callable

For ordinary unary function subtyping, the provided function must handle every allowed input and produce a permitted result.

```text
ExpectedIn <: ActualIn
ActualOut <: ExpectedOut
──────────────────────────────────────────────────────────  Function subtyping
(ActualIn → ActualOut) <: (ExpectedIn → ExpectedOut)
```

A language can also check how the callable uses its captured values. In Rust, a closure that consumes a capture can implement `FnOnce` and fail an `Fn` bound. See [T08](T08-variance-subtyping.md) for variance.

## Example of a callback that measures text

Suppose a caller supplies a callback to compute a number from a string. The wrapper calls it with `"abc"`. A callback of type `Text → Number` fits. A callback that requires a number or returns text fails the interface. The Python example also accepts a function that takes any `object` and returns an `int` because that function can handle the supplied string.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Function type | The callback must accept a `String` and return an `Int`. | [Scala 3 T22](../../plugin/skills/scala3/catalog/T22-callable-typing.md) |
| Python | `Callable` | The annotation specifies the positional argument and result. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | `Fn` bound | The callback receives a borrowed string and produces a `usize`. | [Rust T22](../../plugin/skills/rust/catalog/T22-callable-typing.md) |
| Lean 4 | Function arrow | `String.length` has the required domain and codomain. | [Lean 4 T22](../../plugin/skills/lean/catalog/T22-callable-typing.md) |
| TypeScript | Function type | The numeric callback is rejected under the project's strict settings. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def run(f: String => Int): Int = f("abc")
val length = run(_.length)
val bad = run((n: Int) => n + 1) // error[E007]
```

### Python

```python
from collections.abc import Callable

def run(f: Callable[[str], int]) -> int:
    return f("abc")

def increment(n: int) -> int:
    return n + 1

length = run(len)
bad = run(increment)  # error[reportArgumentType]

def accepts_object(value: object) -> int:
    return len(str(value))

def returns_text(value: str) -> str:
    return value

wide_input = run(accepts_object)
wrong_result = run(returns_text)  # error[reportArgumentType]
```

### Rust

```rust
fn run(f: impl Fn(&str) -> usize) -> usize { f("abc") }
let length = run(str::len);
```

### Lean 4

```lean
def runCallback (f : String → Nat) : Nat := f "abc"
example : runCallback String.length = 3 := rfl
```

### TypeScript

```typescript
function run(f: (s: string) => number): number { return f("abc"); }
const lengthOfText = run(s => s.length);
const bad = run((n: number) => n + 1); // error[TS2345]
```

</details>

## Origins and further reading

In 1978, Robin Milner described ML's polymorphic type discipline. It gives functions arrow types and checks an application by matching the supplied argument type against the function's input type. A type variable can let one function admit many input types while preserving the relation to its result. [A Theory of Type Polymorphism in Programming](https://www.cs.tufts.edu/comp/150FP/archive/robin-milner/type-polymorphism.pdf)

Guido van Rossum, Jukka Lehtosalo, and Łukasz Langa specified `Callable` annotations for Python 3.5 in 2015. An annotation can state the positional parameter types and the return type of a function passed as an argument. [PEP 484: Type Hints](https://peps.python.org/pep-0484/#callable)

[Type System Notation](README.md)
