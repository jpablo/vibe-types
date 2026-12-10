# T19 · Extension methods

Add a `twice` operation for a text value. The declaration can live outside the original type. Member lookup determines whether the caller can use dot syntax.

```text
Γ ⊢ x : Text       lookupExtension(Γ, Text, twice) = f
──────────────────────────────────────────────────────
Γ ⊢ x.twice() : Text     if f : Text → Text
```

The lookup premise includes the declarations in scope. A free function can offer the same operation without changing member lookup. Lean also supports dot notation that resolves to a namespaced function.

## Can an operation use method syntax on an existing type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Extension declaration | A `String` can call the visible extension. | [Scala 3 T19](../../plugin/skills/scala3/catalog/T19-extension-methods.md) |
| Python | Free function | The caller passes the string to the function. Pyright rejects a numeric argument. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Local extension trait | The trait in scope makes the method available on `str`. | [Rust T19](../../plugin/skills/rust/catalog/T19-extension-methods.md) |
| Lean 4 | Namespaced function | Dot notation resolves the function using the type of the argument. | [Lean 4 T19](../../plugin/skills/lean/catalog/T19-extension-methods.md) |
| TypeScript | Free function | Defining the function leaves the string member set unchanged. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
extension (s: String)
  def twice: String = s + s
val result: String = "go".twice
```

### Python

```python
def twice(s: str) -> str:
    return s + s

result = twice("go")
twice(3)  # error[reportArgumentType]
```

### Rust

```rust
trait Twice { fn twice(&self) -> String; }
impl Twice for str {
    fn twice(&self) -> String { self.repeat(2) }
}
let result: String = "go".twice();
```

### Lean 4

```lean
def String.twiceText (s : String) : String := s ++ s
example : "go".twiceText = "gogo" := rfl
```

### TypeScript

```typescript
function twice(s: string): string { return s + s; }
const result = twice("go");
const bad = "go".twice(); // error[TS2339]
```

</details>

[Type System Notation](README.md)
