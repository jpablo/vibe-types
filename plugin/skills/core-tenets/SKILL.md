---
name: core-tenets
description: Use the core type-safety tenets for design and review before you choose a language, across languages, or in a language without a guide. Also use this skill when the user asks for the tenets alone.
---

# Core tenets

Use these tenets as defaults. Let the type checker prove as much as it can.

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
