# Vibe Types

A multi-language guide to type system features — mapping each language's type system capabilities to the constraints and properties they can enforce at compile time.

**Approach:** For each language, a *Technique Catalog* documents what each type feature enables, and a *Use-Case Index* shows which features solve which problem. A shared *Taxonomy* provides cross-language coverage matrices.

---

## Core tenets

Let the type checker prove as much of the correctness of the code as it can. Move each guarantee out of runtime checks, tests, and human care, and into the types. Then a value of a type is proof that the invariants of that type are true. These tenets are defaults. Use them with judgment, and not as absolute rules. Each language skill embeds an adapted copy; the canonical wording lives in **[docs/core-tenets.md](docs/core-tenets.md)**.

**The cost rule:** apply a tenet where an illegal value or step can do real harm, and to new code.

1. **Make each invariant and each assumption explicit.** Write each one in the code. Then enforce it with a type, or verify it with a test or a model.
2. **Make illegal states unrepresentable, and where you cannot, prefer the more precise type.** Model the data so that an illegal combination of values gives a compile error.
3. **Parse, don't validate: keep each fact that a check finds in a type.** A check returns a value of a refined type, and that value is proof that the check ran.
4. **Keep a functional core and an imperative shell.** Put the decisions in pure functions, and put all effects in a small outer layer.
5. **Use a type, not a test, to enforce an invariant.** When the type checker can enforce an invariant, the type is enough.
6. **Make functions total, and let the type checker force each case.** Widen the output (`Option` or `Result`) or narrow the input, and cover each case in a match.
7. **Make values immutable by default, and mark each value that can change.** An immutable value keeps the invariant that a check proved.
8. **Give each value that can change one owner.** Only the owner writes the value, and other code sends a request or reads an immutable copy.
9. **Use a state machine for a lifecycle where an illegal step can do real harm.** Encode each state as a type, so that an illegal step gives a compile error.
10. **Pass authority to a function as a typed parameter.** A function gets each authority (`Clock`, `HttpClient`, `PaymentGateway`) as a parameter, not through a global value.
11. **Make the model of each effect precise and correct.** Give a separate case to each outcome that a caller handles in a different way. Get proof for each case.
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

## Claude Code Integration

### Plugin install

```
/plugin marketplace add jpablo/vibe-types
/plugin install vibe-types@vibe-types-marketplace
```

This registers one skill per language (Python, Rust, Scala 3, Lean 4, TypeScript). Claude auto-loads the relevant skill when it detects a matching topic — no manual setup needed.
