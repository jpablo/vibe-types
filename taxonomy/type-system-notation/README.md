# Type System Notation

This guide compares 64 techniques across Scala 3, Python, Rust, Lean 4, and TypeScript. Each entry uses selected rules to explain a specific question, then shows what the five checkers accept in those examples. The language references cover more cases and exceptions.

Each entry ends with **Origins and further reading**. It links to papers, proposals, and release notes that show where the technique came from and how languages adopted it.

## Read a typing rule

A **judgment** states a fact under a set of assumptions. Read `Γ ⊢ e : T` as “under the assumptions in `Γ`, expression `e` has type `T`.” For example, `n : Int ⊢ n + 1 : Int` says that adding one to an integer gives an integer.

| Notation | Reading |
|---|---|
| `Γ, x : A` | Add a local variable `x` of type `A` to the context `Γ`. |
| `A → B` | A function accepts an argument of type `A` and returns a result of type `B`. |
| `Γ ⊢ e : T ⊣ Δ` | The expression has type `T`. After the expression, `Δ` lists the input variables the caller can still use. |
| `S <: T` | A value of the subtype `S` can be used where `T` is expected. |
| `A ≡ B` | The type system treats `A` and `B` as equal after the specified expansions or reductions. |
| `A × B` | A pair contains a value of each type. |
| `A + B` | A tagged choice contains one of the two alternatives. |
| `∀ A` / `∃ A` | A universal rule works for every admitted `A`. An existential package contains one type chosen by its producer. |

Read an **inference rule** from top to bottom. If every premise above the line holds, the conclusion below it follows. A **derivation** applies rules to establish a conclusion. Each premise needs its own justification. It can come from a declaration, an assumption, or another rule. A page can also use a type equation, a signature, or a rule about scope or evaluation. [Introduction to judgments and inference rules](https://www.cs.cmu.edu/~fp/courses/15312-f02/handouts/02-inductive.pdf)

## Run the examples

Expand **Compiler examples** on any entry. An inline error comment marks a diagnostic that the checker should report. The verifier checks the five language blocks against the repository toolchains. The `text` blocks contain the neutral notation. [Project setup](../../README.md#release-checks)

To check one entry, run this command from the repository root.

```sh
make verify FILE=taxonomy/type-system-notation/T01-algebraic-data-types.md
```

To check all 64 entries, run the loop from the same directory.

```sh
for page in taxonomy/type-system-notation/T[0-9][0-9]-*.md; do
  make verify FILE="$page" || exit 1
done
```

## Technique index

The entries below are grouped by topic. For ID order and links to the individual language catalogs, use the [technique matrix](../techniques.md).

### Data representations

| Technique | Question |
|---|---|
| [T01 · Algebraic data types](T01-algebraic-data-types.md) | If a match omits one variant, which check reports it? |
| [T02 · Union and intersection types](T02-union-intersection.md) | What must the caller supply for each operation? |
| [T03 · Newtypes and opaque types](T03-newtypes-opaque.md) | Can an order ID take the place of a user ID? |
| [T07 · Structural typing](T07-structural-typing.md) | Does a matching member suffice? |
| [T13 · Null safety and optional values](T13-null-safety.md) | When can a caller use an optional value? |
| [T18 · Conversions and coercions](T18-conversions-coercions.md) | Does the call insert a conversion? |
| [T23 · Transparent type aliases](T23-type-aliases.md) | Does changing an alias name create a new type? |
| [T31 · Record types](T31-record-types.md) | What must a record constructor supply? |
| [T52 · Literal and singleton types](T52-literal-types.md) | Can a parameter admit just one value? |
| [T59 · Existential types](T59-existential-types.md) | Which operations survive hiding the concrete type? |
| [T61 · Recursive types](T61-recursive-types.md) | How can a node contain children of its own type? |

### Functions and interfaces

| Technique | Question |
|---|---|
| [T04 · Generic constraints](T04-generics-bounds.md) | Which operations may a generic function use? |
| [T05 · Type classes and capability evidence](T05-type-classes.md) | Who supplies the rendering operation? |
| [T08 · Variance and subtyping](T08-variance-subtyping.md) | Which substitutions do readers, writers, and cells permit? |
| [T19 · Extension methods](T19-extension-methods.md) | Can an operation use method syntax on an existing type? |
| [T20 · Equality constraints](T20-equality-safety.md) | Can the two operands be compared? |
| [T21 · Encapsulation and visibility](T21-encapsulation.md) | Who can construct or inspect a representation? |
| [T22 · Callable types and signatures](T22-callable-typing.md) | Does the callback accept the argument the caller will pass? |
| [T33 · Self types and fluent returns](T33-self-type.md) | Does a fluent call retain the receiver's type? |
| [T36 · Trait objects and dynamic dispatch](T36-trait-objects.md) | Can one collection call an operation on different implementations? |
| [T42 · Context functions](T42-context-functions.md) | Can a value defer its context requirement until use? |
| [T45 · Parameter specifications and variadic types](T45-paramspec-variadic.md) | Does forwarding preserve the full argument list? |
| [T46 · Typed keyword arguments](T46-kwargs-typing.md) | Which names and value types must the caller supply? |
| [T47 · Gradual typing](T47-gradual-typing.md) | When can a caller pass a value without first checking its type? |
| [T49 · Associated types](T49-associated-types.md) | Who selects the item type of a source? |
| [T53 · Path-dependent types](T53-path-dependent-types.md) | Can two instances of one interface select different types? |

### Ownership and state

| Technique | Question |
|---|---|
| [T10 · Ownership and moves](T10-ownership-moves.md) | Can the caller use a binding after handing it over? |
| [T11 · Borrowing and mutability](T11-borrowing-mutability.md) | May a second writer overlap the first? |
| [T24 · Shared pointers and interior mutability](T24-smart-pointers.md) | What happens when two handles write to one cell? |
| [T27 · Phantom parameters and erasure](T27-erased-phantom.md) | Can a unit tag prevent a mix-up without a stored tag? |
| [T32 · Immutability markers](T32-immutability-markers.md) | Does a fixed binding also freeze its contents? |
| [T48 · Lifetimes and reference validity](T48-lifetimes.md) | Can a result refer to a local after the call returns? |
| [T50 · Thread transfer and sharing](T50-send-sync.md) | Who checks that a value may cross a thread boundary? |
| [T57 · Typestate](T57-typestate.md) | After a transition, can the caller use the original handle again? |
| [T60 · Linear and affine use](T60-linear-affine.md) | May a caller discard a value or use it twice? |

### Type-level computation and compiler features

| Technique | Question |
|---|---|
| [T06 · Derivation](T06-derivation.md) | What can a tool obtain from a declaration? |
| [T09 · Dependent and value-indexed types](T09-dependent-types.md) | Can the result type depend on the argument value? |
| [T15 · Constant parameters and fixed sizes](T15-const-generics.md) | Does the length take part in type checking? |
| [T16 · Compile-time computation](T16-compile-time-ops.md) | Can a computed value appear where a constant is required? |
| [T17 · Macros and metaprogramming](T17-macros-metaprogramming.md) | When does generated code acquire its type? |
| [T35 · Kinds and universes](T35-universes-kinds.md) | Does a parameter expect a type or a type constructor? |
| [T37 · Trait and instance resolution](T37-trait-solver.md) | How does the checker solve a nested obligation? |
| [T38 · Implicit parameters and arguments](T38-implicits-auto-bound.md) | Which missing arguments can the checker supply? |
| [T39 · Notation, attributes, and compiler directives](T39-notation-attributes.md) | What changes when a declaration carries a directive? |
| [T40 · Type lambdas and higher-kinded parameters](T40-type-lambdas.md) | Can a caller pass a partially applied type constructor? |
| [T41 · Match types and type-level cases](T41-match-types.md) | Can the checker extract the element type? |
| [T43 · Experimental features and checker settings](T43-experimental-preview.md) | Which environment admits the construct? |
| [T44 · Changed and removed features](T44-changed-dropped.md) | How does a language change affect a declaration? |
| [T62 · Mapped types](T62-mapped-types.md) | Does a patch follow the fields of its source record? |
| [T63 · Template literal types](T63-template-literal-types.md) | Which event names can the checker derive from a key? |

### Proofs and checking

| Technique | Question |
|---|---|
| [T14 · Narrowing and case analysis](T14-type-narrowing.md) | Which member is available inside a branch? |
| [T25 · Coherence and orphan rules](T25-coherence-orphan.md) | Can two parties choose different implementations? |
| [T26 · Refinement types and validated values](T26-refinement-types.md) | What admits a number to the positive subtype? |
| [T28 · Termination checking](T28-termination.md) | Must a recursive call make progress? |
| [T29 · Propositions as types](T29-propositions-as-types.md) | What can a caller do with evidence of equality? |
| [T30 · Proof automation](T30-proof-automation.md) | Who checks a claim over all admitted inputs? |
| [T34 · Bottom and unreachable cases](T34-never-bottom.md) | How can an impossible branch produce any result type? |
| [T51 · Totality and partial functions](T51-totality.md) | What happens for an empty input? |
| [T58 · Witness and evidence types](T58-witness-evidence.md) | What ties a checked index to the collection it can read? |

### Effects and interpreters

| Technique | Question |
|---|---|
| [T12 · Effect tracking and capabilities](T12-effect-tracking.md) | Where does permission to write appear? |
| [T54 · Functor, applicative, and monad operations](T54-functor-applicative-monad.md) | Which composition can choose the next computation from a result? |
| [T55 · Monad transformers and effect order](T55-monad-transformers.md) | Is the final state available after failure? |
| [T56 · Tagless-final programs](T56-tagless-final.md) | Can the same expression have two interpretations? |
| [T64 · Async iteration](T64-async-iteration.md) | What does one asynchronous pull return? |
