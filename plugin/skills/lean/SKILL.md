---
name: lean
description: Lean 4 compile-time safety techniques — dependent types, inductive types, type classes, termination checking, propositions as types, proof automation. Use when designing Lean APIs, proving invariants, or debugging type errors involving inductive types, type classes, tactics, subtypes, or termination. Also use when formalizing invariants, writing proof-carrying code, or porting type patterns from Scala, Rust, or Haskell to Lean.
metadata:
  version: "0.3.0"
---

# Lean 4 — Compile-Time Safety Techniques

Open the [guide index](README.md) for all catalog pages and use cases. The paths below are relative to this skill.

## Core tenets

Use these defaults in design and review. If a type checker is available, state what it enforces. Check the remaining rules where data enters, changes, or leaves the program.

**Terms**

- An **invariant** is a condition that must hold. An **assumption** is a condition the design relies on.
- An **illegal state** violates an invariant. An **illegal step** is a transition the current state does not permit.
- An **effect** observes or changes the outside world. A **task** can run independently of its caller. A **resource** needs a release action.

**Cost rule.** Add a type or a check only when it prevents a specific error. First, name that error and say what it costs. Protect important boundaries and facts used far from their check. A harmless display-only value can stay plain.

- Apply this decision to new code and to old code. A type or a check costs much less when you write new code than when you change old code later. Thus a smaller benefit is sufficient in new code. In old code, look for a concrete benefit, for example to prevent data loss or to catch a silent error.
- Revisit the decision if a value gains another use. A label printed in a report can stay plain. A label used to select a job can need a check.

1. **State invariants and assumptions.** Say how the code enforces each invariant. Record the evidence for each assumption and where it can change.
    - A type, a checked constructor, or the structure of the code can enforce an invariant. Tests and models give evidence for the cases they examine. Record assumptions that still need review.
    - Test laws that the operation promises. Examples include a round trip through a codec or a merge whose result is independent of order. Model important transitions across time or processes.
2. **Choose types that exclude illegal states.** Keep every required value and exclude specific invalid combinations. Distinguish values with different meanings, even when their representations match. → [UC01](usecases/UC01-invalid-states.md), [T03](catalog/T03-newtypes-opaque.md)
    - A closed set of states can exclude unknown combinations. A nonempty sequence can represent every permitted input to a first-item operation. Choose based on which values are legal.
    - Distinct account and order IDs can prevent a mix-up even when both use the same integers.
3. **Parse input into checked values.** Let a successful check create the value. Control other construction paths. Pass the checked value to code that relies on it. → [T26](catalog/T26-refinement-types.md), [T58](catalog/T58-witness-evidence.md)
    - Check input from outside the trusted code. Retain the validated fields. A boolean alone leaves later callers with the original input.
    - When callers can change data through another reference, copy the fields that carry the guarantee or give an owner control over every change.
4. **Keep decisions pure and effects at the boundary.** Give decision functions the data they need. Let the outer code read inputs, call those functions, and apply their decisions. → [UC11](usecases/UC11-effect-tracking.md)
    - For example, the boundary can read the clock and pass the time into a scheduling decision. The same inputs then produce the same decision in a test.
5. **Enforce invariants with types where possible.** Test behavior the checker cannot establish. For a costly misuse, check that a valid call passes and the misuse fails for the intended reason.
    - Test the constructor or parser that establishes the fact. In a rejection test, change only the disputed input and check the diagnostic at that operation.
6. **Make functions total.** Return a meaningful result for every admitted input and ensure the computation terminates. Cover each case the checker can distinguish. → [T51](catalog/T51-totality.md), [T28](catalog/T28-termination.md), [T34](catalog/T34-never-bottom.md)
    - Narrow the input or include each possible outcome in the result. For a closed set, handle its members explicitly so the checker can flag a new case. Reserve a fallback for an open set.
    - Covering the cases still permits a branch to throw or loop. Use a termination proof where available or show progress toward a bound. Give waits, queues, and retries limits when exhausting them needs a caller decision.
7. **Prefer immutable values.** Preserve checked facts with an immutable snapshot or controlled writes. Check facts about the outside world again when they can expire. → [T32](catalog/T32-immutability-markers.md)
    - A read-only view can share storage with a writer. Freezing a record can still leave its nested collection mutable. An immutable credential can expire even when all its fields stay the same.
8. **Give mutable state an owner.** Identify who controls changes. The owner can grant a writer exclusive access for a limited time.
    - An owner can serialize requests or lend exclusive access. A borrower may write while the original owner retains ownership. Give readers a stable view when they need one.
9. **Model a harmful lifecycle with explicit states.** Restrict operations by state. If callers can keep an old handle, check the live state before acting. → [UC13](usecases/UC13-state-machines.md)
    - A state-specific type can rule out calls on the wrong kind of handle. A consuming transition can also prevent reuse when the language enforces exclusive ownership. Otherwise an owner can reject a stale handle at use time.
    - An ordinary state field and checked transitions can suffice for a simple lifecycle.
10. **Pass only the authority a function needs.** Give the caller control over the allowed operations. Pass plain data when the function only needs to read it. → [T12](catalog/T12-effect-tracking.md)
    - Authority is permission to cause an effect. Pass the required clock, database operation, or service interface explicitly. An implementation with access to a global service can still bypass the interface.
    - Limit the data as well. A report that uses two fields can receive just those two fields.
11. **Model the outcomes of each effect.** Record a write as unknown if its reply is lost. Retry only if the receiver guarantees a repeat is safe or you can establish that the first write had no effect. → [UC08](usecases/UC08-error-handling.md)
    - Give a distinct outcome to each case that changes what a caller does. Check these cases against the service contract or observed behavior. Preserve an unfamiliar reply as a separate case.
    - A request ID prevents a duplicate effect only when the receiver honors it for the same operation and for the entire retry period. Even a safe repeat can lose its reply. Query the status if the service supports it. Otherwise retain the unknown outcome for reconciliation.
    - Check the versions of the service for which these guarantees hold.
12. **Give each task and resource an owner and a scope.** Request cancellation when needed. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used. → [UC11](usecases/UC11-effect-tracking.md)
    - Arrange scope exit so that success, failure, and cancellation all wait for child cleanup before closing shared resources. Observe each child’s outcome, including a cleanup failure.
    - A task that outlives its caller needs an explicit handoff to another owner, such as a supervisor. Transfer the resources it still needs with it.
13. **Make errors, repairs, and defaults visible.** Apply a documented default for missing input. Reject malformed input unless the contract permits a repair. Report repairs and relevant defaults to the caller. → [UC08](usecases/UC08-error-handling.md)
    - Make this decision at the boundary. Name the field and cause of an error. A result can carry the decision. Avoid silently dropping a malformed item or turning it into a valid empty value.
14. **Share a wire contract across boundaries.** When you control both sides, generate representations where practical. Test real messages across supported producer and consumer versions, including hand-written mappings. → [UC19](usecases/UC19-serialization.md)
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. Old and new builds can also be separate producers and consumers.

## Full catalog (type system features → constraints they enforce)

- **Inductive types & pattern matching** — closed type hierarchies with exhaustive matching; compiler rejects incomplete matches → [T01](catalog/T01-algebraic-data-types.md)
- **Dependent types & Pi types** — return/field types depend on values; compiler checks index consistency → [T09](catalog/T09-dependent-types.md)
- **Structures, inheritance, constructors** — named-field product types with single-constructor guarantees; `extends` for inheritance → [T31](catalog/T31-record-types.md)
- **Type classes & instance resolution** — constrain generic functions to types with required capabilities → [T05](catalog/T05-type-classes.md)
- **Universes & universe polymorphism** — prevent type-in-type paradoxes; `Sort u`, `Type u`, `Prop` → [T35](catalog/T35-universes-kinds.md)
- **Propositions as types (Prop)** — encode invariants as `Prop`; compiler requires proof terms as evidence → [T29](catalog/T29-propositions-as-types.md)
- **Termination & well-founded recursion** — total recursive definitions must terminate; structural recursion or `termination_by` proof → [T28](catalog/T28-termination.md)
- **Totality, partial functions** — functions must handle all inputs; recursive `partial` definitions are opaque to proofs → [T51](catalog/T51-totality.md)
- **Monads, do-notation, IO** — side effects tracked via monadic types; `IO` demarcates impure computation → [T12](catalog/T12-effect-tracking.md)
- **Coercions & Coe** — automatic safe conversions between types; compiler inserts coercions where declared → [T18](catalog/T18-conversions-coercions.md)
- **Auto-bound implicits & instances** — compiler infers implicit arguments; `[inst : C a]` constrains to types with evidence → [T38](catalog/T38-implicits-auto-bound.md)
- **Macros, elaboration, syntax** — compile-time metaprogramming via `syntax`, `macro_rules`, and `elab` → [T17](catalog/T17-macros-metaprogramming.md)
- **Proof automation (simp, decide, omega)** — automate proof obligations; state what must hold, let tactics verify it → [T30](catalog/T30-proof-automation.md)
- **Subtypes & refinement types** — attach predicates to types (`{ n : Nat // n > 0 }`); construction requires proof → [T26](catalog/T26-refinement-types.md)
- **Opaque definitions & reducibility** — `opaque` blocks kernel reduction through the body; definitional encapsulation → [T21](catalog/T21-encapsulation.md)
- **Notation, attributes, options** — `@[simp]`, `@[inline]`, `@[reducible]` control how the checker treats definitions → [T39](catalog/T39-notation-attributes.md)
- **Literal types** — dependent types subsume literal types; any value can appear in a type via indexing → [T52](catalog/T52-literal-types.md)
- **Path-dependent types** — dependent types subsume path dependence; structures with type-valued fields → [T53](catalog/T53-path-dependent-types.md)
- **Newtypes & opaque definitions** — single-field structures, `abbrev`, `opaque` for hidden definitions → [T03](catalog/T03-newtypes-opaque.md)
- **Null safety** — no null in Lean; `Option α` is the standard pattern → [T13](catalog/T13-null-safety.md)
- **Type narrowing** — pattern matching narrows types; dependent match refines per branch → [T14](catalog/T14-type-narrowing.md)
- **Compile-time computation** — kernel reduction, proof tactics, and execution with `#eval` → [T16](catalog/T16-compile-time-ops.md)
- **Equality safety** — `BEq`/`DecidableEq` are opt-in; propositional vs boolean equality → [T20](catalog/T20-equality-safety.md)
- **Callable typing** — first-class functions, dependent function types, automatic currying → [T22](catalog/T22-callable-typing.md)
- **Type aliases** — `abbrev` (reducible), `def` (semireducible), `opaque` (irreducible) → [T23](catalog/T23-type-aliases.md)
- **Erased types & Prop** — `Prop` universe is erased at runtime; zero-cost proof evidence → [T27](catalog/T27-erased-phantom.md)
- **Immutability** — everything immutable by default; `IO.Ref` for controlled mutation → [T32](catalog/T32-immutability-markers.md)
- **Empty & False** — `Empty` type and `False` proposition; `absurd` for impossible cases → [T34](catalog/T34-never-bottom.md)
- **Type lambdas** — type-level functions are just functions; no special syntax needed → [T40](catalog/T40-type-lambdas.md)
- **Match on types** — dependent match works at the type level naturally → [T41](catalog/T41-match-types.md)
- **Const generics** *(via dependent types)* — dependent types subsume value-parameterized types → [T15](catalog/T15-const-generics.md)
- **Union types** *(via inductives)* — `Sum α β` or custom inductives for alternatives → [T02](catalog/T02-union-intersection.md)
- **Generics** *(via type classes)* — instance arguments `[Ord α]` serve as bounds → [T04](catalog/T04-generics-bounds.md)
- **Derivation** *(limited)* — `deriving Repr, BEq, Inhabited`; Mathlib extends further → [T06](catalog/T06-derivation.md)
- **Extension methods** *(via scoped instances)* — namespaced dot notation, `open ... in` → [T19](catalog/T19-extension-methods.md)
- **Coherence** *(via scoping)* — instance priority, `scoped instance`, overlap handling → [T25](catalog/T25-coherence-orphan.md)
- **Self type** *(via dependent types)* — no `Self` keyword; dependent types express this naturally → [T33](catalog/T33-self-type.md)
- **Instance resolution** — synthesis, backtracking, priority ordering → [T37](catalog/T37-trait-solver.md)
- **Context functions** *(via instance arguments)* — `[Ord α]` is automatically supplied → [T42](catalog/T42-context-functions.md)
- **Associated types** *(via structure fields)* — type-valued fields with `outParam` → [T49](catalog/T49-associated-types.md)
- **Runtime polymorphism** *(via coercions + type classes)* — heterogeneous collections, existential wrappers for open dispatch → [T36](catalog/T36-trait-objects.md)

- **Functor / Applicative / Monad** — native type classes; do-notation desugars to bind → [T54](catalog/T54-functor-applicative-monad.md)
- **Monad transformers** — StateT, ReaderT, ExceptT; MonadLift between layers → [T55](catalog/T55-monad-transformers.md)
- **Tagless final** *(via type class abstraction)* — polymorphic interpretation → [T56](catalog/T56-tagless-final.md)
- **Typestate pattern** — indexed inductive types for protocol states → [T57](catalog/T57-typestate.md)
- **Witness & evidence types** — Prop proofs as evidence; Decidable for runtime → [T58](catalog/T58-witness-evidence.md)
- **Existential types** — Sigma types, existential quantification → [T59](catalog/T59-existential-types.md)
- **Recursive types** — inductive types ARE recursive types; termination checked → [T61](catalog/T61-recursive-types.md)
## Use cases (problem → which features help)

- **Preventing invalid states** — make illegal states unrepresentable at compile time (inductive types, subtypes, dependent types) → [UC01](usecases/UC01-invalid-states.md)
- **Domain modeling with dependent types** — model domain invariants as type-level constraints the compiler enforces → [UC02](usecases/UC02-domain-modeling.md)
- **Totality & exhaustiveness** — every function handles all inputs; no unmatched cases → [UC03](usecases/UC03-exhaustiveness.md)
- **Compile-time invariants** — attach invariants to data; compiler verifies them via proofs → [UC12](usecases/UC12-compile-time.md)
- **Safe effectful programming** — track side effects via IO and monads; prevent untracked mutation → [UC11](usecases/UC11-effect-tracking.md)
- **Generic programming with type classes** — constrain generic code to types with required capabilities → [UC04](usecases/UC04-generic-constraints.md)
- **Safe recursion & termination** — termination of total definitions by a structural or well-founded proof → [UC24](usecases/UC24-termination.md)
- **Encapsulation & module boundaries** — control what leaks across module boundaries → [UC10](usecases/UC10-encapsulation.md)
- **Immutability** — Use immutable updates and local mutation in a pure computation. → [UC06](usecases/UC06-immutability.md)
- **Callable Contracts** — Express callback arguments and results in the function type. → [UC07](usecases/UC07-callable-contracts.md)
- **Error Handling** — Track missing values, domain errors, and IO errors. → [UC08](usecases/UC08-error-handling.md)
- **Configuration and Builder Patterns** — Validate required settings before exposing a configuration. → [UC09](usecases/UC09-builder-config.md)
- **Protocol State Machines** — Restrict each operation to a valid protocol state. → [UC13](usecases/UC13-state-machines.md)
- **Extensibility** — Add operations with type classes and scoped instances. → [UC14](usecases/UC14-extensibility.md)
- **Equality** — Choose equality for computation or for use in a proof. → [UC15](usecases/UC15-equality.md)
- **Nullability** — Handle absent data with `Option`. → [UC16](usecases/UC16-nullability.md)
- **Type Arithmetic** — Check array bounds and matrix dimensions in types. → [UC18](usecases/UC18-type-arithmetic.md)
- **Serialization (Limited Built-in Support)** — Encode and decode external formats and preserve field errors. → [UC19](usecases/UC19-serialization.md)

## Worked examples

- Decode queued and completed jobs, then check a client call and a JSON round trip. [Queue API](examples/JobQueue.lean) · [Client](examples/QueueClient.lean)
- Acquire a resource, give a callback access to one operation, and release the resource when the callback exits. [Scoped writer](examples/ScopedWriter.lean) · [Cleanup client](examples/CleanupClient.lean)
