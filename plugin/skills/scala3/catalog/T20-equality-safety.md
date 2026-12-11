# Multiversal Equality

> **Since:** Scala 3.0 | **Latest change:** Scala 3.10 stabilized SIP-67 for pattern matching under strict equality.

## 1. What It Is

Multiversal equality is an opt-in refinement of Scala's universal `==`/`!=` operators that uses the binary type class `CanEqual[L, R]` to control which pairs of types may be compared. In standard Scala (and Java), any two references can be compared, which silently accepts nonsensical comparisons like `"hello" == 42`. Multiversal equality makes such comparisons a compile-time error for types that declare a `CanEqual` instance, while remaining fully backward-compatible for types that have not opted in.

## 2. What Constraint It Lets You Express

**You can restrict `==` and `!=` so that only semantically meaningful comparisons compile, catching accidental cross-type equality checks at compile time.** Once a type has a reflexive `CanEqual` instance (via `derives CanEqual` or a given definition), comparisons involving that type are checked: `x == y` compiles only if a `CanEqual[T, U]` instance is available for the types of `x` and `y`. Enabling `strictEquality` extends this discipline to *all* types, removing the backward-compatibility fallback entirely.

## 3. Minimal Snippet

```scala
class Name(val value: String) derives CanEqual

val a = Name("Alice")
val b = Name("Bob")

a == b         // OK -- CanEqual[Name, Name] exists
a == "Alice"   // error[E172]: Values of types Name and String cannot be compared
```

Opting into cross-type comparison:

```scala
class Name(val value: String) derives CanEqual

given CanEqual[Name, String] = CanEqual.derived

Name("Alice") == "Alice"   // OK -- authorized by the given above
```

Pick a pair that has no predefined instance. Numeric types are already
cross-comparable out of the box, so a `given CanEqual[Int, Long]` would be inert:
`42 == 42L` compiles with or without it (see the *Predefined instances* note in
section 5).

Full strict mode:

```scala
import scala.language.strictEquality

class Id(val v: Int)   // no CanEqual instance of its own

1 == 1                 // OK -- the stdlib ships CanEqual[Int, Int]
Id(1) == Id(2)         // error[E172]: Values of types Id and Id cannot be compared with == or !=
```

### Match an enum under strict equality

The import enables strict equality in this file. The compiler option `-language:strictEquality` enables the same mode. In Scala 3.10.1 the enum case patterns compile without providing `CanEqual`. Comparing two `Mode` values with `==` under the same import requires comparison evidence. [Scala 3.10 release](https://www.scala-lang.org/news/3.10/)

```scala
import scala.language.strictEquality

enum Mode:
  case Read, Write

def name(mode: Mode): String = mode match
  case Mode.Read => "read"
  case Mode.Write => "write"
```

## 4. Interaction with Other Features

| Feature | How it composes |
|---|---|
| **Type-class derivation** [-> T06](T06-derivation.md) | `derives CanEqual` generates a given instance with independent left and right type parameters, e.g., `CanEqual[Box[T], Box[U]]` requires `CanEqual[T, U]`. This propagates safe equality through generic wrappers. |
| **Enums and ADTs** [-> T01](T01-algebraic-data-types.md) | Adding `derives CanEqual` to an enum ensures that cases of the same enum can be compared, but comparison with unrelated types is rejected. |
| **Given instances** [-> T05](T05-type-classes.md) | You can define asymmetric equality (e.g., `CanEqual[A, B]` and `CanEqual[B, A]`) through explicit given definitions, controlling exactly which cross-type comparisons are allowed. |
| **Opaque types** [-> T03](T03-newtypes-opaque.md) | An opaque type gets its own equality domain, independent of its underlying representation type -- but a `derives` clause is not available (it is only allowed on `class`/`trait`/`object`/`enum`). Write the instance by hand in the companion: `object Meters: given CanEqual[Meters, Meters] = CanEqual.derived`. |
| **Collection operations** | `CanEqual` can be threaded into methods like `contains`, `indexOf`, and `diff` to prevent calling them with impossible argument types, by adding a `using CanEqual[T, U]` parameter. |

## 5. Gotchas and Limitations

- **Backward-compatibility fallback.** Without `strictEquality`, any two types that *both* lack a `CanEqual` instance can still be compared freely. The safety net only activates when at least one side has opted in. This is intentional for migration but means you get no protection for legacy types.
- **Two type parameters are essential.** `CanEqual` takes `[L, R]` rather than a single `[T]` to support the fallback rule ("neither side has a reflexive instance"). A single-parameter design would make the `Any` fallback always available, defeating the purpose.
- **Predefined instances.** The standard library ships `CanEqual` instances for numeric types, `Boolean`, `Char`, `Seq`, `Set`, and `Null`. Numeric types are cross-comparable (e.g., `Int` with `Long`). Two `Seq` subtypes are comparable if their element types are.
- **Lifting rule.** When `strictEquality` is not enabled, the compiler *lifts* types (replacing abstract types in covariant positions with their upper bound) before deciding subtype-based compatibility. This can admit comparisons that look unrelated at the surface.
- **No runtime effect.** `CanEqual` instances exist only for the type checker. At runtime, `==` still dispatches to `equals` as always.
- **Migration path.** The recommended approach is to first add `derives CanEqual` to your own types (which is safe even without `strictEquality`), then eventually enable `strictEquality` project-wide once the ecosystem has caught up.

## 6. Use-Case Cross-References

- [UC15](../usecases/UC15-equality.md) Preventing accidental equality comparisons in domain models
- [UC15](../usecases/UC15-equality.md) Safe equality for ADT hierarchies
- [UC15](../usecases/UC15-equality.md) Hardening collection lookups with type-safe equality

## Release history

Scala 3.0 (2021) introduced multiversal equality. With `strictEquality` enabled, the compiler requires `CanEqual` evidence for comparisons such as `a == b`. Scala 3.8 (2026) added an experimental option for matching enum cases and case objects under strict equality without comparison evidence. Scala 3.10 made that pattern-matching rule standard. In 3.10.1 the old `-language:experimental.strictEqualityPatternMatching` option issues a deprecation warning. [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) · [Scala 3 reference on multiversal equality](https://docs.scala-lang.org/scala3/reference/contextual/multiversal-equality.html) · [Scala 3.8 release](https://www.scala-lang.org/news/3.8/) · [Scala 3.10 release](https://www.scala-lang.org/news/3.10/)
