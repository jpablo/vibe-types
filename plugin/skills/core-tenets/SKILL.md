---
name: core-tenets
description: Type-safety design and review across languages, before language choice, or where no language guide exists. Covers invariants and assumptions, illegal states, parsing input into checked values, total functions, lifecycle states, effects and lost replies, task and resource ownership, visible errors, and wire contracts between producers and consumers. Use for a tenets-only review even when a language is named. For implementation in one supported language, use its guide.
metadata:
  version: "0.2.1"
---

# Core tenets

Use these defaults in design and review. If a type checker is available, state what it enforces. Check the remaining rules where data enters, changes, or leaves the program.

**Terms**

- An **invariant** is a condition that must hold. An **assumption** is a condition the design relies on.
- An **illegal state** violates an invariant. An **illegal step** is a transition the current state does not permit.
- An **effect** observes or changes the outside world. A **task** can run independently of its caller. A **resource** needs a release action.

**Cost rule.** Add a type or a check only when it prevents a specific error. First, name that error and say what it costs. Protect important boundaries and facts used far from their check. A harmless display-only value can stay plain.

- Apply this decision to new code and to old code. A type or a check costs much less when you write new code than when you change old code later. Thus a smaller benefit is sufficient in new code. In old code, look for a concrete benefit, for example to prevent data loss or to catch a silent error.
- Revisit the decision if a value gains another use. A label printed in a report can stay plain. A label used to select a job can need a check.

1. **State invariants and assumptions.** Say how the code enforces each invariant. Record the evidence for each assumption and where it can change.
    - A type, a checked constructor, or the structure of the code can enforce an invariant. Tests and models give evidence for the cases they examine. Record assumptions that still need review.
    - Test laws that the operation promises. Examples include a round trip through a codec or a merge whose result is independent of order. Model important transitions across time or processes.
2. **Choose types that exclude illegal states.** Keep every required value and exclude specific invalid combinations. Distinguish values with different meanings, even when their representations match.
    - A closed set of states can exclude unknown combinations. A nonempty sequence can represent every permitted input to a first-item operation. Choose based on which values are legal.
    - Distinct account and order IDs can prevent a mix-up even when both use the same integers.
3. **Parse input into checked values.** Let a successful check create the value. Control other construction paths. Pass the checked value to code that relies on it.
    - Check input from outside the trusted code. Retain the validated fields. A boolean alone leaves later callers with the original input.
    - When callers can change data through another reference, copy the fields that carry the guarantee or give an owner control over every change.
4. **Keep decisions pure and effects at the boundary.** Give decision functions the data they need. Let the outer code read inputs, call those functions, and apply their decisions.
    - For example, the boundary can read the clock and pass the time into a scheduling decision. The same inputs then produce the same decision in a test.
5. **Enforce invariants with types where possible.** Test behavior the checker cannot establish. For a costly misuse, check that a valid call passes and the misuse fails for the intended reason.
    - Test the constructor or parser that establishes the fact. In a rejection test, change only the disputed input and check the diagnostic at that operation.
6. **Make functions total.** Return a meaningful result for every admitted input and ensure the computation terminates. Cover each case the checker can distinguish.
    - Narrow the input or include each possible outcome in the result. For a closed set, handle its members explicitly so the checker can flag a new case. Reserve a fallback for an open set.
    - Covering the cases still permits a branch to throw or loop. Use a termination proof where available or show progress toward a bound. Give waits, queues, and retries limits when exhausting them needs a caller decision.
7. **Prefer immutable values.** Preserve checked facts with an immutable snapshot or controlled writes. Check facts about the outside world again when they can expire.
    - A read-only view can share storage with a writer. Freezing a record can still leave its nested collection mutable. An immutable credential can expire even when all its fields stay the same.
8. **Give mutable state an owner.** Identify who controls changes. The owner can grant a writer exclusive access for a limited time.
    - An owner can serialize requests or lend exclusive access. A borrower may write while the original owner retains ownership. Give readers a stable view when they need one.
9. **Model a harmful lifecycle with explicit states.** Restrict operations by state. If callers can keep an old handle, check the live state before acting.
    - A state-specific type can rule out calls on the wrong kind of handle. A consuming transition can also prevent reuse when the language enforces exclusive ownership. Otherwise an owner can reject a stale handle at use time.
    - An ordinary state field and checked transitions can suffice for a simple lifecycle.
10. **Pass only the authority a function needs.** Give the caller control over the allowed operations. Pass plain data when the function only needs to read it.
    - Authority is permission to cause an effect. Pass the required clock, database operation, or service interface explicitly. An implementation with access to a global service can still bypass the interface.
    - Limit the data as well. A report that uses two fields can receive just those two fields.
11. **Model the outcomes of each effect.** Record a write as unknown if its reply is lost. Retry only if the receiver guarantees a repeat is safe or you can establish that the first write had no effect.
    - Give a distinct outcome to each case that changes what a caller does. Check these cases against the service contract or observed behavior. Preserve an unfamiliar reply as a separate case.
    - A request ID prevents a duplicate effect only when the receiver honors it for the same operation and for the entire retry period. Even a safe repeat can lose its reply. Query the status if the service supports it. Otherwise retain the unknown outcome for reconciliation.
    - Check the versions of the service for which these guarantees hold.
12. **Give each task and resource an owner and a scope.** Request cancellation when needed. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used.
    - Arrange scope exit so that success, failure, and cancellation all wait for child cleanup before closing shared resources. Observe each child’s outcome, including a cleanup failure.
    - A task that outlives its caller needs an explicit handoff to another owner, such as a supervisor. Transfer the resources it still needs with it.
13. **Make errors, repairs, and defaults visible.** Apply a documented default for missing input. Reject malformed input unless the contract permits a repair. Report repairs and relevant defaults to the caller.
    - Make this decision at the boundary. Name the field and cause of an error. A result can carry the decision. Avoid silently dropping a malformed item or turning it into a valid empty value.
14. **Share a wire contract across boundaries.** When you control both sides, generate representations where practical. Test real messages across supported producer and consumer versions, including hand-written mappings.
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. Old and new builds can also be separate producers and consumers.
