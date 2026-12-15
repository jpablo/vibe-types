---
name: core-tenets
description: Type-safety design and review across languages, before language choice, or where no language guide exists. Covers invariants and assumptions, illegal states, parsing input into checked values, total functions, lifecycle states, effects and lost replies, task and resource ownership, visible errors, and wire contracts between producers and consumers. Use for a tenets-only review even when a language is named. For implementation in one supported language, use its guide.
metadata:
  version: "0.3.1"
---

# Core tenets

Use these defaults in design and review. If a type checker is available, state what it enforces. Check the other rules where data enters, changes, or leaves the program.

**Terms**

- An **invariant** is a condition that must hold. An **assumption** is a condition that the design relies on but does not enforce.
- An **illegal state** violates an invariant. An **illegal step** is a transition the current state does not permit.
- An **effect** observes or changes the outside world. A **task** can run independently of its caller. A **resource** needs a release action.
- A **boundary** is a place where data enters or leaves the program. A **pure** function has no effects. **Authority** is permission to cause an effect.

**Cost rule.** Add a type or a check only when it prevents a specific error. First, name that error and say what it costs. Usually add one at an important boundary, and for a fact that code uses far from its check. A harmless display-only value can stay plain.

- Apply this decision to new code and to old code. A type or a check costs much less when you write new code than when you change old code later. Thus a smaller benefit is sufficient in new code. In old code, look for a concrete benefit, for example to prevent data loss or to catch a silent error.
- Revisit the decision if a value gains another use. A label printed in a report can stay plain. A label used to select a job can need a check.

1. **State invariants and assumptions.** Say how the code enforces each invariant. Record the evidence for each assumption, and the change that can make it false.
    - A type, a checked constructor, or the structure of the code can enforce an invariant. Tests and models give evidence for the cases they examine. Record assumptions that still need review.
    - Write the laws of each core operation, and test them on many generated inputs. A law is an equation that is always true for the operation. Examples are a round trip through a codec, and a merge that gives the same result in each order. When an illegal step across time or across processes can do real harm, check the design with a model checker.
2. **Choose types that exclude illegal states.** The type must hold every legal value. Exclude each illegal combination that a practical type can exclude. Distinguish values with different meanings, even when their representations match.
    - A closed set of states excludes each value outside the set. A nonempty sequence holds every legal input of an operation that reads the first item. When no type excludes every illegal value, choose the type with the fewest illegal values.
    - Separate types for account IDs and order IDs can prevent a mix-up, even when both types hold the same integers.
3. **Parse input into checked values.** Let a successful check create the value. Make the check the only way to create it. Pass the checked value, not the raw input, to the code that relies on the check.
    - Check input from outside the trusted code. Keep the fields that the check covers in the checked value. A check that returns only a boolean gives later code only the raw input, so that code must check again.
    - A mutable input can change after the check, through a reference that other code keeps. After such a change, the result of the check is no longer true. At the check, copy the checked fields into an immutable value, or give one owner control over each change.
4. **Keep decisions pure and effects at the boundary.** Pass the data that a decision function needs as arguments, so that the function does not read it. Let the code at the boundary read inputs, call those functions, and apply their decisions.
    - For example, the code at the boundary can read the clock. It passes the time into a decision about the schedule. As a result, the same inputs produce the same decision in a test.
5. **Enforce invariants with types where possible.** Test behavior the checker cannot establish. For a costly misuse, add a test for the type checker. The test shows that a valid call passes the checker and that the misuse fails with the expected error.
    - The type checker cannot verify the check inside a checked constructor or parser, so test that code directly. In a rejection test, start from a valid call and change only the input under test. Then check that the error names that input.
6. **Make functions total.** Return a meaningful result for every input that the parameter types permit, and ensure the computation terminates. Cover each case the checker can distinguish.
    - Narrow the input or include each possible outcome in the result. For a closed set, handle its members explicitly so the checker can flag a new case. Reserve a fallback for an open set.
    - A function that covers each case can still throw an error or loop forever. Use a termination proof where available, or show that each step moves toward a bound. Put a limit on each wait, queue, and retry. When the code reaches a limit, return a result that the caller must handle.
7. **Prefer immutable values.** Keep a checked fact true with an immutable copy, or let only one owner write the value that holds it. Check facts about the outside world again when they can expire.
    - A read-only view is not immutable, because a writer can still change the storage under it. A frozen record can still contain a mutable collection. An immutable credential can expire even when all its fields stay the same.
8. **Give mutable state an owner.** Identify who controls changes. The owner can grant a writer exclusive access for a limited time.
    - An owner can handle requests one at a time, or lend exclusive access. A borrower can write while the owner keeps ownership. Give readers a stable view when they need one.
9. **Model a lifecycle with explicit states when an illegal step can do harm.** Restrict operations by state. If callers can keep an old handle, check the current state before each operation.
    - A type for each state can prevent a call on a handle in the wrong state. A transition that takes ownership of the old handle can also prevent its reuse, when the language enforces exclusive ownership. Otherwise an owner can reject an old handle at use time.
    - When an illegal step is clear and harmless, a state field and checked transitions are sufficient.
10. **Pass only the authority a function needs.** Let the caller choose which operations the function can use. When the function only reads data, pass the data, not the authority to fetch it.
    - Pass the required clock, database operation, or service interface explicitly. An implementation with access to a global service can still bypass the interface, so keep each effect behind it.
    - Limit the data as well. A report that uses two fields can receive just those two fields.
11. **Model the outcomes of each effect.** Record a write as unknown if its reply is lost. Retry only if the receiver guarantees that a repeat is safe. You can also retry when you can show that the first write had no effect.
    - Give a distinct outcome to each case that changes what a caller does. Check these cases against the service contract or observed behavior. Map an unrecognized reply to its own case, and keep its raw data.
    - A request ID prevents a second effect only if the receiver checks it for the same operation. The receiver must also keep it for the full retry period. Even a safe repeat can lose its reply. Query the status if the service supports it. Otherwise retain the unknown outcome for reconciliation.
    - Record the service versions for which these outcomes are correct, and check the version at the boundary.
12. **Give each task and resource an owner and a scope.** Request the cancellation of a task when the scope no longer needs its result. Wait for tasks and their cleanup, collect their results or errors, then release the resources they used.
    - When the scope ends by success, failure, or cancellation, wait for the cleanup of each child task. Then close the shared resources. Observe the outcome of each child task. A cleanup failure is also an outcome.
    - A task that outlives its caller needs an explicit handoff to another owner, such as a supervisor. Transfer the resources it still needs with it.
13. **Make errors, repairs, and defaults visible.** If the contract documents a default for an absent input, apply it. Reject malformed input unless the contract permits a repair. Report each repair to the caller, and each default that can change what the caller does.
    - Choose the default, the repair, or the rejection at the boundary. Name the field and the cause in each error. The result can tell the caller which default or repair the code applied. Report each malformed item in a collection. Never drop it or change it into a valid empty value.
14. **Share a wire contract across boundaries.** When you control both sides, generate the code for each side from one definition where practical. Test real messages between each supported producer version and consumer version. Also test each conversion between the wire format and a domain type that you write by hand.
    - Use one definition for the wire format. Each program can use its own domain types. Check that fields, numeric ranges, and unknown variants survive the transfer as the contract requires.
    - Where another system owns the contract, check your boundary against its documented behavior. An old build and a new build of one program can also be a producer and a consumer. Put a version in the wire format.
