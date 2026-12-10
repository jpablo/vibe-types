# T58 · Witness and evidence types

A **witness** supplies evidence for a fact. Its type can tie the fact to a value, an index, or a particular resource. An operation can then require a witness for the exact fact it needs.

## Produce and use evidence

Let `P(x)` be a property of `x`. Write `Witness[P(x)]` for evidence of that property.

```text
Γ ⊢ x : A
Γ ⊢ proof : P(x)
──────────────────────────────────────────────────────────  Produce a witness
Γ ⊢ certify(x, proof) : Witness[P(x)]

Γ ⊢ x : A     Γ ⊢ w : Witness[P(x)]
op takes x and requires evidence of P(x)
──────────────────────────────────────────────────────────  Use a witness
Γ admits op(x, w)
```

A proof can supply the evidence. A checked factory can also supply it when a runtime check succeeds. A witness for another value only works if the checker can relate its fact to the required fact.

## Example of reading a checked index

Suppose a caller checks an index before reading an element and wants to reuse that check. In Lean, `Fin[n]` holds a natural number and evidence that it is less than `n`. An index for length `2` does not supply evidence for length `1`. Two collections can use the same bound when the checker can establish that their lengths are equal. The Scala example instead makes the index type specific to a buffer. Returning the checked element or a borrow of it gives the caller the result directly.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Path-dependent index | The factory checks the bound. The member type prevents passing an index from `a` to `b`. | [Scala 3 T58](../../plugin/skills/scala3/catalog/T58-witness-evidence.md) |
| Python | Return the checked element | The check returns the element itself. The caller receives no reusable index proof. | [Python T13](../../plugin/skills/python/catalog/T13-null-safety.md) |
| Rust | Borrowed element as evidence | `get` returns a reference only on success. The reference lifetime is tied to the slice. | [Rust T58](../../plugin/skills/rust/catalog/T58-witness-evidence.md) |
| Lean 4 | Bounded index | `Fin xs.size` carries the bound used by the indexing operation. | [Lean 4 T58](../../plugin/skills/lean/catalog/T58-witness-evidence.md) |
| TypeScript | Discriminated result | The successful alternative carries the text that the caller can use. | [TypeScript T01](../../plugin/skills/typescript/catalog/T01-algebraic-data-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
final class Buffer(values: Vector[String]):
  final class Index private[Buffer] (val n: Int)
  def checked(n: Int): Option[Index] =
    Option.when(0 <= n && n < values.size)(new Index(n))
  def at(i: Index): String = values(i.n)

def local(buffer: Buffer): Option[String] =
  buffer.checked(0).map(buffer.at)

def wrong(a: Buffer, b: Buffer)(i: a.Index): String = b.at(i) // error[E007]
```

### Python

```python
def checked(xs: tuple[str, ...], i: int) -> str | None:
    return xs[i] if 0 <= i < len(xs) else None

def size(xs: tuple[str, ...], i: int) -> int:
    value = checked(xs, i)
    return 0 if value is None else len(value)
```

### Rust

```rust
fn checked(xs: &[String], i: usize) -> Option<&String> { xs.get(i) }
fn size(xs: &[String], i: usize) -> Option<usize> {
    checked(xs, i).map(String::len)
}
```

### Lean 4

```lean
def atIndex (xs : Array String) (i : Fin xs.size) : String :=
  xs[i.val]'i.isLt

#guard atIndex #["go"] ⟨0, by decide⟩ == "go"
def wrongLength (i : Fin 2) : String :=
  atIndex #["go"] i -- error: application type mismatch
```

### TypeScript

```typescript
type Hit = { found: true; value: string } | { found: false };
function checked(xs: readonly string[], i: number): Hit {
  const value = xs[i];
  return value === undefined ? { found: false } : { found: true, value };
}
function size(x: Hit): number { return x.found ? x.value.length : 0; }
```

</details>

## Origins and further reading

Per Martin-Löf's 1975 type theory includes dependent sums. A pair can contain a witness and a second component whose type refers to that witness. Bengt Nordström, Kent Petersson, and Jan Smith developed this explanation for programming in their 1990 book. When the second component is a proof, it certifies a property of the first. [An Intuitionistic Theory of Types: Predicative Part](https://archive-pml.github.io/martin-lof/pdfs/An-Intuitionistic-Theory-of-Types-Predicative-Part-1975.pdf) · [Programming in Martin-Löf's Type Theory](https://ncatlab.org/nlab/files/NordstromPeterssonSmith-TypeTheory.pdf)

Lean's `Fin n` uses this idea for bounded indices. Its fields supply a natural number and a proof that the number is less than `n`. A function that requires such an index can reuse that proof for the specified bound. [Lean reference on finite natural numbers](https://lean-lang.org/doc/reference/latest/Basic-Types/Finite-Natural-Numbers/)

[Type System Notation](README.md)
