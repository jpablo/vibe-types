# T63 · Template literal types

A **template literal type** computes a string type by substituting types into a string template. A finite union of literal choices can produce a union of the resulting strings.

## Expand a finite set of strings

Let `Lit[k]` denote the type of one literal string. This rule puts a fixed prefix `p` and suffix `s` around one inserted string.

```text
Keys = Lit[k₁] ∪ … ∪ Lit[kₙ]
p, s, and each kᵢ are admitted string literals
──────────────────────────────────────────────────────────  Template expansion
Template[p, Keys, s] = Lit[p + k₁ + s] ∪ … ∪ Lit[p + kₙ + s]
```

Here `+` concatenates strings in the type. An argument satisfies the result if its type fits the computed domain. A runtime string can need a check before the checker admits it at the narrower type.

## Example of naming events

Suppose a program sends an event when a door opens or closes. The event name uses the state word followed by `"Changed"`. Substituting the keys `"open"` and `"closed"` gives `"openChanged"` and `"closedChanged"`. The literal `"opened"` fails. A general `string` also fails without evidence that it matches the allowed spellings. TypeScript distributes the template over both keys. Scala computes the two literal names before forming the union. The other examples list the names, select them by an enum, or carry evidence of the naming rule.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Compile-time string operation | The compiler computes each named singleton. The union explicitly lists the two applications. | [Scala 3 T16](../../plugin/skills/scala3/catalog/T16-compile-time-ops.md) |
| Python | Literal union | The author enumerates the resulting spellings. Pyright rejects a different literal. | [Python T52](../../plugin/skills/python/catalog/T52-literal-types.md) |
| Rust | Closed enum and rendering | The enum restricts the internal events. Matching defines the external spellings. | [Rust T01](../../plugin/skills/rust/catalog/T01-algebraic-data-types.md) |
| Lean 4 | Predicate on strings | The subtype requires evidence that the name is the encoding of a key. | [Lean 4 T26](../../plugin/skills/lean/catalog/T26-refinement-types.md) |
| TypeScript | Template literal type | Substitution distributes over the key union and rejects the unrelated name. | [TypeScript T63](../../plugin/skills/typescript/catalog/T63-template-literal-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.compiletime.ops.string.+
type Changed[K <: String] = K + "Changed"
type Event = Changed["open"] | Changed["closed"]
val name: Event = "openChanged"
val invalid: Event = "opened" // error[E007]
```

### Python

```python
from typing import Literal

type Event = Literal["openChanged", "closedChanged"]
good: Event = "openChanged"
bad: Event = "opened"  # error[reportAssignmentType]
```

### Rust

```rust
enum Event { OpenChanged, ClosedChanged }
fn name(e: Event) -> &'static str {
    match e { Event::OpenChanged => "openChanged", Event::ClosedChanged => "closedChanged" }
}
```

### Lean 4

```lean
inductive Key where
  | opened
  | closed
def keyName : Key → String
  | .opened => "open"
  | .closed => "closed"
abbrev Event := { s : String // ∃ k, s = keyName k ++ "Changed" }
def event (k : Key) : Event := ⟨keyName k ++ "Changed", k, rfl⟩
```

### TypeScript

```typescript
type Key = "open" | "closed";
type EventName = `${Key}Changed`;
const good: EventName = "openChanged";
const bad: EventName = "opened"; // error[TS2322]
function fromString(value: string): EventName {
  return value; // error[TS2322]
}
function isEvent(value: string): value is EventName {
  return value === "openChanged" || value === "closedChanged";
}
function checked(value: string): EventName | undefined {
  return isEvent(value) ? value : undefined;
}
```

</details>

## Origins and further reading

ECMAScript 2015 introduced template literals that build strings from interpolated values. Anders Hejlsberg implemented template literal types for TypeScript in 2020. TypeScript 4.1 shipped them, using similar syntax in type positions to compute string literal types. A union in an interpolated position contributes its possible alternatives to the result. [ECMAScript 2015 template literals](https://262.ecma-international.org/6.0/#sec-template-literals) · [Template literal types implementation](https://github.com/microsoft/TypeScript/pull/40336) · [TypeScript 4.1 release announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-4-1/)

Scala 3 supports type-level operations on string singleton types, including concatenation. The event-name example uses those operations to compute individual names before forming their union. [Scala 3 compile-time operations](https://docs.scala-lang.org/scala3/reference/metaprogramming/compiletime-ops.html)

[Type System Notation](README.md)
