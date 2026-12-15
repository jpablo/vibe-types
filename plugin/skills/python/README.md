# Python Type System Constraint Guide

> Status: **In Progress**

This section maps Python's type system features — type hints, the `typing` module, and static checkers (mypy/pyright) — to the constraints they enforce at check time.

Python's key difference from compiled languages: constraints are enforced by **static type checkers** rather than a compiler. The examples use Python 3.14 and the project’s locked Pyright configuration.

---

## Part I: Feature Catalog

One document per type system feature. Each answers: *Given this feature, what constraints can my type checker enforce?*

| ID | Document | Feature | Key constraint | Since |
|---|---|---|---|---|
| T01 | [Enums with Static Typing](catalog/T01-algebraic-data-types.md) | Enums | Values restricted to closed named set; exhaustiveness on match/case | 3.4; `StrEnum` 3.11 |
| T02 | [Union and Literal Types](catalog/T02-union-intersection.md) | Union and Literal | Value must be one of declared types or literal values | 3.5; `Literal` 3.8; `X \| Y` 3.10 |
| T03 | [NewType](catalog/T03-newtypes-opaque.md) | NewType | Distinct type prevents interchanging semantically different values | 3.5.2 |
| T04 | [Generics, TypeVar, Bounded Types](catalog/T04-generics-bounds.md) | Generics and TypeVar | Generic code preserves type relationships; bounds restrict types | 3.5; new syntax 3.12 |
| T05 | [Abstract Base Classes](catalog/T05-type-classes.md) | ABC | Subclasses must implement all abstract methods; cannot instantiate ABC | 3.0; typing 3.5+ |
| T06 | [Dataclasses and Typed Data Modeling](catalog/T06-derivation.md) | Dataclasses | Field types enforced; `@dataclass_transform` extends to third-party | 3.7; `dataclass_transform` 3.11 |
| T07 | [Protocol (Structural Subtyping)](catalog/T07-structural-typing.md) | Protocol | Class satisfies Protocol if it has required methods/attrs — no inheritance | 3.8 |
| T08 | [Generic Classes and Variance](catalog/T08-variance-subtyping.md) | Variance | User-defined generics preserve type-parameter relationships | 3.5; new syntax 3.12 |
| T12 | [Effect Tracking (via Result Patterns and Context Managers)](catalog/T12-effect-tracking.md) | Result unions and context managers | Track failures and release a resource when leaving its scope | context managers 2.5, union operator 3.10, exception groups 3.11 |
| T13 | [Basic Annotations, Optional, None](catalog/T13-null-safety.md) | Type annotations and None handling | Variables/params/returns match declared types; `None` must be handled explicitly | 3.5; `X \| Y` 3.10 |
| T14 | [TypeGuard, TypeIs, Narrowing](catalog/T14-type-narrowing.md) | TypeGuard, TypeIs | User-defined narrowing the checker trusts; exhaustive branch analysis | `TypeGuard` 3.10; `TypeIs` 3.13 |
| T17 | [Macros & Metaprogramming (via Decorators and Metaclasses)](catalog/T17-macros-metaprogramming.md) | Decorators and metaclasses | Describe generated APIs to a checker | decorators 2.4, `dataclass_transform` 3.11 |
| T18 | [Type Conversions (via Dunder Methods)](catalog/T18-conversions-coercions.md) | Conversion methods | Require a conversion at a type boundary | conversion methods 1.x, type hints 3.5 |
| T20 | [Equality Safety (via __eq__ and dataclass)](catalog/T20-equality-safety.md) | Equality and hashing | Keep equality and hashing consistent | dataclasses 3.7 |
| T21 | [Encapsulation (Convention-Based)](catalog/T21-encapsulation.md) | Properties and exports | Control attribute writes and module exports | `__all__` 1.5, `property` 2.2 |
| T22 | [Callable Types and @overload](catalog/T22-callable-typing.md) | Callable, @overload | Constrain function signatures as arguments; per-pattern return types | 3.5; Protocol `__call__` 3.8 |
| T23 | [TypeAlias and the `type` Statement](catalog/T23-type-aliases.md) | TypeAlias, `type` | Explicit alias declarations; lazy evaluation and forward references | `TypeAlias` 3.10; `type` 3.12 |
| T26 | [Annotated and Type Metadata](catalog/T26-refinement-types.md) | Annotated | Attach metadata for runtime validators while keeping base type visible | 3.9 |
| T27 | [Phantom Types (via TYPE_CHECKING and NewType)](catalog/T27-erased-phantom.md) | Phantom types | Distinguish values by a static tag | `NewType` 3.5.2 |
| T31 | [TypedDict](catalog/T31-record-types.md) | TypedDict | Dict keys, value types, and required/optional presence enforced | 3.8; `Required`/`NotRequired` 3.11 |
| T32 | [Final and ClassVar](catalog/T32-immutability-markers.md) | Final, ClassVar | Prevent reassignment/override; distinguish class vs instance attrs | `Final` 3.8; `ClassVar` 3.5.3 |
| T33 | [Self Type](catalog/T33-self-type.md) | Self | Methods return same type as the class they're called on | 3.11 |
| T34 | [Never and NoReturn](catalog/T34-never-bottom.md) | Never, NoReturn | Mark functions that never return; bottom type for exhaustiveness | `NoReturn` 3.5.4; `Never` 3.11 |
| T36 | [Trait Objects & Runtime Polymorphism (via ABC and Protocol)](catalog/T36-trait-objects.md) | ABCs and protocols | Describe nominal or structural interfaces | `ABC` 3.4, `Protocol` 3.8 |
| T45 | [ParamSpec and TypeVarTuple](catalog/T45-paramspec-variadic.md) | ParamSpec, TypeVarTuple | Preserve callable signatures through decorators; variadic generics | `ParamSpec` 3.10; `TypeVarTuple` 3.11 |
| T46 | [Unpack and `**kwargs` Typing](catalog/T46-kwargs-typing.md) | Unpack | Constrain individual keyword argument types via TypedDict | 3.12 |
| T47 | [Type Inference, Gradual Typing, Any](catalog/T47-gradual-typing.md) | Inference, Any | Checker infers types; `Any` disables checks; `--strict` controls enforcement | 3.5+ |
| T49 | [Associated Types (via Protocol Members and ClassVar)](catalog/T49-associated-types.md) | Associated types | Connect an input type to the output type | `Protocol` 3.8 |
| T52 | [Literal Types](catalog/T52-literal-types.md) | Literal values | Restrict an argument to specific values | 3.8+ |
| T57 | [Typestate (via Literal Types and Overload)](catalog/T57-typestate.md) | Typestate | Expose operations for the current state | 3.8+ |
| T59 | [Existential Types (via Protocol and Type Erasure)](catalog/T59-existential-types.md) | Protocols and type erasure | Accept a value with a known interface | 3.8+ |
| T61 | [Recursive Types (via Forward References and Recursive Aliases)](catalog/T61-recursive-types.md) | Recursive types | Represent recursive data with a type alias | `TypeAlias` 3.10, `type` 3.12 |

## Part II: Use-Case Index

One document per constraint category. Each answers: *I want my type checker to enforce X; which features help?*

| ID | Document | Constraint |
|---|---|---|
| UC01 | [Preventing Invalid States](usecases/UC01-invalid-states.md) | Only valid domain states are representable; invalid combinations are type errors |
| UC02 | [Domain Modeling](usecases/UC02-domain-modeling.md) | Domain primitives carry semantic meaning that prevents mix-ups |
| UC03 | [Type Narrowing and Exhaustiveness](usecases/UC03-exhaustiveness.md) | After a check, the type is narrowed; all cases must be handled |
| UC04 | [Generic Constraints](usecases/UC04-generic-constraints.md) | Generic functions accept only types satisfying declared bounds |
| UC05 | [Structural Contracts](usecases/UC05-structural-contracts.md) | Duck typing gets static verification via Protocol |
| UC06 | [Immutability and Finality](usecases/UC06-immutability.md) | Names, fields, and overrides cannot be reassigned; the contents of a mutable field can still change |
| UC07 | [API Contracts and Callable Typing](usecases/UC07-callable-contracts.md) | Callback/decorator signatures preserve parameter and return types |
| UC08 | [Error Handling with Types](usecases/UC08-error-handling.md) | Error paths tracked in the type system rather than try/except convention |
| UC09 | [Configuration and Builder Patterns](usecases/UC09-builder-config.md) | Required fields must be provided; config objects have validated shapes |
| UC10 | [Encapsulation in Python](usecases/UC10-encapsulation.md) | Control attribute and module access |
| UC11 | [Effect Tracking](usecases/UC11-effect-tracking.md) | Represent failures and manage resources |
| UC12 | [Compile-Time Checking (via Static Type Checkers)](usecases/UC12-compile-time.md) | Configure Pyright and select diagnostic rules |
| UC13 | [Protocol and State Machines](usecases/UC13-state-machines.md) | Restrict operations by protocol state |
| UC14 | [Extensibility](usecases/UC14-extensibility.md) | Add new implementations to an interface |
| UC15 | [Equality (via __eq__ and dataclass)](usecases/UC15-equality.md) | Define equality and hashing for domain values |
| UC16 | [Nullability and None Safety](usecases/UC16-nullability.md) | Handle absent values before use |
| UC17 | [Variance](usecases/UC17-variance.md) | Choose sound variance for generic APIs |
| UC19 | [Serialization and Wire Contracts](usecases/UC19-serialization.md) | Parse versioned messages into checked frozen values at the boundary |
| UC21 | [Concurrency (via asyncio Typing)](usecases/UC21-concurrency.md) | Type async callbacks and own concurrent tasks |

---

## Cross-references

- [Techniques](https://github.com/jpablo/vibe-types/blob/main/taxonomy/techniques.md) — cross-language technique coverage matrix

See the [main README](https://github.com/jpablo/vibe-types/blob/main/README.md) for the full project overview.
