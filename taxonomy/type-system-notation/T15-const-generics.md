# T15 · Constant parameters and fixed sizes

A **constant parameter** is a value argument that takes part in forming a type. A length index can make the number of elements part of a container's type. A tuple gives another way to require a fixed number of positions.

## Form and compare indexed types

Let `Vec[A, n]` have elements of type `A` and length `n`.

```text
A is a type
n is a natural-number index admitted by the language
──────────────────────────────────────────────────────────  Formation
Vec[A, n] is a type

Γ ⊢ f : Vec[A, k] → B
Γ ⊢ v : Vec[A, n]
the type checker establishes n ≡ k
──────────────────────────────────────────────────────────  Call at a fixed length
Γ ⊢ f(v) : B
```

A checked constructor must establish that the elements have the promised length. A tuple constructor instead checks the type of each position and the number of positions.

## Example of an input with two elements

Suppose a function needs exactly two elements. A two-slot tuple gives the caller two positions to fill. An indexed container can require length `2` and reject a value of length `3`. Rust requires an admissible compile-time `usize` for its array length. A runtime number fails as a const argument. Lean can also use a natural-number parameter as an index when the types relate it to the value.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Fixed tuple | A pair supplies two positions. This example expresses one arity. | [Scala 3 T15](../../plugin/skills/scala3/catalog/T15-const-generics.md) |
| Python | Tuple shape | Pyright rejects a third element where the annotation requires two. | [Python T45](../../plugin/skills/python/catalog/T45-paramspec-variadic.md) |
| Rust | Const generic array | `N` is part of the array type. The checker rejects an array of the wrong length and a runtime const argument. | [Rust T15](../../plugin/skills/rust/catalog/T15-const-generics.md) |
| Lean 4 | Indexed vector | The length is a natural-number index. A `Vector Nat 3` fails the parameter check. | [Lean 4 T15](../../plugin/skills/lean/catalog/T15-const-generics.md) |
| TypeScript | Tuple type | The checker distinguishes a pair from a general numeric array. | [TypeScript T45](../../plugin/skills/typescript/catalog/T45-paramspec-variadic.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def takePair(x: (Int, Int)): Unit = ()
val good = takePair((1, 2))
val bad = takePair((1, 2, 3)) // error[E007]
```

### Python

```python
def take_pair(x: tuple[int, int]) -> None:
    pass

take_pair((1, 2))
take_pair((1, 2, 3))  # error[reportArgumentType]
```

### Rust

```rust
fn take<const N: usize>(_: [u8; N]) {}
take::<2>([1, 2]);
take::<2>([1, 2, 3]); // error[E0308]

fn from_count(n: usize) {
    take::<{ n }>([1, 2]); // error[E0435]
}
```

### Lean 4

```lean
def takePair (_ : Vector Nat 2) : Unit := ()
def good (x : Vector Nat 2) := takePair x
def bad (x : Vector Nat 3) := takePair x -- error: application type mismatch
```

### TypeScript

```typescript
function takePair(x: [number, number]): void {}
takePair([1, 2]);
takePair([1, 2, 3]); // error[TS2345]
```

</details>

## Origins and further reading

The C++ standards committee discussed non-type template parameters for array bounds in 1996. An array bound can supply the value of a template parameter and participate in checking the type. Hongwei Xi and Frank Pfenning's 1999 DML paper gives a separate approach to value indices in ML, including array lengths. [C++ template issues, N0841](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/1996/N0841.pdf) · [Dependent Types in Practical Programming](https://www.cs.cmu.edu/~fp/papers/popl99.pdf)

Rust RFC 2000 proposed const parameters in 2017. Rust 1.51 stabilized an initial set of const generics in 2021. This made it possible to write one generic function for arrays while preserving their lengths in their types. [Rust RFC 2000: Const generics](https://rust-lang.github.io/rfcs/2000-const-generics.html) · [Rust 1.51 release announcement](https://blog.rust-lang.org/2021/03/25/Rust-1.51.0/)

[Type System Notation](README.md)
