# T56 · Tagless-final programs

A **tagless-final program** uses an interface of operations to build a result at an abstract representation type. An **interpreter** chooses a representation and implements those operations. The program can use that interface with different interpretations.

## Check a program against the algebra

Let `Alg[R]` be the operations available at representation type `R`.

```text
R is an abstract representation type
Γ, R : Type, a : Alg[R] ⊢ body : R
──────────────────────────────────────────────────────────  Build through the algebra
program with body(a) has type ∀ R. Alg[R] → R
```

The body can use the operations provided by the algebra. An algebra that abstracts over a type constructor also needs a way to specify a higher-kinded parameter. See [T40](T40-type-lambdas.md).

## Select an interpreter

```text
program : ∀ R. Alg[R] → R
Γ ⊢ interpreter : Alg[T]
──────────────────────────────────────────────────────────  Interpret
Γ ⊢ program(interpreter) : T
```

## Example of computing or printing an expression

Suppose a small expression language can write numbers and add them. We want to use the same expression to compute a number or display its text. Give `Alg[R]` the operations `lit : Nat → R` and `add : (R, R) → R`. The program that adds two literals uses those operations to build the result without constructing a separate syntax tree. The numeric interpreter yields `3` and the text interpreter yields `"(1+2)"`. An interpreter that omits `add` fails the interface check.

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
const incomplete = program<number>({ lit: x => x }); // error[TS2345]
```

</details>

## Origins and further reading

Jacques Carette, Oleg Kiselyov, and Chung-chieh Shan presented the tagless-final encoding in 2007 and published an expanded account in 2009. They used typed host languages, including Haskell and ML, to represent programs in a typed object language. An expression uses abstract operations, and each interpreter supplies implementations of those operations. The host checker enforces the object typing discipline through their signatures. [Finally Tagless, Partially Evaluated, 2007 paper](https://okmij.org/ftp/tagless-final/APLAS.pdf) · [Expanded 2009 journal paper](https://www.cambridge.org/core/journals/journal-of-functional-programming/article/finally-tagless-partially-evaluated-tagless-staged-interpreters-for-simpler-typed-languages/7B2DC44A2127EBBA71ADE63809D9425F)

In Scala, a generic interface can use the same structure as the example's arithmetic operations. The Cats Tagless project documents this style of encoding and provides operations for composing such interfaces. [Cats Tagless documentation](https://typelevel.org/cats-tagless/)

[Type System Notation](README.md)
