# Propositions as Types (Prop and Proof Terms)

> **Since:** Propositions as types documented in Lean 0.1.

## What it is

In Lean, propositions (logical statements) are types, and proofs are values inhabiting those types. The universe `Prop` contains types that represent logical facts — `2 + 2 = 4` is a type, and a proof of it is a term of that type. When you write a function that requires a proof argument (e.g., `h : n > 0`), the compiler demands *evidence* — you must construct a term that proves the proposition. This is the Curry-Howard correspondence made practical: the same type checker that validates your data types also validates your logical assertions.

From a programming perspective, `Prop` types act as compile-time assertions. They are erased at runtime (they have no computational content), but the compiler guarantees that the assertion was verified during type checking.

## What constraint it enforces

**Logical invariants encoded as `Prop` types must be accompanied by proof terms; the compiler rejects code that lacks evidence.**

More specifically:

- **Proof obligations.** If a function signature includes a `Prop` argument (e.g., `n ≠ 0`), callers must supply a proof. The compiler won't let you skip it.
- **Proof irrelevance.** Two proofs of the same `Prop` are considered equal — the *content* of the proof doesn't matter, only its existence. This means `Prop` types carry zero runtime cost.
- **Elimination restriction.** You generally cannot extract computational data from a `Prop` (large elimination is restricted). A proof that "there exists an `n`" doesn't let you compute with that `n` unless you use `Decidable` or work in `Type`.

## Minimal snippet

```lean
def safeDiv (a b : Nat) (h : b ≠ 0) : Nat :=
  a / b  -- OK: the proof h guarantees b is nonzero

-- safeDiv 10 0 ???  -- error: you must provide a proof that 0 ≠ 0 (which is impossible)
#eval safeDiv 10 3 (by decide)  -- OK: `decide` proves 3 ≠ 0
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Dependent Types** [→ T09](T09-dependent-types.md) | Propositions-as-types is a dependent typing pattern — the proof argument's type depends on the value arguments. |
| **Inductive Types** [→ T01](T01-algebraic-data-types.md) | Core propositions (`And`, `Or`, `Exists`, `Eq`) are inductive types in `Prop`. |
| **Subtypes** [→ T26](T26-refinement-types.md) | `{ x : α // P x }` bundles a value with a `Prop` proof — the main programming interface for proof-carrying data. |
| **Proof Automation** [→ T30](T30-proof-automation.md) | Tactics like `simp`, `decide`, and `omega` automate constructing proof terms. |
| **Universes** [→ T35](T35-universes-kinds.md) | `Prop` is `Sort 0`, the bottom of the universe hierarchy. Its special properties (proof irrelevance, restricted elimination) distinguish it from `Type`. |
| **Termination** [→ T28](T28-termination.md) | Termination proofs are `Prop` terms — you prove that a measure decreases on each recursive call. |

## Gotchas and limitations

1. **Proof irrelevance means no pattern matching into `Type`.** You cannot `match` on a proof of `∃ x, P x` to extract `x` into a computation. Use `Decidable` instances or `Classical.choice` (noncomputable) to bridge the gap.

2. **`decide` only works for `Decidable` propositions.** The `decide` tactic evaluates the proposition and produces a proof, but only if the proposition has a `Decidable` instance. For `Nat` comparisons, `Bool` operations, and finite types, this works. For arbitrary propositions over infinite domains, it doesn't.

3. **`sorry` is the escape hatch — and it does not fail the build.** Writing `sorry` fills in any proof obligation. Lean emits a **warning**, not an error: the file still compiles and `lake build` exits 0, so a stray `sorry` will sail through CI unless you look for it. The reliable detector is `#print axioms`, which reports `sorryAx`. Check the final theorem before relying on its invariant. [UC12](../usecases/UC12-compile-time.md)

   ```lean
   /-- warning: declaration uses `sorry` -/
   #guard_msgs in
   theorem broken : 1 = 2 := by sorry
   -- warning (not an error): declaration uses `sorry` — the file still compiles

   /-- info: 'broken' depends on axioms: [sorryAx] -/
   #guard_msgs in
   #print axioms broken
   ```

4. **`Prop` vs `Bool`.** `Prop` is a logical assertion checked at compile time; `Bool` is a runtime boolean. They are connected via `Decidable`: if `P : Prop` has a `Decidable P` instance, you can use `if P then ... else ...` in code, and the compiler inserts the decision procedure.

5. **Classical vs constructive.** By default, Lean is constructive — you must produce evidence. There is nothing to import: `import Classical` fails with `unknown module prefix 'Classical'`. `Classical.choice` is one of core Lean's three axioms and is always in scope; `Classical.em` (excluded middle) is a *theorem* derived from it. What you sometimes do write is `open Classical`, which brings the `propDecidable` instance into scope so every proposition gets a `Decidable` instance — at the price of being noncomputable. Any of this shows up in `#print axioms` as `[propext, Classical.choice, Quot.sound]`.

   ```lean
   #check @Classical.em                -- ∀ (p : Prop), p ∨ ¬p  — a theorem, not an axiom
   #print axioms Classical.em          -- [propext, Classical.choice, Quot.sound]

   open Classical in
   noncomputable def anyDecide (p : Prop) : Bool := decide p
   #print axioms anyDecide             -- [propext, Classical.choice, Quot.sound]
   ```

## Beginner mental model

Think of `Prop` as a **compile-time assertion that requires proof**. When a function asks for `h : n > 0`, it's like a function precondition, except the compiler *enforces* it — you can't call the function without proving the precondition holds. The proof is erased at runtime, so there's no cost; it's purely a compile-time check.

Coming from Rust: imagine if `assert!(n > 0)` were checked at compile time instead of panicking at runtime. That's what `Prop` gives you.

## Example A — Proof-carrying preconditions

```lean
structure PosNat where
  val : Nat
  pos : val > 0   -- Prop field: proof that val is positive

def mkPosNat (n : Nat) (h : n > 0) : PosNat :=
  ⟨n, h⟩

#eval (mkPosNat 5 (by omega)).val  -- OK: omega proves 5 > 0

-- error: omega could not prove the goal:
def zero : PosNat := mkPosNat 0 (by omega)
-- omega fails to prove 0 > 0
```

## Example B — Using Decidable for runtime decisions

```lean
def classify (n : Nat) : String :=
  if n % 2 = 0 then    -- OK: Nat equality is Decidable
    "even"
  else
    "odd"

-- A plain `if` desugars to `ite (n % 2 = 0) "even" "odd"`.
-- `ite` takes the `Decidable` instance and matches on it, but binds NO
-- hypothesis: neither branch can see whether the test succeeded.

-- To get the proof, you must ask for it with the separate `dite` form,
-- written `if h : c then ... else ...`. Only then is `h` available:
def firstOr (xs : List Nat) (dflt : Nat) : Nat :=
  if h : 0 < xs.length then xs[0]'h else dflt   -- h discharges the bounds obligation

#eval firstOr [7, 8] 0   -- 7
#eval firstOr [] 0       -- 0
```

## Common compiler errors and how to read them

### `type mismatch ... expected ... Prop`

```
type mismatch
  true
has type
  Bool : Type
but is expected to have type
  ... : Prop
```

**Meaning:** You used a `Bool` value (`true`/`false`) where a `Prop` proof was expected. Use `decide`, `by simp`, or construct a proof term instead.

### `failed to synthesize instance Decidable`

```
failed to synthesize instance
  Decidable (P x)
```

**Meaning:** You used `if P x then ... else ...` but `P x` has no `Decidable` instance. Either provide one, use a `Bool`-valued function instead, or restructure to avoid runtime branching on the proposition.

### ``declaration uses `sorry` ``

```
warning: declaration uses `sorry`
```

**Meaning:** Your definition depends on an unproven proposition. Two things to notice. First, the message names no declaration — it is anchored at the declaration's source position and nothing more, so grepping build output for a name will not find it. Second, it is a **warning**: `lake env lean` exits 0 and the build succeeds. To detect it reliably, ask the kernel what the theorem actually rests on:

```
#print axioms myThm
-- 'myThm' depends on axioms: [sorryAx]
```

Replace `sorry` with an actual proof; `sorryAx` disappearing from `#print axioms` is the check that you did.

## Proof perspective (brief)

Propositions-as-types *is* the proof perspective. In Lean, `p : P` means "p is a proof of proposition P." Function types are universal quantifiers: `(n : Nat) → n > 0 → Q n` means "for all natural numbers n, if n > 0 then Q(n)." Applying a function is *modus ponens*; constructing a lambda is introducing a universal quantifier. The entire logical framework is the type system — there is no separate proof language.

## Use-case cross-references

- [→ UC-01](../usecases/UC01-invalid-states.md) — Prop-based preconditions make invalid states unconstructable.
- [→ UC-12](../usecases/UC12-compile-time.md) — Compile-time invariants are propositions that must be proved at construction.

## Release history

Lean 0.1 (2014) already described how a proposition is a type whose terms are proofs. Lean 3.0 (2017) defined basic propositions such as equality and conjunction in `Prop`. Lean 4.0.0 (2023) kept this logical basis and shipped the current proof-term and tactic syntax. [Lean 0.1 tutorial](https://github.com/leanprover/lean3/blob/0.1/doc/lean/tutorial.md) [Lean language reference, history](https://lean-lang.org/doc/reference/latest/Introduction/#history-of-lean) [Lean 3.0.0 core types](https://github.com/leanprover/lean3/blob/v3.0.0/library/init/core.lean) [Lean 4.0.0 release notes](https://lean-lang.org/doc/reference/latest/releases/v4.0.0/) [Lean 4.0.0 prelude](https://github.com/leanprover/lean4/blob/v4.0.0/src/Init/Prelude.lean)

## Source anchors

- *Theorem Proving in Lean 4* — Ch. 3 "Propositions and Proofs"
- *Functional Programming in Lean* — "Propositions, Proofs, and Indexing"
- Lean 4 source: `Init.Prelude` (`Prop`, `Decidable`)
