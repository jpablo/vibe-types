# T14 · Narrowing and case analysis

A reply carries either text or an error code. Testing its variant supplies extra type information that is valid inside that branch.

```text
Γ ⊢ r : TextReply ∪ ErrorReply     test(r) selects TextReply
────────────────────────────────────────────────────────────
Γ, r : TextReply ⊢ payload(r) : Text
```

The refined binding is local to the successful test. With a tagged datatype, a constructor pattern can bind the payload directly. With a union, the checker can narrow the existing variable.

## Which member is available inside a branch?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Enum pattern | The `Text` case introduces a `String` binding. | [Scala 3 T14](../../plugin/skills/scala3/catalog/T14-type-narrowing.md) |
| Python | `isinstance` test | Pyright permits `len` after the string test. | [Python T14](../../plugin/skills/python/catalog/T14-type-narrowing.md) |
| Rust | Enum pattern | The text payload is available only in the matching arm. | [Rust T14](../../plugin/skills/rust/catalog/T14-type-narrowing.md) |
| Lean 4 | Inductive constructors | Matching `.text` binds a string in that equation. | [Lean 4 T14](../../plugin/skills/lean/catalog/T14-type-narrowing.md) |
| TypeScript | Discriminant check | Access to `s` passes in the text branch and fails in the error branch. | [TypeScript T14](../../plugin/skills/typescript/catalog/T14-type-narrowing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
enum Reply:
  case Text(s: String)
  case Error(code: Int)
def size(r: Reply): Int = r match
  case Reply.Text(s) => s.length
  case Reply.Error(_) => 0
```

### Python

```python
def size(r: str | int) -> int:
    if isinstance(r, str):
        return len(r)
    return 0
```

### Rust

```rust
enum Reply { Text(String), Error(i32) }
fn size(r: Reply) -> usize {
    match r { Reply::Text(s) => s.len(), Reply::Error(_) => 0 }
}
```

### Lean 4

```lean
inductive Reply where
  | text (s : String)
  | error (code : Nat)
def size : Reply → Nat
  | .text s => s.length
  | .error _ => 0
```

### TypeScript

```typescript
type Reply = { tag: "text"; s: string } | { tag: "error"; code: number };
function size(r: Reply): number {
  if (r.tag === "text") return r.s.length;
  return r.s.length; // error[TS2339]
}
```

</details>

[Type System Notation](README.md)
