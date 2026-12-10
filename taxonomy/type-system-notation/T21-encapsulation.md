# T21 · Encapsulation and visibility

**Encapsulation** exposes an interface while restricting access to the implementation. **Visibility** determines where a name can be used. Fields, constructors, and methods can have separate access rules.

## Check access to a member

```text
Γ ⊢ x : T
T declares member k : A with access restricted to M
the use site is in an allowed scope for M
──────────────────────────────────────────────────────────  Restricted access
Γ ⊢ x.k : A
```

A public method can read a private field from an allowed scope. Its caller can use the result through the public method. A direct field access from a client fails the scope premise.

## Control construction

```text
the interface exposes make : A → Option[T]
Γ ⊢ a : A
──────────────────────────────────────────────────────────  Public construction interface
Γ ⊢ make(a) : Option[T]
```

A restricted constructor can require clients to use such a factory. The factory must still perform any required validation. A language can also hide a definition from type reduction while exposing its name.

## Example of an account balance

Suppose an account supplies a way to read its balance. The account should also be opened through an operation that checks the starting amount. In Scala, `open` checks for a nonnegative balance before it calls the private constructor. The public `read` method can access the field and a direct client access fails. The separate Lean example exports `balance` as an opaque value. A proof by reflexivity cannot unfold it to `10`.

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
class Account private (private val balance: Int):
  def read: Int = balance
object Account:
  def open(n: Int): Option[Account] =
    Option.when(n >= 0)(new Account(n))
val valid = Account.open(10).map(_.read)
val invalid = new Account(-1) // error[E173]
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

## Origins and further reading

David Parnas described information hiding as a rule for dividing systems into modules in 1972. A module's interface hides decisions that clients need not depend on. In 1977, Barbara Liskov, Alan Snyder, Russell Atkinson, and Craig Schaffert described CLU clusters, which let client programs use a data abstraction through exported operations while the cluster controls access to its representation. [On the Criteria to Be Used in Decomposing Systems into Modules](https://experts.mcmaster.ca/scholarly-works/2169027) · [Abstraction Mechanisms in CLU](https://web.eecs.umich.edu/~weimerw/2011-6610/reading/liskov-clu-abstraction.pdf)

CLU's cluster boundary and the constructor visibility in the examples serve the same purpose. They let the implementation choose how to construct a value and preserve its invariants when clients call public operations. [A History of CLU](https://publications.csail.mit.edu/lcs/pubs/pdf/MIT-LCS-TR-561.pdf)

[Type System Notation](README.md)
