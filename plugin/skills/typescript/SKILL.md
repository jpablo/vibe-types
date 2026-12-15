---
name: typescript
description: TypeScript compile-time safety techniques — discriminated unions/exhaustive narrowing, structural typing, conditional types (keyof, infer, extends), mapped and utility types (Partial/Required/Readonly/Pick/Omit, DeepPartial), template literal types, branded/nominal types, satisfies/const assertions, strictNullChecks/noUncheckedIndexedAccess, generics. Use when the user writes TypeScript, wants to derive static types from validation schemas (Zod z.infer, io-ts, Valibot, TypeBox) to keep schema and types in sync, mentions mapped/utility types (“make every field readonly and optional”), keyof/infer/generic constraints, template literal types, discriminated unions/narrowing or exhaustiveness checks, or asks about tsc/tsserver errors like TS2322/TS2345/TS2559/TS2367. Also use when porting type-level patterns from Scala, Rust, Python, or Haskell to TypeScript. Do not use for JavaScript runtime code, framework behavior (Node/React), build tooling, performance, or schema parsing/validation runtime concerns.
metadata:
  version: "0.3.1"
---

# TypeScript — Compile-Time Safety Techniques

Read paths under `catalog/` and `usecases/` relative to the folder that contains this `SKILL.md`.

The [guide index](README.md) lists every technique and use case. For a complete example, see [parsing a job](usecases/UC19-serialization.md#parse-a-job-retain-its-value-and-format-every-variant) or [canceling and joining two tasks](usecases/UC21-concurrency.md#own-two-tasks-until-both-settle).

For a staged builder, compile the consumer’s full call chain and read the returned fields. Check both the type of an [optional field and whether the key is present](usecases/UC09-builder-config.md#build-a-value-with-an-optional-method).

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
2. **Choose types that exclude illegal states.** Keep every required value and exclude specific invalid combinations. Distinguish values with different meanings, even when their representations match. → [UC01](usecases/UC01-invalid-states.md)
    - A closed set of states can exclude unknown combinations. A nonempty sequence can represent every permitted input to a first-item operation. Choose based on which values are legal.
    - Distinct account and order IDs can prevent a mix-up even when both use the same integers.
3. **Parse input into checked values.** Let a successful check create the value. Control other construction paths. Pass the checked value to code that relies on it. → [UC19](usecases/UC19-serialization.md)
    - Check input from outside the trusted code. Retain the validated fields. A boolean alone leaves later callers with the original input.
    - When callers can change data through another reference, copy the fields that carry the guarantee or give an owner control over every change.
4. **Keep decisions pure and effects at the boundary.** Give decision functions the data they need. Let the outer code read inputs, call those functions, and apply their decisions.
    - For example, the boundary can read the clock and pass the time into a scheduling decision. The same inputs then produce the same decision in a test.
5. **Enforce invariants with types where possible.** Test behavior the checker cannot establish. For a costly misuse, check that a valid call passes and the misuse fails for the intended reason.
    - Test the constructor or parser that establishes the fact. In a rejection test, change only the disputed input and check the diagnostic at that operation.
6. **Make functions total.** Return a meaningful result for every admitted input and ensure the computation terminates. Cover each case the checker can distinguish. → [UC03](usecases/UC03-exhaustiveness.md)
    - Narrow the input or include each possible outcome in the result. For a closed set, handle its members explicitly so the checker can flag a new case. Reserve a fallback for an open set.
    - Covering the cases still permits a branch to throw or loop. Use a termination proof where available or show progress toward a bound. Give waits, queues, and retries limits when exhausting them needs a caller decision.
7. **Prefer immutable values.** Preserve checked facts with an immutable snapshot or controlled writes. Check facts about the outside world again when they can expire. → [UC06](usecases/UC06-immutability.md)
    - A read-only view can share storage with a writer. Freezing a record can still leave its nested collection mutable. An immutable credential can expire even when all its fields stay the same.
8. **Give mutable state an owner.** Identify who controls changes. The owner can grant a writer exclusive access for a limited time.
    - An owner can serialize requests or lend exclusive access. A borrower may write while the original owner retains ownership. Give readers a stable view when they need one.
9. **Model a harmful lifecycle with explicit states.** Restrict operations by state. If callers can keep an old handle, check the live state before acting. → [UC13](usecases/UC13-state-machines.md)
    - A state-specific type can rule out calls on the wrong kind of handle. A consuming transition can also prevent reuse when the language enforces exclusive ownership. Otherwise an owner can reject a stale handle at use time.
    - An ordinary state field and checked transitions can suffice for a simple lifecycle.
10. **Pass only the authority a function needs.** Give the caller control over the allowed operations. Pass plain data when the function only needs to read it.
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

- **Discriminated unions & ADTs** — closed tagged unions; exhaustive `switch`; invalid states unrepresentable → `catalog/T01-algebraic-data-types.md`
- **Union & intersection types** — `A | B`, `A & B`; express alternatives without class hierarchies → `catalog/T02-union-intersection.md`
- **Branded/opaque types** — `type UserId = string & { __brand: "UserId" }`; prevent value mix-ups at zero runtime cost → `catalog/T03-newtypes-opaque.md`
- **Generics & bounds** — `<T extends U>`; generic code only compiles when constraints hold → `catalog/T04-generics-bounds.md`
- **Type classes** — TypeScript supports explicit dictionaries. Automatic instance search is unsupported → `catalog/T05-type-classes.md`
- **Decorators & schema derivation** — stage-3 decorators, `zod.infer<>`, `reflect-metadata`; auto-generate instances from shape → `catalog/T06-derivation.md`
- **Structural typing** — TypeScript's core is structural; shape conformance without inheritance → `catalog/T07-structural-typing.md`
- **Variance & subtyping** — implicit covariance/contravariance in function and generic positions → `catalog/T08-variance-subtyping.md`
- **Effect tracking** — `Promise<T>`, `Result` patterns, fp-ts `IO`; track side effects at type level → `catalog/T12-effect-tracking.md`
- **Null safety** — `strictNullChecks`, `T | null | undefined`, optional chaining; reference types never null by default → `catalog/T13-null-safety.md`
- **Type narrowing & exhaustiveness** — type guards, `in`, `instanceof`, discriminant checks; narrow to specific branch → `catalog/T14-type-narrowing.md`
- **Decorators & metaprogramming** — stage-3 decorators; type-level tricks with conditional/mapped types → `catalog/T17-macros-metaprogramming.md`
- **Type assertions & coercions** — `as`, `satisfies`, `is` predicates; explicit opt-in conversions → `catalog/T18-conversions-coercions.md`
- **Encapsulation & module boundaries** — `private`, `#field`, `readonly`, module exports; control surface area → `catalog/T21-encapsulation.md`
- **Callable types & overloads** — function types, overload signatures, `ReturnType<F>` → `catalog/T22-callable-typing.md`
- **Type aliases** — `type Foo = ...`; recursive aliases, utility types → `catalog/T23-type-aliases.md`
- **Refinement types** — branded types + smart constructors; validate at boundary, carry proof in type → `catalog/T26-refinement-types.md`
- **Phantom types** — brand intersection pattern; compile-time-only type markers, zero runtime cost → `catalog/T27-erased-phantom.md`
- **Record types & interfaces** — `interface`, object literal types, `Record<K, V>`, index signatures → `catalog/T31-record-types.md`
- **Immutability** — `readonly`, `as const`, `Readonly<T>`, `ReadonlyArray<T>`; prevent reassignment → `catalog/T32-immutability-markers.md`
- **Polymorphic `this`** — fluent builder chains; subclass-aware return types → `catalog/T33-self-type.md`
- **Never & bottom type** — `never`; exhaustiveness proofs; unreachable branches → `catalog/T34-never-bottom.md`
- **Runtime polymorphism** — interfaces + class; `instanceof` dispatch; union narrowing → `catalog/T36-trait-objects.md`
- **Conditional types** — `T extends U ? X : Y`; `infer`; type-level branching and computation → `catalog/T41-match-types.md`
- **Variadic tuples** — `[...T]`; `infer` in tuple position; spreading tuple types → `catalog/T45-paramspec-variadic.md`
- **Gradual typing & `any`** — `any`, `unknown`, `--strict` flags; escape hatches and enforcement levels → `catalog/T47-gradual-typing.md`
- **Infer & associated types** — `infer R` in conditional types; `ReturnType`, `Parameters`, `Awaited` → `catalog/T49-associated-types.md`
- **Literal types** — `"foo"`, `42`, `true`; restrict types to specific values; string discriminants → `catalog/T52-literal-types.md`
- **Functor/Monad (fp-ts)** — `map`, `chain`, `pipe`; compositional effect chaining via fp-ts Option/Either/Task → `catalog/T54-functor-applicative-monad.md`
- **Typestate pattern** — phantom brands track state; invalid transitions don't compile → `catalog/T57-typestate.md`
- **Existential types** — pass a hidden type to a generic callback → `catalog/T59-existential-types.md`
- **Recursive types** — self-referential interfaces and `type` aliases; trees, JSON, expressions → `catalog/T61-recursive-types.md`
- **Mapped types & keyof/typeof** — `{ [K in keyof T]: ... }`; `keyof`, `typeof`; transform and query object shapes → `catalog/T62-mapped-types.md`
- **Template literal types** — `` `${A}${B}` ``; string-level type computation; route patterns, CSS → `catalog/T63-template-literal-types.md`
- **Async iteration & generators** — `AsyncIterator`, `for await...of`, async generators; type-safe async streams → `catalog/T64-async-iteration.md`

## Use cases (problem → which features help)

- **Preventing invalid states** — discriminated unions, branded types, phantom types → `usecases/UC01-invalid-states.md`
- **Domain modeling** — newtypes, smart constructors, closed hierarchies → `usecases/UC02-domain-modeling.md`
- **Exhaustiveness checking** — compiler enforces all variants handled → `usecases/UC03-exhaustiveness.md`
- **Generic constraints** — accept only types satisfying required shape → `usecases/UC04-generic-constraints.md`
- **Structural contracts** — interface shape enforcement without inheritance → `usecases/UC05-structural-contracts.md`
- **Immutability** — prevent mutation after construction → `usecases/UC06-immutability.md`
- **Callable contracts** — constrain function signatures and overloads → `usecases/UC07-callable-contracts.md`
- **Error handling** — type-safe error channels via union types and Result → `usecases/UC08-error-handling.md`
- **Builder & config patterns** — DSLs where invalid compositions are type errors → `usecases/UC09-builder-config.md`
- **Encapsulation** — hide representations, control module surface → `usecases/UC10-encapsulation.md`
- **State machines** — enforce valid call ordering at type level → `usecases/UC13-state-machines.md`
- **Extensibility** — interface + declaration merging; open extension → `usecases/UC14-extensibility.md`
- **Equality constraints** — prevent accidental cross-type comparisons → `usecases/UC15-equality.md`
- **Nullability** — eliminate null bugs via strict null checks → `usecases/UC16-nullability.md`
- **Variance** — control covariance/contravariance in generic positions → `usecases/UC17-variance.md`
- **Serialization** — derive types from schemas and parse external data → `usecases/UC19-serialization.md`
- **Async & concurrency** — type-safe async composition (Promise, Awaited, AbortSignal) → `usecases/UC21-concurrency.md`
