# Explicit Nulls (`T | Null`, `.nn`, `unsafeNulls`)

> **Status in Scala 3.10.1** Experimental | **Since:** Scala 3.0

## What it is

Explicit nulls is an experimental compiler mode. With `-Yexplicit-nulls`, Scala removes the subtype relationship between `Null` and ordinary reference types such as `String`. In this hierarchy, `Null` remains a subtype of `Matchable` and `Any`.

## What constraint it lets you express

**A reference type such as `String` can exclude `null`.** Express a nullable string as `String | Null` and check for `null` before accessing its members. Java flexible types and `unsafeNulls` allow existing Java or unchecked Scala APIs to interoperate with this mode.

## Minimal snippet

Enable the check with `-Yexplicit-nulls`. The Scala CLI directive in the snippet passes that flag. Scala 3.10.1 accepts the first assignment under default settings, with `-experimental` alone, or with `-preview` alone. With `-Yexplicit-nulls`, it reports E007. [Explicit nulls](https://docs.scala-lang.org/scala3/reference/experimental/explicit-nulls.html)

```scala
//> using option "-Yexplicit-nulls"

// With explicit nulls, `Null` is no longer a subtype of `String`: a bare
// `null` is rejected and a nullable reference must be written `String | Null`.
@main def explicitNullsDemo(): Unit =
  val x: String = null          // error[E007]: found Null, required String
  val y: String | Null = null   // ok

  // Cannot call methods on a nullable type directly:
  // y.trim                     // would not compile — trim is not a member of String | Null

  // Option 1: flow typing via a null check
  if y != null then
    val len = y.trim.length     // ok, y: String in this branch

  // Option 2: assert non-null with .nn
  val z: String = y.nn          // compiles; throws NPE at runtime if y is null
```

## Interaction with other features

- **Union types.** Nullability is encoded as `T | Null`, reusing Scala 3's first-class union type mechanism. All union-type rules (pattern matching, subtyping) apply directly. [T02](T02-union-intersection.md)
- **Flow typing.** The compiler performs flow-sensitive narrowing: after `if x != null`, `x` is refined to non-nullable within the `then` branch. This extends to `&&`, `||`, `!`, `match` case guards, and `assert`.
- **Java interop / flexible types.** Java-originated reference types are loaded as _flexible types_ (`T?`) with bounds `T | Null <: T? <: T`. This lets them be used as either nullable or non-nullable depending on context, aligning Scala's safety guarantees with Java's. Flexible types are non-denotable (compiler-only). Recognized `@NotNull` annotations (e.g., `@org.jetbrains.annotations.NotNull`) suppress nullification.
- **`unsafeNulls` escape hatch.** Importing `scala.language.unsafeNulls` (or setting `-language:unsafeNulls`) allows `T | Null` to be used as `T` without null checks, enabling gradual migration from Scala 2 or unchecked Scala 3 code.
- **Pattern matching.** Match cases like `case _: String =>` narrow a `String | Null` scrutinee to `String` in the body. [T14](T14-type-narrowing.md)
- **Mutable variables.** Local mutable variables can be tracked for nullability as long as they are not captured or mutated by closures.

## Gotchas and limitations

1. **Unsoundness from uninitialized fields.** Fields in a class start as `null` before their initializer runs, so a non-nullable field can temporarily hold `null` during construction. The `-Wsafe-init` flag can detect this.
2. **No tracking of mutable-variable prefixes.** If `x` is mutable, the compiler cannot track nullability of paths like `x.a`.
3. **No aliasing inference.** `if s != null && s == s2` will narrow `s` but not `s2`, even though they are equal.
4. **`.nn` on mutable variables.** Using `.nn` directly on a mutable variable may introduce an unknown type into the variable's inferred type; prefer a null check instead.
5. **Flexible types are non-denotable.** You cannot write `T?` in source code; only the compiler constructs flexible types when loading Java definitions. Use `-Yno-flexible-types` to get `T | Null` union types instead.
6. **`unsafeNulls` is not equivalent to regular Scala.** Generic Java methods returning `T | Null` where `T` is a type parameter still require `.nn` even under `unsafeNulls`, because the compiler cannot confirm `T` is a reference type.

## Related techniques and use cases

- [T02](T02-union-intersection.md) Nullable Scala references use the union type `T | Null`.
- [T14](T14-type-narrowing.md) Match types and pattern matching integrate with null narrowing.
- [UC16](../usecases/UC16-nullability.md) Java interop patterns: wrapping legacy APIs that return nullable values with safe Scala facades.
- [T27](T27-erased-phantom.md) Erased evidence can carry compile-time constraints. Validate nullable Java values at the boundary.

## Release history

Scala 3.0 (2021) shipped explicit nulls as an opt-in experiment. Under `-Yexplicit-nulls`, a nullable reference can be expressed as `T | Null`. Scala 3.8 (2026) expanded nullable annotations in the standard library. The compiler's explicit null checking remains opt-in. [Scala 3.0.0 release](https://scala-lang.org/download/3.0.0.html) [Scala 3 reference on explicit nulls](https://docs.scala-lang.org/scala3/reference/experimental/explicit-nulls.html) [Scala 3.8 announcement](https://www.scala-lang.org/news/3.8/)
