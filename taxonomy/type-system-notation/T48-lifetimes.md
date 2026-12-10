# T48 · Lifetimes and reference validity

A **lifetime** describes where a reference can remain valid. A reference needs a source that stays valid for that period. A function signature can relate the lifetime of a borrowed result to one of its inputs.

## Form a borrow

```text
p is a place of type A
access to p permits a shared borrow
the owner keeps storage(p) valid throughout r
──────────────────────────────────────────────────────────  Borrow
Γ ⊢ borrow(p, r) : Ref[r, A]
```

## Relate a returned reference to its source

```text
Γ ⊢ input : Ref[r, A]
the signature promises a result valid for r
the body returns a reference derived from input and valid for r
──────────────────────────────────────────────────────────  Return a borrow from an input
Γ ⊢ f(input) : Ref[r, A]
```

A function cannot derive a longer reference from an owner destroyed before the promised lifetime ends. A different interface can return a closure that retains captured values so it can read them later.

## Example of reading text after a call returns

Suppose a caller wants to read text after a function returns. In Rust a function can return a borrow of the caller's string. With two inputs, `first` ties the result to the first input, so the caller can still read it after the second input goes out of scope. A string created and destroyed inside the function cannot supply the escaped borrow. The closure examples keep captured data available through the returned function instead.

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
fn first<'a>(s: &'a str, _: &str) -> &'a str { s }

fn read_after_second_drops() -> usize {
    let owner = String::from("ready");
    let r;
    {
        let other = String::from("short");
        r = first(&owner, &other);
    }
    r.len()
}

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
