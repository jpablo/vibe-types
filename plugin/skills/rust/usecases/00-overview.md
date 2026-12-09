# Use-Case Index — Navigation Guide

## Purpose

Part II of this guide is the **Use-Case Index**: one document per compile-time constraint category. Each document answers:

> *I want the compiler to enforce X; which Rust features help, and how?*

## Document Structure Convention

Every use-case document follows this template:

1. **The constraint** — precise statement of what must be enforced.
2. **Feature toolkit** — relevant catalog features with links.
3. **Patterns** — 2-4 minimal snippets showing common approaches.
4. **Tradeoffs** — where each pattern is strong or weak.
5. **When to use which feature** — practical selection guidance.

## How to navigate

The [complete use-case index](../README.md#part-ii-use-case-index) lists all 21 pages by constraint and stable `UC` number. Each page links to the techniques it uses.

## Snippet Style

- Patterns should be short and constraint-focused.
- Prefer one enforcement point per snippet.
- Keep syntax current and explicit where it improves clarity.
