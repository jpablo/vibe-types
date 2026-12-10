# T58 · Witness and evidence types

A bounds check has already succeeded. To reuse that fact, keep evidence tied to this collection and index, or return the checked element itself.

```text
Γ ⊢ xs : Vec[A, n]       Γ ⊢ i : Nat       Γ ⊢ h : i < n
────────────────────────────────────────────────────────
Γ ⊢ at(xs, i, h) : A
```

`h` witnesses the bound for this particular length. A witness for another collection needs an additional relation between the lengths. Returning an element or a reference directly avoids repeating the indexing operation.

## What ties a checked index to the collection it can read?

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

[Type System Notation](README.md)
