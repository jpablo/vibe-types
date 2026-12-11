# Named Type Arguments, `into`, and Modularity

> **Status:** Named type arguments: experimental since 3.0 | `into`: preview in 3.8 and stable in 3.9 | Modularity: experimental since 3.5

## What it is

**Named type arguments** (experimental) let callers bind type parameters by name rather than position, allowing unneeded parameters to be inferred. **The `into` type** (stable since Scala 3.9) provides fine-grained control over where implicit conversions using `scala.Conversion` are allowed, removing the need for a blanket `import scala.language.implicitConversions`. **Modularity improvements** (experimental; opt in with `import scala.language.experimental.modularity`, or equivalently the `-language:experimental.modularity` flag — `-source:future` is *not* required) add `tracked` class parameters, applied constructor types, and refined-type parents, making dependent-typing-based module composition in Scala as natural as SML functors -- without the infamous `Aux` pattern.

## What constraint it lets you express

**Named type arguments let you selectively specify only the type parameters the compiler cannot infer; `into` restricts implicit conversions to specific parameter sites instead of enabling them globally; `tracked` parameters preserve dependent type information through class constructors, enabling sound modular composition with abstract type members.**

## Minimal snippet

```scala
//> using option "-preview"
// `into` is a preview feature, so this file opts in with `-preview`.
import scala.language.experimental.namedTypeArguments
import scala.language.experimental.modularity
import scala.Conversion.into

// --- Named type arguments ---
def construct[Elem, Coll[_]](xs: Elem*): Coll[Elem] = ???

// --- into (preview, Scala 3.8+) ---
// As a type constructor: conversions allowed only at marked sites
def prepend(elems: into[IterableOnce[Int]]): List[Int] = ???

given Conversion[Array[Int], IterableOnce[Int]] = _.toList

// As a modifier: conversions allowed for any parameter of this type
into trait Modifier
given Conversion[String, Modifier] = ???

def f(m: Modifier): Unit = ()

// --- Tracked parameters (modularity) ---
trait Ordering:
  type T
  def compare(t1: T, t2: T): Int

class SetFunctor(tracked val ord: Ordering):
  type Set = List[ord.T]
  def empty: Set = Nil
  extension (s: Set)
    def add(x: ord.T): Set = x :: s

object intOrdering extends Ordering:
  type T = Int
  def compare(t1: Int, t2: Int): Int = t1 - t2

@main def demo(): Unit =
  val xs1 = construct[Coll = List, Elem = Int](1, 2, 3)  // both named, any order
  val xs2 = construct[Coll = List](1, 2, 3)               // Elem inferred

  val ys = prepend(Array(2, 3))  // conversion applied, no language import needed

  f("hello")  // ok, Modifier is declared `into`

  val IntSet = SetFunctor(intOrdering)
  import IntSet.add                    // bring the extension method into scope
  val s = IntSet.empty.add(1).add(2)   // element type Int is preserved
```

## Interaction with other features

- **Named type arguments and type inference.** Named type arguments compose with local type inference: unspecified parameters are inferred as usual. All arguments must be either all named or all positional -- no mixing. This is especially useful for methods with many type parameters where only one or two are ambiguous.
- **`into` and `Conversion`.** `into[T]` is defined as `opaque type into[+T] >: T = T` in the `Conversion` companion. The lower bound `>: T` is what makes every `T` usable where `into[T]` is expected, and the `+` is what makes `into` covariant, so `into[Int] <: into[Any]` just as `Int <: Any`. It interacts with implicit search: only when the expected type is a valid conversion target type (an `into`-wrapped type, an `into`-modified trait, or a type alias thereof) does the compiler insert a `Conversion` without requiring a language import. Vararg parameters with `into` allow different conversions for each element.
- **`into` unwrapping in method bodies.** Inside a method, `into` wrappers on parameter types are erased from the local type, so `elems: into[IterableOnce[A]]` is seen as `elems: IterableOnce[A]` inside the body -- no `.underlying` call needed.
- **`tracked` and dependent types.** A `tracked val` parameter `x: C` in a class `F` refines the constructor return type to `F { val x: x1.type }`, preserving path-dependent type information. This is inferred automatically when the parameter type has abstract type members. [T53](T53-path-dependent-types.md)
- **Applied constructor types.** With modularity enabled, `C(42)` can be used as a type, expanding to `C { val v: 42 }` for `class C(tracked val v: Any)`. This provides concise syntax for refined types.
- **Refined-type parents.** Classes can now extend refined types directly; refinements are lifted into synthetic members. This lets you express module signatures as type aliases with refinements and then implement them as classes.
- **Export relaxation.** Type member exports are no longer `final`, enabling multiple traits to export the same type member and then be mixed together -- essential for aggregating type-class-like givens.

## Gotchas and limitations

1. **Named type arguments: no mixing.** You cannot mix positional and named type arguments in the same application. It is all-named or all-positional.
2. **`into` subclasses.** Subclasses of an `into`-declared type are _not_ automatically valid conversion targets. If `class C extends T` and `T` is `into`, parameters of type `C` still require a language import for conversions.
3. **`into` and type parameter instantiation.** Type parameters that are not explicitly instantiated to an `into` type do not count as valid conversion targets. For example, `List("a", "b")` where the list element type is inferred (not explicitly `into[Keyword]`) will not allow conversions on the elements.
4. **Two `into` schemes are complementary.** `into` as a type constructor gives per-parameter control (library author wraps specific parameters). `into` as a modifier gives per-type control (all parameters of that type accept conversions). Using too many `into` modifiers weakens the protection that the language import was designed to provide.
5. **`tracked` changes inferred types.** Making a case class parameter `tracked` can cause singleton types to be inferred where wider types were expected, potentially breaking assignments to mutable variables (e.g., `var x = Foo(1); x = Foo(2)` fails if `x` is inferred as `Foo { val v: 1 }`).
6. **`tracked` is not default.** For backward compatibility, `tracked` is not assumed for all `val` parameters. It is only inferred when the parameter type has abstract type members.

## Related techniques and use cases

- [T53](T53-path-dependent-types.md) Dependent function types: `tracked` parameters bring path-dependent typing to class constructors.
- [T05](T05-type-classes.md) Type class patterns: `tracked` and modularity improvements simplify the `Aux` pattern for type classes with associated types.
- [T42](T42-context-functions.md) Context functions: `into` parameters compose with context function types for ergonomic DSL design.
- [UC14](../usecases/UC14-extensibility.md) Module composition: `SetFunctor`-style patterns replace SML functors in Scala.

## Release history

Scala 3.0 (2021) included an experimental switch for named type arguments. Scala 3.5 (2024) included the experimental modularity switch. An earlier experimental form of `into` used a different interface. The SIP-71 version entered preview in Scala 3.8 (2026) and became stable in Scala 3.9 (2026). [Scala 3.0.0 feature declarations](https://github.com/scala/scala3/blob/3.0.0/library/src/scala/runtime/stdLibPatches/language.scala#L1) [Scala 3.5.0 feature declarations](https://github.com/scala/scala3/blob/3.5.0/library/src/scala/runtime/stdLibPatches/language.scala#L1) [Scala 3 reference on modularity](https://docs.scala-lang.org/scala3/reference/experimental/modularity.html) [Scala 3.8 announcement](https://www.scala-lang.org/news/3.8/) [Scala 3.9 announcement](https://www.scala-lang.org/news/3.9/)
