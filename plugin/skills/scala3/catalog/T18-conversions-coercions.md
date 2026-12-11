# Implicit Conversions, By-Name Context Parameters, and Deferred Givens

> **Since:** Scala 3.0 | **Latest changes:** Scala 3.6 (deferred givens)

## 1. What It Is

This document covers three related mechanisms for controlling how the compiler resolves and provides implicit evidence:

- **Implicit conversions** in Scala 3 are given instances of the `scala.Conversion[-T, +U]` abstract class. When the compiler encounters a value of type `T` where a `U` is expected (or where `T` has no member `m` but `U` does), it applies the conversion automatically. Unlike Scala 2's `implicit def`, the `Conversion` type class makes conversions explicit, discoverable, and import-controlled.

- **By-name context parameters** (`=> T` in a `using` clause) let the compiler defer evaluation of a given argument and, crucially, break cycles during implicit search. The synthesized argument is backed by a local `lazy val` only when self-reference would otherwise diverge.

- **Deferred givens** (`given T = deferred`) allow a trait to declare a given whose implementation is filled in automatically by any inheriting class, either by forwarding a constructor-supplied using parameter or by implicit search in the subclass's scope. `deferred` is an ordinary term in `scala.compiletime`, so writing this form by hand requires `import scala.compiletime.deferred`; without it the compiler reports `Not found: deferred`.

## 2. What Constraint It Lets You Express

**You can control implicit widening (which types may silently convert to which), break circular given dependencies with lazy evidence, and propagate type-class requirements through trait hierarchies without boilerplate.**

- `Conversion[T, U]` constrains *which* automatic coercions the compiler may perform: only those backed by an explicit given instance.
- By-name context parameters constrain *when* evidence is materialized, allowing recursive or mutually dependent given structures (e.g., `Codec[Option[T]]` depending on `Codec[T]`) to terminate.
- Deferred givens constrain *where* a given is provided: the trait declares the requirement; the implementing class satisfies it -- either explicitly or via the compiler synthesizing it from the class's own scope.

## 3. Minimal Snippet

**Implicit conversion:**

```scala
case class Token(value: String)

given Conversion[String, Token] = Token(_)

val t: Token = "hello"   // OK -- Conversion[String, Token] applied
```

**By-name context parameter:**

```scala
trait Codec[T]:
  def write(x: T): Unit

given intCodec: Codec[Int] = ???

given optionCodec: [T] => (ev: => Codec[T]) => Codec[Option[T]]:
  def write(xo: Option[T]) = xo match
    case Some(x) => ev.write(x)  // ev evaluated on demand
    case None    =>
```

**Deferred given:**

```scala
import scala.compiletime.deferred   // required to write `deferred` by hand

trait Ord[A]:
  def compare(x: A, y: A): Int

trait Sorted:
  type Element : Ord           // context-bound sugar; needs no import,
                               // the compiler expands it to the fully
                               // qualified scala.compiletime.deferred

trait SortedExplicit:
  type Element
  given Ord[Element] = deferred   // the same thing spelled out -- this is
                                  // the form that needs the import above

class SortedSet[A : Ord] extends Sorted:
  type Element = A
  // compiler auto-fills: override given Ord[Element] = <from using clause>
```

## 4. Interaction with Other Features

| Feature | How it composes |
|---|---|
| **Given instances / using clauses** [-> T05](T05-type-classes.md) | `Conversion` instances are givens and follow all normal scoping, import, and priority rules. By-name context parameters are a modifier on `using` clauses. |
| **Extension methods** [-> T19](T19-extension-methods.md) | When `T` has no member `m`, the compiler tries extension methods *and* implicit conversions to a type with `m`. Conversions are tried after extensions fail. |
| **Opaque types** [-> T03](T03-newtypes-opaque.md) | You can define a `Conversion` from an opaque type's companion to allow controlled widening while keeping the underlying type hidden. |
| **Type-class derivation** [-> T06](T06-derivation.md) | Recursive derivation (e.g., deriving `Eq` for a recursive ADT) relies on by-name context parameters to prevent the implicit search from diverging. |
| **Context bounds in traits** | Context bounds on abstract type members desugar to deferred givens. This lets traits declare type-class requirements that subclasses satisfy through their own constructor parameters. |

## 5. Gotchas and Limitations

### Conversions
- **Import requirement.** Using `Conversion` instances triggers a feature warning unless `scala.language.implicitConversions` is imported (or the `-language:implicitConversions` flag is set).
- **Three trigger points.** Conversions fire on type mismatch, missing member, and inapplicable member. This is the same as Scala 2, but the `Conversion` type class makes the mechanism more visible.
- **Magnet pattern.** Conversions can simulate overloading via a "magnet" enum, useful when normal overloading is impossible (e.g., erased generic parameters).

### By-name context parameters
- **Not immediately available.** The placeholder given created during search is not a candidate for the current level of implicit resolution. It only becomes available in *nested* by-name searches. This is what prevents infinite loops.
- **Lazy val only when needed.** The compiler backs the synthesized argument with a `lazy val` only if the expansion is self-referential; otherwise, the argument is evaluated directly.

### Deferred givens
- **`deferred` must be imported.** A hand-written `given Ord[Element] = deferred` needs `import scala.compiletime.deferred`, otherwise it fails with `Not found: deferred`. The context-bound form on an abstract type member (`type Element : Ord`) needs no import, because the compiler generates the fully qualified reference itself.
- **Override modifier required.** Because `deferred` counts as a concrete right-hand side, any explicit implementation in a subclass must use `override`.
- **Replaces abstract givens.** Abstract givens (`given name: T` with no body) are still supported but are considered superseded by deferred givens as of Scala 3.6.
- **Search scope.** The synthesized implementation is searched for in the inheriting class's environment augmented by its parameters, but *not* its own members (to avoid circular resolution).

## 6. Use-Case Cross-References

- [UC02](../usecases/UC02-domain-modeling.md) Controlled coercion between newtypes and underlying representations
- [UC19](../usecases/UC19-serialization.md) Recursive codec derivation with by-name evidence
- [T05](T05-type-classes.md) Trait-level type-class requirements via deferred givens
- [UC07](../usecases/UC07-callable-contracts.md) Magnet-pattern APIs with Conversion instances

## Release history

The 2004 Scala overview describes implicit conversions as views. Scala 2.13 (2019) added by-name implicit parameters. Scala 3.0 (2021) added `Conversion[A, B]` for expressing conversions as given instances. Scala 3.6 (2024) added deferred givens, which let a trait require evidence from the eventual subclass. [Odersky et al., Scala overview (2004)](https://zenger.org/papers/tr_scala.pdf) [Scala 2.13.0 release notes](https://github.com/scala/scala/releases/tag/v2.13.0) [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on implicit conversions](https://docs.scala-lang.org/scala3/reference/changed-features/implicit-conversions.html) [SIP-64 on context bounds and givens](https://docs.scala-lang.org/sips/sips/typeclasses-syntax.html)
