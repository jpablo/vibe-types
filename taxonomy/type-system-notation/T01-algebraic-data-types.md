# T01 · Algebraic data types

An algebraic data type (ADT) uses products and tagged sums to describe how its values are built. A product `A × B` carries a value of each type. A tagged sum `A + B` carries a value of either type and records which alternative was chosen. Tuples and fixed-field records use products. An enum with fields can use a sum of products.

## Form and use a product

Pair construction requires both components. Given a pair, the projections `fst` and `snd` select its first and second components.

```text
Γ ⊢ a : A     Γ ⊢ b : B
─────────────────────────  Product introduction
Γ ⊢ (a, b) : A × B

Γ ⊢ p : A × B                   Γ ⊢ p : A × B
─────────────────────           ─────────────────────
Γ ⊢ fst(p) : A                   Γ ⊢ snd(p) : B
```

## Form and use a tagged sum

Each alternative is a **variant**. A **constructor** selects a variant and takes its **payload**, the data that the variant carries. Here `left` takes a payload of type `A` and `right` takes one of type `B`.

```text
Γ ⊢ a : A                       Γ ⊢ b : B
─────────────────────           ─────────────────────
Γ ⊢ left(a) : A + B              Γ ⊢ right(b) : A + B

Γ ⊢ v : A + B
Γ, x : A ⊢ eA : R     Γ, y : B ⊢ eB : R
───────────────────────────────────────────────────────────────  Sum elimination
Γ ⊢ match v { left(x) → eA | right(y) → eB } : R
```

The two unguarded constructor patterns cover all values of the sum. Each branch binds only the payload of its variant. Both branches must have the common result type `R`. Even in `A + A`, the tag determines which branch runs. The union `A ∪ A` is just `A`. [T02 · Union and intersection types](T02-union-intersection.md)

## Example of a sum of products

Suppose a service can answer a request with an empty reply or a message. Each message has text and a flag that says whether it is urgent.

Model these two cases as `Reply = Empty | Message(Text, Bool)`. Its shape is `1 + (Text × Bool)`. The `Empty` variant has no fields and corresponds to the unit type `1`, with its single value `()`. The `Message` variant carries the text and flag as a product.

To construct `Message("ready", true)`, pair the text and the flag and select the `Message` variant. To read the text, match both variants and use the first field of the `Message` payload.

```text
r : Reply ⊢ match r { Empty → "" | Message(text, _) → text } : Text
```

Omitting `Message` leaves every message unhandled. A `Message` branch with a guard `text = "ready"` still leaves `Message("later", false)` unhandled. An unguarded fallback can cover those inputs.

## Omit one branch

The incomplete handlers return `Unit`, `None`, or `void`, so the check can focus on coverage. Rust also tests a guard that leaves some messages unhandled. TypeScript tests a construction that supplies only one payload field.

| Language | How it represents the alternatives | Result when the handler covers only `Empty` | Catalog |
|---|---|---|---|
| Scala 3 | An `enum` with two fields on the `Message` case | The compiler issues warning `E029`. The project's `-Werror` option makes the build fail. | [Scala 3](../../plugin/skills/scala3/catalog/T01-algebraic-data-types.md) |
| Python | A union of the `Empty` and `Message` classes | Pyright in the project's strict mode reports `reportMatchNotExhaustive`. The Python interpreter lets an unmatched `match` finish. | [Python T01](../../plugin/skills/python/catalog/T01-algebraic-data-types.md) · [Union examples](../../plugin/skills/python/usecases/UC03-exhaustiveness.md) |
| Rust | An `enum` with a `Message(String, bool)` variant | A `match` must cover both variants. The compiler rejects the missing arm with `E0004`. | [Rust](../../plugin/skills/rust/catalog/T01-algebraic-data-types.md) |
| Lean 4 | An `inductive` type with two constructors | Lean rejects the definition and reports the missing `message` case. | [Lean 4](../../plugin/skills/lean/catalog/T01-algebraic-data-types.md) |
| TypeScript | A union of objects with distinct literal `tag` fields | A `void` function can leave a `switch` incomplete. Adding `r satisfies never` after the returning cases makes the checker report the remaining variant. | [TypeScript](../../plugin/skills/typescript/catalog/T01-algebraic-data-types.md) |

<details>
<summary>Compiler examples</summary>

The incomplete handlers omit some `Message` values. Add an arm that accepts every message that can still reach it. In TypeScript, return from that case so only an unreachable value reaches `satisfies never`.

### Scala 3

```scala
//> using options -Werror
enum Reply:
  case Empty
  case Message(text: String, urgent: Boolean)

def content(r: Reply): String = r match
  case Reply.Empty => ""
  case Reply.Message(text, _) => text

val received = content(Reply.Message("ready", true))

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
    urgent: bool

def content(r: Empty | Message) -> str:
    match r:
        case Empty():
            return ""
        case Message(text, _):
            return text

received = content(Message("ready", True))

def visit(r: Empty | Message) -> None:
    match r:  # error[reportMatchNotExhaustive]
        case Empty():
            pass
```

### Rust

```rust
enum Reply {
    Empty,
    Message(String, bool),
}

fn content(r: Reply) -> String {
    match r {
        Reply::Empty => String::new(),
        Reply::Message(text, _) => text,
    }
}

let received = content(Reply::Message(String::from("ready"), true));

fn visit(r: Reply) {
    match r { // error[E0004]
        Reply::Empty => (),
    }
}

fn visit_ready(r: Reply) {
    match r { // error[E0004]
        Reply::Empty => (),
        Reply::Message(text, _) if text == "ready" => (),
    }
}
```

### Lean 4

```lean
inductive Reply where
  | empty
  | message (text : String) (urgent : Bool)

def content : Reply → String
  | .empty => ""
  | .message text _ => text

example : content (.message "ready" true) = "ready" := rfl

def visit (r : Reply) : Unit :=
  match r with -- error: Missing cases
  | .empty => ()
```

### TypeScript

```typescript
type Reply = { tag: "empty" } | { tag: "message"; text: string; urgent: boolean };

function content(r: Reply): string {
  return r.tag === "message" ? r.text : "";
}

const received = content({ tag: "message", text: "ready", urgent: true });
content({ tag: "message", text: "ready" }); // error[TS2345]

function visit(r: Reply): void {
  switch (r.tag) {
    case "empty": return;
  }
  r satisfies never; // error[TS1360]
}
```

</details>

## Origins and further reading

In 1980, Rod Burstall, David MacQueen, and Donald Sannella described user-defined data types in Hope. A declaration gave the constructors for a type, and equations could match on those constructors to take apart a value. The paper names NPL as a precursor and credits John Darlington with helping to develop it. [Hope: An Experimental Applicative Language](https://homepages.inf.ed.ac.uk/dts/pub/hope.pdf)

Scala 3 uses `enum` for the same data shapes. Each case can carry fields, as in Hope, and a match uses the case to select a branch. [Scala 3 algebraic data types](https://docs.scala-lang.org/scala3/reference/enums/adts.html)

[Type System Notation](README.md)
