# Use-Case Index — Navigation Guide

## Purpose

Part II of this guide is the **Use-Case Index**: one document per type-checking constraint category. Each document answers:

> *I want my type checker to enforce X; which Python features help, and how?*

## Document Structure Convention

Every use-case document follows this template:

1. **The constraint** — precise statement of what must be enforced.
2. **Feature toolkit** — relevant catalog features with links.
3. **Patterns** — 2-4 minimal snippets showing common approaches.
4. **Tradeoffs** — where each pattern is strong or weak.
5. **When to use which feature** — practical selection guidance.
6. **Source anchors** — where the guidance comes from.

## How to Navigate

- By constraint: start in this directory and pick the closest `UC-nn`.
- By feature: jump from catalog docs via use-case links.
- By matrix: use the shared [techniques matrix](https://github.com/jpablo/vibe-types/blob/main/taxonomy/techniques.md).

## Complete index

The [Python guide index](../README.md#part-ii-use-case-index) lists all use cases by stable ID.

## Snippet Style

- Patterns should be short and constraint-focused.
- Prefer one enforcement point per snippet.
- Include "untyped Python comparison" where it illustrates runtime failures types would catch.
