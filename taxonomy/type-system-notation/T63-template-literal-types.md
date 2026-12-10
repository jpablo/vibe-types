# T63 · Template literal types

Generate an event name by appending “Changed” to either “open” or “closed”. A consumer that requires one of the two results should reject an unrelated name.

```text
Keys = {"open", "closed"}
Events = { concat(k, "Changed") | k ∈ Keys }
──────────────────────────────────────────────
"openChanged" ∈ Events       "opened" ∉ Events
```

The set expression maps string concatenation over the allowed keys. A finite list of event names, a closed enum, or a checked constructor can describe a corresponding domain. Only a mapping derives all the names from the input domain.

## Which event names can the checker derive from a key?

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
```

</details>

[Type System Notation](README.md)
