# T51 · Totality and partial functions

Return the first element of a sequence, if present. The empty case must have an outcome. A totality claim also requires that computation finishes for every admitted input.

```text
head?([]) ⇓ None       head?(x :: xs) ⇓ Some(x)
───────────────────────────────────────────────
∀ xs : List[A]. ∃ r : Option[A]. head?(xs) ⇓ r
```

`⇓` means evaluation finishes with the result on the right. The two equations cover all list values and return immediately. An option makes the empty outcome expressible. Its presence in a signature alone does not prove termination or rule out an exception in the body.

## What happens for an empty input?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Optional result | `headOption` covers an empty list. The checker also admits a throwing implementation with the same signature. | [Scala 3 T13](../../plugin/skills/scala3/catalog/T13-null-safety.md) |
| Python | Explicit empty branch | The test selects `None` before indexing. Python type annotations also permit raising an exception. | [Python T13](../../plugin/skills/python/catalog/T13-null-safety.md) |
| Rust | Optional borrow | `first()` covers empty slices. A diverging expression can inhabit the same function body. | [Rust T13](../../plugin/skills/rust/catalog/T13-null-safety.md) |
| Lean 4 | Total pattern definition | The two equations cover both list constructors and make no recursive call. A `partial def` can bypass termination checking and remains opaque to kernel reduction. | [Lean 4 T51](../../plugin/skills/lean/catalog/T51-totality.md) |
| TypeScript | Possibly absent result | Indexed access may produce `undefined`. The same annotation also admits a function that throws. | [TypeScript T13](../../plugin/skills/typescript/catalog/T13-null-safety.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
def headOpt[A](xs: List[A]): Option[A] = xs.headOption
def broken[A](xs: List[A]): Option[A] = throw new Exception("missing")
```

### Python

```python
def head_opt[A](xs: list[A]) -> A | None:
    return xs[0] if xs else None

def broken[A](xs: list[A]) -> A | None:
    raise LookupError("missing")
```

### Rust

```rust
fn head_opt<T>(xs: &[T]) -> Option<&T> { xs.first() }
fn broken<T>(_: &[T]) -> Option<&T> { panic!("missing") }
```

### Lean 4

```lean
def headOpt {α : Type} : List α → Option α
  | [] => none
  | x :: _ => some x
example : headOpt ([] : List Nat) = none := rfl
example : headOpt [3] = some 3 := rfl

def badHead (xs : List Nat) : Nat :=
  match xs with -- error: Missing cases
  | x :: _ => x
```

### TypeScript

```typescript
function headOpt<T>(xs: readonly T[]): T | undefined { return xs[0]; }
function broken<T>(xs: readonly T[]): T | undefined { throw new Error("missing"); }
```

</details>

[Type System Notation](README.md)
