---
name: lean
description: Lean 4 compile-time safety techniques — dependent types, inductive types, type classes, termination checking, propositions as types, proof automation. Use when designing Lean APIs, proving invariants, or debugging type errors involving inductive types, type classes, tactics, subtypes, or termination. Also use when formalizing invariants, writing proof-carrying code, or porting type patterns from Scala, Rust, or Haskell to Lean.
metadata:
  version: "0.3.0"
---

# Lean 4 — Compile-Time Safety Techniques

Open the [guide index](README.md) for all catalog pages and use cases. The paths below are relative to this skill.

## Core tenets

Use these defaults in design and review. If a type checker is available, state what it enforces. Check the other rules where data enters, changes, or leaves the program.

**Terms**

- An **invariant** is a condition that must hold. An **assumption** is a condition that the design relies on but does not enforce.
- An **illegal state** violates an invariant. An **illegal step** is a transition the current state does not permit.
- An **effect** observes or changes the outside world. A **task** can run independently of its caller. A **resource** needs a release action.
- A **boundary** is a place where data enters or leaves the program. A **pure** function has no effects. **Authority** is permission to cause an effect.

**Cost rule.** Add a type or a check only when it prevents a specific error. First, name that error and say what it costs. Usually add one at an important boundary, and for a fact that code uses far from its check. A harmless display-only value can stay plain.

- Apply this decision to new code and to old code. A type or a check costs much less when you write new code than when you change old code later. Thus a smaller benefit is sufficient in new code. In old code, look for a concrete benefit, for example to prevent data loss or to catch a silent error.
- Revisit the decision if a value gains another use. A label printed in a report can stay plain. A label used to select a job can need a check.

1. **State invariants and assumptions.** Say how the code enforces each invariant. Record the evidence for each assumption, and the change that can make it false.
    - A type, a checked constructor, or the structure of the code can enforce an invariant. Tests and models give evidence for the cases they examine. Record assumptions that still need review.
    - Write the laws of each core operation, and test them on many generated inputs. A law is an equation that is always true for the operation. Examples are a round trip through a codec, and a merge that gives the same result in each order. When an illegal step across time or across processes can do real harm, check the design with a model checker.
2. **Choose types that exclude illegal states.** The type must hold every legal value. Exclude each illegal combination that a practical type can exclude. Distinguish values with different meanings, even when their representations match. → [UC01](usecases/UC01-invalid-states.md), [T03](catalog/T03-newtypes-opaque.md)
    - A closed set of states excludes each value outside the set. A nonempty sequence holds every legal input of an operation that reads the first item. When no type excludes every illegal value, choose the type with the fewest illegal values.
    - Separate types for account IDs and order IDs can prevent a mix-up, even when both types hold the same integers.
3. **Parse input into checked values.** Let a successful check create the value. Make the check the only way to create it. Pass the checked value, not the raw input, to the code that relies on the check. → [T26](catalog/T26-refinement-types.md), [T58](catalog/T58-witness-evidence.md)
    - Check input from outside the trusted code. Keep the fields that the check covers in the checked value. A check that returns only a boolean gives later code only the raw input, so that code must check again.
    - A mutable input can change after the check, through a reference that other code keeps. After such a change, the result of the check is no longer true. At the check, copy the checked fields into an immutable value, or give one owner control over each change.
4. **Keep decisions pure and effects at the boundary.** Pass the data that a decision function needs as arguments, so that the function does not read it. Let the code at the boundary read inputs, call those functions, and apply their decisions. → [UC11](usecases/UC11-effect-tracking.md)
    - For example, the code at the boundary can read the clock. It passes the time into a decision about the schedule. As a result, the same inputs produce the same decision in a test.
5. **Enforce invariants with types where possible.** Test behavior the checker cannot establish. For a costly misuse, add a test for the type checker. The test shows that a valid call passes the checker and that the misuse fails with the expected error.
    - The type checker cannot verify the check inside a checked constructor or parser, so test that code directly. In a rejection test, start from a valid call and change only the input under test. Then check that the error names that input.
6. **Make functions total.** Return a meaningful result for every input that the parameter types permit, and ensure the computation terminates. Cover each case the checker can distinguish. → [T51](catalog/T51-totality.md), [T28](catalog/T28-termination.md), [T34](catalog/T34-never-bottom.md)
    - Narrow the input or include each possible outcome in the result. For a closed set, handle its members explicitly so the checker can flag a new case. Reserve a fallback for an open set.
    - A function that covers each case can still throw an error or loop forever. Use a termination proof where available, or show that each step moves toward a bound. Put a limit on each wait, queue, and retry. When the code reaches a limit, return a result that the caller must handle.
7. **Prefer immutable values.** Keep a checked fact true with an immutable copy, or let only one owner write the value that holds it. Check facts about the outside world again when they can expire. → [T32](catalog/T32-immutability-markers.md)
    - A read-only view is not immutable, because a writer can still change the storage under it. A frozen record can still contain a mutable collection. An immutable credential can expire even when all its fields stay the same.
8. **Give mutable state an owner.** Identify who controls changes. The owner can grant a writer exclusive access for a limited time.
    - An owner can handle requests one at a time, or lend exclusive access. A borrower can write while the owner keeps ownership. Give readers a stable view when they need one.
9. **Model a lifecycle with explicit states when an illegal step can do harm.** Restrict operations by state. If callers can keep an old handle, check the current state before each operation. → [UC13](usecases/UC13-state-machines.md)
    - A type for each state can prevent a call on a handle in the wrong state. A transition that takes ownership of the old handle can also prevent its reuse, when the language enforces exclusive ownership. Otherwise an owner can reject an old handle at use time.
    - When an illegal step is clear and harmless, a state field and checked transitions are sufficient.
10. **Pass only the authority a function needs.** Let the caller choose which operations the function can use. When the function only reads data, pass the data, not the authority to fetch it. → [T12](catalog/T12-effect-tracking.md)
    - Pass the required clock, database operation, or service interface explicitly. An implementation with access to a global service can still bypass the interface, so keep each effect behind it.
    - Limit the data as well. A report that uses two fields can receive just those two fields.
11. **Model the outcomes of each effect.** Record a write as unknown if its reply is lost. Retry only if the receiver guarantees that a repeat is safe. You can also retry when you can show that the first write had no effect. → [UC08](usecases/UC08-error-handling.md)
    - Give a distinct outcome to each case that changes what a caller does. Check these cases against the service contract or observed behavior. Map an unrecognized reply to its own case, and keep its raw data.
    - A request ID prevents a second effect only if the receiver checks it for the same operation. The receiver must also keep it for the full retry period. Even a safe repeat can lose its reply. Query the status if the service supports it. Otherwise retain the unknown outcome for reconciliation.
    - Record the service versions for which these outcomes are correct, and check the version at the boundary.
12. **Give each task and resource an owner and a scope.** Request the cancellation of a task when the scope no longer needs its result. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used. → [UC11](usecases/UC11-effect-tracking.md)
    - When the scope ends by success, failure, or cancellation, wait for the cleanup of each child task. Then close the shared resources. Observe the outcome of each child task. A cleanup failure is also an outcome.
    - A task that outlives its caller needs an explicit handoff to another owner, such as a supervisor. Transfer the resources it still needs with it.
13. **Make errors, repairs, and defaults visible.** If the contract documents a default for an absent input, apply it. Reject malformed input unless the contract permits a repair. Report each repair to the caller, and each default that can change what the caller does. → [UC08](usecases/UC08-error-handling.md)
    - Choose the default, the repair, or the rejection at the boundary. Name the field and the cause in each error. The result can tell the caller which default or repair the code applied. Report each malformed item in a collection. Never drop it or change it into a valid empty value.
14. **Share a wire contract across boundaries.** When you control both sides, generate the code for each side from one definition where practical. Test real messages between each supported producer version and consumer version. Also test each conversion between the wire format and a domain type that you write by hand. → [UC19](usecases/UC19-serialization.md)
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. An old build and a new build of one program can also be a producer and a consumer. Put a version in the wire format.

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
