# Vibe Types

A multi-language guide to type system features — mapping each language's type system capabilities to the constraints and properties they can enforce at compile time.

**Approach:** For each language, a *Technique Catalog* documents what each type feature enables, and a *Use-Case Index* shows which features solve which problem. A shared *Taxonomy* provides cross-language coverage matrices.

---

## Install the skills

### Codex, OpenCode, GitHub Copilot, and Cursor

Run this command in the project that will use the skills. It installs the six portable skills for Codex. The installer requires Node.js 22.20 or later.

```sh
npx skills add jpablo/vibe-types --agent codex --copy \
  --skill core-tenets scala3 rust lean typescript python
```

For another client, replace `codex` with `opencode`, `github-copilot`, or `cursor`. To install one guide, pass only its name after `--skill`. To try a local checkout, use its path in place of `jpablo/vibe-types`. [Installer reference](https://github.com/vercel-labs/skills)

For a manual install, copy each complete skill folder from `plugin/skills/` into the client's project skill directory. Codex reads `.agents/skills/`. OpenCode also reads `.opencode/skills/`. If you have a personal skill with the same name, check the path that the client selected. In OpenCode, `opencode debug skill` shows that path. [Codex skill locations](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) · [OpenCode skill locations](https://opencode.ai/docs/skills/#discovery)

### Claude Code marketplace

```
/plugin marketplace add jpablo/vibe-types
/plugin install vibe-types@vibe-types-marketplace
```

Use `/vibe-types:core-tenets` for a design or review across languages. The language commands are `/vibe-types:scala`, `/vibe-types:rust`, `/vibe-types:lean`, `/vibe-types:typescript`, and `/vibe-types:python`. Both `/vibe-types:scala` and `/vibe-types:scala3` open the Scala 3 guide.

---

## Core tenets

Use these defaults in design and review. If a type checker is available, state what it enforces. Check the other rules where data enters, changes, or leaves the program.

**Cost rule.** Add a type or a check only when it prevents a specific error. First, name that error and say what it costs. Usually add one at an important boundary, and for a fact that code uses far from its check. A harmless display-only value can stay plain.

1. **State invariants and assumptions.** Say how the code enforces each invariant. Record the evidence for each assumption, and the change that can make it false.
2. **Choose types that exclude illegal states.** The type must hold every legal value. Exclude each illegal combination that a practical type can exclude. Distinguish values with different meanings, even when their representations match.
3. **Parse input into checked values.** Let a successful check create the value. Make the check the only way to create it. Pass the checked value, not the raw input, to the code that relies on the check.
4. **Keep decisions pure and effects at the boundary.** Pass the data that a decision function needs as arguments, so that the function does not read it. Let the code at the boundary read inputs, call those functions, and apply their decisions.
5. **Enforce invariants with types where possible.** Test behavior the checker cannot establish. For a costly misuse, add a test for the type checker. The test shows that a valid call passes the checker and that the misuse fails with the expected error.
6. **Make functions total.** Return a meaningful result for every input that the parameter types permit, and ensure the computation terminates. Cover each case the checker can distinguish.
7. **Prefer immutable values.** Keep a checked fact true with an immutable copy, or let only one owner write the value that holds it. Check facts about the outside world again when they can expire.
8. **Give mutable state an owner.** Identify who controls changes. The owner can grant a writer exclusive access for a limited time.
9. **Model a lifecycle with explicit states when an illegal step can do harm.** Restrict operations by state. If callers can keep an old handle, check the current state before each operation.
10. **Pass only the authority a function needs.** Let the caller choose which operations the function can use. When the function only reads data, pass the data, not the authority to fetch it.
11. **Model the outcomes of each effect.** Record a write as unknown if its reply is lost. Retry only if the receiver guarantees that a repeat is safe. You can also retry when you can show that the first write had no effect.
12. **Give each task and resource an owner and a scope.** Request the cancellation of a task when the scope no longer needs its result. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used.
13. **Make errors, repairs, and defaults visible.** If the contract documents a default for an absent input, apply it. Reject malformed input unless the contract permits a repair. Report each repair to the caller, and each default that can change what the caller does.
14. **Share a wire contract across boundaries.** When you control both sides, generate the code for each side from one definition where practical. Test real messages between each supported producer version and consumer version. Also test each conversion between the wire format and a domain type that you write by hand.

[Standalone skill](plugin/skills/core-tenets/SKILL.md) · [Full tenets](docs/core-tenets.md)

---

## Languages

| Language | Status | Guide |
|----------|--------|-------|
| [Scala 3](plugin/skills/scala3/README.md) | In Progress | 47 technique catalog entries, 20 use-case documents |
| [Rust](plugin/skills/rust/README.md) | In Progress | 45 technique catalog entries, 21 use-case documents |
| [Lean 4](plugin/skills/lean/README.md) | In Progress | 48 technique catalog entries, 18 use-case documents |
| [TypeScript](plugin/skills/typescript/README.md) | In Progress | 35 technique catalog entries, 17 use-case documents |
| [Python](plugin/skills/python/README.md) | In Progress | 32 technique catalog entries, 18 use-case documents |
| [Java](plugin/skills/java/README.md) | Planned | — |
| [Haskell](plugin/skills/haskell/README.md) | Planned | — |
| [OCaml](plugin/skills/ocaml/README.md) | Planned | — |
| [Agda](plugin/skills/agda/README.md) | Planned | — |
| [TLA+](plugin/skills/tlaplus/README.md) | Planned | — |

---

## Shared Resources

| Document | Contents |
|----------|----------|
| [Techniques](taxonomy/techniques.md) | 64 techniques × 5 languages — cross-language coverage matrix |
| [Type System Notation](taxonomy/type-system-notation/README.md) | Neutral rules and 320 compiler examples for all 64 techniques across five languages |
| [Use Cases](taxonomy/usecases.md) | 22 use cases × 5 languages — cross-language coverage matrix |
| [Sources](taxonomy/sources.md) | References and primary sources per language |
| [Changelog](CHANGELOG.md) | Version history and update log |

---

## Structure

```
vibe-types/
├── plugin/                  # Claude Code plugin (installable)
│   ├── .claude-plugin/
│   │   └── plugin.json
│   └── skills/
│       ├── core-tenets/     # Full tenets for use in any language
│       ├── scala3/          # One skill per language
│       │   ├── SKILL.md
│       │   ├── catalog/     # T01-algebraic-data-types.md, T02-..., etc.
│       │   └── usecases/    # UC01-invalid-states.md, UC02-..., etc.
│       ├── python/
│       ├── rust/
│       ├── lean/
│       └── typescript/
├── taxonomy/                # Cross-language coverage matrices
│   ├── type-system-notation/ # Shared typing rules and language comparisons
│   ├── techniques.md
│   ├── usecases.md
│   └── sources.md
├── .claude-plugin/
│   └── marketplace.json     # For sharing via marketplace
└── docs/                    # Supplementary documentation
```

Technique files use stable IDs (`T01-algebraic-data-types.md`) shared across languages. The same filename = the same concept. Gaps are visible by comparing directory listings.

---

## Release checks

Run `make release-check` from the repository root with Git, uv, Node.js 22.20 or later, rustup, Scala CLI, JDK 21, elan with Lake, and the Codex, OpenCode, and Claude Code CLIs on your path. The Rust project pins its toolchain and WebAssembly target.

Edit the [full tenets](docs/core-tenets.md) and run `make sync-tenets` to update the standalone skill, this summary, and all five language skills. `make tenets-check` checks the 14 numbered rules and their language links.

Run `make verify-core-evals` with Docker or Podman to check routing and the dispatcher and wire-format reference solutions. This target uses local fixtures and needs no model credentials. The release check also installs `core-tenets` alone and checks its project path in Codex and OpenCode. [Routing evaluations](evals/triggering/README.md) · [Dispatcher evaluation](evals/behavioral/README.md#core-tenets-dispatcher) · [Wire-format evaluation](evals/behavioral/README.md#core-tenets-wire-format)

For Lean changes, `make verify-lean` checks the catalog and use cases with the toolchain in `projects/lean-project/lean-toolchain`. `make verify-lean-evals` runs all four fixture pairs, scorer regressions, the queue client, and cleanup tests. Both targets run during `make release-check`.

For Scala changes, `make verify-scala` compiles the guide with the Scala version and dependencies from `projects/scala-project/build.sbt`. `make verify-scala-evals` scores all four fixture pairs and runs the scorer regressions and runnable guide examples. The examples run with the reference build’s strict compiler options. The first value probe pulls the pinned JRE 21 image.

For Rust content changes, `make verify-rust` checks the catalog and use-case snippets with the compiler. It also runs documentation tests from six use-case pages. `make verify-rust-evals` checks the Rust evaluation fixtures, including indexing, division failures, retained request fields, and all six invalid connection calls.

Run `make setup` to install the project dependencies. Start Docker or Podman for the Python, Scala, and TypeScript behavioral checks. Run `make verify-python` to check the guide and `make verify-python-evals` to run the evaluation fixtures, regression tests, and executable examples. For TypeScript, `make verify-typescript` checks the guide and `make verify-typescript-evals` runs all four evaluation pairs, their regression tests, and the published executable examples. [Evaluation setup](evals/behavioral/README.md)

The release check runs these targets and the repository tests. It installs the six skills from the checkout into a temporary project, validates their resources, and checks discovery in Codex and OpenCode. It also tests the local Claude marketplace and command list. [Agent Skills specification](https://agentskills.io/specification)
