# Macros: Quotes and Splices

> **Since:** Scala 3.0

## What It Is

Scala 3 macros are built on a principled multi-stage programming system. **Quotes** `'{ ... }` delay (stage) code for a future compilation phase, producing a value of type `Expr[T]`. **Splices** `${ ... }` evaluate code one stage earlier, inserting the resulting AST into the surrounding quote or program. A macro is an `inline def` whose body contains a top-level splice that calls a separately compiled method to generate code at compile time. The system is statically typed, hygienic, and cross-stage safe: `Expr[T]` tracks the expression type, `Type[T]` carries type information across stages, and `Quotes` provides the context for quote operations.

## What Constraint It Lets You Express

**Quotes and splices enable arbitrary compile-time code generation with full type safety. You can inspect expression structure via quote pattern matching, transform ASTs, summon implicits at the call site, produce custom compile errors, and generate specialized code -- all while the compiler guarantees that generated code is well-typed and hygienic.**

## Minimal Snippets

### Basic macro (code generation)

```scala
// Macro implementation (must be compiled before use)
import scala.quoted.*

def unrolledPowerCode(x: Expr[Double], n: Int)(using Quotes): Expr[Double] =
  if n == 0 then '{ 1.0 }
  else if n == 1 then x
  else '{ $x * ${ unrolledPowerCode(x, n - 1) } }

// Macro entry point
inline def power(x: Double, inline n: Int): Double =
  ${ powerCode('x, 'n) }

def powerCode(x: Expr[Double], n: Expr[Int])(using Quotes): Expr[Double] =
  unrolledPowerCode(x, n.valueOrAbort)
```

```scala ignore
// Usage (in a separate compilation unit from the macro definition above --
// a macro cannot be called in the same source file where it is defined)
power(3.14, 3)  // expands to: 3.14 * 3.14 * 3.14
```

### Lifting values into quotes

```scala
import scala.quoted.*

def liftExample(using Quotes): Expr[Int] =
  val expr2: Expr[Int] = Expr(1 + 1)  // lifts the value 2 into '{ 2 }
  // Compare with '{ 1 + 1 } which stages the computation
  expr2
```

Custom lifting via `ToExpr`:

```scala
import scala.quoted.*

given OptionToExpr: [T: {Type, ToExpr}] => ToExpr[Option[T]]:
  def apply(opt: Option[T])(using Quotes): Expr[Option[T]] =
    opt match
      case Some(x) => '{ Some[T](${ Expr(x) }) }
      case None    => '{ None }
```

### Extracting values from quotes

```scala
import scala.quoted.*

def optimize(n: Expr[Int])(using Quotes): Expr[Int] =
  n match
    case Expr(0) => '{ 0 }        // n is a known constant 0
    case Expr(v) => Expr(v * 2)   // n is a known constant, double it
    case _       => '{ $n * 2 }   // runtime -- generate multiplication
```

### Quote pattern matching (analytical macros)

```scala
import scala.quoted.*

// `power` is the macro defined earlier; its signature must be in scope to
// match against it in a quote pattern.
inline def power(x: Double, inline n: Int): Double = ${ powerCode('x, 'n) }
def powerCode(x: Expr[Double], n: Expr[Int])(using Quotes): Expr[Double] = x

def fusedPowCode(x: Expr[Double], n: Expr[Int])(using Quotes): Expr[Double] =
  x match
    case '{ power($y, $m) } =>             // structural decomposition
      fusedPowCode(y, '{ $n * $m })        // fuse: (y^m)^n => y^(n*m)
    case _ =>
      '{ power($x, $n) }
```

### Type variables in patterns

```scala
import scala.quoted.*

def fuseMapCode(x: Expr[List[Int]])(using Quotes): Expr[List[Int]] =
  x match
    case '{ ($ls: List[t]).map[u]($f).map[Int]($g) } =>
      '{ $ls.map($g.compose($f)) }   // fuse consecutive maps
    case _ => x
```

### Working with types

```scala
import scala.quoted.*

def emptyOf[T: Type](using Quotes): Expr[Option[T]] =
  // The type pattern refines the scrutinee but not the result type `T`, so
  // re-assert each branch's expression type with `asExprOf` (see Gotchas).
  Type.of[T] match
    case '[String]  => '{ Some("") }.asExprOf[Option[T]]
    case '[Int]     => '{ Some(0) }.asExprOf[Option[T]]
    case '[List[t]] => '{ Some(List.empty[t]) }.asExprOf[Option[T]]
    case _          => '{ None }
```

### Summoning implicits in macros

```scala
import scala.quoted.*
import scala.collection.immutable.{TreeSet, HashSet}

inline def setFor[T]: Set[T] =
  ${ setForExpr[T] }

def setForExpr[T: Type](using Quotes): Expr[Set[T]] =
  Expr.summon[Ordering[T]] match
    case Some(ord) => '{ new TreeSet[T]()($ord) }
    case _         => '{ new HashSet[T] }
```

## Interaction with Other Features

| Feature | Interaction |
|---|---|
| **`inline`** | Macros are defined as `inline def` with a body containing `${ ... }`. The inline mechanism is the user-facing entry point; splicing is hidden from end users. |
| **`transparent inline`** | A transparent inline macro can specialize its return type based on the generated code, enabling whitebox-style macros. |
| **`Type[T]`** | Required whenever a generic type `T` is used across staging levels. The compiler performs "type healing" to insert `Type` witnesses automatically. `Type[T <: AnyKind]` supports higher-kinded types. |
| **`Quotes`** | Every quote requires a `Quotes` context. Each splice provides a fresh `Quotes` to its body. `Quotes` also provides the entry point to the reflection API. |
| **Reflection API** | `quotes.reflect` exposes the full typed AST, enabling low-level tree inspection and construction beyond what quote patterns support. |
| **`ExprMap`** | A trait for transforming all sub-expressions of an `Expr`, useful for bottom-up or top-down rewrites of generated code. |
| **Compile-time ops** | `compiletime.error` can be called from macro implementations to produce custom compile errors. `constValue` / `erasedValue` complement macros for simpler type-level computations. |
| **Staging (`scala.quoted.staging`)** | The same `Expr`/`Type`/`Quotes` abstractions support runtime multi-stage programming via `staging.run`, using a `staging.Compiler` backed by the real Scala 3 compiler. |
| **Separate compilation** | The macro implementation method must be compiled before the call site. When defined in the same project, the compiler automatically detects and defers compilation of files that use macros not yet compiled. |

## Gotchas and Limitations

- **Separate compilation requirement.** The method called in a top-level splice must be already compiled. Cyclic dependencies between macro definition and use cause compilation failures.
- **Level consistency.** Local variables can only be used at the same staging level as their definition. A variable defined at level 0 cannot appear inside a quote (level 1) without being lifted, and a variable at level 1 cannot appear in a splice (level 0).
- **No cross-stage persistence of locals.** You cannot reference a local runtime variable directly inside a quote. Use `Expr(value)` to lift it or `'{ localVal }` if it is defined at the right level.
- **Scope extrusion.** Storing an `Expr` via mutable state and using it outside its defining splice scope causes a runtime error (checked with `-Xcheck-macros`). Each `Expr` tracks its scope.
- **`isInstanceOf[Expr[T]]` is unsound.** Due to erasure, runtime type checks on `Expr` ignore the type parameter. Use `isExprOf[T]` and `asExprOf[T]` instead.
- **Top-level splice restrictions.** A top-level splice must contain a single call to a compiled static method with arguments that are literals, quoted expressions, `Type.of` calls, or `Quotes` references. No nested splices in top-level splices.
- **Quote pattern closedness.** A `${ }` in a quote pattern only matches if the extracted expression is closed (does not refer to variables bound in the pattern). Use HOAS patterns `$f(y)` to capture expressions that reference pattern-bound variables.
- **Type variable convention.** In quote patterns, lowercase type names are automatically treated as type variables. Use backticks to refer to an existing type with a lowercase name.
- **`Expr` is covariant.** `Expr[B]` is a subtype of `Expr[A]` if `B <: A`. This is sound but means the static type may be less precise than the actual expression type.

## Recommended Libraries

| Library | Role | Link |
|---|---|---|
| **scalameta** | Syntax tree parsing and transformation; foundation for code analysis and generation tools | [scalameta.org](https://scalameta.org/) |
| **scalafix** | Rewrite rules and linting using semantic analysis; automated code migrations | [scalacenter.github.io/scalafix](https://scalacenter.github.io/scalafix/) |
| **bleep** | Build tool with macro-friendly compilation; first-class support for multi-stage builds | [github.com/oyvindberg/bleep](https://github.com/oyvindberg/bleep) |

## Related techniques and use cases

- [UC12](../usecases/UC12-compile-time.md) Compile-time code generation for boilerplate elimination (serializers, codecs, lenses).
- [UC09](../usecases/UC09-builder-config.md) Optimizing DSLs by fusing operations at compile time via quote pattern matching.
- [T05](T05-type-classes.md) Conditional implicit summoning in macros with `Expr.summon`.
- [UC12](../usecases/UC12-compile-time.md) Staged computation for performance-critical numeric code (power, polynomial evaluation).
- [UC12](../usecases/UC12-compile-time.md) Custom compile-time error messages for domain-specific validation.
- [T16](T16-compile-time-ops.md) Entry point: `inline def` + `${ ... }` connects inline (doc 17) to macros.
- [UC12](../usecases/UC12-compile-time.md) Runtime multi-stage programming with `scala.quoted.staging`.

## Release history

Scala 2.10 (2013) shipped experimental def macros. Scala 3.0 (2021) introduced a different macro API based on typed quotations, splices, and inline entry points. A macro can construct code as an `Expr[T]` and splice it into the caller. [Scala 2 def macro documentation](https://docs.scala-lang.org/overviews/macros/overview.html) [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on quotes and splices](https://docs.scala-lang.org/scala3/reference/metaprogramming/macros.html)
