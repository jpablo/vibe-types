# Const Generics (Subsumed by Dependent Types)

> **Since:** Lean 3.0 included `fin`. Lean 4.15.0 added the current `Vector` to core.

## What it is

Many languages have a separate "const generics" or "value-dependent generics" feature that allows types to be parameterized by compile-time constants (e.g., Rust's `[T; N]` where `const N: usize`). In Lean, **dependent types fully subsume const generics** — types can be parameterized by *any* value, not just compile-time integer constants.

A `Vector α n` is parameterized by a natural number `n`. A `Matrix α m n` is parameterized by two dimensions. A `Fin n` is a natural number provably less than `n`. These are not special features — they are ordinary applications of dependent types.

The key advantage: Lean's approach is strictly more powerful. You can parameterize types by any value of any type, not just integers. You can compute with these parameters at the type level. And the compiler verifies all constraints.

## What constraint it enforces

**Types parameterized by values carry those values in the type; the compiler checks that value parameters are consistent across operations.**

More specifically:

- **Value-indexed types.** `Vector α n` tracks its length `n` at the type level. Concatenating `Vector α m` and `Vector α n` produces `Vector α (m + n)`.
- **Static bounds checking.** `Fin n` ensures an index is less than `n`. Accessing `Vector α n` with a `Fin n` index is guaranteed safe.
- **Arithmetic in types.** The compiler evaluates arithmetic expressions (`m + n`, `n + 1`) during type checking to verify type equality.

## Minimal snippet

```lean
-- Vector parameterized by length (a "const generic" in other languages)
inductive Vec (α : Type) : Nat → Type where
  | nil  : Vec α 0
  | cons : α → Vec α n → Vec α (n + 1)

def Vec.append : Vec α m → Vec α n → Vec α (m + n)
  | .nil,       ys => by rw [Nat.zero_add]; exact ys
  | .cons x xs, ys => by rw [Nat.succ_add]; exact .cons x (xs.append ys)

-- The type tracks lengths:
-- append (cons 1 (cons 2 nil)) (cons 3 nil) : Vec Nat 3
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Dependent Types** [→ catalog/T09](T09-dependent-types.md) | Const generics ARE dependent types. `Vec α n` is an inductive family indexed by `n : Nat`. |
| **Compile-Time Ops** [→ catalog/T16](T16-compile-time-ops.md) | The kernel evaluates arithmetic (`m + n`) during type checking. `decide` and `omega` verify numeric constraints. |
| **Erased Proofs** [→ catalog/T27](T27-erased-phantom.md) | Proof obligations (e.g., `i < n` for `Fin n`) are erased at runtime. Only the numeric value remains. |
| **Refinement Types** [→ catalog/T26](T26-refinement-types.md) | `Fin n` is its own core structure (fields `val : Nat` and `isLt : val < n`), only *isomorphic* to the subtype `{ i : Nat // i < n }` — the two are not definitionally equal, so there is no `rfl` between them. `Subtype` is the general mechanism for value-bounded types; `Fin` is the specialized bounded-index one. |
| **Termination** [→ catalog/T28](T28-termination.md) | Recursive functions over indexed types (like `Vec.append`) must satisfy the termination checker via structural recursion. |

## Gotchas and limitations

1. **Arithmetic unification.** The kernel's definitional equality can handle simple arithmetic (`n + 0 = n`), but complex expressions may not unify automatically. You may need `simp [Nat.add_comm]` or `omega` to help the type checker.

2. **Not just `Nat`.** Unlike Rust's const generics (limited to integer types), Lean allows indexing by any type. You can have `Matrix α (Fin m) (Fin n)` or types indexed by strings, lists, or even other types.

3. **Runtime representation.** Unlike Rust where `[T; N]` has a compile-time-known fixed size, Lean's `Vec α n` is a linked list at runtime. Performance-sensitive code should use `Array` with proof-carrying indices.

4. **Type-level computation can be slow.** When `n` is large, the kernel may take a long time to verify arithmetic equalities. This is *unification of type indices*, and no tactic can speed that up — but the numeric side goals it leaves you (`m + n = n + m`, `i < xs.size`) can be closed with `omega`, `simp [Nat.add_comm]`, or `decide`. Reach for `native_decide` only as a last resort: it evaluates via compiled code *outside* the kernel and adds a `native_decide` axiom to the result (`#print axioms` will show it), so the claim in the intro that "the compiler verifies all constraints" no longer holds for that proof.

## Beginner mental model

Think of const generics as **putting numbers (or any values) into type labels**. A box labeled "contains 5 items" (`Vec α 5`) is different from a box labeled "contains 3 items" (`Vec α 3`). You cannot concatenate them and claim the result has 7 items — the compiler does the arithmetic and checks. In Lean, this is not a special feature; it is just how types work.

Coming from Rust: `Vec α n` ≈ `[T; N]` (array with compile-time known length). But Lean goes further: you can parameterize by *any* value, not just `usize` constants. And you can compute with these parameters (`append` produces `Vec α (m + n)`).

## Example A — Safe matrix dimensions

```lean
structure Matrix (α : Type) (m n : Nat) where
  data : Array (Array α)
  -- invariant: m rows, n columns each

def Matrix.mul [Add α] [Mul α] [OfNat α 0]
    (a : Matrix α m n) (b : Matrix α n p) : Matrix α m p :=
  { data := #[] }  -- shape placeholder; the KEY point is the type:
  -- columns of `a` must equal rows of `b`, enforced by sharing `n`
```

## Example B — Fin as a const-generic index

```lean
def safeGet (xs : Array α) (i : Fin xs.size) : α :=
  xs[i]   -- no bounds check needed; the type guarantees i < xs.size

-- At the call site the bound has to be discharged by a proof. `decide` works:
-- it reduces `#[10, 20, 30].size` to `3` and checks `1 < 3`.
#eval safeGet #[10, 20, 30] ⟨1, by decide⟩   -- 20

-- Out of range: `decide` computes the bound and reports it is *false*.
-- error: Tactic `decide` proved that the proposition
#eval safeGet #[10, 20, 30] ⟨5, by decide⟩
-- Tactic `decide` proved that the proposition 5 < #[10, 20, 30].size is false
```

Note that `omega` fails on **both** calls: it does not evaluate `Array.size`, so it
treats `#[10, 20, 30].size` as an opaque atom and cannot decide either inequality.
Use `decide`/`simp` when the bound needs a literal computed, and `omega` only for
goals that are linear arithmetic over already-atomic terms.

## Use-case cross-references

- [→ UC-01](../usecases/UC01-invalid-states.md) — Value-indexed types make out-of-bounds access unrepresentable.
- [→ UC-02](../usecases/UC02-domain-modeling.md) — Dimension-parameterized types model physical quantities and matrix algebra.
- [→ UC-12](../usecases/UC12-compile-time.md) — Value constraints are verified entirely at compile time.

## Release history

Lean 3.0 (2017) already used a natural-number index in `fin n`. Lean 4.0.0 (2023) shipped the modern `Fin n` and supports indexed inductive types such as the example's `Vec α n`. Lean 4.15.0 (2025) moved the array-backed `Vector α n` and its basic operations from Batteries to core. [Lean 3.0.0 bounded natural numbers](https://github.com/leanprover/lean3/blob/v3.0.0/library/init/data/fin/basic.lean) [Lean 4.0.0 release notes](https://lean-lang.org/doc/reference/latest/releases/v4.0.0/) [Lean 4.0.0 prelude](https://github.com/leanprover/lean4/blob/v4.0.0/src/Init/Prelude.lean) [Lean 4.0.0 command parser](https://github.com/leanprover/lean4/blob/v4.0.0/src/Lean/Parser/Command.lean) [Lean 4.15.0 release notes](https://lean-lang.org/doc/reference/latest/releases/v4.15.0/)

## Source anchors

- *Theorem Proving in Lean 4* — Ch. 7 "Inductive Types" (indexed families)
- *Functional Programming in Lean* — "Dependent Types"
- Lean 4 core: `Init.Prelude` (definition of `Fin`)
