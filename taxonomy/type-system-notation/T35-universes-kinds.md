# T35 · Kinds and universes

A **kind** classifies a type or type constructor. The kind of a parameter specifies which types or constructors can fill it. A **universe** classifies types at a level. A universe hierarchy can assign a universe itself a type at a higher level.

## Apply a type constructor

```text
F : Type → Type
A : Type
──────────────────────────────────────────────────────────  Type constructor application
F(A) : Type
```

The constructor needs an argument of its domain kind. An application with all required arguments can form a type for values.

## Check universe levels

Write `Type u` for the universe at level `u`. A constructor can take an input type in one universe and return a type in another.

```text
F : Type u → Type v
A : Type u
──────────────────────────────────────────────────────────  Application at specified levels
F(A) : Type v

u is a universe level
──────────────────────────────────────────────────────────  Universe formation in Lean
Type u : Type (u + 1)
```

## Example of selecting an element type

Suppose a generic declaration chooses the element type for a container. It needs a constructor it can apply to that choice. It can take `List` and form `List(Nat)`. A plain `Nat` cannot fill the constructor parameter. Conversely, a use that needs a concrete value type must supply the element type when required. Rust and TypeScript reject the omitted argument in their examples.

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
example : Type (u + 1) := Type u
def wrong := atType Nat Nat -- error: application type mismatch
```

### TypeScript

```typescript
type Numbers = Array<number>;
type Missing = Array; // error[TS2314]
```

</details>

## Origins and further reading

Jean-Yves Girard's 1972 thesis developed the higher-order polymorphic lambda calculus known as System Fω. It distinguishes types of terms from type operators that take types as arguments. Kinds classify those different forms. [Girard's 1972 thesis](https://www.cs.cmu.edu/~kw/scans/girard72thesis.pdf)

Per Martin-Löf's 1975 type theory uses levels of universes to classify types. Lean has a universe hierarchy and lets a declaration be polymorphic in the level. The kind of a type constructor and the universe level of a type tell the checker different things about how it can use a declaration. [An Intuitionistic Theory of Types: Predicative Part](https://archive-pml.github.io/martin-lof/pdfs/An-Intuitionistic-Theory-of-Types-Predicative-Part-1975.pdf) · [Lean reference on universes](https://lean-lang.org/doc/reference/latest/The-Type-System/Universes/)

[Type System Notation](README.md)
