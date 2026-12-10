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

Let the type checker prove as much of the correctness of the code as it can. A value of a type then proves that its invariants hold. These tenets are defaults. Each language skill includes the full tenets. The standalone skill contains the short version below. [Standalone skill](plugin/skills/core-tenets/SKILL.md) · [Full tenets](docs/core-tenets.md)

**The cost rule applies to new code and to illegal values or steps that can cause harm.** Name the error that a stronger type would prevent. Keep a value plain when it has one use, no decision depends on it, and an error is clear and harmless.

1. **Make each invariant and each assumption explicit.** Write each one in the code. Then enforce it with a type, or verify it with a test or a model.
2. **Make illegal states unrepresentable, and where you cannot, prefer the more precise type.** Model the data so that an illegal combination of values gives a compile error.
3. **Parse, don't validate: keep each fact that a check finds in a type.** Only a successful check can create a value of the refined type. Pass that value to code that needs the proof.
4. **Keep a functional core and an imperative shell.** Put the decisions in pure functions, and put all effects in a small outer layer.
5. **Use a type, not a test, to enforce an invariant.** Test behavior that the type system cannot express. For a costly error, also test that the type checker rejects the illegal value.
6. **Make functions total, and let the type checker force each case.** Narrow the accepted inputs or include each possible outcome in the result. Handle every case.
7. **Make values immutable by default, and mark each value that can change.** An immutable value keeps the invariant that a check proved.
8. **Give each value that can change one owner.** Only the owner writes the value, and other code sends a request or reads an immutable copy.
9. **Use a state machine for a lifecycle where an illegal step can do real harm.** Encode each state as a type, so that an illegal step gives a compile error.
10. **Pass authority to a function as a typed parameter.** Give the function only the permissions and data that it needs.
11. **Make the model of each effect precise and correct.** Give a separate case to each outcome that a caller handles in a different way. Check each case against the system. A lost reply can leave the result of a write unknown.
12. **Give each task and each resource an owner and a scope.** The owner waits for the task or cancels it, and the scope releases each resource when it ends.
13. **Make each error, each repair, and each default visible.** Reject bad input with a clear error, and record each repair and each default.
14. **Write one definition for each type that crosses a language or process boundary.** Write the type one time, and generate each other copy from that definition.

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
│       ├── core-tenets/     # Short skill for use in any language
│       ├── scala3/          # One skill per language
│       │   ├── SKILL.md
│       │   ├── catalog/     # T01-algebraic-data-types.md, T02-..., etc.
│       │   └── usecases/    # UC01-invalid-states.md, UC02-..., etc.
│       ├── python/
│       ├── rust/
│       ├── lean/
│       └── typescript/
├── taxonomy/                # Cross-language coverage matrices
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

For Lean changes, `make verify-lean` checks the catalog and use cases with the toolchain in `projects/lean-project/lean-toolchain`. `make verify-lean-evals` runs all four fixture pairs, scorer regressions, the queue client, and cleanup tests. Both targets run during `make release-check`.

For Scala changes, `make verify-scala` compiles the guide with the Scala version and dependencies from `projects/scala-project/build.sbt`. `make verify-scala-evals` scores all four fixture pairs and runs the scorer regressions and runnable guide examples. The examples run with the reference build’s strict compiler options. The first value probe pulls the pinned JRE 21 image.

For Rust content changes, `make verify-rust` checks the catalog and use-case snippets with the compiler. It also runs documentation tests from six use-case pages. `make verify-rust-evals` checks the Rust evaluation fixtures, including normal division, division by zero, and signed overflow.

Run `make setup` to install the project dependencies. Start Docker or Podman for the Python, Scala, and TypeScript behavioral checks. Run `make verify-python` to check the guide and `make verify-python-evals` to run the evaluation fixtures, regression tests, and executable examples. For TypeScript, `make verify-typescript` checks the guide and `make verify-typescript-evals` runs all four evaluation pairs, their regression tests, and the published executable examples. [Evaluation setup](evals/behavioral/README.md)

The release check runs these targets and the repository tests. It installs the six skills from the checkout into a temporary project, validates their resources, and checks discovery in Codex and OpenCode. It also tests the local Claude marketplace and command list. [Agent Skills specification](https://agentskills.io/specification)
