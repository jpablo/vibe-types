# Changelog

All notable changes to this guide are documented here.

Format: each entry records the date, the language (if applicable), and what changed.

---

## 2026-12-15 — Language guides aligned with the core tenets (1.14.0)

- Updated the five language skills to `0.4.0`. A review compared each page that a tenet links to with the tenet text of 1.13.1. It found 71 faults, and this release fixes all of them. [Tenet alignment review](tenet-alignment-review.md)
- Each page about error results (UC08) now models a write whose reply is lost: applied, rejected, unknown, or unrecognized. Each serialization page puts a version in the wire format and checks it first. The Python skill has a new serialization use case, UC19.
- The examples now report each default and repair, and each error names the field and the cause. Checked constructors return an error and do not panic. A match over a closed set has no wildcard arm, and each wait and loop has a limit.
- The pages no longer call a read-only view or a shallow freeze immutable. An old handle fails at use time, and a cleanup error reaches the owner. The tenet links changed for Rust tenet 12, TypeScript tenet 6, and Python tenets 7 and 14.

---

## 2026-12-15 — Missing conditions in the core tenets (1.13.1)

- Updated the standalone `core-tenets` skill to `0.3.1`. The tenet 3 note now says that a mutable input can change after the check, and that the copy happens at the check.
- Added conditions that were missing or wrong. A default applies only when the contract documents one (tenet 13). A state field is sufficient only when an illegal step is clear and harmless (tenet 9). An assumption is a condition that the design relies on but does not enforce.
- Added qualifiers and clear referents in tenets 2, 3, 4, 7, 9, 12, 13, and 14. Tenet 14 again says to put a version in the wire format. The README summary and the five language guides have the same text. [Core tenets](docs/core-tenets.md)

---

## 2026-12-15 — Clearer core tenets (1.13.0)

- Updated the standalone `core-tenets` skill to `0.3.0`. Its description now lists the topics of all 14 tenets. The old description named only wire formats, schema compatibility, and invariants across services.
- The cost rule now starts with its purpose: add a type or a check only when it prevents a specific error. Its first note again compares the cost of a type in new code with the cost of a later change to old code.
- Rewrote the sentences in the tenets that had no referent, a vague verb, or a compression from 1.10.0 that lost its meaning. Tenet 6 again puts a limit on each wait, queue, and retry. Tenet 9 has a new title: "Model a lifecycle with explicit states when an illegal step can do harm."
- The Terms list now defines a boundary, a pure function, and authority. The tenets now pass the STE check. The README summary and the five language guides have the same text. [Core tenets](docs/core-tenets.md)

---

## 2026-12-14 — Full core tenets in the standalone skill (1.12.0)

- Updated the standalone `core-tenets` skill to `0.2.0`. It now contains the full text of `docs/core-tenets.md`: the terms, the notes on the cost rule, and the notes below each of the 14 tenets. Before this release, it contained only the first line of each tenet. [Core tenets](docs/core-tenets.md)
- The README summary keeps the short form. `make tenets-check` now rejects language and tool names in all of the shared text, and a new test checks that the skill has every line of the full tenets.

---

## 2026-12-10 — Rust and Scala 3 skill descriptions (1.11.1)

- The Rust skill description (`0.3.1`) now covers wildcard match arms that hide new enum variants, overlapping mutable borrows, and consuming typestate transitions.
- The Scala 3 skill description (`0.3.2`) now covers extension method imports across packages and type class derivation with `derives`.

---

## 2026-12-09 — Language guides and behavioral evaluations (1.11.0)

- Updated the Python, Scala 3, and TypeScript skills to `0.3.1`. The Python examples cover integer division overflow and how to schedule callbacks in a task group. The Scala and TypeScript examples test the exact calls that a client makes to a connection or request builder.
- The Rust evaluations now check the value at each index, retained request fields, and all six invalid connection calls. The Python division and task ownership evaluations check the declared failure value and cleanup after cancellation.
- Added a core-tenets evaluation for reading v1 JSON, writing v2 JSON that v1 can read, and forwarding new fields through a v1 relay. The Lean division scorer accepts both `Option Int` and `Except ε Int` and checks that callers handle failure before arithmetic. [Behavioral evaluations](evals/behavioral/README.md)

---

## 2026-12-09 — Core tenets and skill evaluations (1.10.0)

- Added the first version number, `0.1.0`, to the standalone skill. Tenet 11 explains when a caller can retry a write after a lost reply. Tenet 12 requires the owner to wait for task cleanup before releasing shared resources. [Core tenets audit](core-tenets-skill-audit.md)
- The standalone skill, README, and five language guides now use one source for all 14 rules. Run `make sync-tenets` to update them and `make tenets-check` to check the copies and their links.
- Added six skill selection cases and a dispatcher evaluation for lost replies, overlapping deliveries, cleanup, and display labels. The release check also installs the standalone skill on its own and checks that Codex and OpenCode can find it.

---

## 2026-12-09 — Scala 3 skill and verifier (1.8.0)

- Updated the portable Scala 3 skill to `0.3.0`. The index links to all 47 techniques and 20 use cases. [Scala 3 audit](scala3-skill-audit.md)
- Corrected the guide on builder states, dimensions, pattern matching, and resource lifetime. Added runnable examples for job validation, JSON codecs, and cleanup after a task fails.
- Fixed the verifier to preserve Scala CLI directives and check the diagnostic at the marked line in negative examples. A compiler or dependency failure now fails the check.
- Updated all four Scala evaluations to compile a separate caller and run valid calls on a JVM. The release check now includes the Scala guide, evaluation fixtures, regression tests, and installed guide links.

---

## 2026-12-09 — TypeScript skill and verifier (1.7.0)

- Updated the portable TypeScript skill to `0.3.0`. Corrected the guidance on narrowing, immutability, typestate, and wire types. The indexes link to all 35 techniques and 17 use cases. [TypeScript audit](typescript-skill-audit.md)
- Added executable examples for parsing job data, preserving validated values, checking wire dates, and canceling tasks through cleanup.
- Updated the verifier to check the diagnostic code and source line in negative examples. It also detects unused `@ts-expect-error` directives and compiler failures.
- Updated all four TypeScript evaluations to run valid calls in Node and check invalid calls with the compiler. The release check now includes the TypeScript guide, evaluations, regression tests, and installed guide links.

---

## 2026-12-09 — Python skill and verifier (1.6.0)

- Updated the portable Python skill to `0.3.0`. Corrected the guide's claims about type narrowing, validation, immutability, and exhaustive matching. The index covers all 32 techniques and 18 use cases. [Python audit](python-catalog-review.md)
- Added executable examples for parsing JSON, checking field constraints, using read-only fields, forwarding keyword arguments, and cleaning up async tasks.
- Fixed the verifier to distinguish tool failures from source errors. It now checks inline diagnostics at the marked line and verifies each named Pyright rule.
- Updated the four Python evaluations and added two for input validation and async task cleanup. The release check now runs the Python guide, evaluation fixtures, and regression tests.

---

## 2026-12-09 — Rust skill and verifier (1.5.0)

- Updated the portable Rust skill to `0.3.0`. Corrected the guide's claims about ownership, effects, traits, and validation. Fixed the links to all 21 use cases. [Rust audit](rust-catalog-review.md)
- Added tested examples for pinning, lifetime capture in Rust 2024, Serde validation, typestate, and task cancellation.
- Fixed the verifier to report errors from macros and reject compile-fail examples that lack a required diagnostic. The division evaluation now checks signed quotients, zero divisors, and overflow.
- Added the Rust compiler, documentation, and evaluation tests to `make release-check`.

---

## 2026-12-09 — Portable Agent Skills (1.4.0)

- Made the five language guides installable as Agent Skills alongside `core-tenets`. Each guide reads its catalog and use cases from its installed folder.
- Added direct install instructions and a release check for Codex, OpenCode, and Claude Code. The original Scala command opens the portable `scala3` guide.

---

## 2026-12-09 — Standalone core-tenets skill (1.3.0)

- Added `/vibe-types:core-tenets` for designs and reviews across languages. It contains the cost rule and a short form of all 14 tenets.
- Extended `make tenets-check` to check the numbered titles against the full tenets and the short text against the README.

---

## 2026-12-08 — Release 1.2.0 (ship the new core tenets)

- Changed the plugin version to `1.2.0` in `plugin/.claude-plugin/plugin.json`
  and `.claude-plugin/marketplace.json`. With this release, installed copies of
  the plugin get the 14 core tenets.

---

## 2026-12-08 — Core tenets: 14 numbered tenets, terms, and the cost rule

- Replaced the 11 tenets in `docs/core-tenets.md` with 14 numbered tenets, a
  list of terms, and the cost rule. The text is in Simplified Technical English.
  - Two old tenets are now parts of other tenets. "Prefer a more precise type"
    is part of tenet 2. "Upgrade information at the edges" is part of tenet 3.
  - "Add precision where a wrong value would do real harm" is now the cost rule.
    The cost rule applies to each tenet.
  - Six tenets are new:
    - 1: explicit invariants and assumptions
    - 8: one owner for each value that can change
    - 11: a precise and correct model of each effect
    - 12: an owner and a scope for each task and each resource
    - 13: visible errors, repairs, and defaults
    - 14: one definition for each type that crosses a language or process
      boundary
- Copied the new text to the five language skills. Each skill keeps its links.
  Four tenets have new links:
  - Tenet 8: `T10-ownership-moves` and `T11-borrowing-mutability` (Rust).
  - Tenet 11: `UC08-error-handling` (Scala 3, Rust, Python, Lean).
  - Tenet 12: `UC20-ownership-apis` (Rust) and `UC21-concurrency` (Scala 3).
  - Tenet 14: `UC19-serialization` (Scala 3, Rust, Lean).
- Updated the short list of tenets in `README.md`.

---

## 2026-06-22 — Release 1.1.0 (ship the TypeScript skill)

- Bumped the plugin to `1.1.0` in `plugin/.claude-plugin/plugin.json` and
  `.claude-plugin/marketplace.json`. The published `1.0.0` artifact predated the
  TypeScript `SKILL.md`, so `vibe-types:typescript` never registered for
  installed users (a triggering eval measured 0/8 recall on TS queries while the
  other four languages triggered) even though the guide was documented complete.
  The skill files were already correct; only the version gated the release, so
  `/plugin marketplace update` saw no change. No skills list to edit — skills
  auto-discover from `skills/*/SKILL.md`.
- Optimized the TypeScript skill `description` (→ `version: 0.2.1`) using the new
  Layer-1 triggering eval + the GEPA library (`evals/`). Verified at runs=3:
  triggering recall 50% → **75%** with no precision loss (0/12 over-trigger).
  Ships in 1.1.0.

---

## 2026-06-20 — Documentation correctness pass (pre-launch review)

- Reviewed all five language guides and shared docs for code/advice correctness.
- Fixed verified factual errors, including: inverted monad-transformer state/error
  semantics (Scala `T55`, Lean `T55`); Scala `Float`/`Double` literal types
  (`T52`); opaque-type "no boxing / zero-cost always" overclaims (Scala);
  non-exhaustive `match` described as a compile error rather than a warning
  (Scala); Lean's `Nat.add` "definitionally commutative" claim (`T09`); `<:<`
  variance (`T58`); plus ~25 smaller corrections across Scala, Lean, TypeScript,
  Python, and Rust.
- Rewrote `python/catalog/T61-recursive-types.md`, whose second half had become
  corrupted (leaked editorial text, broken code fences, `any` vs `Any`).
- Fixed broken internal links (98 Scala use-case→catalog links, TypeScript
  cross-references, taxonomy depth) and stale source URLs (Lean reference manual
  links, a PEP 3119 typo).
- Synced stale counts and statuses across `README.md`, the taxonomy matrices, and
  the plugin manifests; TypeScript is now listed as a complete guide (previously
  "Planned"), and wired into `make tenets-check`.

---

## 2026-06-20 — Lean 4 guide + Lean snippet verification

- Added the Lean 4 skill: 48 technique-catalog entries + 18 use-case documents
  and the embedded core tenets.
- Added Lean support to the verify-markdown-snippets skill — each ` ```lean `
  fence is checked with `lake env lean` against the core library (no Mathlib).

---

## 2026-06-19 — TypeScript guide + canonical core tenets

- Added the TypeScript skill: 35 technique-catalog entries + 17 use-case
  documents, a reference `tsconfig` project, and TypeScript support in
  verify-markdown-snippets.
- Added `docs/core-tenets.md` as the canonical, language-agnostic statement of
  the type-safety tenets; embedded an adapted copy in each language skill and
  added `make tenets-check` to keep them in sync.

---

## 2026-06-12 — Scala reference project + Scala snippet verification

- Added `projects/scala-project/` — reference sbt build for strongly typed
  functional Scala 3:
  - sbt 1.12.11 (latest stable), Scala 3.8.4, scalafmt 3.11.1.
  - Strict compiler baseline with rationale comments: `-Wsafe-init`,
    `-Wvalue-discard`, `-Wnonunit-statement`, `-Wunused:all`, `-new-syntax`,
    `-Werror`; optional hardening (`-source:future`, `-language:strictEquality`,
    `-Yexplicit-nulls`) documented but off by default.
  - Library baseline matching the catalog's ecosystem entries: cats-core,
    cats-effect, zio, iron (+ munit for tests).
- Added Scala support to the verify-markdown-snippets skill:
  - New `scripts/verify_scala.py` — compiles each ` ```scala ` fence with
    `scala-cli`, pinned to the Scala version and dependencies parsed from
    `projects/scala-project/build.sbt` (single source of truth), with a
    relaxed doc-friendly flag subset plus `-experimental`.
  - REPL-style snippets with bare top-level statements are auto-retried
    wrapped in an `@main def` stub, diagnostics mapped back to snippet lines.
  - Orchestrator, report renderer, and LLM error-matcher now handle
    `scala` fences; reports for Scala-dominant files land in
    `projects/scala-project/reports/<timestamp>/`.

---

## 2026-03-09 — Python type system constraint guide

- Added complete Python typing guide: 20 catalog entries + 12 use-case entries.
- Feature Catalog (`python/catalog/01` – `20`):
  - Basic annotations & None, Union & Literal, TypedDict, NewType, Enums,
    Dataclasses, Generics & TypeVar, ParamSpec & TypeVarTuple, Protocol,
    ABC, Callable & @overload, Final & ClassVar, TypeGuard & TypeIs,
    Never & NoReturn, Annotated, Self, TypeAlias & `type` statement,
    Generic classes & variance, Unpack & **kwargs, Inference & gradual typing.
- Use-Case Index (`python/usecases/01` – `12`):
  - Preventing invalid states, Domain modeling, Type narrowing & exhaustiveness,
    Generic constraints, Structural contracts, Immutability & finality,
    API contracts & callable typing, Error handling with types,
    Configuration & builder patterns, Typed dictionaries & records,
    Decorator typing, Gradual adoption.
- Each catalog entry follows the 11-section template (what it is, constraint,
  minimal snippet, interactions, gotchas, beginner mental model, two examples,
  common type-checker errors, use-case cross-references, source anchors).
- Each use-case entry follows the 6-section template (constraint, feature
  toolkit, patterns, tradeoffs, when to use which feature, source anchors).
- Added Python 20×12 matrix to `appendix/feature-matrix.md`.
- Added `skills/python.md` — compact trigger index for LLM context integration.
- Updated `python/README.md` as the Python landing page with full tables.

---

## 2026-03-06 — Skills: compact trigger indexes for LLM context

- Added `skills/rust.md` and `skills/scala3.md` — compact per-language trigger
  indexes listing each catalog entry and use case as a one-line
  problem-oriented description with a path to the full doc.
- Intended usage: paste into `~/.claude/CLAUDE.md` (or project-level
  `CLAUDE.md`) so the LLM always has the index in context and can proactively
  recognise when a compile-time safety technique applies — even for users who
  don't know the technique exists.
- Architecture: two-layer (trigger index → full catalog entry). No
  intermediate skill/command layer needed; the index is compact enough to serve
  as both trigger and navigation.
- Evaluated mechanisms for bringing vibe-types into LLM context (slash commands,
  skills, MCP servers, CLAUDE.md) and documented the rationale for the chosen
  approach.

---

## 2026-02-24 — Rust catalog teaching expansion

- Expanded all Rust catalog entries (`rust/catalog/01-ownership-moves.md` through `rust/catalog/14-trait-solver-param-env.md`) to be more beginner-friendly.
- Added per-feature teaching sections:
  - beginner mental model,
  - two practical examples,
  - common compiler errors and how to read them.
- Updated `rust/catalog/00-overview.md` with richer beginner reading guidance and updated document structure conventions.
- Updated `rust/README.md` to advertise the new catalog teaching format.
- Normalized examples and formatting for consistency (including compile-fail annotations where appropriate).

---

## 2026-02-24 — Rust guide scaffold and first pass

- Added Rust landing page index with catalog and use-case tables
- Added Rust feature catalog docs:
  - `rust/catalog/00-overview.md`
  - `rust/catalog/01-ownership-moves.md` through `rust/catalog/14-trait-solver-param-env.md`
- Added Rust use-case docs:
  - `rust/usecases/00-overview.md`
  - `rust/usecases/01-preventing-invalid-states.md` through `rust/usecases/08-value-level-invariants-with-types.md`
- Added source analysis and planning artifacts under `rust/analysis/`
- Added Rust input source list in `rust/inputs.md`
- Enriched all Rust catalog and use-case docs with:
  - stronger constraint wording,
  - minimal patterns/snippets,
  - gotchas/limitations,
  - source anchors.

---

## 2026-02-13 — Multi-language restructure

- Renamed project from `scala3-type-guide` to `vibe-types`
- Moved Scala 3 content into `scala3/` subdirectory (`catalog/`, `usecases/`)
- Created `scala3/README.md` as the Scala 3 landing page
- Rewrote root `README.md` as a multi-language hub
- Added placeholder directories for TypeScript, Rust, Python, Haskell, and Lean
- Fixed internal links after directory restructure

---

## 2026-02-08 — Initial release

- Created complete guide with 44 documents
- Feature Catalog: 23 documents covering all Scala 3 type system features
- Use-Case Index: 15 documents mapping constraints to features
- Appendix: glossary (40+ terms), feature matrix (23×15), further reading
- Added Scala version annotations to all catalog documents

### Version coverage

Features documented as of this release:

| Scala Version | Features |
|---------------|----------|
| 3.0 | Union/intersection types, type lambdas, match types, dependent/polymorphic function types, givens/using, context functions/bounds, extension methods, type class derivation, multiversal equality, conversions, enums/ADTs/GADTs, opaque types, open/export/transparent, matchable/TypeTest, structural/refined types, kind polymorphism, inline/compiletime, macros, explicit nulls (experimental), erased definitions (experimental) |
| 3.2 | Capture checking (experimental) |
| 3.4 | `open` class warning becomes default |
| 3.5 | Given disambiguation rule 9 (most-general preference) |
| 3.6 | New given syntax (`[T] => ...`), named context bounds (`as`), aggregate bounds (`{Ord, Show}`), context bounds on type members and polymorphic functions, deferred givens |
| 3.7 | Named tuples |
| 3.8 | `into` type (preview) |

### Experimental / research features

- Explicit nulls — experimental since 3.0
- Erased definitions — experimental since 3.0
- Capture checking — experimental research project since 3.2
- Named type arguments — experimental since 3.0
- Modularity (`tracked`, applied constructor types) — experimental
