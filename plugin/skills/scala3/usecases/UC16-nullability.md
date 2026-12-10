# Nullability and Optionality

## 1. The Constraint

**Drastically reduce NPEs through the type system.**
With `-Yexplicit-nulls`, ordinary Scala reference types exclude `null`. Nullability must be declared explicitly in the type, and every nullable value must be checked before use. The compiler rejects code that dereferences a potentially-null reference without proof of non-nullness. The guarantee is not total: a non-nullable field can still hold `null` during construction before its initializer runs (use `-Wsafe-init` to detect this), and Java-interop flexible types can let `null` slip through at the boundary.

## 2. Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| Explicit nulls | Under `-Yexplicit-nulls`, `Null` is no longer a subtype of reference types; nullable values must be typed `T \| Null`. | [-> T13](../catalog/T13-null-safety.md) |
| Union types | `T \| Null` is the standard encoding of "nullable T," reusing first-class union types. | [-> T02](../catalog/T02-union-intersection.md) |
| Opaque types | Wrap nullable representations with a safe API that hides the `null` from callers. | [-> T03](../catalog/T03-newtypes-opaque.md) |
| Flow typing | A null check narrows a stable reference in the non-null branch. | [T13](../catalog/T13-null-safety.md) |

## 3. Patterns

### Pattern A: Enabling Explicit Nulls

Enable `-Yexplicit-nulls` in the compiler options. Every reference type `T` becomes non-nullable. To express nullability, use `T | Null`.

```scala
//> using option "-Yexplicit-nulls"

val name: String = "Ada"
// val bad: String = null      // error: found Null, required String

val nullable: String | Null = null  // ok

// Cannot call methods directly on nullable types:
// nullable.length  // error: length is not a member of String | Null

// Flow-sensitive narrowing after a null check:
if nullable != null then
  println(nullable.length)  // ok: nullable is refined to String here

// Assert non-null with .nn (throws NPE if null):
val forced: String = nullable.nn
```

### Pattern B: `T | Null` for Nullable Values and `.nn` for Assertion

Model nullable data explicitly. Use a null check or a match to obtain a value. The `.nn` assertion throws if the value is null.

```scala
//> using option "-Yexplicit-nulls"
def findUser(id: Long): User | Null =
  if id > 0 then User(id, "found") else null

case class User(id: Long, name: String)

// Pattern match to handle both cases:
findUser(42) match
  case u: User => println(u.name)
  case null    => println("not found")

// Convert to Option for idiomatic Scala:
val maybeUser: Option[User] = findUser(42) match
  case null => None
  case u: User => Some(u)

// Chain with .nn when you are certain it is non-null:
val user: User = findUser(42).nn  // throws NPE if null
```

### Pattern C: Java Interop with Nullability Annotations

Java methods return flexible types by default. Recognized `@NonNull` / `@Nullable` annotations refine the types at the Scala boundary.

```scala ignore
// ignore: demonstrates Java-interop flexible types — requires the annotated
// Java classes `Repository`/`User` on the classpath so the compiler can read
// @Nullable/@NonNull and produce `T | Null` / `T`. That behavior cannot be
// reproduced by an isolated pure-Scala snippet, which is the point of the example.

// Given Java code:
//   public class Repository {
//     @Nullable public User findById(long id) { ... }
//     @NonNull  public List<User> findAll() { ... }
//   }

// In Scala 3 with explicit nulls:
val repo = Repository()

val user: User | Null = repo.findById(1)  // @Nullable => T | Null
val all: java.util.List[User] = repo.findAll()  // @NonNull => T (non-nullable)

// Without annotations, Java types are flexible (T?) --
// assignable to either T or T | Null depending on context.
// Use -Yno-flexible-types to force everything to T | Null for maximum safety.

// Escape hatch for gradual migration:
import scala.language.unsafeNulls
val unsafeUser: User = repo.findById(1)  // compiles, but may NPE
```

### Pattern D: Narrow a nullable reference

```scala,run
//> using option "-Yexplicit-nulls"
def nonNull[A <: AnyRef](value: A | Null): Option[A] =
  if value == null then None else Some(value)

@main def nullExample(): Unit =
  val present: Option[String] = nonNull[String]("ok")
  assert(present.contains("ok"))
  assert(nonNull[String](null).isEmpty)
```

## 4. Scala 2 Comparison

| Aspect | Scala 2 | Scala 3 with explicit nulls |
|---|---|---|
| Null subtyping | `Null <: AnyRef`. Every reference variable can hold `null`. | `Null <: Any` only. `String` does not accept `null`. |
| Expressing nullability | Convention: use `Option[T]`. But nothing prevents `val s: String = null`. | Type system: `T \| Null` for nullable, `T` for non-nullable. The compiler enforces it. |
| Java interop | All Java reference types implicitly nullable; no compile-time check. | Flexible types (`T?`) bridge the gap. `@Nullable` / `@NonNull` annotations are recognized. |
| Flow typing | Not available. Null checks did not narrow the type. | After `if x != null`, `x` is refined to non-nullable in the branch body. |
| Gradual migration | No migration path -- `null` was always valid. | `unsafeNulls` import allows treating `T \| Null` as `T` during migration. |

## 5. When to Use Which Feature

| If you need... | Prefer |
|---|---|
| Project-wide null safety | Enable **`-Yexplicit-nulls`** (Pattern A). Let the compiler find every unhandled null. |
| Idiomatic nullable return values | Use **`T \| Null`** at API boundaries and convert to **`Option`** immediately (Pattern B). |
| Safe Java interop | Annotate Java code with **`@NonNull`** / **`@Nullable`** (Pattern C). Use `-Yno-flexible-types` for strictest checking. |
| Generic nullable references | Use **flow typing** (Pattern D) to return `Option[A]`. |
| Gradual migration from Scala 2 | Start with **`unsafeNulls`** import in files that are not yet migrated; remove it file by file. |
| A safe wrapper over a nullable representation | Use an **opaque type** whose companion provides a smart constructor that rejects `null`, hiding the representation from callers. |
