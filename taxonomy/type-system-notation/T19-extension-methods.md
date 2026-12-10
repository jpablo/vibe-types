# T19 · Extension methods

An **extension method** makes an operation available with member syntax on an existing type. The checker must find the declaration and confirm that it accepts the receiver.

## Resolve an extension

```text
Γ ⊢ r : A
member lookup selects extension f for name m
f : Receiver → R
A is admissible at Receiver under the language's receiver rules
──────────────────────────────────────────────────────────  Extension selection
Γ ⊢ r.m() : R
```

Lookup considers scope, receiver adaptation, and precedence among applicable members. The underlying operation can also be an ordinary function. Defining a free function alone leaves member lookup unchanged.

```text
Γ ⊢ f : A → R
Γ ⊢ r : A
──────────────────────────────────────────────────────────  Free function call
Γ ⊢ f(r) : R
```

## Example of repeating text

Suppose a program needs to join two copies of each text fragment. Two copies of `"go"` give `"gogo"`. Scala supplies an extension for the string receiver. Rust uses an in-scope trait implementation for `str`. The integer call fails because there is no matching implementation for that receiver. Lean's dot notation can find `String.twiceText`. The Python and TypeScript examples call a free function. TypeScript accepts `twice("go")` and rejects the attempt to find a `twice` member on the string.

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
let explicit: String = Twice::twice("go");
let wrong_receiver = 5_u32.twice(); // error[E0599]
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

## Origins and further reading

In 2000, Curt Clifton, Gary Leavens, Craig Chambers, and Todd Millstein presented MultiJava, an extension of Java. It let a programmer add methods to existing classes without editing them. Its open classes also interact with multiple dispatch. [MultiJava: Modular Open Classes and Symmetric Multiple Dispatch for Java](https://projectsweb.cs.washington.edu/research/projects/cecil/www/pubs/oopsla00.html)

C# 3.0 added extension methods in 2007 as part of the language support for LINQ. Scala 3.0 added dedicated `extension` declarations in 2021. These features let a caller use method syntax for operations defined outside the receiver's type. [History of C#](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-version-history#c-version-30) · [New in Scala 3](https://docs.scala-lang.org/scala3/new-in-scala3.html) · [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html)

[Type System Notation](README.md)
