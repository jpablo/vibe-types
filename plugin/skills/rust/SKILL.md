---
name: rust
description: Rust compile-time safety techniques — ownership, borrowing, lifetimes, traits, generics, Send/Sync, const generics. Use this skill whenever the user writes Rust code, mentions ownership or borrowing, asks about lifetime errors, discusses trait bounds, Send/Sync, derive macros, PhantomData, newtype patterns, or any Rust type system feature. Also use when debugging borrow checker errors or porting type patterns from Scala, Python, or Haskell to Rust.
metadata:
  version: "0.3.0"
---

# Rust — Compile-Time Safety Techniques

Read paths under `catalog/` and `usecases/` relative to the folder that contains this `SKILL.md`.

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
8. **Give each value that can change one owner.** When two parts of the code write one value, each part can break an invariant of the other part. No type shows this conflict. Let only the owner write the value. Other code sends a request to the owner, or reads an immutable copy. In Rust, `&mut` and an actor that owns the value enforce this. → `catalog/T10-ownership-moves.md`, `catalog/T11-borrowing-mutability.md`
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
12. **Give each task and each resource an owner and a scope.** A task with no owner can run after its caller stops, and a resource with no owner stays in use. The owner is the code that starts the task or gets the resource. The scope is the part of the code in which the task or the resource can exist. The owner must wait for the task or cancel it before the scope ends. The scope must release each resource when it ends, also after an error or a cancellation. → `usecases/UC20-ownership-apis.md`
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

- **Ownership & moves** — a move transfers responsibility for the value. Initialized values normally drop at scope exit → `catalog/T10-ownership-moves.md`
- **Borrowing & mutability** — eliminate data races and iterator invalidation via aliasing rules (`&T` xor `&mut T`) → `catalog/T11-borrowing-mutability.md`
- **Lifetimes** — borrows and Rust 2024 lifetime capture in returned `impl Trait` → `catalog/T48-lifetimes.md`
- **Structs, enums, newtypes** — make invalid states unrepresentable; exhaustive match forces handling all variants → `catalog/T01-algebraic-data-types.md`
- **Generics & where clauses** — generic code compiles only when operations are justified by declared bounds → `catalog/T04-generics-bounds.md`
- **Traits & impls** — define a contract. Coherence prevents overlapping implementations for the same type and trait arguments → `catalog/T05-type-classes.md`
- **Associated types & advanced traits** — each trait implementation defines its associated outputs → `catalog/T49-associated-types.md`
- **Trait objects (`dyn`)** — runtime polymorphism when concrete types are unknown; only object-safe traits qualify → `catalog/T36-trait-objects.md`
- **Inference, aliases, conversions** — maintain type safety while permitting local inference; no silent conversions → `catalog/T18-conversions-coercions.md`
- **Smart pointers & interior mutability** — flexible ownership (shared, interior-mutable) while preserving memory safety → `catalog/T24-smart-pointers.md`
- **Send & Sync** — prevent data races at compile time by controlling what crosses thread boundaries → `catalog/T50-send-sync.md`
- **Const generics** — encode sizes, dimensions, capacities in types; distinct values = distinct types → `catalog/T15-const-generics.md`
- **Coherence & orphan rules** — prevent conflicting impls across crates; ensure independent publishing → `catalog/T25-coherence-orphan.md`
- **Trait solver & param env** — deterministic zero-cost trait resolution; guides correct bounds → `catalog/T37-trait-solver.md`
- **Refinement types** — newtype + smart constructor pattern; validated values with private fields; nutype derive macro → `catalog/T26-refinement-types.md`
- **Literal types** — Rust lacks first-class literal types; const generics, enums, and `typenum` serve as alternatives → `catalog/T52-literal-types.md`
- **Path-dependent types** — associated types as path-dependent analogs; GATs for higher-kinded path dependence → `catalog/T53-path-dependent-types.md`
- **Newtypes** — zero-cost wrapper types with private fields; prevent value mix-ups → `catalog/T03-newtypes-opaque.md`
- **Derive macros** — `#[derive(Debug, Clone, Serialize)]`; auto-generate trait impls from structure → `catalog/T06-derivation.md`
- **Null safety** — references are non-null. `Option<T>` represents absence → `catalog/T13-null-safety.md`
- **Type narrowing** — `if let`, `match`, `let-else`; exhaustive pattern matching → `catalog/T14-type-narrowing.md`
- **Compile-time computation** — `const fn`, `const` blocks, compile-time evaluation → `catalog/T16-compile-time-ops.md`
- **Macros** — `macro_rules!`, proc macros, `syn`/`quote` for code generation → `catalog/T17-macros-metaprogramming.md`
- **Equality safety** — `PartialEq`/`Eq` are opt-in; no accidental cross-type equality → `catalog/T20-equality-safety.md`
- **Encapsulation** — `pub`/`pub(crate)`/private-by-default module system → `catalog/T21-encapsulation.md`
- **Callable typing** — `Fn`/`FnMut`/`FnOnce` trait hierarchy; closures and function pointers → `catalog/T22-callable-typing.md`
- **Type aliases** — `type Alias = ConcreteType`; transparent aliases vs newtypes → `catalog/T23-type-aliases.md`
- **Phantom types** — `PhantomData<T>` for variance control, typestate, lifetime markers → `catalog/T27-erased-phantom.md`
- **Record types** — named-field structs; struct update syntax; destructuring → `catalog/T31-record-types.md`
- **Immutability** — immutable by default; `mut` is opt-in; `const` for compile-time constants → `catalog/T32-immutability-markers.md`
- **Self type** — `Self` refers to the implementing type; builders, `From`/`Into` → `catalog/T33-self-type.md`
- **Never type** — `!` bottom type; `Infallible`; empty enums; coerces to any type → `catalog/T34-never-bottom.md`
- **Union types** *(via enums)* — enums as sum types; trait bounds as intersection → `catalog/T02-union-intersection.md`
- **Structural typing** *(via traits)* — nominal typing with trait-based contracts → `catalog/T07-structural-typing.md`
- **Variance** *(implicit rules)* — compiler-inferred variance; `PhantomData` for control → `catalog/T08-variance-subtyping.md`
- **Effects** — use `Result` for recoverable errors and `Future` for deferred work. See the pinning and polling examples → `catalog/T12-effect-tracking.md`
- **Extension methods** *(via traits)* — extension trait pattern; orphan rules → `catalog/T19-extension-methods.md`

- **Functor / Monad** *(via Iterator/Option/Result)* — map, and_then, ? operator → `catalog/T54-functor-applicative-monad.md`
- **Monad transformers** *(via middleware)* — tower layers, async middleware → `catalog/T55-monad-transformers.md`
- **Tagless final** *(via trait DI)* — trait-based dependency injection → `catalog/T56-tagless-final.md`
- **Typestate pattern** — PhantomData for zero-cost state encoding; canonical Rust pattern → `catalog/T57-typestate.md`
- **Witness types** *(via PhantomData markers)* — compile-time evidence of preconditions → `catalog/T58-witness-evidence.md`
- **Existential types** — dyn Trait, impl Trait; type erasure with contracts → `catalog/T59-existential-types.md`
- **Affine ownership** — a non-`Copy` value can be borrowed repeatedly and moved out of a place once before reinitialization → `catalog/T60-linear-affine.md`
- **Recursive types** — a pointer or reference breaks a recursive size dependency → `catalog/T61-recursive-types.md`

## Use cases (problem → which features help)

The [use-case index](README.md#part-ii-use-case-index) lists all 21 cases, including serialization and typestate builders.

- **Preventing invalid states** — represent only valid domain states so invalid combinations won't compile (enums, newtypes, phantom types) → `usecases/UC01-invalid-states.md`
- **Ownership-safe APIs** — encode ownership transfer, borrowing, and lifetimes in signatures to prevent use-after-free in caller code → `usecases/UC20-ownership-apis.md`
- **Generic capability constraints** — accept only types satisfying required traits; reject unsuitable types with clear errors → `usecases/UC04-generic-constraints.md`
- **Extensible polymorphic interfaces** — allow plugins/alternative implementations without losing compile-time safety → `usecases/UC14-extensibility.md`
- **Compile-time concurrency** — threaded code compiles only when transfer and sharing are safe (`Send`/`Sync`) → `usecases/UC21-concurrency.md`
- **Value-level invariants with types** — encode lengths, dimensions, shapes in types so mismatches are caught at compile time → `usecases/UC18-type-arithmetic.md`
