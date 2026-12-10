# T14 · Narrowing and case analysis

**Narrowing** uses information from a test to give a value a more precise type along a control-flow path. **Case analysis** checks the paths separately. A constructor pattern can also introduce bindings for its payload.

## Narrow a variable

Consider two tagged alternatives `A` and `B` with distinct tags. Let the test succeed exactly for the `A` tag.

```text
Γ ⊢ x : A ∪ B
test(x) succeeds on the current value
the path to the use preserves the tested fact
──────────────────────────────────────────────────────────  True branch
x may be used as A on this path

Γ ⊢ x : A ∪ B
test(x) fails on the current value
the path to the use preserves the tested fact
──────────────────────────────────────────────────────────  False branch
x may be used as B on this path
```

The false branch depends on the test ruling out all `A` values and on `B` being the only remaining alternative. An assignment can change which facts hold for the variable.

## Bind a payload

A constructor pattern checks the variant and binds the fields of that variant inside the matching arm. Their types come from the constructor declaration. Each arm must satisfy the result requirement for the match. See [T01](T01-algebraic-data-types.md).

## Example of inspecting a reply

Suppose a request returns either text or an error code. To get the length of the text, first check which kind of reply arrived. In the tagged representation, testing for `"text"` gives access to the string field `s`. The error branch can read `code`, but accessing `s` there fails. Reassigning the variable to an error inside the text branch also makes the text access fail. A constructor match can instead bind a separate text variable in the matching arm.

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
function codeOrLength(r: Reply): number {
  if (r.tag === "text") return r.s.length;
  return r.code;
}
function changed(r: Reply): number {
  if (r.tag === "text") {
    r = { tag: "error", code: 0 };
    return r.s.length; // error[TS2339]
  }
  return r.code;
}
```

</details>

## Origins and further reading

Sam Tobin-Hochstadt and Matthias Felleisen described occurrence typing in Typed Scheme in 2008. An expression such as a predicate application supplies information about the type of a variable in each branch. This lets the checker use the result of a test to type later occurrences of that variable. [The Design and Implementation of Typed Scheme](https://www2.ccs.neu.edu/racket/pubs/popl08-thf.pdf)

TypeScript 2.0 added control-flow analysis for local variables and parameters in 2016. Its release notes show how a test, assignment, or return affects the inferred type at each point in a function. [TypeScript 2.0 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-0.html)

[Type System Notation](README.md)
