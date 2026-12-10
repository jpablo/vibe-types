# T56 · Tagless-final programs

Write an addition expression using an interface that supplies literals and addition. Select the representation when interpreting the expression. A numeric interpreter computes a value. A text interpreter can print the expression.

```text
Alg(R) = { lit : Nat → R, add : (R, R) → R }
program : ∀ R. Alg(R) → R
program(a) = a.add(a.lit(1), a.lit(2))
```

`R` is the result representation chosen by the interpreter. The program can build its result with the supplied operations. It can run against a different interpreter without constructing a syntax tree. This arithmetic interface needs one representation type. An algebra abstracted over an effect constructor also needs a way to express a type parameter such as `F[_]`. [T40 · Type lambdas](T40-type-lambdas.md)

## Can the same expression have two interpretations?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Generic algebra | The same method accepts a numeric algebra and a text algebra. | [Scala 3 T56](../../plugin/skills/scala3/catalog/T56-tagless-final.md) |
| Python | Generic protocol | The protocol relates the result of `lit` to both inputs of `add`. | [Python T05](../../plugin/skills/python/catalog/T05-type-classes.md) |
| Rust | Trait with associated result | The implementing algebra selects `Repr` once for all operations. | [Rust T56](../../plugin/skills/rust/catalog/T56-tagless-final.md) |
| Lean 4 | Parameterized record | The same definition computes a natural number or produces text. | [Lean 4 T56](../../plugin/skills/lean/catalog/T56-tagless-final.md) |
| TypeScript | Generic interface | The caller selects the representation with the algebra argument. | [TypeScript T04](../../plugin/skills/typescript/catalog/T04-generics-bounds.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Alg[R]:
  def lit(n: Int): R
  def add(a: R, b: R): R
def program[R](a: Alg[R]): R = a.add(a.lit(1), a.lit(2))
object Eval extends Alg[Int]:
  def lit(n: Int) = n
  def add(a: Int, b: Int) = a + b
object Print extends Alg[String]:
  def lit(n: Int) = n.toString
  def add(a: String, b: String) = s"($a+$b)"
val n: Int = program(Eval)
val text: String = program(Print)
val bad: Int = program(Print) // error[E007]
```

### Python

```python
from typing import Protocol

class Alg[R](Protocol):
    def lit(self, n: int) -> R: ...
    def add(self, a: R, b: R) -> R: ...

def program[R](alg: Alg[R]) -> R:
    return alg.add(alg.lit(1), alg.lit(2))
```

### Rust

```rust
trait Alg {
    type Repr;
    fn lit(&self, n: u32) -> Self::Repr;
    fn add(&self, a: Self::Repr, b: Self::Repr) -> Self::Repr;
}
fn program<A: Alg>(a: &A) -> A::Repr { a.add(a.lit(1), a.lit(2)) }
```

### Lean 4

```lean
structure Alg (R : Type) where
  lit : Nat → R
  add : R → R → R
def program {R : Type} (a : Alg R) := a.add (a.lit 1) (a.lit 2)
def evalAlg : Alg Nat := ⟨id, Nat.add⟩
def printAlg : Alg String := ⟨toString, fun x y => "(" ++ x ++ "+" ++ y ++ ")"⟩
example : program evalAlg = 3 := rfl
example : program printAlg = "(1+2)" := rfl
```

### TypeScript

```typescript
type Alg<R> = { lit(n: number): R; add(a: R, b: R): R };
function program<R>(a: Alg<R>): R { return a.add(a.lit(1), a.lit(2)); }
const n = program<number>({ lit: x => x, add: (a, b) => a + b });
const text = program<string>({ lit: String, add: (a, b) => "(" + a + "+" + b + ")" });
```

</details>

[Type System Notation](README.md)
