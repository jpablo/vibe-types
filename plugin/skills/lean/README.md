# Lean 4 Type System Constraint Guide

> 48 feature catalog entries and 18 use cases. Examples use the pinned core Lean 4 toolchain.

Lean 4 is both a programming language and a theorem prover built on dependent type theory (Calculus of Inductive Constructions). This guide focuses on the **programming** side — using Lean's type system to prevent bugs at compile time. The 16 core catalog entries include a "Proof perspective" subsection for readers curious about the mathematical angle.

---

## How to Use This Guide

| Goal | Start here |
|------|-----------|
| Learn what a specific feature enforces | [Part I: Feature Catalog](#part-i-feature-catalog) |
| Find which features solve a specific problem | [Part II: Use-Case Index](#part-ii-use-case-index) |
| See which features cover which problems | [Techniques](https://github.com/jpablo/vibe-types/blob/main/taxonomy/techniques.md) |

### Worked examples

The queue client decodes jobs and checks a JSON round trip. The cleanup client checks resource release after a successful call, a failed call, and failed acquisition. Run these commands from the installed skill directory with elan and Lean 4.31.0 available. [Queue API](examples/JobQueue.lean) · [Queue client](examples/QueueClient.lean) · [Scoped writer](examples/ScopedWriter.lean) · [Cleanup client](examples/CleanupClient.lean)

```sh
(
  set -eu
  cd examples
  output=$(mktemp -d)
  trap 'rm -rf -- "$output"' EXIT
  export LEAN_PATH="$output"
  toolchain=leanprover/lean4:v4.31.0
  for module in JobQueue ScopedWriter; do
    elan run "$toolchain" lean -o "$LEAN_PATH/$module.olean" "$module.lean"
  done
  elan run "$toolchain" lean --run QueueClient.lean
  elan run "$toolchain" lean --run CleanupClient.lean
)
```

### Version and Dependency Annotations

- `> **Since:** Lean 4 (stable)` — available in core Lean 4.
- `> **Status:** Requires Mathlib` — depends on the Mathlib4 library.

---

## Part I: Feature Catalog

| # | Document | Feature | Key Constraint |
|---|----------|---------|----------------|
| 00 | [Reading Guide](catalog/00-overview.md) | Overview | — |
| T01 | [Inductive Types](catalog/T01-algebraic-data-types.md) | Inductive Types and Pattern Matching | Closed type hierarchies with exhaustive matching; compiler rejects incomplete matches |
| T02 | [Union types](catalog/T02-union-intersection.md) | Union & Intersection Types (via Inductive Types and Type Classes) | `Sum α β` or custom inductives for alternatives |
| T03 | [Newtypes & opaque definitions](catalog/T03-newtypes-opaque.md) | Newtypes, Abbrev, and Opaque Wrappers | single-field structures, `abbrev`, `opaque` for hidden definitions |
| T04 | [Generics](catalog/T04-generics-bounds.md) | Generics & Bounded Polymorphism (via Type Classes and Universes) | instance arguments `[Ord α]` serve as bounds |
| T05 | [Type Classes](catalog/T05-type-classes.md) | Type Classes and Instance Resolution | Constrain generic functions to types with required capabilities |
| T06 | [Derivation](catalog/T06-derivation.md) | Type-Class Derivation (Limited Built-in Support) | `deriving Repr, BEq, Inhabited`; Mathlib extends further |
| T09 | [Dependent Types](catalog/T09-dependent-types.md) | Dependent Types and Pi Types | Return/field types depend on values; compiler checks index consistency |
| T12 | [Monads & IO](catalog/T12-effect-tracking.md) | Monads, Do-Notation, and the IO Type | Side effects tracked via monadic types; `IO` demarcates impure computation |
| T13 | [Null safety](catalog/T13-null-safety.md) | Null Safety — Option and the Absence of Null | no null in Lean; `Option α` is the standard pattern |
| T14 | [Type narrowing](catalog/T14-type-narrowing.md) | Type Narrowing via Dependent Pattern Matching | pattern matching narrows types; dependent match refines per branch |
| T15 | [Const generics](catalog/T15-const-generics.md) | Const Generics (Subsumed by Dependent Types) | dependent types subsume value-parameterized types |
| T16 | [Compile-time computation](catalog/T16-compile-time-ops.md) | Compile-Time Computation | kernel reduction, proof tactics, and execution with `#eval` |
| T17 | [Macros](catalog/T17-macros-metaprogramming.md) | Macros, Elaboration, and Syntax Extensions | Compile-time metaprogramming via `syntax`, `macro_rules`, and `elab` |
| T18 | [Coercions](catalog/T18-conversions-coercions.md) | Coercions and Coe | Automatic safe conversions between types; compiler inserts coercions where declared |
| T19 | [Extension methods](catalog/T19-extension-methods.md) | Extension Methods (Not a First-Class Feature) | namespaced dot notation, `open ... in` |
| T20 | [Equality safety](catalog/T20-equality-safety.md) | Equality Safety — BEq, DecidableEq, and Propositional Equality | `BEq`/`DecidableEq` are opt-in; propositional vs boolean equality |
| T21 | [Opaque Defs](catalog/T21-encapsulation.md) | Opaque Definitions and Reducibility | `opaque` blocks kernel reduction through the body; definitional encapsulation |
| T22 | [Callable typing](catalog/T22-callable-typing.md) | Callable Typing — First-Class and Dependent Functions | first-class functions, dependent function types, automatic currying |
| T23 | [Type aliases](catalog/T23-type-aliases.md) | Type Aliases — Abbrev, Def, and Reducibility | `abbrev` (reducible), `def` (semireducible), `opaque` (irreducible) |
| T25 | [Coherence](catalog/T25-coherence-orphan.md) | Coherence & Instance Resolution (via Scoping Rules) | instance priority, `scoped instance`, overlap handling |
| T26 | [Subtypes](catalog/T26-refinement-types.md) | Subtypes and Refinement Types | Attach predicates to types (`{ n : Nat // n > 0 }`); construction requires proof |
| T27 | [Erased types & Prop](catalog/T27-erased-phantom.md) | Erased and Phantom Types — Prop, Proof Erasure, and Subsingleton | `Prop` universe is erased at runtime; zero-cost proof evidence |
| T28 | [Termination](catalog/T28-termination.md) | Termination and Well-Founded Recursion | Total recursive definitions must terminate; structural recursion or `termination_by` proof |
| T29 | [Propositions as Types](catalog/T29-propositions-as-types.md) | Propositions as Types (Prop and Proof Terms) | Encode invariants as `Prop`; compiler requires proof terms as evidence |
| T30 | [Proof Automation](catalog/T30-proof-automation.md) | Simp, Decide, Omega — Proof Automation | Automate proof obligations; state what must hold, let tactics verify it |
| T31 | [Structures](catalog/T31-record-types.md) | Structures, Inheritance, Anonymous Constructors | Named-field product types with single-constructor guarantees; `extends` for inheritance |
| T32 | [Immutability](catalog/T32-immutability-markers.md) | Immutability by Default | everything immutable by default; `IO.Ref` for controlled mutation |
| T33 | [Self type](catalog/T33-self-type.md) | Self Type (via Dependent Types) | no `Self` keyword; dependent types express this naturally |
| T34 | [Empty & False](catalog/T34-never-bottom.md) | Never / Bottom — Empty, False, and Absurd | `Empty` type and `False` proposition; `absurd` for impossible cases |
| T35 | [Universes](catalog/T35-universes-kinds.md) | Universes and Universe Polymorphism | Prevent type-in-type paradoxes; `Sort u`, `Type u`, `Prop` |
| T36 | [Runtime polymorphism](catalog/T36-trait-objects.md) | Runtime Polymorphism (via Coercions and Type Classes) | heterogeneous collections, existential wrappers for open dispatch |
| T37 | [Instance resolution](catalog/T37-trait-solver.md) | Instance Resolution (Lean's Trait Solver) | synthesis, backtracking, priority ordering |
| T38 | [Implicits](catalog/T38-implicits-auto-bound.md) | Auto-Bound Implicit and Instance Arguments | Compiler infers implicit arguments; `[inst : C a]` constrains to types with evidence |
| T39 | [Notation](catalog/T39-notation-attributes.md) | Notation, Attributes, and Compiler Options | `@[simp]`, `@[inline]`, `@[reducible]` control how the checker treats definitions |
| T40 | [Type lambdas](catalog/T40-type-lambdas.md) | Type-Level Functions and Universe Polymorphism | type-level functions are just functions; no special syntax needed |
| T41 | [Match on types](catalog/T41-match-types.md) | Match Types — Dependent Pattern Matching at the Type Level | dependent match works at the type level naturally |
| T42 | [Context functions](catalog/T42-context-functions.md) | Context Functions (via Instance Arguments) | `[Ord α]` is automatically supplied |
| T49 | [Associated types](catalog/T49-associated-types.md) | Associated Types (via Structure Fields) | type-valued fields with `outParam` |
| T51 | [Totality](catalog/T51-totality.md) | Totality, Partial Functions, and `partial` | Functions must handle all inputs; recursive `partial` definitions are opaque to proofs |
| T52 | [Literal types](catalog/T52-literal-types.md) | Literal Types (Subsumed by Dependent Types) | dependent types subsume literal types; any value can appear in a type via indexing |
| T53 | [Path-dependent types](catalog/T53-path-dependent-types.md) | Path-Dependent Types (Subsumed by Dependent Types) | dependent types subsume path dependence; structures with type-valued fields |
| T54 | [Functor / Applicative / Monad](catalog/T54-functor-applicative-monad.md) | Functor, Applicative, and Monad | native type classes; do-notation desugars to bind |
| T55 | [Monad transformers](catalog/T55-monad-transformers.md) | Monad Transformers | StateT, ReaderT, ExceptT; MonadLift between layers |
| T56 | [Tagless final](catalog/T56-tagless-final.md) | Tagless Final (via Type Class Abstraction) | polymorphic interpretation |
| T57 | [Typestate pattern](catalog/T57-typestate.md) | Typestate | indexed inductive types for protocol states |
| T58 | [Witness & evidence types](catalog/T58-witness-evidence.md) | Witness and Evidence Types | Prop proofs as evidence; Decidable for runtime |
| T59 | [Existential types](catalog/T59-existential-types.md) | Existential Types | Sigma types, existential quantification |
| T61 | [Recursive types](catalog/T61-recursive-types.md) | Recursive Types | inductive types ARE recursive types; termination checked |

---

## Part II: Use-Case Index

| # | Document | Constraint |
|---|----------|-----------|
| 00 | [Navigation Guide](usecases/00-overview.md) | Overview |
| UC01 | [Preventing Invalid States](usecases/UC01-invalid-states.md) | Make illegal states unrepresentable at compile time |
| UC02 | [Domain Modeling](usecases/UC02-domain-modeling.md) | Model domain invariants as type-level constraints the compiler enforces |
| UC03 | [Totality & Exhaustiveness](usecases/UC03-exhaustiveness.md) | Every function handles all inputs; no unmatched cases |
| UC04 | [Generic Programming](usecases/UC04-generic-constraints.md) | Constrain generic code to types with required capabilities |
| UC06 | [Immutability](usecases/UC06-immutability.md) | Use immutable updates and local mutation in a pure computation |
| UC07 | [Callable Contracts](usecases/UC07-callable-contracts.md) | Express callback arguments and results in the function type |
| UC08 | [Error Handling](usecases/UC08-error-handling.md) | Track missing values, domain errors, and IO errors |
| UC09 | [Configuration and Builder Patterns](usecases/UC09-builder-config.md) | Validate required settings before exposing a configuration |
| UC10 | [Encapsulation](usecases/UC10-encapsulation.md) | Control what leaks across module boundaries |
| UC11 | [Safe Effectful Programming](usecases/UC11-effect-tracking.md) | Track side effects via IO and monads; prevent untracked mutation |
| UC12 | [Compile-Time Invariants](usecases/UC12-compile-time.md) | Attach invariants to data; compiler verifies them via proofs |
| UC13 | [Protocol State Machines](usecases/UC13-state-machines.md) | Restrict each operation to a valid protocol state |
| UC14 | [Extensibility](usecases/UC14-extensibility.md) | Add operations with type classes and scoped instances |
| UC15 | [Equality](usecases/UC15-equality.md) | Choose equality for computation or for use in a proof |
| UC16 | [Nullability](usecases/UC16-nullability.md) | Handle absent data with `Option` |
| UC18 | [Type Arithmetic](usecases/UC18-type-arithmetic.md) | Check array bounds and matrix dimensions in types |
| UC19 | [Serialization (Limited Built-in Support)](usecases/UC19-serialization.md) | Encode and decode external formats and preserve field errors |
| UC24 | [Safe Recursion](usecases/UC24-termination.md) | Prove termination for total functions; structural or well-founded proof |

---

## Cross-References

- [Techniques](https://github.com/jpablo/vibe-types/blob/main/taxonomy/techniques.md)
- [Source Material](https://github.com/jpablo/vibe-types/blob/main/taxonomy/sources.md#lean-4)
