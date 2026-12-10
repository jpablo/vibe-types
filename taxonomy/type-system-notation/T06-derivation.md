# T06 · Derivation

**Derivation** generates an implementation from information in a declaration. A generator can inspect the fields or variants and choose operations that form the implementation. A type-level mapping can use the same declaration to compute required signatures.

## Derive field-based equality

Consider a generator that compares all fields in declaration order. Let `Eq(A)` supply equality on values of type `A`.

```text
fields(T) lists fields kᵢ with types Aᵢ
for each kᵢ, Γ supplies eqᵢ : Eq(Aᵢ)
──────────────────────────────────────────────────────────  Generate a comparison
deriveEq(T)(p, q) compares p.kᵢ with q.kᵢ using eqᵢ for every field
```

Under this contract, a field without equality evidence blocks generation. A generator can use a different contract, such as calling a general equality operation that resolves at runtime.

## Map declarations to signatures

```text
k is a field of T     T[k] = A
──────────────────────────────────────────────────────────  Map one field
Comparers(T)[k] = (A, A) → Bool
```

The mapped type specifies the functions an implementation must supply.

## Example of comparing records

Suppose two points are equal when their corresponding coordinates are equal. The declaration of `Point` gives the generator the coordinate types. Rust can derive `PartialEq` for the point and rejects the derive for `Mark` because its `Token` field has no `PartialEq`. The Python dataclass generates a method that compares fields at runtime. The TypeScript example maps field types to comparer signatures and supplies the functions in an object.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Case class | The compiler supplies construction and field-based equality for this case class. | [Scala 3 T06](../../plugin/skills/scala3/catalog/T06-derivation.md) |
| Python | Dataclass | The decorator creates the initializer and equality method for the annotated fields. | [Python T06](../../plugin/skills/python/catalog/T06-derivation.md) |
| Rust | Derive attribute | `derive(PartialEq)` works for the point and fails when a field has no comparison. | [Rust T06](../../plugin/skills/rust/catalog/T06-derivation.md) |
| Lean 4 | Deriving handler | `deriving DecidableEq` produces a decision procedure for equality. | [Lean 4 T06](../../plugin/skills/lean/catalog/T06-derivation.md) |
| TypeScript | Mapped type | The mapping derives a comparer signature for each field. The object supplies the actual code. | [TypeScript T06](../../plugin/skills/typescript/catalog/T06-derivation.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
case class Point(x: Int, y: Int)
val same = Point(1, 2) == Point(1, 2)
```

### Python

```python
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

same: bool = Point(1, 2) == Point(1, 2)
Point(1)  # error[reportCallIssue]
```

### Rust

```rust
#[derive(PartialEq)]
struct Point { x: i32, y: i32 }
let equal: bool = Point { x: 1, y: 2 } == Point { x: 1, y: 2 };

struct Token;
#[derive(PartialEq)]
struct Mark { id: u32, token: Token } // error[E0369]
```

### Lean 4

```lean
structure Point where
  x : Int
  y : Int
  deriving DecidableEq

example : (Point.mk 1 2) = (Point.mk 1 2) := by decide
```

### TypeScript

```typescript
type Point = { x: number; y: number };
type Comparers<T> = { [K in keyof T]: (a: T[K], b: T[K]) => boolean };
const compare: Comparers<Point> = {
  x: (a, b) => a === b,
  y: (a, b) => a === b,
};
```

</details>

## Origins and further reading

Haskell 1.0 already had a `deriving` clause in 1990. It let the compiler generate selected class instances from the constructors and fields of a data type. The Haskell 98 report gives the rules for instances such as `Eq` and `Show`. [A History of Haskell](https://www.scs.stanford.edu/~dbg/readings/haskell-history.pdf) · [Haskell 98 rules for derived instances](https://www.haskell.org/onlinereport/derived.html)

Eric V. Smith's 2017 proposal for Python data classes defines a library decorator that generates methods from annotated fields. Python 3.7 added it. This is the mechanism that supplies the generated constructor in the Python example. [PEP 557: Data Classes](https://peps.python.org/pep-0557/)

[Type System Notation](README.md)
