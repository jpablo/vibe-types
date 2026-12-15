---
name: python
description: Python type-checking constraint techniques — annotations, Union, Literal, TypedDict, Protocol, generics, TypeGuard, Final, dataclasses. Use this skill whenever the user writes Python with type hints, mentions mypy or pyright, asks about typing module features, discusses Protocol, TypedDict, NewType, dataclasses, Literal, overload, ParamSpec, or any type annotation. Also use when adding types to untyped code or debugging type checker errors.
metadata:
  version: "0.3.1"
---

# Python — Type-Checking Constraint Techniques

Read paths under `catalog/` and `usecases/` relative to the folder that contains this `SKILL.md`.

The [Python guide index](README.md) lists every technique and use case, including [message validation](usecases/UC01-invalid-states.md#parse-a-job-message) and [task cleanup](usecases/UC21-concurrency.md#e--own-concurrent-tasks-through-failure).

For numeric APIs, test the declared failure value for [zero and overflow](usecases/UC08-error-handling.md#a--optional-return-for-nullable-results). When scheduling a callback, check whether its return type is a [coroutine or a general awaitable](usecases/UC21-concurrency.md#c--async-callback-typing).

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
3. **Parse input into checked values.** Let a successful check create the value. Control other construction paths. Pass the checked value to code that relies on it. → [T26](catalog/T26-refinement-types.md), [T14](catalog/T14-type-narrowing.md)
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
14. **Share a wire contract across boundaries.** When you control both sides, generate representations where practical. Test real messages across supported producer and consumer versions, including hand-written mappings.
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. Old and new builds can also be separate producers and consumers.

## Full catalog (type system features → constraints they enforce)

- **Basic annotations, Optional, None** — variables/params/returns match declared types; None must be handled explicitly → `catalog/T13-null-safety.md`
- **Union and Literal types** — value must be one of declared types or literal values → `catalog/T02-union-intersection.md`
- **TypedDict** — dict keys, value types, and required/optional presence enforced statically → `catalog/T31-record-types.md`
- **NewType** — distinct type prevents interchanging semantically different values → `catalog/T03-newtypes-opaque.md`
- **Enums with static typing** — values restricted to closed named set; exhaustiveness on match/case → `catalog/T01-algebraic-data-types.md`
- **Dataclasses and typed data modeling** — field types enforced; @dataclass_transform extends to third-party decorators → `catalog/T06-derivation.md`
- **Generics, TypeVar, bounded types** — generic code preserves type relationships; bounds restrict acceptable types → `catalog/T04-generics-bounds.md`
- **ParamSpec and TypeVarTuple** — preserve callable signatures through decorators; variadic generics → `catalog/T45-paramspec-variadic.md`
- **Protocol (structural subtyping)** — class satisfies Protocol if it has required methods/attrs — no inheritance needed → `catalog/T07-structural-typing.md`
- **Abstract base classes** — subclasses must implement all abstract methods; cannot instantiate ABC directly → `catalog/T05-type-classes.md`
- **Callable types and @overload** — constrain function signatures as arguments; different return types per arg pattern → `catalog/T22-callable-typing.md`
- **Final and ClassVar** — prevent reassignment/override; distinguish class-level from instance-level attrs → `catalog/T32-immutability-markers.md`
- **TypeGuard, TypeIs, and type narrowing** — user-defined narrowing functions the checker trusts; exhaustive branch analysis → `catalog/T14-type-narrowing.md`
- **Never and NoReturn** — mark functions that never return; bottom type for exhaustiveness proofs → `catalog/T34-never-bottom.md`
- **Annotated and type metadata** — attach metadata for runtime validators (Pydantic, beartype) while keeping base type visible → `catalog/T26-refinement-types.md`
- **Self type** — methods return same type as the class they're called on; fluent/builder APIs → `catalog/T33-self-type.md`
- **TypeAlias and the `type` statement** — explicit alias declarations; lazy evaluation and forward references → `catalog/T23-type-aliases.md`
- **Generic classes and variance** — user-defined generics preserve type-parameter relationships; variance prevents unsound substitutions → `catalog/T08-variance-subtyping.md`
- **Unpack and **kwargs typing** — constrain individual keyword argument types via TypedDict → `catalog/T46-kwargs-typing.md`
- **Type inference, gradual typing, Any** — checker infers types; Any disables checks; --strict controls enforcement → `catalog/T47-gradual-typing.md`
- **Literal types** — restrict parameters to specific values (`Literal["a", "b"]`); discriminate without enums → `catalog/T52-literal-types.md`
- **Effect tracking** *(via Result patterns)* — `T | Error` unions, context managers, exception groups → `catalog/T12-effect-tracking.md`
- **Metaprogramming** *(via decorators)* — decorators, metaclasses, `__init_subclass__`, `dataclass_transform` → `catalog/T17-macros-metaprogramming.md`
- **Type conversions** *(via dunder methods)* — `__int__`, `__float__`, `__str__`; no implicit conversions → `catalog/T18-conversions-coercions.md`
- **Equality safety** *(via __eq__)* — opt-in equality, `@dataclass(eq=True)`, Protocol for comparison → `catalog/T20-equality-safety.md`
- **Encapsulation** *(convention-based)* — `_private`, `__mangling`, `__all__`, `@property` → `catalog/T21-encapsulation.md`
- **Phantom types** *(via TYPE_CHECKING)* — `if TYPE_CHECKING:` guards, NewType for type-level tracking → `catalog/T27-erased-phantom.md`
- **Runtime polymorphism** *(via ABC/Protocol)* — ABC and Protocol as trait-object analogs → `catalog/T36-trait-objects.md`
- **Associated types** *(via Protocol members)* — Protocol type annotations, ClassVar, Generic output types → `catalog/T49-associated-types.md`

- **Typestate pattern** *(via Literal + overload)* — Generic state parameter, checker-enforced → `catalog/T57-typestate.md`
- **Existential types** *(via Protocol)* — interface without knowing concrete type → `catalog/T59-existential-types.md`
- **Recursive types** *(via forward references)* — recursive type aliases, annotations → `catalog/T61-recursive-types.md`
## Use cases (problem → which features help)

- **Preventing invalid states** — only valid domain states are representable; invalid combinations are type errors (enums, Literal, NewType, Union) → `usecases/UC01-invalid-states.md`
- **Domain modeling** — domain primitives carry semantic meaning that prevents mix-ups (NewType, dataclasses, TypedDict, Annotated) → `usecases/UC02-domain-modeling.md`
- **Type narrowing and exhaustiveness** — after a check, the type is narrowed; all cases must be handled (isinstance, TypeGuard, TypeIs, assert_never) → `usecases/UC03-exhaustiveness.md`
- **Generic constraints** — generic functions accept only types satisfying declared bounds (TypeVar, Protocol, ABC) → `usecases/UC04-generic-constraints.md`
- **Structural contracts** — duck typing gets static verification (Protocol) → `usecases/UC05-structural-contracts.md`
- **Immutability and finality** — values, attrs, and hierarchies cannot be modified after declaration (frozen dataclass, Final) → `usecases/UC06-immutability.md`
- **API contracts and callable typing** — callback/decorator signatures preserve parameter and return types (Callable, ParamSpec, @overload) → `usecases/UC07-callable-contracts.md`
- **Error handling with types** — error paths tracked in the type system rather than try/except convention (Optional, Union results, NoReturn) → `usecases/UC08-error-handling.md`
- **Configuration and builder patterns** — required fields must be provided; config objects have validated shapes (TypedDict, dataclasses, Unpack) → `usecases/UC09-builder-config.md`
