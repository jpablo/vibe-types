# T07 · Structural typing

A reader needs one text field or operation. The caller has a larger record with the required member. A structural check compares the members at the use site.

```text
members(S) contains name : Text        Γ ⊢ x : S
────────────────────────────────────────────────────────────────
Γ ⊢ readName(x) : Text     under structural record compatibility
```

The premise names the required member and its type. A nominal interface adds a separate premise that the argument implements that interface. A projection into a smaller record is another explicit way to meet the contract.

## Does a matching member suffice?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Structural refinement | `Selectable` support permits a refinement that names just the required member. | [Scala 3 T07](../../plugin/skills/scala3/catalog/T07-structural-typing.md) |
| Python | Protocol | A matching property suffices without inheriting the protocol. | [Python T07](../../plugin/skills/python/catalog/T07-structural-typing.md) |
| Rust | Explicit trait implementation | A field of the right name does not supply the required trait implementation. | [Rust T07](../../plugin/skills/rust/catalog/T07-structural-typing.md) |
| Lean 4 | Nominal structures | The caller explicitly builds a `Named` value from `Person.name`. | [Lean 4 T31](../../plugin/skills/lean/catalog/T31-record-types.md) |
| TypeScript | Structural object type | A variable with an extra field passes the member check. | [TypeScript T07](../../plugin/skills/typescript/catalog/T07-structural-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.reflect.Selectable.reflectiveSelectable

type Named = { def name: String }
class Person(val name: String, val age: Int)
def readName(x: Named): String = x.name
val label = readName(Person("Ada", 32))
```

### Python

```python
from typing import Protocol

class Named(Protocol):
    @property
    def name(self) -> str: ...

class Person:
    name: str = "Ada"

def read_name(x: Named) -> str:
    return x.name

label = read_name(Person())
```

### Rust

```rust
trait Named { fn name(&self) -> &str; }
struct Person { name: String }
fn read_name<T: Named>(x: &T) -> &str { x.name() }
let p = Person { name: String::from("Ada") };
let _label = read_name(&p); // error[E0277]
```

### Lean 4

```lean
structure Named where
  name : String
structure Person where
  name : String
  age : Nat
def readName (x : Named) := x.name
def readPerson (p : Person) := readName ⟨p.name⟩
```

### TypeScript

```typescript
function readName(x: { name: string }): string { return x.name; }
const person = { name: "Ada", age: 32 };
const label = readName(person);
```

</details>

[Type System Notation](README.md)
