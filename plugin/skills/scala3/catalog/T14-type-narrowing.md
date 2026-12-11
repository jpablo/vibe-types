# Matchable and TypeTest

> **Since:** Scala 3.0

## What It Is

`Matchable` is a universal marker trait sitting between `Any` and the concrete root classes `AnyVal` and `AnyRef` in the Scala 3 type hierarchy. It controls which values may be used as the scrutinee of a pattern match. `TypeTest[S, T]` is a type class in `scala.reflect` that provides a safe, compiler-verified way to perform runtime type tests on abstract types -- replacing the unsound `ClassTag.unapply` mechanism from Scala 2. Together, `Matchable` restricts _where_ pattern matching is allowed, while `TypeTest` governs _how_ type tests on abstract types are performed soundly.

## What Constraint It Lets You Express

**`Matchable` prevents pattern matching from breaking type abstractions (opaque types, unbounded type parameters), and `TypeTest` ensures that runtime type checks on abstract types are sound by requiring an explicit witness rather than relying on erased class information alone.**

## Minimal Snippets

### Matchable

```scala
object IArrayDemo:
  opaque type IArray[+T] = Array[? <: T]

  def wrap(a: Array[Int]): IArray[Int] = a

  // INSIDE the defining scope the representation is visible, so the selector
  // has type Array[? <: Int], which is Matchable. No warning here.
  def breakInside(imm: IArray[Int]): Unit =
    imm match
      case a: Array[Int] => a(0) = 1

// OUTSIDE the defining scope the type is abstract and not Matchable.
// This is where the check bites -- but only under `-source:future`
// (or `-source:future-migration`); by default 3.x stays silent.
def breakOutside(imm: IArrayDemo.IArray[Int]): Unit =
  imm match
    case a: Array[Int] => a(0) = 1
    // With -source:future:
    //   [E165] Type Warning: pattern selector should be an instance of
    //   Matchable, but it has unmatchable type IArrayDemo.IArray[Int] instead
```

Fix by bounding a type parameter with `Matchable` when matching is needed:

```scala
def process[T <: Matchable](x: T): String = x match
  case s: String => s
  case i: Int    => i.toString
  case _         => "other"
```

### TypeTest

```scala
import scala.reflect.TypeTest

trait Peano:
  type Nat
  type Zero <: Nat
  type Succ <: Nat

  given zeroTest: TypeTest[Nat, Zero]
  given succTest: TypeTest[Nat, Succ]

  def safeDiv(m: Nat, n: Succ): (Nat, Nat)

  def divOpt(m: Nat, n: Nat)(using TypeTest[Nat, Zero], TypeTest[Nat, Succ]): Option[(Nat, Nat)] =
    n match
      case _: Zero => None           // safe -- TypeTest witnesses the check
      case s: Succ => Some(safeDiv(m, s))
```

The `Typeable[T]` alias simplifies context bounds when the source type is `Any`:

```scala
import scala.reflect.Typeable

def f[T: Typeable]: Boolean =
  "abc" match
    case _: T => true
    case _    => false

f[String] // true
f[Int]    // false
```

## Interaction with Other Features

| Feature | Interaction |
|---|---|
| **Opaque types** | `Matchable` exists precisely to protect opaque type abstractions from being circumvented via pattern matching. An opaque type is not `Matchable` unless its bound is. |
| **Unbounded type parameters** | A type parameter `T` (bounded only by `Any`) is not `Matchable`. To pattern-match on it, bound it with `T <: Matchable`. |
| **Universal equality / `equals`** | A type pattern on `that: Any` compiles under the default source settings. Under `-source:future` it can produce warning E165. |
| **Multiversal equality** | `strictEquality` complements `Matchable` by turning `==` between unrelated types into a compile error, addressing the same class of abstraction-breaking problems. |
| **Transparent traits** | `Matchable` is automatically treated as transparent, so it is dropped from inferred intersection types. |
| **ClassTag (legacy)** | `TypeTest` replaces `ClassTag.unapply`. `ClassTag` only checks the class component, so it is unsound for parameterized types — and, crucially, it emits **no warning at all**: a `ClassTag`-based `case ct(t) =>` test for `List[String]` matches `List(1, 2, 3)` and returns `Some(List(1, 2, 3))` silently. That silence *is* the hazard; do not expect an `unchecked` warning to flag it. Only the synthesized `TypeTest` path warns (see Gotchas). `ClassTag` is not deprecated. |
| **Inline match** | `inline match` performs type tests at compile time and does not require `TypeTest` instances because no runtime check occurs. |

## Gotchas and Limitations

- **`Matchable` warnings are gated.** In Scala 3.x, the warning requires `-source future-migration` or higher. It will become a default warning in a future version.
- **`equals` and `Matchable`.** With `-source:future` and `-Werror`, the warning becomes an error at the type pattern. A narrow cast to `Matchable` at this boundary opts into inspecting the representation.

```scala,compile_fail
//> using option "-source:future" "-Werror"
final class Label:
  override def equals(that: Any): Boolean = that match
    case _: Label => true  // error[E165]: selector has unmatchable type Any
    case _ => false
  override def hashCode(): Int = 0
```
- **TypeTest does not solve erasure entirely.** The compiler synthesizes `TypeTest` instances that may produce unchecked warnings if the target type has erased type parameters (e.g., `TypeTest[Any, List[Int]]`).
- **TypeTest is contravariant in S.** `TypeTest[-S, T]` means a `TypeTest[Any, T]` (i.e., `Typeable[T]`) can be used wherever a `TypeTest[S, T]` is needed.
- **Synthesized instances.** When no explicit `TypeTest` is in scope, the compiler generates one that internally does a standard class-based `isInstanceOf` check, which may be unchecked for generic types.
- **`Matchable` has no methods.** It is a pure marker trait. Methods like `getClass` and `isInstanceOf` remain on `Any` for now but may migrate to `Matchable` in the future.

## Related techniques and use cases

- [UC10](../usecases/UC10-encapsulation.md) Protecting opaque type invariants from pattern-match circumvention.
- [UC05](../usecases/UC05-structural-contracts.md) Safe runtime dispatch on abstract type members in a cake pattern or module system.
- [UC03](../usecases/UC03-exhaustiveness.md) ADT exhaustivity where sealed hierarchies use abstract types internally.
- [T59](T59-existential-types.md) Replacing `ClassTag`-based type tests with `TypeTest` for soundness in generic code.
- [UC15](../usecases/UC15-equality.md) Implementing `equals` correctly under strict Matchable checking.

## Release history

Scala 3.0 (2021) adopted `Matchable` to mark types whose representations can be inspected by patterns. The same release included `TypeTest` for providing runtime test evidence for a pattern against an abstract type. [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on Matchable](https://docs.scala-lang.org/scala3/reference/other-new-features/matchable.html) [Scala 3 reference on TypeTest](https://docs.scala-lang.org/scala3/reference/other-new-features/type-test.html)
