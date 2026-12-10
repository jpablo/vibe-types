# T35 · Kinds and universes

A list constructor needs an element type before a term can have that list type. A universe system also records the level in which a type lives. These are two separate formation checks.

```text
F : Type → Type       A : Type
───────────────────────────────────────────────────────────────────
F(A) : Type

Type u : Type (u + 1)                              (universe level)
```

The first rule checks the input to a type constructor. The second places a universe in a higher universe, as in Lean. A language can check constructor arity without exposing a hierarchy of universes.

## Does a parameter expect a type or a type constructor?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Higher-kinded parameter | `F[_]` expects a unary constructor. Applying it to `Int` gives a type for values. | [Scala 3 T35](../../plugin/skills/scala3/catalog/T35-universes-kinds.md) |
| Python | Parameterized generic | A complete application gives a value type. The checker checks the element type. | [Python T04](../../plugin/skills/python/catalog/T04-generics-bounds.md) |
| Rust | Generic type constructor | `Vec<u8>` is a value type. Omitting the required argument from this signature fails. | [Rust T04](../../plugin/skills/rust/catalog/T04-generics-bounds.md) |
| Lean 4 | Universe-polymorphic constructor | The input and result may inhabit different universe levels. | [Lean 4 T35](../../plugin/skills/lean/catalog/T35-universes-kinds.md) |
| TypeScript | Generic arity | The checker accepts `Array<number>` and rejects a bare `Array` type. | [TypeScript T04](../../plugin/skills/typescript/catalog/T04-generics-bounds.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
type AtInt[F[_]] = F[Int]
val numbers: AtInt[List] = List(1)
```

### Python

```python
values: list[int] = [1]
values.append("one")  # error[reportArgumentType]
```

### Rust

```rust
fn good(_: Vec<u8>) {}
fn bad(_: Vec) {} // error[E0107]
```

### Lean 4

```lean
universe u v
def atType (F : Type u → Type v) (A : Type u) : Type v := F A
example : atType List Nat = List Nat := rfl
```

### TypeScript

```typescript
type Numbers = Array<number>;
type Missing = Array; // error[TS2314]
```

</details>

[Type System Notation](README.md)
