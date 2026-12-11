# Scala 3 Type System Constraint Guide

An exhaustive reference mapping every Scala 3 type system feature to the constraints and properties it can enforce at compile time.

**Audience:** Experienced Scala developers who want to know *which feature solves which problem* — and vice versa.

---

## How to Use This Guide

| If you want to…                        | Start here                        |
|-----------------------------------------|-----------------------------------|
| Learn what a specific feature enables   | [Part I: Feature Catalog](#part-i-feature-catalog) |
| Enforce a specific property at compile time | [Part II: Use-Case Index](#part-ii-use-case-index) |
| See the full feature × use-case mapping | [Techniques](https://github.com/jpablo/vibe-types/blob/main/taxonomy/techniques.md) |

---

## Part I: Feature Catalog

[How to read these pages](catalog/00-overview.md)

| ID | Document | Feature |
|----|----------|----------|
| T01 | [Enums, ADTs, GADTs](catalog/T01-algebraic-data-types.md) | closed variant sets with exhaustive matching; per-branch type refinement |
| T02 | [Union & intersection types](catalog/T02-union-intersection.md) | express alternatives without common supertype (`A \| B`); combine capabilities (`A & B`) |
| T03 | [Opaque types](catalog/T03-newtypes-opaque.md) | distinct types sharing the same representation; prevent value mix-ups, no boxing in monomorphic use (boxes when used as a type argument, like any type, with no overhead beyond the underlying type) |
| T04 | [Generics & bounded polymorphism](catalog/T04-generics-bounds.md) | upper/lower bounds, context bounds, F-bounded polymorphism |
| T05 | [Givens & using clauses](catalog/T05-type-classes.md) | principled type-class dispatch; compiler supplies evidence automatically |
| T06 | [Type-class derivation](catalog/T06-derivation.md) | auto-generate instances for any ADT from compile-time structure |
| T07 | [Structural & refined types, named tuples](catalog/T07-structural-typing.md) | statically-checked duck typing; lightweight records without case classes |
| T08 | [Variance & subtyping](catalog/T08-variance-subtyping.md) | covariant `+A`, contravariant `-A`, invariant; Liskov at the type level |
| T09 | [Dependent types](catalog/T09-dependent-types.md) | approximate value-indexed patterns |
| T12 | [Capture checking & CanThrow](catalog/T12-effect-tracking.md) | track retained capabilities and required exception handlers |
| T13 | [Explicit nulls](catalog/T13-null-safety.md) | enable explicit nulls and narrow references of type `T \| Null` |
| T14 | [Matchable & TypeTest](catalog/T14-type-narrowing.md) | check abstract selectors under `-source:future` and supply runtime type-test witnesses |
| T15 | [Singleton types & compile-time value parameters](catalog/T15-const-generics.md) | literal types, `constValue`, `compiletime.ops`; encode sizes/dimensions in types |
| T16 | [Inline & compile-time ops](catalog/T16-compile-time-ops.md) | constant folding, dead-branch elimination, compile-time specialization |
| T17 | [Macros (quotes & splices)](catalog/T17-macros-metaprogramming.md) | type-safe compile-time code generation and AST transformation |
| T18 | [Conversions, by-name params, deferred givens](catalog/T18-conversions-coercions.md) | explicit opt-in conversions; break circular given dependencies |
| T19 | [Extension methods](catalog/T19-extension-methods.md) | attach operations to types you don't own; conditional syntax via type-class evidence |
| T20 | [Multiversal equality](catalog/T20-equality-safety.md) | restrict `==` so only semantically meaningful comparisons compile |
| T21 | [open, export, transparent](catalog/T21-encapsulation.md) | control extensibility; delegate via composition; suppress traits from inferred types |
| T22 | [Callable types & overloading](catalog/T22-callable-typing.md) | function types, SAM types, eta-expansion, method overloading |
| T23 | [Type aliases](catalog/T23-type-aliases.md) | transparent aliases, parameterized aliases, type members, path-dependent types |
| T25 | [Coherence & instance scoping](catalog/T25-coherence-orphan.md) | no orphan rule; import-based visibility |
| T26 | [Refinement types](catalog/T26-refinement-types.md) | value-level predicates enforced at compile time via Iron or refined libraries |
| T27 | [Erased definitions](catalog/T27-erased-phantom.md) | compile-time-only parameters; zero-cost type-level evidence |
| T31 | [Record types & data modeling](catalog/T31-record-types.md) | case classes, named tuples, product types with auto-derived methods |
| T32 | [Immutability markers](catalog/T32-immutability-markers.md) | `val`, `final`, `sealed`, immutable collections; immutability is the default |
| T33 | [Self types](catalog/T33-self-type.md) | self-type annotations (`self: T =>`), capability requirements without inheritance |
| T34 | [Nothing & bottom type](catalog/T34-never-bottom.md) | universal subtype, `throw`, `???`, empty collections, covariant widening |
| T35 | [Kind polymorphism](catalog/T35-universes-kinds.md) | type parameters ranging over any kind; universal type tags |
| T36 | [Trait-based dynamic dispatch](catalog/T36-trait-objects.md) | traits + abstract classes for runtime polymorphism; JVM vtable |
| T37 | [Given/implicit resolution](catalog/T37-trait-solver.md) | Scala's trait solver: search scopes, priority, divergence detection |
| T39 | [Annotations & compiler directives](catalog/T39-notation-attributes.md) | `@inline`, `@tailrec`, `@targetName`, `@deprecated` |
| T40 | [Type lambdas](catalog/T40-type-lambdas.md) | abstract over type constructors inline; partially apply binary constructors for type-class shapes |
| T41 | [Match types](catalog/T41-match-types.md) | compute types from types via pattern matching; type-level conditional logic |
| T42 | [Context functions & context bounds](catalog/T42-context-functions.md) | abstract over contextual dependencies as types; lightweight capability annotation |
| T43 | [Named type arguments, `into`, modularity, and preview syntax](catalog/T43-experimental-preview.md) | selective type parameter binding; fine-grained conversion control |
| T44 | [Changed & dropped features](catalog/T44-changed-dropped.md) | more predictable inference and resolution; removed unsound Scala 2 features |
| T49 | [Associated types](catalog/T49-associated-types.md) | abstract type members in traits; alternative to type parameters |
| T52 | [Literal types](catalog/T52-literal-types.md) | every literal has a singleton type; foundation for type-level computation and value discrimination |
| T53 | [Path-dependent types](catalog/T53-path-dependent-types.md) | type members, instance-dependent types (`x.Inner`), abstract type members |
| T54 | [Functor / Applicative / Monad](catalog/T54-functor-applicative-monad.md) | map, flatMap, pure; compositional effect chaining via cats |
| T55 | [Monad transformers](catalog/T55-monad-transformers.md) | EitherT, StateT, ReaderT; compose effects in a stack |
| T56 | [Tagless final](catalog/T56-tagless-final.md) | decouple program description from interpretation; swap runtimes |
| T57 | [Typestate pattern](catalog/T57-typestate.md) | phantom types track state; invalid transitions don't compile |
| T58 | [Witness & evidence types](catalog/T58-witness-evidence.md) | =:=, <:<, given evidence; compiler proves preconditions |
| T59 | [Existential types](catalog/T59-existential-types.md) | abstract type members, wildcard types; hide concrete types |
| T61 | [Recursive types](catalog/T61-recursive-types.md) | sealed enum/trait hierarchies defined in terms of themselves |

## Part II: Use-Case Index

[How to read these pages](usecases/00-overview.md)

| ID | Document | Constraint |
|----|----------|----------|
| UC01 | [Preventing invalid states](usecases/UC01-invalid-states.md) | make impossible states impossible via ADTs, opaque types, phantom types, GADTs |
| UC02 | [Domain modeling](usecases/UC02-domain-modeling.md) | newtypes, smart constructors, closed state hierarchies, capability composition |
| UC03 | [Exhaustiveness](usecases/UC03-exhaustiveness.md) | handle every case in a closed hierarchy |
| UC04 | [Generic constraints](usecases/UC04-generic-constraints.md) | require type bounds and evidence before calling a function |
| UC05 | [Structural contracts](usecases/UC05-structural-contracts.md) | select named members from unrelated types |
| UC06 | [Immutability](usecases/UC06-immutability.md) | preserve immutable state when callers retain aliases |
| UC07 | [Callable contracts](usecases/UC07-callable-contracts.md) | constrain argument, result and capability types |
| UC08 | [Error handling](usecases/UC08-error-handling.md) | CanThrow capabilities, error ADTs, union type channels |
| UC09 | [DSL & builder patterns](usecases/UC09-builder-config.md) | type-safe DSLs where invalid compositions are compile errors; context functions, phantom builders |
| UC10 | [Access & encapsulation](usecases/UC10-encapsulation.md) | hide representations, selective delegation, controlled inheritance, scope qualifiers |
| UC11 | [Effect tracking](usecases/UC11-effect-tracking.md) | checked exceptions, capability passing, Reader/Writer patterns, tagless final |
| UC12 | [Compile-time programming](usecases/UC12-compile-time.md) | inline branching, type-level arithmetic, macros for validation and codegen |
| UC13 | [Protocol & state machines](usecases/UC13-state-machines.md) | enforce valid call ordering at compile time; phantom builders, GADT protocols |
| UC14 | [Extensibility](usecases/UC14-extensibility.md) | type-class pattern, extension methods, export for delegation, open modifier |
| UC15 | [Equality & comparison](usecases/UC15-equality.md) | prevent nonsensical equality checks; multiversal equality, CanEqual derivation |
| UC16 | [Nullability & optionality](usecases/UC16-nullability.md) | eliminate NPEs through explicit nulls, union types, match types |
| UC17 | [Variance & subtyping](usecases/UC17-variance.md) | control covariance/contravariance precisely; opaque types breaking subtyping |
| UC18 | [Type-level arithmetic](usecases/UC18-type-arithmetic.md) | enforce numeric constraints at compile time; compiletime.ops, match type recursion |
| UC19 | [Serialization codecs](usecases/UC19-serialization.md) | auto-derive serializers with full type safety; Mirror inspection, schema validation |
| UC21 | [Concurrency](usecases/UC21-concurrency.md) | own fibers and resources and coordinate atomic updates |

## Scala Version Coverage

Each catalog document includes a version annotation showing which Scala 3.x version introduced the feature. The guide currently covers features through **Scala 3.8**. See the [Changelog](https://github.com/jpablo/vibe-types/blob/main/CHANGELOG.md) for update history.

---

## Legend

| Symbol | Meaning |
|--------|---------|
| `Tnn` | Cross-reference to feature catalog entry *nn* |
| `UCnn` | Cross-reference to use-case entry *nn* |
| ⚠️ | Gotcha or common pitfall |
| 🧪 | Experimental feature (may change) |
| ★ | Key constraint insight |
