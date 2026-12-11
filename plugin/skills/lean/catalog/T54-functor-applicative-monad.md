# Functor, Applicative, and Monad

> **Since:** Lean 3.0 already included functor, applicative, and monad classes.

## What it is

Lean provides `Functor`, `Applicative`, and `Monad` as built-in type classes in the standard library. **Functor** declares `map : (α → β) → f α → f β` for transforming values inside a context. **Applicative** extends `Functor` with `pure : α → f α` and `seq : f (α → β) → (Unit → f α) → f β` for lifting values and applying functions within a context. **Monad** extends `Applicative` with `bind : f α → (α → f β) → f β` for sequencing dependent computations.

Lean's `do`-notation desugars directly to `bind` (monadic bind), making imperative-looking code work over any Monad instance. Core provides `Monad` instances for `Option`, `Except`, `IO`, `StateM`, and `ReaderM` — but **not** for `List`, which has only a `Functor` instance (no `Applicative`, no `Monad`); supply your own if you want `do`-notation over lists. Core also ships the lawful versions in `Init.Control.Lawful` — `LawfulFunctor`, `LawfulApplicative`, `LawfulMonad` — which carry the proof obligations for the functor and monad laws. Plain `Monad` enforces no laws at all; the `Lawful*` classes are where the proofs live.

## What constraint it enforces

**A function constrained by `[Monad m]` can only use `pure`, `bind`, `map`, and `seq` — it cannot access implementation details of the concrete monad, and the compiler rejects calls where no instance exists. Lawful variants additionally guarantee that identity, composition, and associativity laws hold.**

## Minimal snippet

```lean
def addOpt [Monad m] (mx : m Nat) (my : m Nat) : m Nat := do
  let x ← mx
  let y ← my
  pure (x + y)

-- core ships `Monad Option`; give `List` a Monad instance to demo polymorphism
instance : Monad List where
  pure a     := [a]
  bind xs f  := xs.flatMap f

#eval addOpt (some 3) (some 4)  -- => some 7
#eval addOpt (some 3) (none : Option Nat) -- none
#eval addOpt [1, 2] [10, 20]  -- => [11, 21, 12, 22]
```

Why the extra instance is needed — core stops at `Functor` for `List`:

```lean
#synth Functor List   -- List.instFunctor
-- failed to synthesize Monad List
-- error: failed to synthesize
#synth Monad List
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Type classes** [-> T05](T05-type-classes.md) | `Functor`, `Applicative`, `Monad` are type classes. `[Monad m]` is an instance-implicit argument resolved automatically. |
| **Do-notation** | `do` blocks desugar to `bind`. `let x ← mx` becomes `bind mx (fun x => ...)`. `return` is `pure`. |
| **Monad transformers** [-> T55](T55-monad-transformers.md) | `StateT`, `ReaderT`, `ExceptT` compose monadic effects. `MonadLift` lifts operations between layers. |
| **Dependent types** [-> T09](T09-dependent-types.md) | Monadic computations can carry dependent types — `do` blocks can produce terms whose types depend on intermediate results. |
| **Tactics and metaprogramming** | Lean's tactic framework (`TacticM`) is itself a monad. `MetaM`, `TermElabM`, and `CommandElabM` form a monad transformer stack. |
| **Lawful type classes** | `LawfulFunctor`, `LawfulApplicative`, `LawfulMonad` (core, `Init.Control.Lawful`) require proofs of the functor/monad laws — `#synth LawfulMonad Option` succeeds out of the box. Downstream libraries such as Mathlib build on them, but they are not Mathlib additions. |

## Gotchas and limitations

1. **`Applicative` uses thunked `seq`.** The signature is `f (α → β) → (Unit → f α) → f β` — the second argument is thunked to enable short-circuiting. This differs from Haskell's `<*> : f (α → β) → f α → f β`. Note the resolvable name is **`Seq.seq`**, not `Applicative.seq`: `seq` is a field of the separate `Seq` class that `Applicative` extends, so `#check @Applicative.seq` reports `Unknown constant`.

2. **`do`-notation is Monad, not Applicative.** Unlike Haskell's `ApplicativeDo`, Lean's `do` always desugars to `bind`. Independent computations in a `do` block are still sequenced, not parallelized.

3. **No automatic Applicative accumulation.** `do`-notation short-circuits on the first failure. For error accumulation, you need explicit Applicative combinators or a `Validated`-style type (not in stdlib).

4. **Universe polymorphism.** `Monad` is universe-polymorphic. When defining your own monadic type, you may need to annotate universe levels explicitly to avoid unification errors.

5. **Instance search limits.** Complex monad transformer stacks can exhaust instance resolution, but pick the right knob: `synthInstance.maxSize` bounds the size of the solution the search may build and `maxRecDepth` bounds elaborator recursion, while `synthInstance.maxHeartbeats` is a *time* budget, not a depth or size one. Raise the one the error message names, or provide the instance explicitly.

## Beginner mental model

Think of `m α` as a **recipe that produces an `α`**. `Functor.map` changes what the recipe produces without changing how it runs. `Applicative.pure` creates a trivial recipe that just returns a value. `Monad.bind` chains recipes: "run this recipe, then use its result to pick the next recipe." `do`-notation is syntactic sugar that makes recipe-chaining read like step-by-step instructions.

Coming from Scala: `do` = for-comprehension, `bind` = `flatMap`, `pure` = wrapping in the context (e.g., `Some`, `Right`). Coming from Rust: `bind` is like `and_then`, and `do`-notation is like the `?` operator but generalized to any monad.

## Example A -- Custom monad instance

```lean
inductive Validated (ε α : Type) where
  | ok  : α → Validated ε α
  | err : ε → Validated ε α

instance : Monad (Validated ε) where
  pure := Validated.ok
  bind
    | .ok a,  f => f a
    | .err e, _ => .err e

def safeDivide (x y : Int) : Validated String Int :=
  if y == 0 then .err "division by zero"
  else .ok (x / y)

#eval do                                  -- do-notation works
  let a ← safeDivide 10 2
  let b ← safeDivide a 0                  -- short-circuits here
  pure (a + b)                            -- Validated.err "division by zero"
```

## Example B -- Generic monadic pipeline

```lean
def pipeline [Monad m] (step1 : α → m β) (step2 : β → m γ) (x : α) : m γ := do
  let b ← step1 x
  step2 b

def parseNat (s : String) : Option Nat := s.toNat?
def halve (n : Nat) : Option Nat := if n % 2 == 0 then some (n / 2) else none

#eval pipeline parseNat halve "42"  -- => some 21
-- odd
#eval pipeline parseNat halve "7"  -- none
-- parse failure
#eval pipeline parseNat halve "abc"  -- none
```

## Do-notation

Lean's `do`-notation desugars `let x ← mx` into `bind mx (fun x => ...)`. It makes monadic code read like imperative statements while preserving the pure functional semantics underneath.

```lean
-- This do block:
def greet : IO Unit := do
  let stdin ← IO.getStdin
  let name ← stdin.getLine
  let greeting := s!"Hello, {name.trim}!"
  IO.println greeting

-- Desugars to:
def greet' : IO Unit :=
  IO.getStdin >>= fun stdin =>
    stdin.getLine >>= fun name =>
      let greeting := s!"Hello, {name.trim}!"
      IO.println greeting
```

**Key desugaring rules:**
- `let x ← mx` → `bind mx (fun x => ...)` (monadic bind)
- `let x := e` → plain let-binding (no monadic effect)
- `return e` → `pure e` **only in tail position**. Anywhere else, `return` drives do-notation's early-return machinery (the block is rewritten so the rest is skipped), and swapping in `pure` changes the program's type: in `do if b then return 1; pure 2 : Option Nat`, replacing `return 1` with `pure 1` makes the `if` a statement, so `1` is checked against `PUnit` and elaboration fails.
- `if` / `match` inside `do` → standard control flow, each branch returns `m α`
- Statements without `let` → `bind stmt (fun () => ...)` (sequencing for side effects)

`do`-notation works with **any type that has a `Monad` instance** — `IO`, `Option`, `Except`, `StateM`, custom monads. The same syntax adapts to different computational contexts:

```lean
-- Option monad: short-circuits on none
def safeDivide (a b : Nat) : Option Nat := do
  guard (b ≠ 0)    -- fails with none if b = 0
  pure (a / b)

-- Except monad: short-circuits on error
def parseAge (s : String) : Except String Nat := do
  let n ← s.toNat?.elim (.error s!"not a number: {s}") .ok
  if n > 150 then throw s!"unrealistic age: {n}"
  pure n
```

## Use-case cross-references

- [-> UC-01](../usecases/UC01-invalid-states.md) -- Monadic chaining in `Option`/`Except` prevents operating on absent or invalid values.
- [-> UC-04](../usecases/UC04-generic-constraints.md) -- `[Monad m]` constraints express that a function works for any monadic context.
- [-> UC-11](../usecases/UC11-effect-tracking.md) -- Monad constraints track which effects a computation requires at the type level.

## Release history

Lean 3.0 (2017) already provided `functor`, `applicative`, and `monad` classes. Lean 4.0.0 (2023) shipped the current `Functor`, `Applicative`, and `Monad` hierarchy along with `do` notation for sequencing operations through the monad interface. [Lean 3.0.0 applicative class](https://github.com/leanprover/lean3/blob/v3.0.0/library/init/category/applicative.lean) [Lean 3.0.0 monad classes](https://github.com/leanprover/lean3/blob/v3.0.0/library/init/category/monad.lean) [Lean 4.0.0 release notes](https://lean-lang.org/doc/reference/latest/releases/v4.0.0/) [Lean 4.0.0 prelude](https://github.com/leanprover/lean4/blob/v4.0.0/src/Init/Prelude.lean) [Lean 4.0.0 `do` parser](https://github.com/leanprover/lean4/blob/v4.0.0/src/Lean/Parser/Do.lean)

## Source anchors

- *Functional Programming in Lean* -- "Monads" chapter
- Lean 4 source: `Init.Prelude` (Functor, Applicative, Monad definitions)
- Lean 4 source: `Init.Control.Basic` (MonadLift, MonadControl)
- *Theorem Proving in Lean 4* -- Ch. 10 "Type Classes"
