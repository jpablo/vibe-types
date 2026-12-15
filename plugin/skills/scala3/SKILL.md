---
name: scala3
description: Scala 3 type safety for Scala code and ports to Scala 3. Use for opaque types, enums, ADTs, GADTs, givens, match types, context functions, inline, capture checking, Scala compiler errors, and resource ownership or cancellation in Cats Effect and ZIO. Consult for type class derivation with `derives` and extension method lookup, including how to import a method on String or another receiver across packages.
metadata:
  version: "0.4.0"
---

# Scala 3 — Compile-Time Safety Techniques

Read paths under `catalog/` and `usecases/` relative to the folder that contains this `SKILL.md`.

Use the [complete guide index](README.md) for all techniques and use cases. For input validation, start with the [job parser](usecases/UC01-invalid-states.md#6--parse-a-job-at-the-input-boundary). For cancellation and resource lifetime, use the [Cats Effect ownership example](usecases/UC21-concurrency.md#2--keep-a-resource-open-until-child-cleanup-finishes).

Compile an external caller with the exact public syntax. A requested `listen().accept()` or `build()` needs an empty parameter list on each named method. [State transitions](usecases/UC13-state-machines.md) · [Builder evidence](usecases/UC09-builder-config.md)

**Compiler settings.** Examples target Scala 3.10.1. Incomplete matches produce warning E029 by default. Enable `-Werror` to make them fail the build. Matchable checks use `-source:future`. Null checks use `-Yexplicit-nulls`. Capture checking and safer exceptions are experimental.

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
6. **Make functions total.** Return a meaningful result for every input that the parameter types permit, and ensure the computation terminates. Cover each case the checker can distinguish. → [UC03](usecases/UC03-exhaustiveness.md), [T34](catalog/T34-never-bottom.md)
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
12. **Give each task and resource an owner and a scope.** Request the cancellation of a task when the scope no longer needs its result. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used. → [UC21](usecases/UC21-concurrency.md)
    - When the scope ends by success, failure, or cancellation, wait for the cleanup of each child task. Then close the shared resources. Observe the outcome of each child task. A cleanup failure is also an outcome.
    - A task that outlives its caller needs an explicit handoff to another owner, such as a supervisor. Transfer the resources it still needs with it.
13. **Make errors, repairs, and defaults visible.** If the contract documents a default for an absent input, apply it. Reject malformed input unless the contract permits a repair. Report each repair to the caller, and each default that can change what the caller does.
    - Choose the default, the repair, or the rejection at the boundary. Name the field and the cause in each error. The result can tell the caller which default or repair the code applied. Report each malformed item in a collection. Never drop it or change it into a valid empty value.
14. **Share a wire contract across boundaries.** When you control both sides, generate the code for each side from one definition where practical. Test real messages between each supported producer version and consumer version. Also test each conversion between the wire format and a domain type that you write by hand. → [UC19](usecases/UC19-serialization.md)
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. An old build and a new build of one program can also be a producer and a consumer. Put a version in the wire format.

## Full catalog (type system features → constraints they enforce)

- **Union & intersection types** — express alternatives without common supertype (`A | B`); combine capabilities (`A & B`) → `catalog/T02-union-intersection.md`
- **Type lambdas** — abstract over type constructors inline; partially apply binary constructors for type-class shapes → `catalog/T40-type-lambdas.md`
- **Match types** — compute types from types via pattern matching; type-level conditional logic → `catalog/T41-match-types.md`
- **Givens & using clauses** — principled type-class dispatch; compiler supplies evidence automatically → `catalog/T05-type-classes.md`
- **Context functions & context bounds** — abstract over contextual dependencies as types; lightweight capability annotation → `catalog/T42-context-functions.md`
- **Extension methods** — attach operations to types you don't own; conditional syntax via type-class evidence → `catalog/T19-extension-methods.md`
- **Type-class derivation** — auto-generate instances for any ADT from compile-time structure → `catalog/T06-derivation.md`
- **Multiversal equality** — restrict `==` so only semantically meaningful comparisons compile → `catalog/T20-equality-safety.md`
- **Conversions, by-name params, deferred givens** — explicit opt-in conversions; break circular given dependencies → `catalog/T18-conversions-coercions.md`
- **Enums, ADTs, GADTs** — closed variant sets with exhaustive matching; per-branch type refinement → `catalog/T01-algebraic-data-types.md`
- **Opaque types** — distinct types sharing the same representation; prevent value mix-ups, no boxing in monomorphic use (boxes when used as a type argument, like any type, with no overhead beyond the underlying type) → `catalog/T03-newtypes-opaque.md`
- **open, export, transparent** — control extensibility; delegate via composition; suppress traits from inferred types → `catalog/T21-encapsulation.md`
- **Matchable & TypeTest** — check abstract selectors under `-source:future` and supply runtime type-test witnesses → `catalog/T14-type-narrowing.md`
- **Structural & refined types, named tuples** — statically-checked duck typing; lightweight records without case classes → `catalog/T07-structural-typing.md`
- **Kind polymorphism** — type parameters ranging over any kind; universal type tags → `catalog/T35-universes-kinds.md`
- **Inline & compile-time ops** — constant folding, dead-branch elimination, compile-time specialization → `catalog/T16-compile-time-ops.md`
- **Macros (quotes & splices)** — type-safe compile-time code generation and AST transformation → `catalog/T17-macros-metaprogramming.md`
- **Explicit nulls** — enable explicit nulls and narrow references of type `T | Null` → `catalog/T13-null-safety.md`
- **Erased definitions** — compile-time-only parameters; zero-cost type-level evidence → `catalog/T27-erased-phantom.md`
- **Capture checking & CanThrow** — track retained capabilities and required exception handlers → `catalog/T12-effect-tracking.md`
- **Named type arguments, `into`, modularity, and preview syntax** — selective type parameter binding; fine-grained conversion control → `catalog/T43-experimental-preview.md`
- **Changed & dropped features** — more predictable inference and resolution; removed unsound Scala 2 features → `catalog/T44-changed-dropped.md`
- **Refinement types** — value-level predicates enforced at compile time via Iron or refined libraries → `catalog/T26-refinement-types.md`
- **Generics & bounded polymorphism** — upper/lower bounds, context bounds, F-bounded polymorphism → `catalog/T04-generics-bounds.md`
- **Variance & subtyping** — covariant `+A`, contravariant `-A`, invariant; Liskov at the type level → `catalog/T08-variance-subtyping.md`
- **Callable types & overloading** — function types, SAM types, eta-expansion, method overloading → `catalog/T22-callable-typing.md`
- **Type aliases** — transparent aliases, parameterized aliases, type members, path-dependent types → `catalog/T23-type-aliases.md`
- **Record types & data modeling** — case classes, named tuples, product types with auto-derived methods → `catalog/T31-record-types.md`
- **Self types** — self-type annotations (`self: T =>`), capability requirements without inheritance → `catalog/T33-self-type.md`
- **Nothing & bottom type** — universal subtype, `throw`, `???`, empty collections, covariant widening → `catalog/T34-never-bottom.md`
- **Singleton types & compile-time value parameters** — literal types, `constValue`, `compiletime.ops`; encode sizes/dimensions in types → `catalog/T15-const-generics.md`
- **Literal types** — every literal has a singleton type; foundation for type-level computation and value discrimination → `catalog/T52-literal-types.md`
- **Path-dependent types** — type members, instance-dependent types (`x.Inner`), abstract type members → `catalog/T53-path-dependent-types.md`
- **Immutability markers** — `val`, `final`, `sealed`, immutable collections; immutability is the default → `catalog/T32-immutability-markers.md`
- **Trait-based dynamic dispatch** — traits + abstract classes for runtime polymorphism; JVM vtable → `catalog/T36-trait-objects.md`
- **Given/implicit resolution** — Scala's trait solver: search scopes, priority, divergence detection → `catalog/T37-trait-solver.md`
- **Associated types** — abstract type members in traits; alternative to type parameters → `catalog/T49-associated-types.md`
- **Annotations & compiler directives** — `@inline`, `@tailrec`, `@targetName`, `@deprecated` → `catalog/T39-notation-attributes.md`
- **Dependent types** *(via path-dependent + match types)* — approximate value-indexed patterns → `catalog/T09-dependent-types.md`
- **Coherence & instance scoping** *(via given import rules)* — no orphan rule; import-based visibility → `catalog/T25-coherence-orphan.md`

- **Functor / Applicative / Monad** — map, flatMap, pure; compositional effect chaining via cats → `catalog/T54-functor-applicative-monad.md`
- **Monad transformers** — EitherT, StateT, ReaderT; compose effects in a stack → `catalog/T55-monad-transformers.md`
- **Tagless final** — decouple program description from interpretation; swap runtimes → `catalog/T56-tagless-final.md`
- **Typestate pattern** — phantom types track state; invalid transitions don't compile → `catalog/T57-typestate.md`
- **Witness & evidence types** — =:=, <:<, given evidence; compiler proves preconditions → `catalog/T58-witness-evidence.md`
- **Existential types** — abstract type members, wildcard types; hide concrete types → `catalog/T59-existential-types.md`
- **Recursive types** — sealed enum/trait hierarchies defined in terms of themselves → `catalog/T61-recursive-types.md`
## Use cases (problem → which features help)

- **Preventing invalid states** — make impossible states impossible via ADTs, opaque types, phantom types, GADTs → `usecases/UC01-invalid-states.md`
- **Domain modeling** — newtypes, smart constructors, closed state hierarchies, capability composition → `usecases/UC02-domain-modeling.md`
- **Exhaustiveness** — handle every case in a closed hierarchy → `usecases/UC03-exhaustiveness.md`
- **Generic constraints** — require type bounds and evidence before calling a function → `usecases/UC04-generic-constraints.md`
- **Structural contracts** — select named members from unrelated types → `usecases/UC05-structural-contracts.md`
- **Immutability** — preserve immutable state when callers retain aliases → `usecases/UC06-immutability.md`
- **Callable contracts** — constrain argument, result and capability types → `usecases/UC07-callable-contracts.md`
- **Access & encapsulation** — hide representations, selective delegation, controlled inheritance, scope qualifiers → `usecases/UC10-encapsulation.md`
- **Effect tracking** — checked exceptions, capability passing, Reader/Writer patterns, tagless final → `usecases/UC11-effect-tracking.md`
- **Compile-time programming** — inline branching, type-level arithmetic, macros for validation and codegen → `usecases/UC12-compile-time.md`
- **Protocol & state machines** — enforce valid call ordering at compile time; phantom builders, GADT protocols → `usecases/UC13-state-machines.md`
- **Extensibility** — type-class pattern, extension methods, export for delegation, open modifier → `usecases/UC14-extensibility.md`
- **Equality & comparison** — prevent nonsensical equality checks; multiversal equality, CanEqual derivation → `usecases/UC15-equality.md`
- **Nullability & optionality** — eliminate NPEs through explicit nulls, union types, match types → `usecases/UC16-nullability.md`
- **Variance & subtyping** — control covariance/contravariance precisely; opaque types breaking subtyping → `usecases/UC17-variance.md`
- **Type-level arithmetic** — enforce numeric constraints at compile time; compiletime.ops, match type recursion → `usecases/UC18-type-arithmetic.md`
- **Serialization codecs** — auto-derive serializers with full type safety; Mirror inspection, schema validation → `usecases/UC19-serialization.md`
- **DSL & builder patterns** — type-safe DSLs where invalid compositions are compile errors; context functions, phantom builders → `usecases/UC09-builder-config.md`
- **Concurrency** — own fibers and resources and coordinate atomic updates → `usecases/UC21-concurrency.md`
- **Error handling** — CanThrow capabilities, error ADTs, union type channels → `usecases/UC08-error-handling.md`


When this skill is loaded, say "Scala skill loaded 🎯"
