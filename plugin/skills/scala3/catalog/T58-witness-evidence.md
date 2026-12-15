# Witness and Evidence Types

> **Since:** Scala 2.8 (`=:=`, `<:<`); Scala 3 refines with `summon`, `Conversion`, given-based evidence

## What it is

Witness and evidence types encode **proofs at the type level** that the compiler supplies via implicit (given) search. The core types are `=:=[A, B]` (evidence that `A` and `B` are the same type) and `<:<[A, B]` (evidence that `A` is a subtype of `B`). A method that demands `(using ev: A =:= B)` can only be called when the compiler can prove the two types are equal.

In Scala 3, `summon[T]` retrieves any given instance, so `summon[A =:= B]` either succeeds (proving equality) or fails at compile time. `Conversion[A, B]` provides evidence that `A` can be implicitly converted to `B`. Together with given instances, context bounds, and inline matches, evidence types let you write APIs where capabilities are unlocked only when the caller can provide the right proof.

## What constraint it enforces

**A method guarded by an evidence parameter cannot be called unless the compiler can synthesize a value of the evidence type. This turns type-level relationships into compile-time-checked prerequisites.**

- `=:=[A, B]` enforces type equality: the method is callable only when `A` and `B` are identical.
- `<:<[A, B]` enforces subtyping: the method is callable only when `A <: B`.
- Custom evidence (e.g., `given CanSerialize[A]`) encodes domain-specific capabilities.

## Minimal snippet

```scala
def collapse[A, B](a: A, b: B)(using ev: A =:= B): List[A] =
  List(a, ev.flip(b))   // ev.flip converts B back to A

collapse(1, 2)              // OK — Int =:= Int
// collapse(1, "two")       // error: Cannot prove that Int =:= String
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Type classes** [-> T05](T05-type-classes.md) | Evidence types are type classes whose instances the compiler auto-derives. `=:=` and `<:<` have a single canonical given instance each. |
| **Context functions** [-> T42](T42-context-functions.md) | Evidence parameters are context parameters (`using`). Context functions let you thread evidence through lambdas without explicit passing. |
| **Match types** [-> T41](T41-match-types.md) | `inline` methods with `summon` can branch on evidence availability, selecting implementations at compile time based on type relationships. |
| **Path-dependent types** [-> T53](T53-path-dependent-types.md) | `=:=` evidence provides `apply` and `flip` methods that convert values between the two proven-equal types, similar to a path-dependent cast. |
| **Opaque types** [-> T03](T03-newtypes-opaque.md) | Evidence types complement opaque types: an opaque `Token` can require `given Authenticated` evidence before exposing its inner value. |

## Gotchas and limitations

1. **`=:=` and `<:<` evidence is a single shared singleton — not a per-call allocation.** `=:=.tpEquals` and `<:<.refl` each return one cached instance that is `asInstanceOf`-cast at every use site, and it is the *same* object for both: `summon[Int =:= Int] eq summon[String =:= String] eq summon[Int <:< Any]` is `true`. There is nothing to allocate and nothing to box, so "optimising away the witness" is not a real tuning lever. (Two dead ends worth naming: `@specialized` is a no-op in Scala 3 — specialization was dropped and the annotation emits no `$mc*$sp` variants — and `compiletime.erasedValue` cannot supply evidence at all, since it is itself `erased` and is only legal as an `inline match` scrutinee; using it as a value fails with "method erasedValue is declared as `erased`, but is in fact used".) What *does* remove the parameter is the experimental `erased` modifier with hand-rolled evidence [-> T27](T27-erased-phantom.md); it cannot be applied to `=:=` itself.

2. **Ambiguous implicits.** If multiple given instances could provide the evidence, the compiler rejects the call with an ambiguity error. Keep evidence instances canonical and avoid overlapping givens.

3. **Evidence does not transport through an invariant constructor by itself.** `<:<` is contravariant in its first parameter (`From`) and covariant in its second (`To`). Note that this variance is about the *evidence value*, not about lifting a proof under a type constructor. For a covariant constructor nothing is needed: `summon[List[Nothing] <:< List[Any]]` succeeds directly, and `summon[Nothing <:< Any].liftCo[List]` builds the same proof explicitly (`liftContra` does the contravariant direction). For an **invariant** constructor there is no such proof: `summon[Set[Nothing] <:< Set[Any]]` fails with "Cannot prove that `Set[Nothing] <:< Set[Any]`", and so does the `Array` version — `liftCo` does not apply, because it requires an `F[+_]`.

4. **No negation.** You cannot express "A is NOT equal to B" as an evidence type. The `NotGiven[A =:= B]` pattern from Scala 3 approximates this but has edge cases with ambiguity.

5. **Summoning inside inline methods.** `summon` inside an `inline` method resolves at the **definition** site, not the call site: the given in scope where the method is written wins over a competing given in scope at the call, and if no given is in scope at the definition the *method itself* fails to compile ("No given instance of type `Tag[Int]` was found for parameter x of method summon"). To defer resolution to the expansion site, use `scala.compiletime.summonInline` instead — that is the API whose whole purpose is call-site (post-inlining) implicit search.

## Beginner mental model

Think of evidence types as **ID badges**. A method guarded by `(using ev: A =:= B)` is a locked door that only opens when you present a badge proving A equals B. The compiler is the badge office -- it automatically issues the badge if the proof is obvious, or refuses if it cannot verify the claim. Callers cannot forge `=:=` or `<:<` badges. A custom evidence type is different: any caller can write a `given` for an open trait. Make the class `final` with a private constructor, so that only its check can issue the badge (Example B).

## Example A -- Conditional method with =:= evidence

```scala
enum Container[A]:
  case Box(value: A)

  // flatten is only available when A is itself a Container
  def flatten[B](using ev: A =:= Container[B]): Container[B] = this match
    case Box(value) => ev(value)   // convert A to Container[B]

val nested = Container.Box(Container.Box(42))
val flat = nested.flatten   // OK — A is Container[Int]

val simple = Container.Box(42)
// simple.flatten            // error: Cannot prove that Int =:= Container[B]
```

## Example B -- Custom domain evidence with given

An open trait or a global `given` lets each caller make the proof. Make the evidence class `final`. Keep its constructor private. Then only `IsAdmin.check` can create the proof, after it checks the user.

```scala
enum Permission:
  case Admin, Reader

final case class User(name: String, permission: Permission)

final class IsAdmin private ()

object IsAdmin:
  def check(user: User): Option[IsAdmin] =
    Option.when(user.permission == Permission.Admin)(new IsAdmin)

def deleteAll()(using IsAdmin): Unit =
  println("All records deleted")

def handle(user: User): Unit = IsAdmin.check(user) match
  case Some(proof) =>
    given IsAdmin = proof
    deleteAll()   // OK — evidence found
  case None => println(s"${user.name} is not an admin")

// deleteAll()     // error: No given instance of type IsAdmin
// new IsAdmin     // error: constructor IsAdmin cannot be accessed
```

## Use-case cross-references

- [-> UC01](../usecases/UC01-invalid-states.md) -- Evidence types make invalid operations unrepresentable by requiring compile-time proof of preconditions.
- [-> UC10](../usecases/UC10-encapsulation.md) -- Evidence-guarded methods expose capabilities selectively without runtime checks.
- [-> UC13](../usecases/UC13-state-machines.md) -- State transitions can require evidence that the current state permits the transition.

## Release history

Scala 2.8 (2010) supplied `<:<` and `=:=` in `Predef` as witnesses of subtyping and type equality. Scala 3.0 (2021) added `given`, `using`, and `summon` syntax and APIs for defining, passing, and obtaining evidence. [Scala 2.8.0 Predef source](https://github.com/scala/scala/blob/v2.8.0/src/library/scala/Predef.scala) [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on given instances](https://docs.scala-lang.org/scala3/reference/contextual/givens.html) [Scala 3 reference on using clauses and summon](https://docs.scala-lang.org/scala3/reference/contextual/using-clauses.html)

## Source anchors

- [Scala 3 Reference -- Context Parameters](https://docs.scala-lang.org/scala3/reference/contextual/using-clauses.html)
- [Scala API -- scala.=:=](https://scala-lang.org/api/3.x/scala/=:=.html)
- [Scala API -- scala.<:<](https://scala-lang.org/api/3.x/scala/$less$colon$less.html)
- [Scala 3 Reference -- Given Instances](https://docs.scala-lang.org/scala3/reference/contextual/givens.html)
- [Scala 3 Reference -- summon](https://docs.scala-lang.org/scala3/reference/contextual/using-clauses.html#summoning-instances)
