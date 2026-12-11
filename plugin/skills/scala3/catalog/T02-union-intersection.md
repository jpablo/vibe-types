# Union Types (`A | B`) and Intersection Types (`A & B`)

> **Since:** Scala 3.0

## What it is

Union types and intersection types are first-class type combinators in Scala 3 that express disjunction and conjunction of types without requiring a shared supertype or a new trait definition. A union type `A | B` denotes values that are either of type `A` or of type `B`, while an intersection type `A & B` denotes values that are simultaneously of type `A` and type `B`. Together they replace Scala 2's compound types (`with`) and remove the need for ad-hoc wrapper hierarchies when expressing alternatives.

## What constraint it lets you express

**Union types let you say "this value is one of several types" without introducing a common supertype; intersection types let you say "this value satisfies all of several type constraints simultaneously."** This is the key duality: `|` widens the set of accepted values, `&` narrows it by demanding combined capabilities.

## Minimal snippet

```scala
// Intersection: combining capabilities
trait Resettable:
  def reset(): Unit

trait Growable[T]:
  def add(t: T): Unit

def f(x: Resettable & Growable[String]) =
  x.reset()
  x.add("first")

// Union: accepting alternatives without a shared supertype
case class UserName(name: String)
case class Password(hash: Int)

def help(id: UserName | Password): String = id match
  case UserName(n) => s"user: $n"
  case Password(h) => s"pass: $h"
```

## Interaction with other features

- **Pattern matching.** Union types work naturally with `match` expressions for type narrowing. The compiler checks exhaustiveness over the union's members and *warns* (`[E029] Pattern Match Exhaustivity Warning`) when a case is missing. This fires for unions generally -- non-sealed case classes like `UserName | Password` above, and even `Int | String` -- but it is a warning, not an error, unless you compile with `-Werror`.
- **Commutativity.** Both operators are commutative: `A & B =:= B & A` and `A | B =:= B | A`.
- **Distributivity.** Intersection distributes over union: `A & (B | C) =:= (A & B) | (A & C)`.
- **Member merging (intersection).** When both sides of `&` define a member with the same name, the member's type in the intersection is the intersection of the two member types. For covariant type constructors this simplifies naturally (e.g., `List[A] & List[B]` becomes `List[A & B]`).
- **Type inference (union).** An inferred union is widened to its join only when its members share a common supertype that is neither a top type (`Any`, `AnyRef`, `Matchable`) nor `transparent`. Under `sealed trait Animal`, `if cond then Dog(...) else Cat(...)` widens to `Animal`. When no such supertype exists the inferred type *stays* the union: `if cond then 1 else "s"` infers `Int | String`, and `if cond then UserName(...) else Password(...)` infers `UserName | Password` (their only shared parents are `Any` plus the transparent `Product`/`Serializable`).
- **Transparent traits.** Declaring a parent trait as `transparent` causes the compiler to infer the union type instead of widening to the parent.
- **Match types.** Union and intersection types can appear as scrutinees or pattern types in match type definitions. [T41](T41-match-types.md)
- **Givens / type classes.** You can provide given instances for intersection types to require combined evidence. [T05](T05-type-classes.md)

## Gotchas and limitations

1. **An inferred union can be widened away.** Writing `val x = if cond then a else b` where `a: A` and `b: B` yields the join (least upper bound), not `A | B`, whenever `A` and `B` share a non-transparent, non-top supertype -- annotate explicitly if you wanted the union. If they do not, the union survives inference: `val z = if cond then 1 else "s"` is `Int | String`.
2. **No members on union types.** You cannot call methods on `A | B` directly (unless both `A` and `B` share the member through a common supertype). You must narrow first via pattern matching or type tests.
3. **Intersection of conflicting concrete types.** `String & Int` is an empty type (no values inhabit it). The compiler will not warn you about this; you simply cannot construct a value.
4. **Ordering-independent but rendering-dependent.** While `A & B` and `B & A` are the same type, error messages and IDE hints may display them differently.
5. **Intersection replaces `with` in types.** Scala 2's `A with B` type syntax is deprecated in favor of `A & B`. The semantics differ: `&` is commutative, `with` was not.

## Related techniques

- [T41](T41-match-types.md) Match types can branch on union/intersection scrutinees.
- [T53](T53-path-dependent-types.md) Dependent function types can return intersection-typed results where the path-dependent member combines capabilities.
- [T05](T05-type-classes.md) Given instances can require combined evidence by stacking context bounds: `given [T: Ord : Show] => Ord[List[T]]` (or `[T: {Ord, Show}]`, Scala 3.6+). Note that `[T: Ord & Show]` is a *kind* error -- a context bound takes type constructors, not an intersection of them.
- [T42](T42-context-functions.md) Context functions can use union types as the parameter type to accept alternative capability providers.

## Release history

Scala 2 used compound types such as `A with B` when one value had to meet multiple requirements. Scala 3.0 (2021) added `A & B` for intersection types and `A | B` for union types. The union syntax allows alternatives without declaring a shared superclass for them. [Scala 2.13 specification on compound types](https://www.scala-lang.org/files/archive/spec/2.13/03-types.html#compound-types) [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on intersection types](https://docs.scala-lang.org/scala3/reference/new-types/intersection-types.html) [Scala 3 reference on union types](https://docs.scala-lang.org/scala3/reference/new-types/union-types.html)
