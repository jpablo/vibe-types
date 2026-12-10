# T48 · Lifetimes and reference validity

Return something that reads data created inside a function. A borrowed result needs an owner that lives long enough. A returned value or a closure that retains its data can meet the contract another way.

```text
Γ ⊢ p : A       storage(p) lives throughout r
─────────────────────────────────────────────
Γ ⊢ borrow(p, r) : Ref[r, A]
```

`r` is the lifetime promised for the reference. Local storage that ends on return cannot justify a longer borrow. The other examples keep data reachable or return it as part of an ordinary value.

## Can a result refer to a local after the call returns?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Captured value | The returned function retains access to the local string. | [Scala 3 T22](../../plugin/skills/scala3/catalog/T22-callable-typing.md) |
| Python | Captured value | The returned callable retains the string after the outer function returns. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Lifetime bound | Borrowing caller-owned text works. Returning a reference into a local `String` fails. | [Rust T48](../../plugin/skills/rust/catalog/T48-lifetimes.md) |
| Lean 4 | Captured immutable data | A returned function can use the input string each time it runs. | [Lean 4 T22](../../plugin/skills/lean/catalog/T22-callable-typing.md) |
| TypeScript | Closure | The local array remains reachable through the returned function. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def reader(): () => Int =
  val text = "ready"
  () => text.length
val size = reader()()
```

### Python

```python
from collections.abc import Callable

def reader() -> Callable[[], int]:
    text = "ready"
    return lambda: len(text)

size = reader()()
```

### Rust

```rust
fn from_input(s: &str) -> &str { s }
fn escaped<'a>() -> &'a str {
    let local = String::from("ready");
    local.as_str() // error[E0515]
}
```

### Lean 4

```lean
def reader (text : String) : Unit → Nat := fun _ => text.length
def later := reader "ready"
example : later () = 5 := rfl
```

### TypeScript

```typescript
function reader(): () => number {
  const values = [1, 2];
  return () => values.length;
}
const size = reader()();
```

</details>

[Type System Notation](README.md)
