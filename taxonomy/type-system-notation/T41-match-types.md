# T41 · Match types and type-level cases

Define a type operation that recovers the element type of a container. With a known input constructor, the selected branch can return its type argument.

```text
Elem(List[A]) ↦ A
──────────────────────────
Elem(List[Text]) ≡ Text
```

`↦` is one step of type-level computation. A match type can inspect a type. Associated types, an indexed family of codes, and generic signatures can express narrower versions of the same relationship.

## Can the checker extract the element type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Match type | With `List[String]` known, the matching case reduces to `String`. | [Scala 3 T41](../../plugin/skills/scala3/catalog/T41-match-types.md) |
| Python | Generic signature | Matching `list[A]` during call inference determines the result type of `head`. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Associated type | The `Vec<T>` implementation supplies `Elem = T`. | [Rust T49](../../plugin/skills/rust/catalog/T49-associated-types.md) |
| Lean 4 | Match on a type code | Cases of a declared index compute the associated result type. | [Lean 4 T41](../../plugin/skills/lean/catalog/T41-match-types.md) |
| TypeScript | Conditional type and `infer` | The array pattern binds its element type and returns it. | [TypeScript T41](../../plugin/skills/typescript/catalog/T41-match-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
type Elem[X] = X match
  case List[a] => a
val value: Elem[List[String]] = "ready"
```

### Python

```python
def head[A](xs: list[A]) -> A:
    return xs[0]

text: str = head(["ready"])
```

### Rust

```rust
trait Container { type Elem; }
impl<T> Container for Vec<T> { type Elem = T; }
let text: <Vec<String> as Container>::Elem = String::from("ready");
```

### Lean 4

```lean
inductive Code where
  | texts
  | counts
def Elem : Code → Type
  | .texts => String
  | .counts => Nat
def text : Elem .texts := "ready"
```

### TypeScript

```typescript
type Elem<X> = X extends readonly (infer A)[] ? A : never;
const text: Elem<string[]> = "ready";
const bad: Elem<string[]> = 3; // error[TS2322]
```

</details>

[Type System Notation](README.md)
