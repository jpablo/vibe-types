# Serialization Codecs

## The Constraint

Derivation requires a codec for each field. Decoding still checks external JSON at run time. Validate domain constraints during decoding so a successful result carries those guarantees.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| Type class derivation (`derives`) | One-keyword automatic codec generation for ADTs | [-> T06](../catalog/T06-derivation.md) |
| Mirror (ProductOf / SumOf) | Compiler-generated structural descriptions for manual derivation | [-> T06](../catalog/T06-derivation.md) |
| Inline / compiletime | Compile-time selection of field codecs | [-> T16](../catalog/T16-compile-time-ops.md) |
| Macros | Full compile-time code generation when inline is insufficient | [-> T17](../catalog/T17-macros-metaprogramming.md) |
| Match types | Compute codec types from structure (e.g., field type -> wire format) | [-> T41](../catalog/T41-match-types.md) |

## Patterns

### 1 — Derive a JSON codec with a validated field

Add `io.circe::circe-parser:0.14.17` to the Scala CLI dependencies. Circe supplies the JSON parser and printer. The port decoder checks the numeric range. Its error retains the path to the field.

The wire format carries a `version` field. The decoder checks the version before the other fields. `withStrictDecoding` makes the decoder reject an unknown field. A default decoder ignores it.

```scala,run
//> using dep "io.circe::circe-parser:0.14.17"
import io.circe.{Codec, Decoder, Encoder}
import io.circe.derivation.{Configuration, ConfiguredCodec}
import io.circe.parser.decode
import io.circe.syntax.*

object Ports:
  opaque type Port = Int
  def from(n: Int): Either[String, Port] =
    Either.cond(n >= 1 && n <= 65535, n, "port outside 1..65535")
  private val decoder: Decoder[Port] = Decoder.decodeJson.emap { json =>
    json.asNumber.flatMap(_.toInt).toRight("port must be a JSON integer").flatMap(from)
  }
  given Codec[Port] = Codec.from(decoder, Encoder.encodeInt)

object Versions:
  opaque type Version = Int
  val current: Version = 1
  private val decoder: Decoder[Version] =
    Decoder.decodeInt.emap(n => Either.cond(n == current, n, s"unsupported version $n"))
  given Codec[Version] = Codec.from(decoder, Encoder.encodeInt)

import Ports.Port
import Versions.Version
import Ports.given
import Versions.given

case class Config(version: Version, host: String, port: Port)
object Config:
  // withStrictDecoding rejects a field that Config does not declare.
  private given Configuration = Configuration.default.withStrictDecoding
  private val fields: Codec.AsObject[Config] = ConfiguredCodec.derived
  // Check the version first, so that a newer message reports its version.
  given Codec.AsObject[Config] =
    Codec.AsObject.from(Decoder[Version].at("version").flatMap(_ => fields), fields)

@main def codecExample(): Unit =
  val host = "api\"\\node\n\t"
  val cfg = Config(Versions.current, host, Ports.from(443).toOption.get)
  val wire = cfg.asJson.noSpaces
  assert(decode[Config](wire) == Right(cfg))
  assert(decode[Config]("""{"version":1,"host":"x","port":443,"extra":true}""").isLeft)
  val newer = decode[Config]("""{"version":2,"host":"x","port":443,"tls":true}""")
  assert(newer.swap.exists(_.getMessage.contains("unsupported version 2")))
  assert(decode[Config]("""{"host":"x","port":443}""").isLeft)
  assert(decode[Config]("""{"version":1,"host":"x"}""").isLeft)
  assert(decode[Config]("""{"version":1,"host":"x","port":"443"}""").isLeft)
  assert(decode[Config]("""{"version":1,"host":"x","port":0}""").isLeft)
  assert(decode[Config]("""{"version":1,"host":"x","port":1.5}""").isLeft)
  assert(decode[Config]("""{"version":1,"host":"x","port":65536}""").isLeft)
```

### 2 — Inspect product fields with Mirror.ProductOf

This product example pairs each label with a field value for inspection. The resulting map has no decoder.

```scala
import scala.deriving.Mirror
import scala.compiletime.{erasedValue, summonInline}

trait Encoder[A]:
  def encode(a: A): Map[String, Any]

object Encoder:
  given Encoder[String] with
    def encode(a: String) = Map("value" -> a)
  given Encoder[Int] with
    def encode(a: Int) = Map("value" -> a)

  inline given derived[A](using m: Mirror.ProductOf[A]): Encoder[A] =
    new Encoder[A]:
      def encode(a: A): Map[String, Any] =
        val elems  = a.asInstanceOf[Product].productIterator.toList
        val labels = labelsOf[m.MirroredElemLabels]
        labels.zip(elems).toMap

  inline def labelsOf[T <: Tuple]: List[String] =
    inline erasedValue[T] match
      case _: EmptyTuple     => Nil
      case _: (head *: tail) =>
        scala.compiletime.constValue[head].toString :: labelsOf[tail]

case class Point(x: Int, y: Int) derives Encoder

val m = summon[Encoder[Point]].encode(Point(1, 2))
// Map("x" -> 1, "y" -> 2)
```

### 3 — Derive a product writer from field writers

Each field writer returns a JSON value. Circe's printer escapes field names and string values. Inline recursion selects each writer at compile time. Building the object still allocates at run time.

```scala,run
//> using dep "io.circe::circe-parser:0.14.17"
import io.circe.Json
import io.circe.parser.parse
import scala.compiletime.{constValue, erasedValue, summonInline}
import scala.deriving.Mirror

@FunctionalInterface
trait Write[A]:
  def write(value: A): Json

object Write:
  given Write[Int] = Json.fromInt
  given Write[String] = Json.fromString

  inline def fields[Ts <: Tuple, Ls <: Tuple](p: Product, i: Int): List[(String, Json)] =
    inline (erasedValue[Ts], erasedValue[Ls]) match
      case _: (EmptyTuple, EmptyTuple) => Nil
      case _: (t *: ts, l *: ls) =>
        val label = constValue[l].toString
        val value = summonInline[Write[t]].write(p.productElement(i).asInstanceOf[t])
        (label -> value) :: fields[ts, ls](p, i + 1)

  inline def derived[A <: Product](using m: Mirror.ProductOf[A]): Write[A] =
    a => Json.fromFields(fields[m.MirroredElemTypes, m.MirroredElemLabels](a, 0))

case class Endpoint(host: String, port: Int) derives Write

@main def writerExample(): Unit =
  val value = Endpoint("line\n\"quoted\"\\", 443)
  val wire = summon[Write[Endpoint]].write(value).noSpaces
  assert(parse(wire).flatMap(_.hcursor.get[String]("host")) == Right(value.host))
```

### 4 — Compile-time schema validation

This example checks the number of fields. Its simple comma-separated output assumes that field values contain no commas, quotes, or line breaks.

```scala
import scala.compiletime.ops.int.*

// Type-level field count, computed from a product's element-types tuple:
type FieldCount[Elems <: Tuple] = scala.Tuple.Size[Elems]

// Type-level "has at least N fields" predicate:
type HasAtLeast[Elems <: Tuple, N <: Int] =
  scala.Tuple.Size[Elems] >= N =:= true

// Constrain a codec to only work on types with >= 2 fields
inline def toCsv[A](a: A)(
  using m: scala.deriving.Mirror.ProductOf[A],
        ev: HasAtLeast[m.MirroredElemTypes, 2]
): String =
  a.asInstanceOf[Product].productIterator.mkString(",")

case class Row(id: Int, name: String, score: Int)
toCsv(Row(1, "Ada", 100))     // compiles — 3 fields >= 2
// case class Solo(x: Int)
// toCsv(Solo(1))              // compile error — 1 field < 2
```

## Scala 2 Comparison

| Technique | Scala 2 | Scala 3 |
|---|---|---|
| Automatic derivation | Shapeless `Generic` + `LabelledGeneric`; complex implicit chains | `derives` keyword + `Mirror` — built into the language |
| Field iteration | `HList` folding with `Poly`; steep learning curve | `inline erasedValue` + `Tuple` — reads like normal Scala |
| Sum type derivation | `Generic.Aux[A, Repr]` with `Coproduct` | `Mirror.SumOf` with `ordinal`; `enum` seals the hierarchy |
| Compile-time reflection | Macro-based `TypeTag`, `WeakTypeTag` — fragile across versions | `Mirror` + `constValue` — stable compiler API |
| Generated codecs | Required macro annotations (e.g., `@JsonCodec`) | `inline` unrolling — no macro annotation needed |

## When to Use Which Feature

**Use `derives`** as the default. If a library supports it, a single keyword gives you a codec with no boilerplate. This covers the vast majority of product and sum types.

**Use `Mirror` directly** when you are building a codec library or need custom derivation logic (renaming fields, skipping defaults, transforming enums). `Mirror.ProductOf` and `Mirror.SumOf` give you the structural metadata.

**Use `inline` + `compiletime`** when you want to select field writers without runtime reflection. The compiler unrolls field access into straight-line code.

**Reach for macros** when inline derivation hits limitations — e.g., generating companion objects, producing custom error messages, or handling recursive types that exceed inline recursion depth.

**Use match types** for schema-level constraints (minimum field counts, field type restrictions) that should be enforced before the codec is even instantiated.
