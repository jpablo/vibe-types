# Named Type Arguments, `into`, Modularity, and Preview Syntax

> **Status in Scala 3.10.1** Named type arguments and modularity are experimental. `into` has been stable since Scala 3.9. Relaxed lambda syntax is in preview.

## What it is

**Named type arguments** let a caller specify type parameters by name. The compiler can infer the parameters the caller omits. **`into`** marks a type as a permitted target for a `scala.Conversion`. **Modularity** adds tracked class parameters, applied constructor types, and refined-type parents. **Relaxed lambda syntax** lets a lambda and its body start on the same line as a colon argument.

## What constraint it lets you express

A caller can fix a type argument by name and leave the remaining arguments to inference. A library can mark particular parameter or target types for implicit conversion. A tracked parameter lets a constructor result preserve the exact value of a field, so methods can use the field's dependent types.

## Compiler settings

| Feature | Setting for the example |
|---|---|
| Named type arguments | Import `scala.language.experimental.namedTypeArguments` or use `-language:experimental.namedTypeArguments`. |
| `into` | Use the default compiler settings. Import `scala.Conversion.into` for the short type name `into[T]`. The declaration modifier is available directly. |
| Modularity | Import `scala.language.experimental.modularity` or use `-language:experimental.modularity`. |
| Relaxed lambda syntax | Use `-preview`. The Scala CLI directive in the snippet passes this flag to the compiler. |

Use the specific opt-in for each experimental syntax example. The project-wide `-experimental` flag permits access to experimental definitions. With that flag alone, the named type argument and modularity snippets each fail. [Experimental definitions](https://docs.scala-lang.org/scala3/reference/other-new-features/experimental-defs.html) · [Named type arguments](https://docs.scala-lang.org/scala3/reference/experimental/named-typeargs.html) · [Modularity](https://docs.scala-lang.org/scala3/reference/experimental/modularity.html)

## Minimal snippets

Save a single snippet as `Example.scala`. Check it with `scala-cli compile --server=false --scala 3.10.1 Example.scala`.

### Name type arguments

The `keepSecond` function takes two values and returns the second. The first call specifies both type arguments by name in reverse order. The second call lets the compiler infer `A` from the integer argument.

```scala
import scala.language.experimental.namedTypeArguments

def keepSecond[A, B](first: A, second: B): B = second

val reordered = keepSecond[B = String, A = Int](1, "ready")
val inferred = keepSecond[B = String](1, "ready")
```

### Mark conversion targets with `into`

Suppose a display function takes a `Label` and callers sometimes have a string. An `into[Label]` parameter lets the compiler apply the string conversion at that call. The second example marks the `Rule` trait itself so functions that take a `Rule` can accept a string via `Conversion`. Both calls compile with `-feature -Werror`. Removing `into[...]` from the `Label` parameter makes the first call issue an implicit-conversion warning unless `implicitConversions` is enabled. [The `into` type and modifier](https://docs.scala-lang.org/scala3/reference/other-new-features/into.html)

```scala
import scala.Conversion.into

case class Label(text: String)
given Conversion[String, Label] = Label(_)
def show(label: into[Label]): String = label.text
val labelText = show("ready")

into trait Rule:
  def name: String

case class NamedRule(name: String) extends Rule
given Conversion[String, Rule] = NamedRule(_)
def showRule(rule: Rule): String = rule.name
val ruleName = showRule("ready")
```

### Track a constructor argument

A formatter specifies the type of value it can show. `IntFormat` specifies `Int`. The renderer tracks that exact formatter in its result type, so the compiler knows that `intRenderer.show` accepts an `Int`.

```scala
import scala.language.experimental.modularity

trait Format:
  type Value
  def show(value: Value): String

object IntFormat extends Format:
  type Value = Int
  def show(value: Int): String = value.toString

class Renderer(tracked val format: Format):
  def show(value: format.Value): String = format.show(value)

val intRenderer: Renderer(IntFormat) = Renderer(IntFormat)
val text = intRenderer.show(3)
```

### Use a preview lambda

The lambda below adds one to each number in a list. With `-preview`, the lambda and its body can follow the colon on the same line. Scala 3.10.1 still accepts the old `scala.language.experimental.relaxedLambdaSyntax` import and its `-language:experimental.relaxedLambdaSyntax` option with a deprecation warning. [Relaxed lambda syntax](https://docs.scala-lang.org/scala3/reference/preview/relaxed-lambdas.html)

```scala
//> using option "-preview"
val codes = List(1, 2).map: n => n + 1
```

## Interaction with other features

- **Type inference.** Named type arguments can appear in any order. Unspecified arguments use local type inference. Supply either all arguments by name or all by position within one type argument list.
- **`into` and `Conversion`.** The type constructor marks individual parameters. The modifier marks a class, trait, or opaque type alias as a conversion target. Both use a suitable `Conversion` when the argument needs adaptation. An `into` vararg parameter permits conversion of each element.
- **Parameter types inside a method.** In `show`, the body sees `label: Label`. The wrapper controls argument conversion at the call. Scala keeps `into` wrappers in contravariant positions, such as the parameter type of a callback.
- **`tracked` and dependent types.** A `tracked val` field refines the constructor result to preserve the argument value's type. With modularity enabled, Scala can infer tracking for a `val` parameter whose type has abstract type members. [T53](T53-path-dependent-types.md)
- **Applied constructor types.** `Renderer(IntFormat)` in a type position describes a renderer whose `format` field has the singleton type `IntFormat.type`.
- **Refined-type parents.** A class can extend a refined type directly. The compiler turns its refinements into members of the class.
- **Exported type members.** Modularity permits multiple traits to export type members and mix those traits together.

## Gotchas and limitations

- **`into` belongs to the target type.** A subclass of a type declared with `into` needs its own marker or an `into[Subclass]` parameter to allow conversions to the subclass without a feature warning.
- **Generic conversion targets.** When a method needs a conversion to a type parameter, an explicit type argument such as `into[Label]` can make the target eligible.
- **Tracked fields can narrow inferred types.** A mutable variable initialized with a tracked constructor result can infer a singleton refinement. Give the variable a wider type if it must later accept another result.

## Related techniques and use cases

- [T53](T53-path-dependent-types.md) covers the dependent types preserved by tracked parameters.
- [T05](T05-type-classes.md) covers associated types in type classes.
- [T42](T42-context-functions.md) covers context function types that can take `into` parameters.
- [T39](T39-notation-attributes.md) explains which scopes can use an experimental definition.
- [UC14](../usecases/UC14-extensibility.md) covers module composition.

## Release history

Scala 3.0 (2021) included an experimental switch for named type arguments. Scala 3.5 (2024) included the experimental modularity switch. The SIP-71 form of `into` entered preview in Scala 3.8 (2026) and became stable in Scala 3.9 (2026). [Scala 3.0.0 feature declarations](https://github.com/scala/scala3/blob/3.0.0/library/src/scala/runtime/stdLibPatches/language.scala#L1) · [Scala 3.5.0 feature declarations](https://github.com/scala/scala3/blob/3.5.0/library/src/scala/runtime/stdLibPatches/language.scala#L1) · [Scala 3.8 release](https://www.scala-lang.org/news/3.8/) · [Scala 3.9 release](https://www.scala-lang.org/news/3.9/)

Scala 3.10 (2026) introduced preview support for relaxed lambda syntax, `@unroll`, and referenceable package objects. Scala 3.10.1 added experimental method block end markers. Enable those markers with `import scala.language.experimental.methodBlockEndMarkers` or `-language:experimental.methodBlockEndMarkers`. [Scala 3.10 release](https://www.scala-lang.org/news/3.10/) · [Scala 3.10.1 release](https://www.scala-lang.org/news/3.10.1/)
