# T21 · Encapsulation and visibility

An account exposes a balance through an operation. The representation can be visible inside the defining scope and hidden at a client call site.

```text
member balance is private to M       client ∉ M
───────────────────────────────────────────────
lookup(client, Account, balance) fails
```

The lookup rule concerns access to a name. It is separate from validation of the value. Privacy can come from a module, a class boundary, a checker convention, or a runtime field mechanism.

## Who can construct or inspect a representation?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Class-private field | The public method can read the field. The client cannot. | [Scala 3 T21](../../plugin/skills/scala3/catalog/T21-encapsulation.md) |
| Python | Private-name convention | A public method exposes the amount. Pyright's strict private-usage check flags external access to a private name. | [Python T21](../../plugin/skills/python/catalog/T21-encapsulation.md) |
| Rust | Module-private field | A sibling client cannot read the field of a public struct. | [Rust T21](../../plugin/skills/rust/catalog/T21-encapsulation.md) |
| Lean 4 | Opaque definition | An interface can export a value while keeping its defining equation out of definitional reduction. | [Lean 4 T21](../../plugin/skills/lean/catalog/T21-encapsulation.md) |
| TypeScript | ECMAScript private field | The class method can access the private field. An external access fails. | [TypeScript T21](../../plugin/skills/typescript/catalog/T21-encapsulation.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
class Account(private val balance: Int):
  def read: Int = balance
def client(a: Account): Int = a.balance // error[E173]
```

### Python

```python
class Account:
    def __init__(self, value: int) -> None:
        self.__balance = value

    def read(self) -> int:
        return self.__balance

def client(a: Account) -> int:
    return a.__balance  # error[reportPrivateUsage]
```

### Rust

```rust
mod bank {
    pub struct Account { balance: u32 }
    impl Account { pub fn read(&self) -> u32 { self.balance } }
}
fn client(a: bank::Account) -> u32 {
    a.balance // error[E0616]
}
```

### Lean 4

```lean
opaque balance : Nat := 10
def readBalance : Nat := balance
example : balance = 10 := rfl -- error: type mismatch
```

### TypeScript

```typescript
class Account {
  #balance = 10;
  read(): number { return this.#balance; }
}
function client(a: Account): number {
  return a.#balance; // error[TS18013]
}
```

</details>

[Type System Notation](README.md)
