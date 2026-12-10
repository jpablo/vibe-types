# T33 · Self types and fluent returns

A **receiver-dependent return type** refers to the type of the value on which the method is called. A method can use `Self` to preserve the receiver's static type through a fluent call. A singleton return type can also specify the receiver value itself.

## Select the result type

```text
Γ ⊢ r : S
member lookup finds m with result Self
on this receiver, the language binds Self to S
──────────────────────────────────────────────────────────  Receiver-dependent call
Γ ⊢ r.m() : S
```

## Check the implementation

Check a method body with a `Self` result for each permitted receiver type. Returning the receiver satisfies the requirement. A more general result can omit operations that are available on the receiver's type.

## Example of calling a subclass method after a fluent call

Suppose a base class offers a method that returns its receiver so the caller can continue calling methods. Its subclass offers an additional method. Giving `keep` a receiver-dependent return lets `Child().keep` expose `extra`. Widening the result to `Base` removes the subclass operation from the visible type. In Python, creating a new `Base` fails the check for a `Self` result because the receiver might be a `Child`. Scala's `this.type` can require the same receiver object. Lean preserves the concrete type through a polymorphic identity function.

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

    def replace(self) -> Self:
        return Base()  # error[reportReturnType]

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

## Origins and further reading

In 1995, Kim Bruce, Adrian Fiech, Angela Schuett, and Robert van Gent described `MyType` in PolyTOIL. It names the type of the receiver in a method signature. A method can use it to return an object of the receiver's type, including when a subclass inherits the method. [PolyTOIL: A Type-Safe Polymorphic Object-Oriented Language](https://www.cs.williams.edu/~kim/README.html)

Pradeep Kumar Srinivasan and James Hilton-Balfe proposed `Self` for Python in 2021. Python 3.11 adopted it in 2022. One use is to keep the subclass type when callers chain methods that return the receiver. [PEP 673: Self Type](https://peps.python.org/pep-0673/)

[Type System Notation](README.md)
