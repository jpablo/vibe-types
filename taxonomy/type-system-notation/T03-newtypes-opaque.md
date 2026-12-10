# T03 · Newtypes and opaque types

A **newtype** gives values a distinct static type with a chosen representation. A constructor can introduce the new type from a representation value. An **opaque type alias** also controls the scope in which the checker can use equality with its representation.

## Introduce and use a distinct type

Let `N` be a new type represented by `R`. The interface can expose a constructor `wrap` and an operation `use`.

```text
wrap : R → N is available in Γ
Γ ⊢ r : R
──────────────────────────────────────────────────────────  Construction
Γ ⊢ wrap(r) : N

use : N → B is available in Γ
Γ ⊢ n : N
──────────────────────────────────────────────────────────  Use
Γ ⊢ use(n) : B
```

The call to `use` checks compatibility with `N`. If the checker has no equality, subtype relation, or inserted conversion from another type to `N`, a value of that type fails the argument check.

## Check representation equality at a use site

In a system with opaque aliases, the declaration can make `N ≡ R` available inside a defining scope. A client outside that scope uses the public interface. A transparent alias makes its expansion available at client type checks as well. See [T23](T23-type-aliases.md).

## Example of distinct identifiers

A service looks up users by numeric ID and also stores numeric order IDs. Both IDs carry an integer, so give them distinct types `UserId` and `OrderId`. Construct a user ID from a number before passing it to `takeUser`. A raw number or an order ID fails the client argument check. The static check can distinguish the IDs even when they share a runtime representation. A factory that must also ensure the number is positive needs a check or proof of that property.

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
val raw = takeUser(1) // error[E007]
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

## Origins and further reading

The Haskell committee added `newtype` in Haskell 1.3 in 1996. The constructor distinguishes the declared type from its field type during type checking. The two types can use the same run-time representation. [Haskell report archive](https://www.haskell.org/definition/) · [Changes from Haskell 1.2 to Haskell 1.3](https://www.haskell.org/definition/from12to13.html)

Erik Osheim and Jorge Vicente Cantero proposed opaque type aliases for Scala in 2017. Scala 3.0 adopted a revised design in 2021. Inside the defining scope, the checker can use the alias as its underlying type. Outside that scope the checker preserves the distinction, as with the two identifiers on this page. [SIP-35: Opaque types](https://docs.scala-lang.org/sips/opaque-types.html)

[Type System Notation](README.md)
