---
name: scala3
description: Scala 3 type safety for Scala code and ports to Scala 3. Use for opaque types, enums, ADTs, GADTs, givens, match types, context functions, inline, capture checking, Scala compiler errors, and resource ownership or cancellation in Cats Effect and ZIO. Consult for type class derivation with `derives` and extension method lookup, including how to import a method on String or another receiver across packages.
metadata:
  version: "0.3.2"
---

# Scala 3 — Compile-Time Safety Techniques

Read paths under `catalog/` and `usecases/` relative to the folder that contains this `SKILL.md`.

Use the [complete guide index](README.md) for all techniques and use cases. For input validation, start with the [job parser](usecases/UC01-invalid-states.md#6--parse-a-job-at-the-input-boundary). For cancellation and resource lifetime, use the [Cats Effect ownership example](usecases/UC21-concurrency.md#2--keep-a-resource-open-until-child-cleanup-finishes).

Compile an external caller with the exact public syntax. A requested `listen().accept()` or `build()` needs an empty parameter list on each named method. [State transitions](usecases/UC13-state-machines.md) · [Builder evidence](usecases/UC09-builder-config.md)

**Compiler settings.** Examples target Scala 3.10.1. Incomplete matches produce warning E029 by default. Enable `-Werror` to make them fail the build. Matchable checks use `-source:future`. Null checks use `-Yexplicit-nulls`. Capture checking and safer exceptions are experimental.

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
6. **Make functions total.** Return a meaningful result for every admitted input and ensure the computation terminates. Cover each case the checker can distinguish. → [UC03](usecases/UC03-exhaustiveness.md), [T34](catalog/T34-never-bottom.md)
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
12. **Give each task and resource an owner and a scope.** Request cancellation when needed. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used. → [UC21](usecases/UC21-concurrency.md)
    - Arrange scope exit so that success, failure, and cancellation all wait for child cleanup before closing shared resources. Observe each child’s outcome, including a cleanup failure.
    - A task that outlives its caller needs an explicit handoff to another owner, such as a supervisor. Transfer the resources it still needs with it.
13. **Make errors, repairs, and defaults visible.** Apply a documented default for missing input. Reject malformed input unless the contract permits a repair. Report repairs and relevant defaults to the caller.
    - Make this decision at the boundary. Name the field and cause of an error. A result can carry the decision. Avoid silently dropping a malformed item or turning it into a valid empty value.
14. **Share a wire contract across boundaries.** When you control both sides, generate representations where practical. Test real messages across supported producer and consumer versions, including hand-written mappings. → [UC19](usecases/UC19-serialization.md)
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. Old and new builds can also be separate producers and consumers.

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
