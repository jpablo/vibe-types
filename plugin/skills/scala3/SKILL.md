---
name: scala3
description: Scala 3 compile-time safety techniques — opaque types, enums/ADTs/GADTs, givens, match types, inline, capture checking. Use this skill whenever the user writes Scala 3 code, mentions type safety, asks about compiler errors, discusses ADTs, opaque types, given instances, context functions, match types, extension methods, or any Scala type system feature. Use it for typed resource ownership and cancellation with Cats Effect or ZIO. Also use when porting type patterns from Rust, Python, or Haskell to Scala 3.
metadata:
  version: "0.3.0"
---

# Scala 3 — Compile-Time Safety Techniques

Read paths under `catalog/` and `usecases/` relative to the folder that contains this `SKILL.md`.

Use the [complete guide index](README.md) for all techniques and use cases. For input validation, start with the [job parser](usecases/UC01-invalid-states.md#6--parse-a-job-at-the-input-boundary). For cancellation and resource lifetime, use the [Cats Effect ownership example](usecases/UC21-concurrency.md#2--keep-a-resource-open-until-child-cleanup-finishes).

**Compiler settings.** Examples target Scala 3.8.4. Incomplete matches produce warning E029 by default. Enable `-Werror` to make them fail the build. Matchable checks use `-source:future`. Null checks use `-Yexplicit-nulls`. Capture checking and safer exceptions are experimental.

## Core tenets

Let the type checker prove as much of the correctness of the code as it can. Move each guarantee out of runtime checks, tests, and human care, and into the types. Then a value of a type is proof that the invariants of that type are true. Where possible, make an illegal value impossible to write, so that no check is necessary later. These tenets are defaults. Use them with judgment, and not as absolute rules.

**Terms**
- **Type checker:** the compiler in Rust and TypeScript, and pyright in Python. A compile error is an error from the type checker.
- **Invariant:** a condition that is always true for a value.
- **Assumption:** a condition that the code depends on and does not check, for example about its input or the world.
- **Illegal value:** a value that must never occur.
- **Illegal step:** a transition that the current state does not permit.
- **Effect:** an action on the world outside the program, such as a change to a file or a network call.
- **Task:** work that runs apart from its caller, such as a thread, an async task, a subprocess, or a container.
- **Resource:** a thing that the code must release, such as a lock, a socket, a file, or GPU memory.

**The cost rule: apply a tenet where an illegal value or step can do real harm, and to new code.** Each tenet adds work: a new type, a state machine, or an authority parameter. Apply a tenet only where its protection is worth that work. The protection is worth the work in these cases:
- The code is new. It costs much less to write good code at the start than to change old code later.
- No error shows the illegal value or step.
- The illegal value or step is expensive, for example in money, in access, or in lost data.
- The value crosses a boundary: untrusted input, a public API, or data that the code stores or sends.
- Many parts of the code use the same fact, or code far from the check uses it.

Keep a value plain when the code uses it in one place only, and no branch depends on it. This is correct only when an illegal value of it is clear and harmless. Examples are a string that the code only shows, a log message, and a script for one use. Before you add a type, a state, or a parameter, find the illegal value or step that it prevents. Then find the cost if that value or step occurs. If it prevents nothing, keep the plain form.

1. **Make each invariant and each assumption explicit.** A change can break an unwritten invariant or assumption, and no tool or reviewer sees it. Write each one in the code: in a type, a name, an assertion, or a comment. A type enforces an invariant: code that breaks it gives a compile error. A test or a model verifies an invariant in the cases that it examines. Then choose how to enforce or verify it, and apply the cost rule:
    - Where possible, enforce it with a precise type or with the structure of the code (tenets 2 to 14).
    - Where a type cannot enforce it, verify it with a property-based test. This test checks the invariant on many generated inputs.
    - Write the laws of each core operation. A property-based test can then check each law. A law is an equation that is always true for the operation, such as `decode(encode(x)) == x` for a codec. Another law: an operation gives the same result when it runs two times. Another law: a merge gives the same result in each order.
    - Where an illegal step across time or across processes can do real harm, verify the design with a Quint model. A model checker then examines each reachable state of the model.
    - Keep the text of each assumption that no method covers, so that a reviewer can check it.
2. **Make illegal states unrepresentable, and where you cannot, prefer the more precise type.** Model the data so that an illegal combination of values gives a compile error. When no practical type can exclude each illegal value, choose the more precise type. The inhabitants of a type are the values that it can hold. A type is more precise when it holds each legal value and fewer illegal values. Among the types that can hold each legal value, choose the type with the fewest inhabitants. → `usecases/UC01-invalid-states.md`, `catalog/T03-newtypes-opaque.md`
    - `Bool` has two inhabitants, and an enum with three cases has three. The extra inhabitants of a type are its illegal values. Without a precise type, the code must check for each of them.
    - Examples: for a yes or no choice, `Bool` is more precise than `Int`. A closed enum is more precise than a `String`. `NonEmptyList` is more precise than `List`.
    - A newtype covers a second case. `UserId` and `OrderId` can have the same number of inhabitants as the integer under them. But they are different types, so the code cannot use one in place of the other.
3. **Parse, don't validate: keep each fact that a check finds in a type.** At the boundary, make each check return a value of a refined type. That value is proof that the check ran. A check that returns only a boolean loses the fact that it found. Do this at each parse, check, and branch in the code, not only for input. → `catalog/T26-refinement-types.md`, `catalog/T58-witness-evidence.md`
    - Pass the refined value to the core. Then the core uses the proof, and it does not check or parse the value again.
    - The refined value must be immutable (tenet 7). A value that can change after the check does not prove that the check is still true. For example, a mutable Python `list` in a validated wrapper proves nothing.
    - Let only the parse function make a value of the refined type. Make the constructor private, so that no other code can make a value without the check. In Python, any code can call `UserId(5)` on a `NewType`, and in Rust, a `pub` field permits the same.
4. **Keep a functional core and an imperative shell.** Put the decisions and the calculations in pure functions. A pure function takes values, returns values, and has no effects. Put all effects (tenet 10 lists them) in a small outer layer, the shell, that calls the core. Then the core is deterministic, and it is easy to test and to understand. → `usecases/UC11-effect-tracking.md`
5. **Use a type, not a test, to enforce an invariant.** When the type checker can enforce an invariant, the type is enough. Use tests for the behavior that types cannot express. One exception: when an illegal value can do real harm (the cost rule), also write a compile-fail test. This test proves that the type rejects the illegal value. If a later change makes the type accept that value again, the test fails.
    - Examples of tools: Rust `trybuild` and TypeScript `// @ts-expect-error`.
6. **Make functions total, and let the type checker force each case.** A total function has a result for each input that its parameter types permit. No input makes it throw an error, run forever, or return a meaningless result. To make a function total, widen the output or narrow the input. In a match, cover each constructor, and use a catch-all case only for an open set of cases. Then a new variant gives a compile error, not a silent fall-through. → `usecases/UC03-exhaustiveness.md`, `catalog/T34-never-bottom.md`
    - Widen the output: return `Option` or `Result`. The result type makes the missing case visible to the caller.
    - Narrow the input: for example, take a `NonEmptyList`. Then `head` always has an answer.
    - Close a branch that cannot occur with a value of an empty type. An empty type has no inhabitants, so this proves that the branch is unreachable. The name of the empty type changes with the language: `Nothing`, `Never`, `!`, or `Empty`. A "can't happen" error proves nothing, and a later change can make it a real crash.
    - Prefer a definition that provably terminates over one that you only expect to terminate. Python, Rust, and TypeScript do not check termination. In these languages, loop over a finite collection, or put a limit on the loop. A retry budget and a timeout are examples of a limit.
    - Put a limit on each wait and on each queue too. A wait with no timeout can stop the program, and a queue with no limit can use all the memory. Make each limit a named value, so that a reader can find it. When the code reaches a limit, return a case that the caller must handle.
7. **Make values immutable by default, and mark each value that can change.** After a check proves an invariant, an immutable value keeps that invariant. A mutable value can lose the invariant after the check, and no error shows this. Make mutation and shared references visible with an explicit marker in the type. Then the type shows which values can change. → `catalog/T32-immutability-markers.md`
8. **Give each value that can change one owner.** When two parts of the code write one value, each part can break an invariant of the other part. No type shows this conflict. Let only the owner write the value. Other code sends a request to the owner, or reads an immutable copy. In Rust, `&mut` and an actor that owns the value enforce this.
9. **Use a state machine for a lifecycle where an illegal step can do real harm.** Some invariants are true across time and between calls, not in one value. An object with a lifecycle or a protocol has invariants of this kind. Encode each state of the object as a type. Then an illegal step gives a compile error. Apply the cost rule: when an illegal step is clear and harmless, an enum field and a match are enough. → `usecases/UC13-state-machines.md`
    - A code reviewer understands an explicit state machine much more easily. Make each state machine explicit.
10. **Pass authority to a function as a typed parameter.** Authority is the right to cause an effect. Give a function each authority that it needs as a parameter, not through a global value or a singleton. The parameter makes this dependency visible. If the language also permits global access, the implementation must keep effects behind that interface. The caller decides which authority to pass, and a test can pass a different value. → `catalog/T12-effect-tracking.md`
    - Examples of authority parameters: a `Clock`, an `HttpClient`, and a `PaymentGateway`.
    - Pass an authority for access to the filesystem, a database, the network, or a subprocess. Use the same rule for clocks, randomness, environment variables, secrets, and payments.
    - This tenet controls the shell of tenet 4. The core gets no authority. The shell passes each authority only to the code that uses it.
    - Apply the same rule to data: give a function the least data that it needs. A function that takes a full session object can depend on all of it. A function that takes two fields can depend only on those fields. A generic function cannot depend on a type that it does not know.
11. **Make the model of each effect precise and correct.** The interface of an effect is a model of a part of the world. A precise model gives a separate case to each outcome that a caller handles in a different way. A coarse model, such as one generic exception, makes each caller guess or check at runtime. The type checker can prove that code uses the model correctly, but not that the model matches the world. Get proof for each case from the source code, the documentation, or a test against the real system. → `usecases/UC08-error-handling.md`
    - Add a case for an outcome that the model does not know, and keep the raw data in it. Map an unknown outcome only to this case, never to the nearest known case.
    - Include the case "the outcome is unknown". For example, after a timeout, the write possibly occurred.
    - Make each effect safe to repeat. Give each request an identity, so that a second try has no second effect. Then a retry resolves an unknown outcome.
    - Record in the model the range of versions for which it is correct. Check the version at the boundary.
    - Apply the cost rule: add a case only when a caller acts on it in a different way.
12. **Give each task and each resource an owner and a scope.** A task with no owner can run after its caller stops, and a resource with no owner stays in use. The owner is the code that starts the task or gets the resource. The scope is the part of the code in which the task or the resource can exist. The owner must wait for the task or cancel it before the scope ends. The scope must release each resource when it ends, also after an error or a cancellation. → `usecases/UC21-concurrency.md`
    - For a task, use a task group: `asyncio.TaskGroup` in Python or `JoinSet` in Rust. For a resource, use `with` in Python or `Drop` in Rust.
    - The owner also gets the result or the error of the task, so no error is lost.
    - Make cancellation a case in the result type of the task. Then the caller knows if the task completed, failed, or stopped.
    - A task that must run longer than its caller gets another explicit owner, such as a supervisor.
    - Tenet 8 gives each value one owner. This tenet does the same for tasks and resources.
13. **Make each error, each repair, and each default visible.** The other tenets prevent an illegal value. This tenet covers the places where prevention stops: bad input, an unknown outcome (tenet 11), and an absent value. Code that continues there with no record hides the problem. Reject bad input at the boundary with an error that names the input and the cause. When the code repairs input, it must record the repair and tell the caller.
    - A default value is a decision. Make it in the parse step (tenet 3), where a reader can see it, and not in the core.
    - These hide a problem: an empty `except` block, `unwrap_or_default()`, `.get(key, default)`, and a filter that drops an item.
    - A record can be a log line, a metric, or a value that the caller gets.
14. **Write one definition for each type that crosses a language or process boundary.** The type checker checks one program in one language. It cannot compare a Rust type with the Python type for the same message. Two hand-written copies of one type are two models, and a change to one copy does not change the other. Write the type one time, in a schema or in one language. Generate each other copy from that definition. → `usecases/UC19-serialization.md`
    - Where no tool can generate a copy, add a test that fails when the copies are different. For example, one program writes a value, and the other program reads it.
    - This applies to a message between processes, a row in a shared database, a file, and an HTTP API.
    - Tenet 11 covers a system that you do not control. This tenet covers a boundary where you control the two sides.
    - An old build and a new build of one program are also two sides. Put a version in the format.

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
- **Experimental: named type args, `into`, modularity** — selective type parameter binding; fine-grained conversion control → `catalog/T43-experimental-preview.md`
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
