# Changed & Dropped Features: Type Inference, Implicit Resolution, Existential Types, Type Projection

> **Since:** Scala 3.0 | **Latest changes:** Scala 3.7 (given disambiguation rule 9), Scala 3.6 (recursive given avoidance rule 10)

## What it is

Scala 3 deliberately changes several type-system behaviors inherited from Scala 2 and drops features that proved unsound or overly complex. **Type inference** is improved with better GADT support and a new algorithm. **Implicit resolution** uses a new search algorithm with refined disambiguation, proper ambiguity propagation, and prevention of recursive givens. **Existential types** (`forSome`) are removed entirely. **General type projection** (`T#A`) is restricted to class-type prefixes: an abstract type or type parameter can no longer be used as the prefix. Together these changes make the type system more predictable, sound, and amenable to tooling.

## What constraint it lets you express

**By tightening inference rules, fixing implicit resolution anomalies, and removing unsound features, Scala 3 ensures that the types the compiler infers and the implicits it selects are consistent, unambiguous, and free from the soundness holes that plagued Scala 2.** The constraints you lose (existential types, abstract type projection) are replaced by safer alternatives (path-dependent types, wildcard refinements).

## Minimal snippet

```scala
// --- Implicit resolution: nesting now matters ---
def f(implicit i: C) =
  def g(implicit j: C) =
    implicitly[C]   // resolves to j (more deeply nested), not ambiguity error

// --- Implicit resolution: ambiguity propagates ---
class A; class B extends C; class C
implicit def a1: A = ???
implicit def a2: A = ???
implicit def b(implicit a: A): B = ???
implicit def c: C = ???

// implicitly[C] is ambiguous: b(a1) and b(a2) are both better than c,
// but neither is better than the other. Scala 2 would have picked c.

// --- NotGiven replaces negation-by-ambiguity hack ---
import scala.util.NotGiven
def onlyIfNoOrdering[T](x: T)(using NotGiven[Ordering[T]]): String =
  "no ordering available"

// --- Dropped: existential types ---
// Scala 2:  List[T] forSome { type T }   // no longer compiles
// Scala 3:  List[?]                       // wildcard, treated as refined type

// --- Dropped: general type projection on abstract types ---
// Scala 2:  T#A where T is an abstract type  // unsound, no longer compiles
// Scala 3:  the prefix must be a class type (class or trait)
class Outer { class Inner }
type Valid = Outer#Inner            // ok: Outer is a class
trait Container { type Elem }
type AlsoValid = Container#Elem     // ok: trait prefix, abstract member projected
// type Invalid[T <: Container] = T#Elem   // "T is not a legal path" — T is abstract
```

## Interaction with other features

- **Explicit given types (rule 1).** Implicit vals and defs at class or object level must have an explicitly declared result type. This improves compilation speed (no need to infer the type before indexing) and prevents accidental implicit widening. Local implicit *vals* inside blocks are exempt; a local implicit `def` is not — `implicit def d = new C` inside a method still fails with "result type of implicit definition needs to be given explicitly".
- **Nesting-based priority (rule 2).** When two implicits of the same type are in scope and one is more deeply nested, the inner one wins. Scala 2 treated this as ambiguous. This eliminates the old "shadowing" failure mode.
- **Package prefixes excluded (rule 3).** Package-level givens are no longer in the implicit scope of types defined in sub-packages. Only companion objects and explicit imports contribute. This makes implicit scope more predictable.
- **Ambiguity propagation (rule 4).** An ambiguity found during a recursive step of implicit search now propagates to the caller rather than being silently discarded. This prevents Scala 2's surprising behavior where an ambiguity in a sub-query caused fallback to a less-specific alternative.
- **`NotGiven[Q]` (rule 4 corollary).** The `scala.util.NotGiven` type replaces the Scala 2 hack of exploiting ambiguity for negated implicit search. `NotGiven[Q]` succeeds if and only if no implicit of type `Q` is found.
- **Divergence as soft failure (rule 5).** A divergent implicit search is treated as a normal failure, allowing other candidates to be tried, rather than aborting the entire search.
- **Given disambiguation (rule 9).** From source version **3.7**, when multiple givens match an expected type, the _most general_ one is preferred (not the most specific, as in overloading resolution). Under `-source:3.5` the compiler still picks the most specific and says nothing; the change is announced by a warning under `-source:3.6`/`-source:3.6-migration` ("will change in the future release") and confirmed under `-source:3.7-migration` ("has changed"). (The scala-lang reference page dates this to 3.5; the compiler is the authority.)
- **Recursive given avoidance (rule 10).** Since source version **3.6** this is on by default — no flag needed — so it is already active on current compilers: implicit resolution discards search results that lead back to the given definition currently being checked. This is what makes `given Ordering[Price] = summon[Ordering[BigDecimal]]` in an opaque type companion resolve to `Ordering.BigDecimal` instead of looping. Under `-source:3.5` the same code is a hard error telling you to opt in with `-source 3.6` (or the corresponding `scala.language` import).
- **Path-dependent types replace existentials.** Any use case previously requiring `forSome` can be expressed with path-dependent types, wildcards (refined types), or match types. [T53](T53-path-dependent-types.md)
- **Class-type prefixes only for projection.** `T#A` is allowed when `T` is a class type — a trait or an abstract class counts, and the projected member may itself be abstract (`trait Container { type Elem }; type FromTrait = Container#Elem` compiles). What is rejected is an *abstract type* as the prefix: a type parameter or abstract type member (`type Bad[T <: Container] = T#Elem` fails with "T is not a legal path / since it is not a concrete type"). For those, use path-dependent types (`x.A` for some value `x: T`). [T53](T53-path-dependent-types.md)

## Gotchas and limitations

1. **Migration of negated implicits.** Scala 2 code that relied on ambiguity-based negation patterns must be rewritten to use `NotGiven`. The `-source:3.0-migration` flag helps identify these.
2. **Implicit scope narrowing.** Removing package prefixes from implicit scope means that some Scala 2 code relying on package-level implicits will stop compiling. Move such implicits into companion objects or import them explicitly.
3. **Call-by-name priority dropped (rule 6).** Scala 2 gave lower priority to implicit conversions with call-by-name parameters. Scala 3 treats them equally, so previously working code with both `conv(x: Int)` and `conv(x: => Int)` may become ambiguous.
4. **Existential type approximation.** When reading Scala 2 classfiles containing existential types, Scala 3 performs a best-effort approximation silently — no warning is emitted, not even under `-Wall`. Some types may not round-trip precisely.
5. **Type projection restriction.** Dropping `T#A` for abstract `T` (type parameters and abstract type members) breaks type-level encoding tricks (e.g., the SKI combinator calculus encoding). The recommended alternative is path-dependent types, which require a value-level witness.
6. **Given preference reversal.** The shift from "most specific" to "most general" in given disambiguation (rule 9) can silently change which instance is selected. The flip happens at source version **3.7**, not 3.5 — `-source:3.5` and `-source:3.5-migration` still pick the most specific and warn about nothing. Compile with `-source:3.6-migration` (or plain `-source:3.6`) before the switch, and `-source:3.7-migration` after it, to see every site whose selection changes.

## Related techniques

- [T53](T53-path-dependent-types.md) Path-dependent types: the primary replacement for existential types and abstract type projections.
- [T05](T05-type-classes.md) Given instances: all implicit resolution changes directly affect type class derivation and given search.
- [T42](T42-context-functions.md) Context functions: changes to implicit resolution apply equally to `?=>` parameter synthesis.
- [T43](T43-experimental-preview.md) Modularity: `tracked` parameters reduce the need for `Aux`-pattern workarounds that were partly motivated by type projection limitations.

## Release history

Scala 3.0 (2021) removed `forSome` syntax, restricted type projections on abstract prefixes, and revised implicit search. Scala 3.6 (2024) enabled recursive given avoidance by default for its source version. Scala 3.7 (2025) changed the default rule for choosing among eligible givens. [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on existential types](https://docs.scala-lang.org/scala3/reference/dropped-features/existential-types.html) [Scala 3 reference on type projections](https://docs.scala-lang.org/scala3/reference/dropped-features/type-projection.html) [Scala 3 reference on implicit resolution](https://docs.scala-lang.org/scala3/reference/changed-features/implicit-resolution.html) [Scala 3.7.0 announcement](https://www.scala-lang.org/news/3.7.0/)
