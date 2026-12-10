# T60 · Linear and affine use

Count uses of one input binding along an execution path. An affine discipline allows dropping a value and prevents duplicating its ownership. A linear discipline also requires a use.

```text
affine(x) ⇒ uses(x) ≤ 1       linear(x) ⇒ uses(x) = 1
─────────────────────────────────────────────────────
(x, x) requires permission to duplicate x
```

Here a use consumes the binding. Borrowing it temporarily is a different operation. The Rust example checks a move of a non-`Copy` value. The other examples show what ordinary reusable bindings permit.

## May a caller discard a value or use it twice?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Ordinary reference | Both pair components can refer to the same object. | [Scala 3 T57](../../plugin/skills/scala3/catalog/T57-typestate.md) |
| Python | Ordinary reference | The type checker accepts returning the same handle twice. | [Python T57](../../plugin/skills/python/catalog/T57-typestate.md) |
| Rust | Affine ownership | `drop` consumes one `String`. The duplicate pair fails on the second move. | [Rust T60](../../plugin/skills/rust/catalog/T60-linear-affine.md) |
| Lean 4 | Unrestricted term variable | The same variable may appear in both components, or in neither. | [Lean 4 T57](../../plugin/skills/lean/catalog/T57-typestate.md) |
| TypeScript | Ordinary reference | The pair preserves the handle type and can contain the same object twice. | [TypeScript T57](../../plugin/skills/typescript/catalog/T57-typestate.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
class Handle
def duplicate(h: Handle): (Handle, Handle) = (h, h)
```

### Python

```python
class Handle: pass

def duplicate(h: Handle) -> tuple[Handle, Handle]:
    return h, h
```

### Rust

```rust
fn discard(s: String) { drop(s); }
fn duplicate(s: String) -> (String, String) {
    (s, s) // error[E0382]
}
```

### Lean 4

```lean
def duplicate {α : Type} (x : α) : α × α := (x, x)
def discard {α : Type} (_ : α) : Unit := ()
```

### TypeScript

```typescript
type Handle = { id: string };
function duplicate(h: Handle): [Handle, Handle] { return [h, h]; }
```

</details>

[Type System Notation](README.md)
