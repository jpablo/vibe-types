---
name: lean
description: Lean 4 compile-time safety techniques — dependent types, inductive types, type classes, termination checking, propositions as types, proof automation. Use when designing Lean APIs, proving invariants, or debugging type errors involving inductive types, type classes, tactics, subtypes, or termination. Also use when formalizing invariants, writing proof-carrying code, or porting type patterns from Scala, Rust, or Haskell to Lean.
metadata:
  version: "0.3.0"
---

# Lean 4 — Compile-Time Safety Techniques

Open the [guide index](README.md) for all catalog pages and use cases. The paths below are relative to this skill.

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
6. **Make functions total, and let the type checker force each case.** A total function has a result for each input that its parameter types permit. No input makes it throw an error, run forever, or return a meaningless result. To make a function total, widen the output or narrow the input. In a match, cover each constructor, and use a catch-all case only for an open set of cases. Then a new variant gives a compile error, not a silent fall-through. → `catalog/T51-totality.md`, `catalog/T28-termination.md`, `catalog/T34-never-bottom.md`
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
12. **Give each task and each resource an owner and a scope.** A task with no owner can run after its caller stops, and a resource with no owner stays in use. The owner is the code that starts the task or gets the resource. The scope is the part of the code in which the task or the resource can exist. The owner must wait for the task or cancel it before the scope ends. The scope must release each resource when it ends, also after an error or a cancellation. → `usecases/UC11-effect-tracking.md`
    - For a task, use a task group: `asyncio.TaskGroup` in Python or `JoinSet` in Rust. For a resource, use `with` in Python or `Drop` in Rust.
    - The owner also gets the result or the error of the task, so no error is lost.
    - Make cancellation a case in the result type of the task. Then the caller knows if the task completed, failed, or stopped.
    - A task that must run longer than its caller gets another explicit owner, such as a supervisor.
    - Tenet 8 gives each value one owner. This tenet does the same for tasks and resources.
13. **Make each error, each repair, and each default visible.** The other tenets prevent an illegal value. This tenet covers the places where prevention stops: bad input, an unknown outcome (tenet 11), and an absent value. Code that continues there with no record hides the problem. Reject bad input at the boundary with an error that names the input and the cause. When the code repairs input, it must record the repair and tell the caller. → `usecases/UC08-error-handling.md`
    - A default value is a decision. Make it in the parse step (tenet 3), where a reader can see it, and not in the core.
    - These hide a problem: an empty `except` block, `unwrap_or_default()`, `.get(key, default)`, and a filter that drops an item.
    - A record can be a log line, a metric, or a value that the caller gets.
14. **Write one definition for each type that crosses a language or process boundary.** The type checker checks one program in one language. It cannot compare a Rust type with the Python type for the same message. Two hand-written copies of one type are two models, and a change to one copy does not change the other. Write the type one time, in a schema or in one language. Generate each other copy from that definition. → `usecases/UC19-serialization.md`
    - Where no tool can generate a copy, add a test that fails when the copies are different. For example, one program writes a value, and the other program reads it.
    - This applies to a message between processes, a row in a shared database, a file, and an HTTP API.
    - Tenet 11 covers a system that you do not control. This tenet covers a boundary where you control the two sides.
    - An old build and a new build of one program are also two sides. Put a version in the format.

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
