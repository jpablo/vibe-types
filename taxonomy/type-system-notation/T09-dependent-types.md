# T09 · Dependent and value-indexed types

A **dependent type** can mention a value. A **type family** `B` assigns a type `B(x)` to each index `x : A`. A dependent function uses such a family for its result.

## Check the body and substitute the argument

```text
B is a type family over A
Γ, x : A ⊢ body : B(x)
──────────────────────────────────────────────────────────  Dependent function
Γ ⊢ (λ x. body) : (x : A) → B(x)

Γ ⊢ f : (x : A) → B(x)
Γ ⊢ a : A
──────────────────────────────────────────────────────────  Dependent application
Γ ⊢ f(a) : B(a)
```

If the index type is a sum, matching on the index can give a different result obligation in each branch. An application at a known index can reduce the result type. At an abstract index the result retains its dependence on that index.

## Example of a request for a count or message

Suppose a client can ask for either an item count or a status message. A Boolean request flag selects the count when true and the message when false. Define `B(true) ≡ Nat` and `B(false) ≡ Text`. The true branch of `get : (b : Bool) → B(b)` must return a number. The false branch must return text. A text result for true would fail this rule even though it fits `Bool → (Nat ∪ Text)`.

Lean checks the dependent result directly. Finite overloads describe selected literal inputs. TypeScript computes a conditional result from a type argument. Type members and associated types select a result through a value path or an implementing type.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Dependent method result | The argument's type member determines the exact result at the call. | [Scala 3 T09](../../plugin/skills/scala3/catalog/T09-dependent-types.md) |
| Python | Literal overloads | Literal arguments select precise results. A general boolean gets the union from the fallback overload. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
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
@overload
def get(b: bool) -> int | str: ...
def get(b: bool) -> int | str:
    return 3 if b else "off"

count: int = get(True)

def assume_count(flag: bool) -> int:
    return get(flag)  # error[reportReturnType]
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

## Origins and further reading

Per Martin-Löf's 1975 presentation of intuitionistic type theory includes dependent products and sums. In a dependent product, an argument can occur in the type of the result. In a dependent sum, the first component can occur in the type of the second component. These are rules of a formal theory. [An Intuitionistic Theory of Types: Predicative Part](https://archive-pml.github.io/martin-lof/pdfs/An-Intuitionistic-Theory-of-Types-Predicative-Part-1975.pdf)

Hongwei Xi and Frank Pfenning applied a restricted form of dependent typing to an ML implementation called DML in 1999. They used indices such as array lengths to check properties of programs. Restrictions on index expressions let the checker use a solver for the constraints the program generates. [Dependent Types in Practical Programming](https://www.cs.cmu.edu/~fp/papers/popl99.pdf)

[Type System Notation](README.md)
