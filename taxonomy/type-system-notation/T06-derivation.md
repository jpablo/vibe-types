# T06 · Derivation

A point has two integer coordinates. A derivation inspects the declared fields to generate an operation or describe a related type.

```text
fields(Point) = [(x, Int), (y, Int)]       Eq(Int)
───────────────────────────────────────────────────
deriveEq(Point)(p, q) = eq(p.x, q.x) ∧ eq(p.y, q.y)
```

`Eq(Int)` supplies integer equality. For two points `p` and `q`, the generated comparison requires both coordinate comparisons to succeed. The language examples also distinguish generated runtime operations from transformations that produce only a type.

## What can a tool obtain from a declaration?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Case class | The compiler supplies construction and field-based equality for this case class. | [Scala 3 T06](../../plugin/skills/scala3/catalog/T06-derivation.md) |
| Python | Dataclass | The decorator creates the initializer and equality method for the annotated fields. | [Python T06](../../plugin/skills/python/catalog/T06-derivation.md) |
| Rust | Derive attribute | `derive(PartialEq)` generates the comparison using both fields. | [Rust T06](../../plugin/skills/rust/catalog/T06-derivation.md) |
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

[Type System Notation](README.md)
