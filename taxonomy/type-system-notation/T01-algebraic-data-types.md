# T01 · Algebraic data types

A reply is either empty or carries one text value. A consumer can return a text value for every reply if it handles both variants.

```text
Reply = Empty | Message(Text)

Γ ⊢ r : Reply       Γ ⊢ a : R       Γ, s : Text ⊢ b : R
────────────────────────────────────────────────────────────
Γ ⊢ match r { Empty → a | Message(s) → b } : R
```

The declaration gives `Empty : Reply` and `Message : Text → Reply`. Read the match rule with `a = ""` and `b = s`. The empty branch returns an empty string. The message branch binds the payload `s` and returns it. Both branches produce `Text`. These two unguarded patterns cover the closed type `Reply`. Remove the message branch and `Message("ready")` has no matching branch.

## Omit one branch

Use a handler that returns `Unit` (`None` or `void` in Python or TypeScript). This lets us test coverage even when the function can finish without returning a value.

| Language | How it represents the alternatives | Result when the handler covers only `Empty` | Catalog |
|---|---|---|---|
| Scala 3 | An `enum` with a field on the `Message` case | The compiler issues warning `E029`. The project's `-Werror` option makes the build fail. | [Scala 3](../../plugin/skills/scala3/catalog/T01-algebraic-data-types.md) |
| Python | A union of the `Empty` and `Message` classes | Pyright in the project's strict mode reports `reportMatchNotExhaustive`. The Python interpreter lets an unmatched `match` finish. | [Python T01](../../plugin/skills/python/catalog/T01-algebraic-data-types.md) · [Union examples](../../plugin/skills/python/usecases/UC03-exhaustiveness.md) |
| Rust | An `enum` with a `Message(String)` variant | A `match` must cover both variants. The compiler rejects the missing arm with `E0004`. | [Rust](../../plugin/skills/rust/catalog/T01-algebraic-data-types.md) |
| Lean 4 | An `inductive` type with two constructors | Lean rejects the definition and reports the missing `message` case. | [Lean 4](../../plugin/skills/lean/catalog/T01-algebraic-data-types.md) |
| TypeScript | A union of objects with distinct literal `tag` fields | A `void` function can leave a `switch` incomplete. Adding `r satisfies never` after the returning cases makes the checker report the remaining variant. | [TypeScript](../../plugin/skills/typescript/catalog/T01-algebraic-data-types.md) |

<details>
<summary>Compiler examples</summary>

Each handler omits `Message`. To make it pass, add an arm that accepts every message and returns. In TypeScript, return from that case so only an unreachable value reaches `satisfies never`.

### Scala 3

```scala
//> using options -Werror
enum Reply:
  case Empty
  case Message(text: String)

def visit(r: Reply): Unit = r match // error[E029]
  case Reply.Empty => ()
```

### Python

```python
from dataclasses import dataclass

class Empty:
    pass

@dataclass
class Message:
    text: str

def visit(r: Empty | Message) -> None:
    match r:  # error[reportMatchNotExhaustive]
        case Empty():
            pass
```

### Rust

```rust
enum Reply {
    Empty,
    Message(String),
}

fn visit(r: Reply) {
    match r { // error[E0004]
        Reply::Empty => (),
    }
}
```

### Lean 4

```lean
inductive Reply where
  | empty
  | message (text : String)

def visit (r : Reply) : Unit :=
  match r with -- error: Missing cases
  | .empty => ()
```

### TypeScript

```typescript
type Reply = { tag: "empty" } | { tag: "message"; text: string };

function visit(r: Reply): void {
  switch (r.tag) {
    case "empty": return;
  }
  r satisfies never; // error[TS1360]
}
```

</details>

[Type System Notation](README.md)
