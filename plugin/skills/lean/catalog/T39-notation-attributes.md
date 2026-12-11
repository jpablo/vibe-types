# Notation, Attributes, and Compiler Options

> **Since:** Custom notation documented in Lean 0.1. Lean 4.0.0 included the current notation and attribute forms.

## What it is

Lean provides three orthogonal mechanisms for controlling how the compiler treats definitions:

1. **Notation** — declares syntactic sugar for expressions. `notation "‖" x "‖" => norm x` lets you write `‖v‖` instead of `norm v`. Notations are lightweight macros [→ T17](T17-macros-metaprogramming.md) with precedence control.

2. **Attributes** — metadata tags attached to definitions that affect how the compiler, simplifier, or other tools process them. Common attributes:
   - `@[simp]` — register as a simplifier lemma
   - `@[inline]` — inline the function at call sites
   - `@[reducible]` — raise elaborator transparency: `whnf`, unification, and instance search unfold it eagerly
   - `@[irreducible]` — lower it: the elaborator refuses to unfold it (the kernel still will)
   - `@[ext]` — register as an extensionality lemma
   - `@[instance]` — register as a type class instance (usually implicit in `instance` declarations)

3. **Compiler options** — `set_option` commands that control the compiler's behavior, such as `set_option maxHeartbeats 400000` (type checking budget) or `set_option pp.all true` (pretty-printing).

## What constraint it enforces

**Attributes and options control the compiler's treatment of definitions; incorrect attributes cause type-check failures, and options control resource limits and output.**

More specifically:

- **`@[simp]` scope.** Any proposition can be tagged, not just equalities and iffs: `simp` normalizes a non-equational `p` into the rewrite `p = True`, and implications and `def`s are accepted too. What it rejects are rules that carry no information, such as an equation whose sides are identical.
- **`@[inline]` is a hint.** Marking a function `@[inline]` asks the compiler to inline it; the compiler may decline. `@[always_inline]` is the forcing form. Neither changes semantics.
- **Option scoping.** `set_option` is scoped to the enclosing `section`, `namespace`, or file — it never escapes it. This prevents global side effects.
- **`@[reducible]`/`@[irreducible]` are elaborator settings.** They change what `whnf`, unification, and instance search will unfold, which can make *elaboration* succeed or fail. The kernel ignores them entirely and unfolds any `def`. Only `opaque` is a kernel-level barrier.

## Minimal snippet

```lean
-- Notation
notation "‖" x "‖" => Float.sqrt (x * x)
#eval ‖3.0‖  -- OK: 3.0

-- Attribute
@[simp] theorem Nat.add_zero' (n : Nat) : n + 0 = n := Nat.add_zero n
example : 5 + 0 = 5 := by simp  -- OK: uses the @[simp] lemma

-- Compiler option
set_option maxHeartbeats 200000 in
def expensiveComputation : Nat := 1 + 1
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Proof Automation** [→ T30](T30-proof-automation.md) | `@[simp]` populates the simplifier database. `@[ext]` enables `ext` tactic. `@[omega]`-like rules are built into `omega` directly. |
| **Opaque Definitions** [→ T21](T21-encapsulation.md) | `@[reducible]` and `@[irreducible]` move a `def` along the *elaborator's* transparency spectrum. They do not bind the kernel; `opaque` is the only genuine barrier. |
| **Macros & Elaboration** [→ T17](T17-macros-metaprogramming.md) | `notation` is a macro. Custom attributes can be defined using the elaboration framework. |
| **Type Classes** [→ T05](T05-type-classes.md) | `@[instance]` explicitly registers a definition as a type class instance (usually inferred from `instance` syntax). `@[default_instance]` supplies a fallback for when the class's type is still an unassigned metavariable — the numeric-literal defaulting mechanism — and does *not* set priority; that is `instance (priority := …)`. |

## Gotchas and limitations

1. **`@[simp]` loops.** If you register a lemma that creates a cycle (e.g., `a = b` and `b = a` both as `@[simp]`), the simplifier loops. Use `@[simp]` only for oriented rewrites (left side is "more complex").

2. **Notation precedence.** Incorrect precedence makes notation parse unexpectedly. Use `notation:65` (with explicit precedence) to control binding strength.

3. **`scoped` attributes.** `@[scoped simp]` makes the attribute active only when the current namespace is opened. This prevents polluting the global `simp` set.

4. **`set_option` scope — the risk is leaking, not stopping.** A bare `set_option maxHeartbeats 1000000` applies from that point to the end of the *enclosing scope* (section, namespace, or file), so it affects every subsequent command, not just the next one. The single-command form is the one that needs extra syntax: `set_option ... in <command>`. Wrap a `set_option` in a `section ... end` when you want to bound its reach.

5. **`@[inline]` vs `@[always_inline]`.** `@[inline]` is a hint; the compiler may ignore it. `@[always_inline]` forces inlining.

6. **`@[irreducible]` does not stop the kernel.** It is an elaborator transparency setting. The kernel unfolds any `def` regardless, so a proof that only the kernel needs to check still goes through:

   ```lean
   @[irreducible] def n5 : Nat := 5

   -- The elaborator honours the attribute: plain `rfl` cannot see through `n5`.
   -- The kernel does not honour it, so `with_unfolding_all` produces a term it accepts:
   theorem k2 : n5 = 5 := by with_unfolding_all rfl
   #print axioms k2   -- 'k2' does not depend on any axioms

   -- `opaque` is the real barrier: neither elaborator nor kernel can see through it.
   opaque secret : Nat := 5
   -- error: Tactic `rfl` failed: The left-hand side
   example : secret = 5 := by with_unfolding_all rfl
   -- Tactic `rfl` failed: `secret` is not definitionally equal to `5`
   ```

## Beginner mental model

Think of attributes as **sticky notes on your definitions** that tell the compiler how to treat them. `@[simp]` says "use this in simplification." `@[inline]` says "copy this code into call sites for speed." Notation is **custom syntax sugar** — it lets you write math-like expressions that desugar to Lean code. Options are **knobs on the compiler** — turn them to adjust behavior for a specific section.

Coming from Rust: `@[inline]` ≈ `#[inline]`, `@[simp]` has no direct Rust equivalent (it's a proof-system feature). `notation` ≈ a limited form of `macro_rules!` for operator syntax.

## Example A — Custom notation with precedence

```lean
-- Left-associative, precedence 65 (same as +)
-- (`⊕` is taken by core Lean's `Sum`, so we use `⊞`)
infixl:65 " ⊞ " => fun a b => a + b + 1

#eval 1 ⊞ 2 ⊞ 3  -- (1 ⊞ 2) ⊞ 3 = (1+2+1) + 3 + 1 = 8
```

## Example B — Scoped simp lemma

```lean
namespace MyModule

@[scoped simp] theorem myLemma : ∀ n : Nat, n + 0 = n := Nat.add_zero

example : 5 + 0 = 5 := by simp  -- OK: myLemma is in scope

end MyModule

-- Outside MyModule, myLemma is NOT in the simp set
-- (unless you `open MyModule`)
```

## Common compiler errors and how to read them

### `Invalid simp theorem`

```lean
-- error: Invalid simp theorem: Equation is equivalent to
@[simp] theorem triv (n : Nat) : n = n := rfl
-- Invalid simp theorem: Equation is equivalent to n = n
```

```
Invalid simp theorem: Equation is equivalent to
  n = n
```

**Meaning:** The tagged theorem carries no rewriting information — both sides of the equation are the same. Note what does *not* trigger this: being a non-equation is fine. `@[simp] theorem myLt : 1 < 2` is accepted (`simp` stores it as `(1 < 2) = True`), as are implications and `@[simp] def`s. The sibling messages are `Invalid simp theorem: Expected a proposition, but found …` and `Unexpected kind of simp theorem …`.

### `maximum heartbeats exceeded`

```
(deterministic) timeout at 'whnf', maximum number of heartbeats (200000) has been reached
```

**Meaning:** Type checking exceeded the computation budget. Use `set_option maxHeartbeats 400000` to increase the limit, or simplify the definition. This often indicates a `simp` loop or expensive dependent type computation.

### `unknown attribute`

```
unknown attribute [myattr]
```

**Meaning:** You used an attribute that hasn't been defined. Check the spelling, or import the module that defines it.

## Proof perspective (brief)

Attributes are the primary way to organize proof automation in Lean and Mathlib. `@[simp]` lemmas form a convergent rewriting system — the simplifier applies them in a fixed order to normalize terms. `@[ext]` lemmas enable extensionality proofs ("to prove two functions are equal, prove they agree on all inputs"). `@[instance]` populates the instance database and `instance (priority := …)` orders it, while `@[default_instance]` covers the separate case where the class's type is still an unassigned metavariable. Mathlib's entire proof automation ecosystem is built on tagged lemmas and tactic-facing attributes.

## Use-case cross-references

- [→ UC-10](../usecases/UC10-encapsulation.md) — Attributes control what the simplifier sees across module boundaries.

## Release history

Lean 0.1 (2014) already allowed authors to define notation. Lean 3.0 (2017) supported declaration attributes such as `[instance]` and a priority setting. Lean 4.0.0 (2023) shipped the notation, attribute, and `set_option` command forms used here. [Lean 0.1 notation example](https://github.com/leanprover/lean3/blob/0.1/examples/lean/set.lean) [Lean language reference, history](https://lean-lang.org/doc/reference/latest/Introduction/#history-of-lean) [Lean 3.0.0 attribute test](https://github.com/leanprover/lean3/blob/v3.0.0/tests/lean/run/priority_test.lean) [Lean 4.0.0 release notes](https://lean-lang.org/doc/reference/latest/releases/v4.0.0/) [Lean 4.0.0 command parser](https://github.com/leanprover/lean4/blob/v4.0.0/src/Lean/Parser/Command.lean)

## Source anchors

- *Theorem Proving in Lean 4* — Ch. 5 "Tactics" (simp attributes)
- Lean 4 source: `Lean.Elab.Attribute`, `Lean.Parser.Command` (notation)
- Lean 4 documentation: "Attributes" reference
