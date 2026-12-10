# T51 · Totality and partial functions

A **total function** returns a result for every admitted input. A **partial function** can fail to return a result for some of its inputs. To check totality, establish coverage and successful termination.

## Check a total result

Write `e ⇓ r` when evaluating expression `e` finishes with result `r`.

```text
the cases of f cover all inputs of type A
in each covered case, f(x) finishes with an r : B
──────────────────────────────────────────────────────────  Total function
for every x : A, there is an r : B with f(x) ⇓ r
```

A recursive case needs a reason why its evaluation finishes. See [T28](T28-termination.md). An optional result can express absence as a value. Its type alone does not establish that the body returns.

## Example of finding the first list element

Suppose a caller wants the first item in a list that may be empty. The operation returns `None` on the empty list and `Some(x)` on a list beginning with `x`. These cases cover all lists and finish directly. To return an element without an option, Lean's `List.head` takes evidence that the list is nonempty. Without that restriction, covering only the nonempty pattern fails.

The functions called `broken` have the same optional result types as their successful counterparts and throw or panic instead of returning normally.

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
example : ([3] : List Nat).head (by decide) = 3 := rfl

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

## Origins and further reading

David A. Turner proposed a discipline of total functional programming in 1995 and gave a fuller account in 2004. It requires functions to give results throughout their declared domains and uses restrictions on recursion to ensure termination. One way to make a list operation total is to include an explicit result for the empty case. [Elementary Strong Functional Programming](https://kar.kent.ac.uk/19100/) · [Total Functional Programming](https://people.mpi-sws.org/~skilpat/plerg/papers/turner-total-fp-2up.pdf)

Lean 4 checks total definitions using exhaustiveness and termination rules. Proofs can narrow a domain, as with the evidence of a nonempty list on this page. Lean also lets a programmer mark certain recursive definitions `partial` and keeps their bodies opaque to the proof kernel. [Lean reference on recursive definitions](https://lean-lang.org/doc/reference/latest/Definitions/Recursive-Definitions/)

[Type System Notation](README.md)
