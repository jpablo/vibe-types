# T33 · Self types and fluent returns

Call an operation defined on a base interface with a more specific receiver. A receiver-dependent return permits the next operation to use the specific type.

```text
Γ ⊢ r : S       keep : (self : S) → S
─────────────────────────────────────
Γ ⊢ keep(r) : S
```

The result follows the receiver chosen at the call site. Returning only the base interface loses this information. Some forms additionally promise the very same object.

## Does a fluent call retain the receiver's type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Singleton return type | `this.type` retains `extra`. Widening the result to `Base` loses access to that method. | [Scala 3 T33](../../plugin/skills/scala3/catalog/T33-self-type.md) |
| Python | `Self` | Pyright preserves the subclass through the inherited method. | [Python T33](../../plugin/skills/python/catalog/T33-self-type.md) |
| Rust | `Self` result | The default method returns the concrete implementor by value. | [Rust T33](../../plugin/skills/rust/catalog/T33-self-type.md) |
| Lean 4 | Polymorphic identity | The type parameter preserves the argument type through an ordinary function call. | [Lean 4 T33](../../plugin/skills/lean/catalog/T33-self-type.md) |
| TypeScript | Polymorphic `this` | An inherited method returns the specific receiver type. | [TypeScript T33](../../plugin/skills/typescript/catalog/T33-self-type.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
class Base:
  def keep: this.type = this
class Child extends Base:
  def extra: Int = 3
val result = Child().keep.extra
val widened: Base = Child().keep
val bad = widened.extra // error[E008]
```

### Python

```python
from typing import Self

class Base:
    def keep(self) -> Self:
        return self

class Child(Base):
    def extra(self) -> int:
        return 3

result: int = Child().keep().extra()
```

### Rust

```rust
trait Keep: Sized { fn keep(self) -> Self { self } }
struct Child(u32);
impl Keep for Child {}
let result: u32 = Child(3).keep().0;
```

### Lean 4

```lean
structure Child where
  extra : Nat
def keep {α : Type} (x : α) : α := x
example : (keep (Child.mk 3)).extra = 3 := rfl
```

### TypeScript

```typescript
class Base { keep(): this { return this; } }
class Child extends Base { extra(): number { return 3; } }
const result: number = new Child().keep().extra();
```

</details>

[Type System Notation](README.md)
