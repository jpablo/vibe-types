# Erased Definitions (`erased` parameters, `erased` vals, `compiletime.Erased`)

> **Status in Scala 3.10.1** Experimental | **Since:** Scala 3.0 (`erased` parameters) and Scala 3.7.3 (`Erased` base trait).

## What it is

Erased definitions are an experimental feature (`import scala.language.experimental.erasedDefinitions`) that allows parameters and `val` definitions to be marked `erased`, meaning they exist only at compile time and are completely removed before code generation. An erased parameter serves as compile-time evidence -- the compiler verifies it can be constructed, but no runtime object is ever allocated or passed. This enables zero-cost type-level programming where evidence types such as type class witnesses, state machine tokens, and capability markers carry no runtime overhead whatsoever.

## What constraint it lets you express

**A function can require compile-time proof (evidence) of an arbitrary type-level property without paying any runtime cost for that proof.** The `erased` modifier guarantees that evidence values are checked during compilation and then stripped entirely, producing bytecode with no trace of the evidence parameters.

## Minimal snippet

The package-level import enables `erased` in this file. Use `-language:experimental.erasedDefinitions` to enable the same feature through the compiler. With `-experimental` alone, the compiler rejects the `erased` parameter syntax. [Erased definitions](https://docs.scala-lang.org/scala3/reference/experimental/erased-defs.html)

```scala
import scala.language.experimental.erasedDefinitions

// State machine: only valid transitions compile
sealed trait State
final class On extends State
final class Off extends State

class IsOff[S <: State]
object IsOff:
  inline given IsOff[Off]()

class IsOn[S <: State]
object IsOn:
  inline given IsOn[On]()

class Machine[S <: State]:
  def turnOn(using erased isOff: IsOff[S]): Machine[On] = Machine[On]()
  def turnOff(using erased isOn: IsOn[S]): Machine[Off] = Machine[Off]()

@main def test =
  val m = Machine[Off]()
  val m1 = m.turnOn       // ok
  val m2 = m1.turnOff     // ok
  // m1.turnOn             // error: State must be Off
  // m2.turnOff            // error: State must be On
```

Scala 3.10.1 requires a name for an explicit `erased` method parameter. At runtime, `turnOn` and `turnOff` take zero arguments because the compiler erases the evidence.

## Interaction with other features

- **Given instances and context bounds.** A context bound such as `[T: CanSerialize]` adds a `using` parameter. The compiler erases that parameter if `CanSerialize` extends `compiletime.Erased`.
- **Inline and pure expressions.** Arguments to erased parameters must be _pure expressions_ (constants, non-lazy immutable vals, or constructor applications with no initializer). Inline given definitions satisfy this after inlining, which is why erased evidence typically uses `inline given`.
- **`CanThrow` capabilities.** The `CanThrow[E]` class used for safer exceptions extends `Erased`, making exception capabilities zero-cost at runtime. [UC08](../usecases/UC08-error-handling.md)
- **`CanEqual` (multiversal equality).** The `CanEqual` evidence for equality checking is a candidate for becoming `Erased`, removing its runtime footprint. [T20](T20-equality-safety.md)
- **Function types.** Erased parameters are reflected in function types: `(erased T, U) => R` is a distinct type from `(T, U) => R`, with no subtype relation between them. Polymorphic function literals may carry erased parameters too — both `[T] => (erased e: Ev, t: T) => t` and the context-function form `[T] => (t: T) => (erased e: Ev) ?=> t` type-check and run.
- **Overriding.** Erased and non-erased parameters must match exactly in overrides; you cannot change a parameter from erased to non-erased or vice versa.

## Gotchas and limitations

1. **Purity requirement.** Arguments passed to erased parameters must be pure. Side-effecting expressions, non-inline method calls, and lazy vals are rejected. This prevents "faking" evidence via `null.asInstanceOf[Evidence]` or recursive definitions.
2. **Cannot use erased values in computation.** An erased parameter cannot appear in non-erased expressions. It can only be forwarded to another erased parameter or used in the path of a dependent type.
3. **No `lazy val`, `var`, or `object`.** The `erased` modifier cannot appear on lazy vals, mutable variables, or object definitions.
4. **No call-by-name.** Erased parameters cannot be call-by-name (`erased` cannot combine with `=> T`).
5. **`erasedValue` vs `unsafeErasedValue`.** `compiletime.erasedValue[T]` is an erased reference that must be eliminated by inlining; it is not a pure expression and cannot persist as erased evidence. The escape hatch `scala.caps.unsafe.unsafeErasedValue[T]` counts as pure but should only be used when safety can be proven by other means.
6. **Overloading after erasure.** Methods whose signatures differ only in erased parameters may collide after erasure, since erased parameters are removed.

## Related techniques and use cases

- [T58](T58-witness-evidence.md) Type class evidence (e.g., `CanEqual`, `Ordering`) can be erased for zero-overhead constraints.
- [UC16](../usecases/UC16-nullability.md) Explicit nulls: erased capabilities compose with null-safe types for comprehensive static checking.
- [UC08](../usecases/UC08-error-handling.md) `CanThrow` capabilities for safer exceptions are the flagship use of erased definitions.
- [UC13](../usecases/UC13-state-machines.md) Phantom types / state machines use erased evidence to enforce valid state transitions at zero runtime cost.

## Release history

Scala 3.0 (2021) included experimental `erased` parameters. Scala 3.7.3 (2025) added the `scala.compiletime.Erased` base trait, which lets the compiler recognize types whose values are erased in eligible definitions. The `erasedDefinitions` language feature remains experimental. [Scala 3.0.0 feature declarations](https://github.com/scala/scala3/blob/3.0.0/library/src/scala/runtime/stdLibPatches/language.scala#L1) [Scala 3.7.3 release notes](https://github.com/scala/scala3/releases/tag/3.7.3) [Scala 3 reference on erased definitions](https://docs.scala-lang.org/scala3/reference/experimental/erased-defs.html)
