# T39 · Notation, attributes, and compiler directives

**Notation** gives source text a meaning through syntax expansion. An **attribute** marks a declaration and can require the checker to enforce a property. A **compiler option** can change a rule over a larger scope, such as a file or project.

## Expand notation

```text
the current scope defines notation n
expand(n) yields expression e
Γ ⊢ e : A
──────────────────────────────────────────────────────────  Notation
Γ ⊢ n : A
```

## Check a marked declaration

```text
declaration d has attribute a
a requires property P of d or its uses
the checker establishes P at the applicable use or declaration
──────────────────────────────────────────────────────────  Attribute check
the annotated declaration or use passes this check
```

An option sets the rules that apply to every declaration or expression within its scope. See [T43](T43-experimental-preview.md) for checks on the compiler environment.

## Check a reference that requires permission

An attribute can restrict where code refers to a definition. Let `P` name the required permission and let `E` give the compiler settings that apply at the reference. An enclosing declaration or a compiler option can supply the permission if the language defines that scope rule.

```text
d : A is visible in Γ
d requires permission P at its use site
the use site has P under E
──────────────────────────────────────────────────────────  Admit a restricted reference
E ; Γ ⊢ d : A
```

The declaration supplies the type. The ordinary typing rules check any call through the reference.

## Example of notation and compiler instructions

Suppose a program needs a short expression for doubling a natural number. Lean's local notation `twiceNat(3)` expands to addition with `3` in both positions. The ordinary addition types apply after expansion.

If a wrapper must share a field's representation, Rust's `repr(transparent)` checks the representation conditions. The single-field wrapper passes and the pair of two `u32` fields fails. A compiler option can instead affect how the checker handles a possibly empty array. With TypeScript's `noUncheckedIndexedAccess`, the function that reads the first string needs a fallback when no element is present.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `@tailrec` | The compiler verifies that the recursive call is in tail position. | [Scala 3 T39](../../plugin/skills/scala3/catalog/T39-notation-attributes.md) |
| Python | `@final` | Pyright reports a subclass of a class declared final. | [Python T32](../../plugin/skills/python/catalog/T32-immutability-markers.md) |
| Rust | Representation attribute | `repr(transparent)` rejects a wrapper containing two nonzero-sized data fields. | [Rust T03](../../plugin/skills/rust/catalog/T03-newtypes-opaque.md) |
| Lean 4 | Local notation | The notation expands to a natural-number addition, checked by the ordinary rules. | [Lean 4 T39](../../plugin/skills/lean/catalog/T39-notation-attributes.md) |
| TypeScript | Compiler option | With the project's `noUncheckedIndexedAccess`, array lookup may return `undefined`. | [TypeScript T13](../../plugin/skills/typescript/catalog/T13-null-safety.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
import scala.annotation.tailrec
@tailrec def count(n: Int, acc: Int): Int =
  if n <= 0 then acc else count(n - 1, acc + 1)
```

### Python

```python
from typing import final

@final
class Token: pass

class Child(Token):  # error[reportGeneralTypeIssues]
    pass
```

### Rust

```rust
#[repr(transparent)]
struct Id(u32);

#[repr(transparent)]
struct Pair(u32, u32); // error[E0690]
```

### Lean 4

```lean
local notation "twiceNat(" n ")" => Nat.add n n
example : twiceNat(3) = 6 := rfl
```

### TypeScript

```typescript
function head(xs: string[]): string {
  return xs[0]; // error[TS2322]
}
function headOr(xs: string[], fallback: string): string {
  return xs[0] ?? fallback;
}
```

</details>

## Experimental scope in Scala 3.10.1

Suppose a library is trying a new counter operation. It marks the method `next` with `@experimental` to restrict who can call it. The annotation on `result` gives its initializer permission to call `next`. Save the first block as `Example.scala` and run `scala-cli compile --server=false --scala 3.10.1 Example.scala`. Remove `@experimental` from `result` and the compiler rejects the call because `next` is experimental. Passing `-experimental` marks top-level definitions as experimental and accepts that same call. A package-level import such as `import scala.language.experimental.namedTypeArguments` can also give its top-level definitions that scope. [Experimental definitions](https://docs.scala-lang.org/scala3/reference/other-new-features/experimental-defs.html)

An override has a further check. Callers can use `toString` through its stable base declaration. Scala rejects an override that adds `@experimental` to the method with `E164`. [Experimental overriding](https://docs.scala-lang.org/scala3/reference/other-new-features/experimental-defs.html#experimental-overriding)

<details>
<summary>Compiler examples for experimental scope</summary>

```scala
import scala.annotation.experimental

@experimental def next(count: Int): Int = count + 1

@experimental val result = next(1)
```

```scala
import scala.annotation.experimental

final class Counter:
  @experimental override def toString: String = "count" // error[E164]
```

</details>

## Origins and further reading

Python 2.4 adopted decorators in 2004. The design lets a programmer apply a function to a declaration using the `@` syntax. PEP 591 later used decorator syntax for `@final`, which asks a type checker to enforce a restriction on inheritance or overriding. Rust RFC 1758 proposed `repr(transparent)` in 2016 to control how a wrapper is represented. [PEP 318: Decorators for Functions and Methods](https://peps.python.org/pep-0318/) · [PEP 591: Adding a Final Qualifier to Typing](https://peps.python.org/pep-0591/) · [Rust RFC 1758: Transparent representation](https://rust-lang.github.io/rfcs/1758-repr-transparent.html)

Sebastian Ullrich and Leonardo de Moura described Lean 4's hygienic syntax expansion in 2020. A notation can expand into an ordinary term that the checker then analyzes. TypeScript 4.1, also in 2020, added `noUncheckedIndexedAccess` as a compiler setting for stricter checks on lookups. [Beyond Notations](https://arxiv.org/abs/2001.10490) · [TypeScript 4.1 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-1.html#checked-indexed-accesses---nouncheckedindexedaccess)

[Type System Notation](README.md)
