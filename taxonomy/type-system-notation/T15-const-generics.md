# T15 · Constant parameters and fixed sizes

A function accepts exactly two elements. A length index can enforce this at the call. An ordinary list length requires a separate check.

```text
Γ ⊢ v : Vec[A, n]       n = 2
─────────────────────────────
Γ ⊢ takePair(v) : Unit
```

`n` is an index in the type. A two-field tuple also states a fixed shape. A phantom index only protects a length invariant if its construction path checks or preserves that invariant.

## Does the length take part in type checking?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Fixed tuple | A pair supplies two positions. This example expresses one arity. | [Scala 3 T15](../../plugin/skills/scala3/catalog/T15-const-generics.md) |
| Python | Tuple shape | Pyright rejects a third element where the annotation requires two. | [Python T45](../../plugin/skills/python/catalog/T45-paramspec-variadic.md) |
| Rust | Const generic array | `N` is part of the array type. Selecting `N = 2` rejects an array of length three. | [Rust T15](../../plugin/skills/rust/catalog/T15-const-generics.md) |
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

[Type System Notation](README.md)
