# T09 · Dependent and value-indexed types

Consider a request whose result changes with a flag. The strongest signature allows the caller to use that dependency inside generic code.

```text
B(true) = Nat       B(false) = Text       Γ ⊢ b : Bool
──────────────────────────────────────────────────────
Γ ⊢ get(b) : B(b)
```

`B` is a family of types indexed by values. Substituting a known index reduces the result type. Finite overloads can describe selected inputs, and a type member can express a dependency on a stable path.

## Can the result type depend on the argument value?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Dependent method result | The argument's type member determines the exact result at the call. | [Scala 3 T09](../../plugin/skills/scala3/catalog/T09-dependent-types.md) |
| Python | Literal overloads | Two overloads describe the known flags. The implementation checks a union of results. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Associated type on a request type | The type of `Count` selects the result. A runtime boolean cannot select this associated type. | [Rust T49](../../plugin/skills/rust/catalog/T49-associated-types.md) |
| Lean 4 | Dependent function | Matching the boolean refines the result in each branch. A caller cannot use the `true` result as text. | [Lean 4 T09](../../plugin/skills/lean/catalog/T09-dependent-types.md) |
| TypeScript | Conditional type | A literal type argument selects the result in the public signature. | [TypeScript T41](../../plugin/skills/typescript/catalog/T41-match-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Request:
  type Out
  def value: Out
object Count extends Request:
  type Out = Int
  def value: Int = 3
def get(r: Request): r.Out = r.value
val count: Int = get(Count)
```

### Python

```python
from typing import Literal, overload

@overload
def get(b: Literal[True]) -> int: ...
@overload
def get(b: Literal[False]) -> str: ...
def get(b: bool) -> int | str:
    return 3 if b else "off"

count: int = get(True)
```

### Rust

```rust
trait Request { type Out; fn get(self) -> Self::Out; }
struct Count;
impl Request for Count {
    type Out = u32;
    fn get(self) -> u32 { 3 }
}
let count: u32 = Count.get();
```

### Lean 4

```lean
def ResultOf : Bool → Type
  | true => Nat
  | false => String
def get : (b : Bool) → ResultOf b
  | true => (3 : Nat)
  | false => "off"
example : get true = (3 : Nat) := rfl
def wrong : String := get true -- error: type mismatch
```

### TypeScript

```typescript
type ResultOf<B extends boolean> = B extends true ? number : string;
declare function get<B extends boolean>(flag: B): ResultOf<B>;
const count: number = get(true);
const text: string = get(false);
```

</details>

[Type System Notation](README.md)
