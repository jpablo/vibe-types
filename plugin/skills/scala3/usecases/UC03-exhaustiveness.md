# Exhaustiveness

## The Constraint

A sealed hierarchy lets the compiler detect missing cases. Scala reports E029 as a warning by default. Enable `-Werror` to make an incomplete match fail the build. An incomplete match can throw `MatchError` at run time.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| Enums / sealed traits | Closed hierarchies define the full case set for exhaustiveness checks | [-> T01](../catalog/T01-algebraic-data-types.md) |
| Match types | Type-level pattern matching with exhaustiveness on type cases | [-> T41](../catalog/T41-match-types.md) |
| Matchable constraint | Sets a bound on the selector type | [T14](../catalog/T14-type-narrowing.md) |
| Fatal warnings | `-Werror` promotes exhaustiveness warnings to errors. | [Worked boundary](UC01-invalid-states.md) |

## Patterns

### 1 — Sealed trait with exhaustive match

A `sealed` trait restricts its subtypes to the defining file. The compiler knows every possible case.

```scala
sealed trait Result
case class Success(value: String) extends Result
case class Failure(error: String) extends Result
case object Pending               extends Result

def describe(r: Result): String = r match
  case Success(v)  => s"ok: $v"
  case Failure(e)  => s"error: $e"
  case Pending     => "waiting"
  // removing any branch → compile warning: "match may not be exhaustive"
```

### 2 — Enum exhaustiveness

Enums are sealed by definition. Adding a case produces E029 at matches that omit it and have no catch-all.

```scala
enum Color:
  case Red, Green, Blue

def hex(c: Color): String = c match
  case Color.Red   => "#FF0000"
  case Color.Green => "#00FF00"
  case Color.Blue  => "#0000FF"

// If someone adds `case Yellow`, this match receives E029.
```

### 3 — Return an explicit result for an unused event

Name each current variant so the compiler can report a missing branch when a new one appears.

```scala,run
enum Event:
  case Click(x: Int, y: Int)
  case KeyPress(key: Char)
  case Scroll(delta: Int)
  case Resize(w: Int, h: Int)

def handleInput(e: Event): Option[String] = e match
  case Event.Click(x, y) => Some(s"clicked at ($x, $y)")
  case Event.KeyPress(k) => Some(s"pressed $k")
  case Event.Scroll(d)   => Some(s"scrolled $d")
  case Event.Resize(_, _) => None

@main def eventExample(): Unit =
  assert(handleInput(Event.Resize(100, 50)).isEmpty)
  assert(handleInput(Event.KeyPress('a')).contains("pressed a"))
```

### 4 — Matchable constraint

Under `-source:future`, a type pattern on a selector of type `Any` can produce warning E165. Add `-Werror` to reject it. An API that needs type tests can require a `Matchable` bound.

```scala
// AnyRef and AnyVal extend Matchable. Any is its supertype.
def process[A <: Matchable](a: A): String = a match
  case i: Int    => s"int: $i"
  case s: String => s"str: $s"
  case other     => other.toString

// With a non-Matchable bound, matching is restricted:
// def unsafe[A](a: A): String = a match  // warning under -source:future
//   case _: Int => "int"                  // A is not <: Matchable
```

### 5 — Exhaustiveness with GADTs

GADT pattern matches refine the type parameter. The compiler tracks which cases are possible for each type and rejects truly impossible branches.

```scala
enum Expr[A]:
  case IntLit(v: Int)       extends Expr[Int]
  case BoolLit(v: Boolean)  extends Expr[Boolean]
  case Not(e: Expr[Boolean]) extends Expr[Boolean]

def eval[A](e: Expr[A]): A = e match
  case Expr.IntLit(v)  => v        // A =:= Int
  case Expr.BoolLit(v) => v        // A =:= Boolean
  case Expr.Not(e)     => !eval(e) // A =:= Boolean
  // exhaustive: all cases for all possible A are covered
```

## Scala 2 Comparison

| Technique | Scala 2 | Scala 3 |
|---|---|---|
| Sealed hierarchies | `sealed trait` + case classes — same idea, exhaustiveness was a warning by default | `enum` — concise syntax; non-exhaustive match warns by default (error under `-Werror`) |
| Suppression | `@unchecked` on the match scrutinee — coarse, hides all warnings | `@nowarn` with message filters — fine-grained, auditable |
| Matchable | Not available; any value could be matched on | `Matchable` constraint restricts matching; enforced under `-source:future` |
| GADT exhaustiveness | Supported but fragile; compiler often could not prove coverage | Improved GADT support; compiler refines types and checks exhaustiveness reliably |

## When to Use Which Feature

**Use `enum`** for any closed set of alternatives. It is the default tool — concise, exhaustive, well-supported by tooling and derivation.

**Use `sealed trait`** when you need class-based features that `enum` does not support (e.g., mixing in traits per case, complex inheritance).

**Return `Option`** when some cases have no useful result. An explicit arm keeps the match exhaustive.

**Require `Matchable`** when an implementation needs to perform type tests on a generic parameter.
