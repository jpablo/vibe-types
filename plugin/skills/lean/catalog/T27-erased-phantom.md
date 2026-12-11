# Erased and Phantom Types — Prop, Proof Erasure, and Subsingleton

> **Since:** Proofs as terms documented in Lean 0.1. Lean 4.0.0 erased proofs in compiled code.

## What it is

Lean has a built-in universe `Prop` for propositions. All values in `Prop` are **erased at runtime** — proofs carry zero runtime cost. This is not an optimization; it is a fundamental design principle. The compiler guarantees that no runtime code depends on *which* proof was provided, only *that* one exists.

Key concepts:

- **`Prop`** — The universe of propositions. Types in `Prop` are logically meaningful but computationally irrelevant.
- **Proof irrelevance.** Any two proofs of the same proposition are considered equal: if `h₁ h₂ : P`, then `h₁ = h₂`. The runtime never distinguishes between them.
- **Subsingleton.** A type with at most one inhabitant. Every `Prop` is a subsingleton by proof irrelevance. `Subsingleton α` is a type class, used for types in `Type` that happen to have ≤ 1 inhabitant.
- **Universe separation.** Matching on a `Prop` normally can only produce a `Prop` result. This prevents extracting computational content from proofs. The exception is *syntactic* (the subsingleton-eliminator condition, below) — not "the type is a subsingleton", which every `Prop` already is.

This means that dependent types carrying proof obligations — `{ x : Nat // x > 0 }`, `Fin n`, proof arguments — add **zero runtime overhead** for the proof component.

## What constraint it enforces

**Proof terms in `Prop` are erased at runtime; the type system tracks them at compile time for safety but they have no runtime cost.**

More specifically:

- **Zero-cost proofs.** Subtype proofs, `Fin` bound proofs, and precondition proofs are all erased. The runtime value of `{ x : Nat // x > 0 }` is just a `Nat`.
- **No proof inspection.** Runtime code cannot branch on which proof was provided. Two values differing only in their proof component are operationally identical.
- **Large elimination restriction.** You cannot pattern-match on a `Prop` to produce data in `Type` — unless the inductive meets the **subsingleton-eliminator condition**: at most one constructor, all of whose fields are themselves proofs. `And`, `Eq`, `False` and `Acc` qualify and get a `Sort u` eliminator; `Or` and `Exists` do not and eliminate only into `Prop`.

## Minimal snippet

```lean
-- The proof `h` is erased at runtime; only `n` exists at runtime
def safeDiv (a : Nat) (b : Nat) (h : b ≠ 0) : Nat :=
  a / b

-- Subtype: proof is erased, only the Nat is kept at runtime
def posNat : { n : Nat // n > 0 } := ⟨42, by omega⟩

-- At runtime, posNat is just the number 42
#eval posNat.val   -- 42
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Propositions as Types** [→ catalog/T29](T29-propositions-as-types.md) | `Prop` is the universe where propositions live. Proof erasure means proofs are compile-time only. |
| **Dependent Types** [→ catalog/T09](T09-dependent-types.md) | Dependent types often carry `Prop` proof obligations. Erasure means these add no runtime cost. |
| **Refinement Types** [→ catalog/T26](T26-refinement-types.md) | Subtypes `{ x : α // P x }` carry an erased proof. The runtime representation is just `α`. |
| **Universes** [→ catalog/T35](T35-universes-kinds.md) | `Prop` is at the bottom of the universe hierarchy, below `Type 0`. Universe separation enforces the erasure boundary. |
| **Compile-Time Ops** [→ catalog/T16](T16-compile-time-ops.md) | `decide` produces a `Prop` proof at compile time, which is then erased — zero runtime cost for the verification. |

## Gotchas and limitations

1. **Large elimination restriction.** You cannot match on `Or P Q` (a `Prop`) to produce a `Type` result: `Or.rec`'s motive is fixed at `Prop`. Use `Decidable` or `Sum` instead when you need computational content from a disjunction. Contrast `And`, which *does* satisfy the subsingleton-eliminator condition (one constructor, both fields proofs) and therefore eliminates into any `Sort u`:

   ```lean
   def fromAnd (h : True ∧ True) : Nat := h.rec (fun _ _ => 5)   -- OK: And large-eliminates

   -- failed to elaborate eliminator, invalid motive — Or.rec cannot land in Type
   -- error: failed to elaborate eliminator, invalid motive
   -- error: numerals are data in Lean, but the expected type is a proposition
   def fromOr (h : True ∨ True) : Nat := h.rec (fun _ => 1) (fun _ => 2)
   ```

2. **`Decidable` is the escape hatch — and it is not a `Prop` at all.** `Decidable : Prop → Type`. It is a two-constructor inductive, `isTrue (h : p)` and `isFalse (h : ¬p)`, carrying the proof *directly*; it does not wrap an `Or`. That is precisely the point: `p ∨ ¬p` is a `Prop` and `Or` cannot be eliminated into `Type`, so a decision procedure could never be recovered from it. `Decidable` lives one universe up, so matching on it to produce data is ordinary elimination with no restriction to dodge — which is what makes `if … then … else …` compute.

3. **Not the same as Haskell phantom types.** In Haskell, phantom type parameters appear in the type but not in the value. Lean's erased proofs are conceptually different — they are present in the value at the type level but erased during compilation.

4. **`Prop` autocompletion confuses beginners.** Lean's `Prop` is `Sort 0`, while `Type` is `Sort 1`. The universe hierarchy can be confusing. Just remember: `Prop` = proofs (erased), `Type` = data (kept).

## Beginner mental model

Think of proofs as **safety seals on a package**. At the factory (compile time), the seal proves the package was properly assembled. Once shipped (runtime), the seal is removed — the package works without it. The seal costs nothing to ship, but the factory refuses to ship packages without valid seals.

Coming from Rust: There is no direct Rust equivalent. The closest analogy is `PhantomData<T>`, which is zero-sized. But Lean's proof erasure is much more powerful — entire proof *computations* are erased, not just marker types.

## Example A — Proof-carrying function with zero runtime cost

```lean
def checkedIndex (xs : Array α) (i : Nat) (h : i < xs.size) : α :=
  xs[i]  -- h is erased; only xs and i exist at runtime

#eval checkedIndex #["a", "b", "c"] 1 (by decide)  -- "b"
```

## Example B — Subsingleton elimination

```lean
-- Decidable lives in Type, so it can branch computationally
def isEven (n : Nat) : Bool :=
  if n % 2 = 0 then true else false
  -- `if c then a else b` is `ite c a b`, which takes the `Decidable c`
  -- instance and matches on it. The instance is data, so the match is
  -- unrestricted — this is where the computational content comes from.

-- Direct Prop elimination into Prop is always allowed
theorem even_or_odd (n : Nat) : n % 2 = 0 ∨ n % 2 = 1 := by omega
```

## Use-case cross-references

- [→ UC-12](../usecases/UC12-compile-time.md) — Proof erasure enables zero-cost compile-time verification.
- [→ UC-01](../usecases/UC01-invalid-states.md) — Erased proofs enforce invariants with no runtime penalty.

## Release history

Lean 0.1 (2014) already treated proofs as terms. Lean 3.0 (2017) had a separate `Prop` universe in its core library. Lean 4.0.0 (2023) shipped a compiler that erases proofs during code generation and a library with the `Subsingleton` class. [Lean 0.1 tutorial](https://github.com/leanprover/lean3/blob/0.1/doc/lean/tutorial.md) [Lean language reference, history](https://lean-lang.org/doc/reference/latest/Introduction/#history-of-lean) [Lean 3.0.0 core types](https://github.com/leanprover/lean3/blob/v3.0.0/library/init/core.lean) [Lean 4.0.0 release notes](https://lean-lang.org/doc/reference/latest/releases/v4.0.0/) [Lean 4.0.0 compiler erasure pass](https://github.com/leanprover/lean4/blob/v4.0.0/src/Lean/Compiler/LCNF/ToLCNF.lean) [Lean 4.0.0 prelude](https://github.com/leanprover/lean4/blob/v4.0.0/src/Init/Prelude.lean)

## Source anchors

- *Theorem Proving in Lean 4* — Ch. 3 "Propositions and Proofs" (Prop universe)
- *Theorem Proving in Lean 4* — Ch. 7 "Inductive Types" (large elimination)
- Lean 4 source: `Lean/Compiler/LCNF/CompilerM.lean` (LCNF compiler pipeline, where `Prop` values are erased)
