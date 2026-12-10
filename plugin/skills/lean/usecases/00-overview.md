# Use-Case Index — Navigation Guide

## Purpose

Part II of this guide is the **Use-Case Index**: one document per compile-time constraint category. Each document answers:

> *I want the Lean compiler to enforce X; which features help, and how?*

## Document Structure Convention

Every use-case document follows this template:

1. **The constraint** — precise statement of what must be enforced.
2. **Feature toolkit** — relevant catalog features with links.
3. **Patterns** — 2–4 minimal snippets showing common approaches.
4. **Tradeoffs** — where each pattern is strong or weak.
5. **When to use which feature** — practical selection guidance.
6. **Source anchors** — where the guidance comes from.

## How to Navigate

- By constraint: start in this directory and pick the closest `UC-nn`.
- By feature: jump from catalog docs via use-case links.
- By matrix: use the shared [techniques matrix](https://github.com/jpablo/vibe-types/blob/main/taxonomy/techniques.md).

## Use cases

- [UC01 — Preventing Invalid States](UC01-invalid-states.md)
- [UC02 — Domain Modeling with Dependent Types](UC02-domain-modeling.md)
- [UC03 — Totality and Exhaustiveness](UC03-exhaustiveness.md)
- [UC04 — Generic Programming with Type Classes](UC04-generic-constraints.md)
- [UC06 — Immutability](UC06-immutability.md)
- [UC07 — Callable Contracts](UC07-callable-contracts.md)
- [UC08 — Error Handling](UC08-error-handling.md)
- [UC09 — Configuration and Builder Patterns](UC09-builder-config.md)
- [UC10 — Encapsulation and Module Boundaries](UC10-encapsulation.md)
- [UC11 — Safe Effectful Programming](UC11-effect-tracking.md)
- [UC12 — Compile-Time Invariants](UC12-compile-time.md)
- [UC13 — Protocol State Machines](UC13-state-machines.md)
- [UC14 — Extensibility](UC14-extensibility.md)
- [UC15 — Equality](UC15-equality.md)
- [UC16 — Nullability](UC16-nullability.md)
- [UC18 — Type Arithmetic](UC18-type-arithmetic.md)
- [UC19 — Serialization (Limited Built-in Support)](UC19-serialization.md)
- [UC24 — Safe Recursion and Termination](UC24-termination.md)

## Snippet Style

- Patterns should be short and constraint-focused.
- Prefer one enforcement point per snippet.
- Use `-- error` and `-- OK` Lean comment conventions.
