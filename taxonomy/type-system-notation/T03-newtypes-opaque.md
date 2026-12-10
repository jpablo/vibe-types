# T03 · Newtypes and opaque types

Two IDs can have the same representation and different meanings. The following rule applies at the public interface, where the caller sees the ID types.

```text
takeUser : UserId → Unit       u : UserId       o : OrderId
OrderId is not assignable to UserId at the public interface
───────────────────────────────────────────────────────────
Γ ⊢ takeUser(u) : Unit          Γ ⊬ takeUser(o) : Unit
```

`⊬` means the call has no typing derivation under these assumptions. Giving each ID a distinct type allows the checker to detect a swap. The constructor or an explicit conversion can still create an ID. Runtime representation is a separate property of each implementation.

## Can an order ID take the place of a user ID?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Opaque type members | Outside `Ids`, the underlying `Int` cannot make the two types interchangeable. | [Scala 3 T03](../../plugin/skills/scala3/catalog/T03-newtypes-opaque.md) |
| Python | `NewType` | Pyright rejects the other ID. Calling a `NewType` constructor at runtime returns its input. | [Python T03](../../plugin/skills/python/catalog/T03-newtypes-opaque.md) |
| Rust | Tuple structs | Each declaration creates a distinct nominal type. | [Rust T03](../../plugin/skills/rust/catalog/T03-newtypes-opaque.md) |
| Lean 4 | Structures | Two one-field structures have distinct types even when both fields have type `Nat`. | [Lean 4 T03](../../plugin/skills/lean/catalog/T03-newtypes-opaque.md) |
| TypeScript | Distinct brands | Different literal brand fields make the intersections incompatible. | [TypeScript T03](../../plugin/skills/typescript/catalog/T03-newtypes-opaque.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
object Ids:
  opaque type User = Int
  opaque type Order = Int
  def user(n: Int): User = n
  def order(n: Int): Order = n

def takeUser(x: Ids.User): Unit = ()
val good = takeUser(Ids.user(1))
val bad = takeUser(Ids.order(1)) // error[E007]
```

### Python

```python
from typing import NewType

UserId = NewType("UserId", int)
OrderId = NewType("OrderId", int)

def take_user(x: UserId) -> None:
    pass

take_user(UserId(1))
take_user(OrderId(1))  # error[reportArgumentType]
```

### Rust

```rust
struct UserId(u32);
struct OrderId(u32);
fn take_user(_: UserId) {}

take_user(UserId(1));
take_user(OrderId(1)); // error[E0308]
```

### Lean 4

```lean
structure UserId where
  value : Nat
structure OrderId where
  value : Nat
def takeUser (_ : UserId) : Unit := ()
def good := takeUser (UserId.mk 1)
def bad := takeUser (OrderId.mk 1) -- error: application type mismatch
```

### TypeScript

```typescript
type UserId = number & { readonly tag: "user" };
type OrderId = number & { readonly tag: "order" };
declare const user: UserId;
declare const order: OrderId;
declare function takeUser(x: UserId): void;
takeUser(user);
takeUser(order); // error[TS2345]
```

</details>

[Type System Notation](README.md)
