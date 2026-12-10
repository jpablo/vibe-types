# T07 · Structural typing

**Structural typing** checks compatibility from the available members and their types. A read-only record interface can accept a larger record that supplies each required member with a compatible read type.

## Match and read a member

Let `readable(S, k) = U` mean that a client can read member `k` of type `U` on a value of type `S`. This rule assumes subtyping by extra fields and by compatible read types.

```text
readable(S, k) = U     U <: A
──────────────────────────────────────────────────────────  Read-only structural compatibility
S <: { read k : A }

Γ ⊢ x : { read k : A }
──────────────────────────────────────────────────────────  Projection
Γ ⊢ x.k : A
```

For a requirement with several members, the check must succeed for each member. If the interface permits writes, the checker must also consider the values it allows a caller to store. See [T08](T08-variance-subtyping.md).

## Example of reading a name

A directory can display a person's name using records that also carry details such as age. The display operation needs only a readable text member called `name`. A record with an extra field passes the structural check. A record whose `name` is numeric fails the member type check. With nominal conformance the same field can be present and a separate declaration can still be required. The Rust example needs a trait implementation. The Lean example builds a `Named` value explicitly.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Structural refinement | `Selectable` support permits a refinement that names just the required member. | [Scala 3 T07](../../plugin/skills/scala3/catalog/T07-structural-typing.md) |
| Python | Protocol | A matching property suffices without inheriting the protocol. | [Python T07](../../plugin/skills/python/catalog/T07-structural-typing.md) |
| Rust | Explicit trait implementation | A field of the right name does not supply the required trait implementation. | [Rust T07](../../plugin/skills/rust/catalog/T07-structural-typing.md) |
| Lean 4 | Nominal structures | The caller explicitly builds a `Named` value from `Person.name`. | [Lean 4 T31](../../plugin/skills/lean/catalog/T31-record-types.md) |
| TypeScript | Structural object type | A variable with an extra field passes the member check. A numeric version of the required member fails. | [TypeScript T07](../../plugin/skills/typescript/catalog/T07-structural-typing.md) |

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
readName({ name: 32 }); // error[TS2322]
```

</details>

## Origins and further reading

In 1984, Luca Cardelli presented a formal account of subtyping for records. A record with more fields can be used where fewer fields are required, provided the required field types agree with the rule. The 1988 journal paper includes the record and function rules. [Cardelli's publication archive](https://lucacardelli.name/indexPapers.html) · [A Semantics of Multiple Inheritance](https://lucacardelli.name/Papers/Inheritance.A4.pdf)

Ivan Levkivskyi, Jukka Lehtosalo, and Łukasz Langa specified Python protocols for Python 3.8 in 2019. A type checker can accept an object against a protocol when its members have the required types. The object can come from a class that has no declaration of the protocol as a base class. [PEP 544: Protocols](https://peps.python.org/pep-0544/)

[Type System Notation](README.md)
