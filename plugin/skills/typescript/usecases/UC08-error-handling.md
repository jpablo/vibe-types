# Type-Safe Error Channels

## The Constraint

A `Result<T, E>` makes failure visible in the signature. A caller must narrow the result to read its success value. TypeScript accepts a discarded result and a branch that ignores an error. Use an exhaustive handler where every error needs a response.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| **Union types** | Encode `Result<T, E>` as a discriminated union of success and failure variants | [-> T02](../catalog/T02-union-intersection.md) |
| **Effect tracking** | `Promise` encodes async effect; the resolved type can carry errors via `TaskEither` | [-> T12](../catalog/T12-effect-tracking.md) |
| **Null safety** | `T \| null` for simple optionality where no error detail is needed | [-> T13](../catalog/T13-null-safety.md) |
| **fp-ts Either** | Composable, typed error channel — chainable without nested conditionals | [-> T54](../catalog/T54-functor-applicative-monad.md) |
| **Type narrowing** | Refine a `Result` union to its success or failure variant inside a branch | [-> T14](../catalog/T14-type-narrowing.md) |

## Patterns

### Pattern A — `Result<T, E>` discriminated union

A `Result` is a union of two variants. The discriminant field `ok` lets TypeScript narrow to `value` or `error` inside each branch. Callers who want the value must handle the failure case — there is no way to access `value` without first checking `ok`.

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };

// Smart constructors (no unsafe casts at call sites):
const ok  = <T>(value: T): Result<T, never> => ({ ok: true,  value });
const err = <E>(error: E): Result<never, E> => ({ ok: false, error });

// Exhaustiveness guard (see Pattern D):
function assertNever(x: never): never {
  throw new Error(`Unhandled case: ${JSON.stringify(x)}`);
}

// Domain errors as a discriminated union so callers can handle each case:
type DbError =
  | { kind: "NotFound";    id: string }
  | { kind: "Unauthorized" }
  | { kind: "Timeout";     ms: number };

function findUser(id: string): Result<{ id: string; name: string }, DbError> {
  if (id === "") return err({ kind: "NotFound", id });
  return ok({ id, name: "Alice" });
}

const result = findUser("u1");

if (result.ok) {
  console.log(result.value.name); // OK — narrowed to success variant
} else {
  // result.error is DbError here; each case has its own fields
  switch (result.error.kind) {
    case "NotFound":     console.error(`Not found: ${result.error.id}`); break;
    case "Unauthorized": console.error("Unauthorized"); break;
    case "Timeout":      console.error(`Timed out after ${result.error.ms}ms`); break;
    default:             assertNever(result.error); // Adding a new DbError variant → compile error here
  }
}

// Accessing value without checking is a compile error:
result.value; // error[TS2339]: Property 'value' does not exist on type '{ ok: false; error: DbError }'
```

### Pattern B — `T | null` for simple optionality

When a caller only needs to know whether a value is present — and the absence carries no diagnostic information — `T | null` is the simplest typed error channel. `--strictNullChecks` forces the caller to handle `null` before using the value.

```typescript
function findById(id: string, store: Map<string, string>): string | null {
  return store.get(id) ?? null;
}

const store = new Map([["a", "Alice"]]);
const name = findById("a", store);

// Caller must narrow before using:
if (name !== null) {
  console.log(name.toUpperCase()); // OK
}

name.toUpperCase(); // error[TS18047]: Object is possibly 'null'

// Optional chaining composes well with T | null:
const upper = name?.toUpperCase() ?? "(not found)";
```

### Pattern C — fp-ts `Either<E, A>` for composable error chains

`Either` from fp-ts lets you chain multiple fallible operations using `pipe` and `chain` without nesting `if/else` blocks. Each step in the pipeline short-circuits on `Left` (error) and passes the unwrapped value into the next step on `Right` (success).

```typescript
import { pipe } from "fp-ts/function";
import * as E from "fp-ts/Either";

type ParseError = { tag: "ParseError"; input: string };
type NotFound   = { tag: "NotFound";   id: number };
type AppError   = ParseError | NotFound;

// parseInt accepts "3xy" as 3. Check the digits first, then convert the whole string.
function parseId(raw: string): E.Either<AppError, number> {
  const n = Number(raw);
  return /^\d+$/.test(raw) && Number.isSafeInteger(n)
    ? E.right(n)
    : E.left({ tag: "ParseError", input: raw });
}

const userDb = new Map([[1, { id: 1, name: "Alice" }]]);

function lookupUser(id: number): E.Either<AppError, { id: number; name: string }> {
  const user = userDb.get(id);
  return user ? E.right(user) : E.left({ tag: "NotFound", id });
}

function greet(user: { name: string }): string {
  return `Hello, ${user.name}!`;
}

// Compose: parse → lookup → transform — each step typed; error short-circuits:
const greeting = pipe(
  parseId("1"),
  E.chain(lookupUser),
  E.map(greet),
);
// Type: E.Either<AppError, string>

if (E.isRight(greeting)) {
  console.log(greeting.right); // "Hello, Alice!"
} else {
  const error = greeting.left; // AppError — exhaustively typed
  switch (error.tag) {
    case "ParseError": console.error(`Cannot parse: ${error.input}`); break;
    case "NotFound":   console.error(`No user with id ${error.id}`);   break;
  }
}
```

### Pattern D — `never` for throw utilities and exhaustiveness guards

`never` is TypeScript's bottom type: a function that returns `never` never returns normally. This serves two purposes that other typed languages call `NoReturn`: (1) utility helpers that always throw, and (2) exhaustiveness guards that turn missing branches into compile errors.

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };

// A function returning never tells the compiler: control flow stops here.
function assertNever(x: never): never {
  throw new Error(`Unhandled case: ${JSON.stringify(x)}`);
}

function fail(message: string): never {
  throw new Error(message);
}

// fail() narrows downstream types — the ?? operand resolves to string, not string | never:
function getConfig(key: string, env: Record<string, string>): string {
  return env[key] ?? fail(`Missing required config key: ${key}`);
}

// assertNever() as the default branch turns unhandled union variants into compile errors:
type ApiError =
  | { code: "NOT_FOUND";    resource: string }
  | { code: "UNAUTHORIZED" }
  | { code: "RATE_LIMITED"; retryAfterMs: number };

function describeError(e: ApiError): string {
  switch (e.code) {
    case "NOT_FOUND":    return `${e.resource} not found`;
    case "UNAUTHORIZED": return "access denied";
    case "RATE_LIMITED": return `retry in ${e.retryAfterMs}ms`;
    default:             return assertNever(e);
    // If a new variant is added to ApiError without updating this switch,
    // the compiler reports: Argument of type 'NewVariant' is not assignable to parameter of type 'never'.
  }
}

// The same pattern works with if-else chains:
function handleResult(r: Result<string, ApiError>): string {
  if (!r.ok) return describeError(r.error);
  if (r.value === "") return fail("unexpected empty success");
  return r.value;
}
```

`assertNever` is not part of Node's `assert` module or the TypeScript standard library — keep the local implementation above, or use a utility library that exports one. The key is the `never` parameter: if any runtime value reaches it, a variant was not handled.

### Pattern E — Parse, don't validate

Instead of a `validateEmail(raw): boolean` that callers may forget to call, return a `Result<Email, ValidationError>`. Callers who need an `Email` are forced through the parser; an unvalidated `string` is not assignable to `Email`. See [Parse, don't validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/).

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
const ok  = <T>(value: T): Result<T, never> => ({ ok: true,  value });
const err = <E>(error: E): Result<never, E> => ({ ok: false, error });

declare const __brand: unique symbol;
type Brand<B>      = { readonly [__brand]: B };
type Branded<T, B> = T & Brand<B>;

type Email = Branded<string, "Email">;

type ValidationError =
  | { kind: "EmptyInput" }
  | { kind: "InvalidFormat"; input: string };

function parseEmail(raw: string): Result<Email, ValidationError> {
  if (raw === "") return err({ kind: "EmptyInput" });
  // The pattern rejects white space, so the parser does not trim the input.
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(raw)) {
    return err({ kind: "InvalidFormat", input: raw });
  }
  // Lowercase only the domain. The local part can be case-sensitive.
  const at = raw.indexOf("@");
  return ok((raw.slice(0, at) + raw.slice(at).toLowerCase()) as Email);
}

function sendInvite(to: Email): void {
  console.log(`Sending invite to ${to}`);
}

const result = parseEmail("alice@example.com");
if (result.ok) {
  sendInvite(result.value); // OK — Email, validated once at the boundary
}

sendInvite("alice@example.com"); // error[TS2345]: string is not assignable to Email
```

### Pattern F — Outcomes of a write whose reply can be lost

A write to another service can succeed, fail, or end with no reply. If the reply is lost after the send, the write possibly occurred. Record that outcome as `Unknown`, and keep its request ID. Retry it only when the receiver checks the request ID. Otherwise query the status, or keep the outcome for reconciliation.

```typescript,run
export {};
declare function setTimeout(handler: () => void, ms: number): number;
declare function clearTimeout(id: number | undefined): void;
function assertNever(x: never): never {
  throw new Error(`Unhandled case: ${JSON.stringify(x)}`);
}

type WriteOutcome =
  | { kind: "Applied" }
  | { kind: "Rejected"; reason: string }
  | { kind: "Unknown"; requestId: string; cause: unknown }  // sent, but no reply
  | { kind: "Unrecognized"; status: number; raw: unknown }; // a reply that the contract does not list

type Reply = { status: number; body: unknown };

// The contract of this service lists 200 (applied) and 422 with a reason (rejected).
function classify(reply: Reply): WriteOutcome {
  const body = reply.body;
  if (reply.status === 200) return { kind: "Applied" };
  if (reply.status === 422 && typeof body === "object" && body !== null &&
      "reason" in body && typeof body.reason === "string") {
    return { kind: "Rejected", reason: body.reason };
  }
  return { kind: "Unrecognized", status: reply.status, raw: body };
}

// A timeout or a network error can occur after the send, so the outcome is unknown.
async function write(send: (requestId: string) => Promise<Reply>, requestId: string, ms: number): Promise<WriteOutcome> {
  let timer: number | undefined;
  const timeout = new Promise<"timeout">(resolve => { timer = setTimeout(() => resolve("timeout"), ms); });
  try {
    const reply = await Promise.race([send(requestId), timeout]);
    return reply === "timeout" ? { kind: "Unknown", requestId, cause: reply } : classify(reply);
  } catch (cause) {
    return { kind: "Unknown", requestId, cause };
  } finally {
    clearTimeout(timer);
  }
}

type Receiver = { checksRequestId: boolean; hasStatusQuery: boolean };
type Next =
  | { kind: "done"; outcome: WriteOutcome }
  | { kind: "retry"; requestId: string }
  | { kind: "queryStatus"; requestId: string }
  | { kind: "reconcile"; outcome: WriteOutcome };

// A retry is safe only if the receiver ignores a repeat of the same request ID.
function next(outcome: WriteOutcome, receiver: Receiver, attemptsLeft: number): Next {
  switch (outcome.kind) {
    case "Applied":
    case "Rejected":     return { kind: "done", outcome };
    case "Unrecognized": return { kind: "reconcile", outcome };
    case "Unknown":
      if (receiver.checksRequestId && attemptsLeft > 0) return { kind: "retry", requestId: outcome.requestId };
      if (receiver.hasStatusQuery) return { kind: "queryStatus", requestId: outcome.requestId };
      return { kind: "reconcile", outcome };
    default: return assertNever(outcome);
  }
}

const lost = await write(() => new Promise<Reply>(() => {}), "req-1", 10);
if (lost.kind !== "Unknown" || lost.requestId !== "req-1") throw Error("a lost reply must be unknown");
if (next(lost, { checksRequestId: false, hasStatusQuery: false }, 3).kind !== "reconcile") throw Error("unsafe retry");
if (next(lost, { checksRequestId: true, hasStatusQuery: false }, 3).kind !== "retry") throw Error("missed a safe retry");
if (next(lost, { checksRequestId: true, hasStatusQuery: true }, 0).kind !== "queryStatus") throw Error("retried past the limit");
const odd = await write(async () => ({ status: 503, body: "busy" }), "req-2", 10);
if (odd.kind !== "Unrecognized" || odd.raw !== "busy") throw Error("lost an unrecognized reply");
const refused = await write(async () => ({ status: 422, body: { reason: "duplicate" } }), "req-3", 10);
if (refused.kind !== "Rejected" || refused.reason !== "duplicate") throw Error("lost the reason");
```

## JavaScript / pre-TypeScript Comparison

| Technique | JavaScript | TypeScript |
|---|---|---|
| Fallible operations | `throw` on failure; callers use `try/catch` with an `any`-typed `catch (e)` — no enforcement | `Result<T, E>` union; callers must unwrap; error type is precise and exhaustively checkable |
| Optional lookup | Return `undefined`; callers use `if (result)` by convention; silent `undefined` dereference common | `T \| null` with `--strictNullChecks`; dereference without null check is a compile error |
| Chained fallible ops | Nested `try/catch` blocks or callback-style with `(err, value)` — no type safety on error shape | fp-ts `Either` with `pipe` and `chain` — each step typed; error union grows automatically |
| Validated values | `isValidEmail(s)` returns `boolean`; caller may pass the raw string anyway | `parseEmail` returns `Result<Email, …>`; `Email` branded type enforces parsing at all call sites |

## Tradeoffs

| Approach | Strength | Weakness |
|---|---|---|
| `Result<T, E>` union | Zero deps; typed error; narrowing enforced by the compiler | Callers must explicitly unwrap; no `?`-style propagation |
| `T \| null` | Simplest; idiomatic for lookups | No error detail — caller only knows "absent" |
| fp-ts `Either` | Composable pipelines; error union grows automatically | Requires fp-ts; steeper learning curve |
| `never` helpers (`assertNever`, `fail`) | Exhaustiveness enforced at compile time; cleans up nullable assertions | Just utility functions — not a standalone error strategy |
| Branded types + `Result` | Unvalidated values cannot reach domain functions | Boilerplate; cast at the parse boundary |

## When to Use Which Feature

**`Result<T, E>` union** (Pattern A) is the right default for any operation with a meaningful error. It is zero-dependency, readable, and integrates naturally with TypeScript's narrowing. Use it when error detail matters and the codebase does not already use fp-ts.

**`T | null`** (Pattern B) is appropriate when absence is the only failure mode — lookups, optional configuration, find operations — and callers do not need to know *why* the value is absent.

**fp-ts `Either`** (Pattern C) pays off in pipelines of three or more chained fallible steps. The `pipe` + `chain` pattern eliminates nesting and keeps error types accumulating in a union without manual merging. Adopt it only if the team is comfortable with functional style.

**`never` utilities** (Pattern D) do not replace a Result strategy — they reinforce it. Add `assertNever` as the `default` branch in every discriminated-union switch to make unhandled variants a compile error. Use `fail()` to eliminate `T | undefined` casts in non-null assertions.

**Parse, don't validate** (Pattern E) applies whenever unvalidated primitives must be prevented from flowing into domain functions. Combine it with branded types and `Result` to create a single, trustworthy entry point for each validation rule.

**Write outcomes** (Pattern F) apply to each write to another service. Give a lost reply its own `Unknown` outcome. Retry the write only when the receiver checks the request ID.

## When to Use It

Use typed error channels when:

- An operation can fail in multiple distinct ways (Pattern A/C: `Result<T, E>` / `Either`)
- The error carries diagnostic information needed for recovery or logging
- You need to prevent unvalidated primitives from reaching domain logic (Pattern E)
- A pipeline has 3+ chained fallible operations where nesting becomes unwieldy
- You need exhaustiveness checking across error variants

**Example: Multi-way failure with recovery**
```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };

type NetworkError = { kind: "Network"; status: number };
type AuthError    = { kind: "Auth" };
type ParseError   = { kind: "Parse"; input: string };
type ApiError = NetworkError | AuthError | ParseError;

type User = { id: string; name: string };

declare function fetchUserData(token: string, url: string): Result<User, ApiError>;
// Each variant drives different recovery logic
```

**Example: Validated types at boundaries**
```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };

type Age = number & { readonly __brand: "Age" };

declare function parseAge(raw: string): Result<Age, { kind: "InvalidNumber"; input: string }>;
// Age is a branded type — cannot pass "3xy" directly
```

## When Not to Use It

Avoid typed error channels when:

- The operation is expected to never fail under normal operation
- Error details are irrelevant — callers only need success/failure flag
- Prototyping or throwaway code where type safety is not a priority
- Integrating with APIs that use exceptions as primary error mechanism
- Simple synchronous value transformations with no external dependencies

**Example: When throwing is appropriate**
```typescript
import { z } from "zod";
const ConfigSchema = z.object({ port: z.number().int() });
type Config = z.output<typeof ConfigSchema>;
declare const fs: { readFileSync(path: string): string };

function loadConfig(): Config {
  const raw = fs.readFileSync("config.json");
  return ConfigSchema.parse(JSON.parse(raw)); // Let unexpected parse errors crash
}
```

**Example: Simple optional value**
```typescript
function getFirst(arr: string[]): string | undefined {
  return arr[0] ?? undefined;
}
// Not a Result — just returning presence/absence
```

## Antipatterns When Using It

### Antipattern A — Swallowing errors with empty branches

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
declare function parseInput(raw: string): Result<number, string>;
declare const data: string;
declare function use(value: number): void;

const result = parseInput(data);
if (result.ok) {
  use(result.value);
} else {
  // Silent failure — error is ignored
  // or
  console.log("error"); // Lost in logs
}
// Prefer: handle each error variant specifically
```

### Antipattern B — Nested Results without flattening

```typescript ignore
function loadAndProcess(): Result<Result<Data, ParseE>, IoE> {
  const io = fetchData();
  if (!io.ok) return err(io.error);
  return parse(io.value); // Returns Result<Data, ParseE>
}
// Returns: Result<Result<Data, ParseE>, IoE> — need two unwraps!
// Prefer: use Either.chain() or flatMap pattern
```

### Antipattern C — Overly broad error types

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
type Data = { rows: number };

type AppError = { message: string }; // No discriminant!

function handle(r: Result<Data, AppError>) {
  if (!r.ok) {
    // Cannot distinguish between error kinds
    console.log(r.error.message);
  }
}
// Prefer: discriminated union with exhaustive variants
```

### Antipattern D — Re-throwing to escape error handling

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
const ok = <T>(value: T): Result<T, never> => ({ ok: true, value });
type Data = { rows: number };
type E = { message: string };
declare function parse(input: string): Result<Data, E>;

function process(input: string): Result<Data, E> {
  const parsed = parse(input);
  if (!parsed.ok) throw new Error(parsed.error.message);
  return ok(parsed.value);
}
// Prefer: propagate error in Result, let caller decide to throw
```

## Antipatterns with Other Techniques (Result-Fixes)

### Antipattern E — Boolean return with forgotten check

```typescript
// BAD: Caller must remember to check the flag
let age = 0;
declare function use(value: number): void;

function parseAge(raw: string): boolean {
  const n = parseInt(raw);
  age = n > 0 ? n : age;
  return n > 0 && n < 150;
}

const valid = parseAge("200"); // valid == false
use(age); // Uses stale/invalid age!
```

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
const ok  = <T>(value: T): Result<T, never> => ({ ok: true,  value });
const err = <E>(error: E): Result<never, E> => ({ ok: false, error });
type Age = number & { readonly __brand: "Age" };

// FIX with Result. parseInt accepts "3xy" as 3, so check the digits first:
type AgeError = { kind: "NotANumber"; input: string } | { kind: "OutofRange"; value: number };
function parseAge(raw: string): Result<Age, AgeError> {
  if (!/^\d+$/.test(raw)) return err({ kind: "NotANumber", input: raw });
  const n = Number(raw);
  if (n <= 0 || n > 150) return err({ kind: "OutofRange", value: n });
  return ok(n as Age);
}
```

### Antipattern F — Optional chaining hiding errors

```typescript
type User = { id: number; profile?: { id: number; name: string } };
declare const user: User;

// BAD: Multiple silent fallbacks, impossible to debug
const userId = user?.profile?.id ?? user.id ?? 0;
const name = user?.profile?.name ?? "Unknown";
```

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
const ok  = <T>(value: T): Result<T, never> => ({ ok: true,  value });
const err = <E>(error: E): Result<never, E> => ({ ok: false, error });
type User = { id: number; profile?: { id: number; name: string } };
type MissingFieldError = { field: string };

// FIX with Result:
function extractUserData(u: User): Result<{ id: number; name: string }, MissingFieldError> {
  if (!u.profile?.id) return err({ field: "id" });
  if (!u.profile?.name) return err({ field: "name" });
  return ok({ id: u.profile.id, name: u.profile.name });
}
```

### Antipattern G — try/catch with generic Error

```typescript ignore
// BAD: Cannot tell which error occurred
try {
  const data = process(input);
} catch (e) {
  if (e.message.includes("not found")) {
    handleNotFound();
  } else if (e.message.includes("timeout")) {
    handleTimeout();
  }
}
// String matching is fragile; adding new error types risks missing them
```

```typescript
type Result<T, E> =
  | { readonly ok: true;  readonly value: T }
  | { readonly ok: false; readonly error: E };
function assertNever(x: never): never {
  throw new Error(`Unhandled case: ${JSON.stringify(x)}`);
}
type Data = { rows: number };
type NotFoundError = { kind: "NotFound" };
type TimeoutError  = { kind: "Timeout" };
declare const result: Result<Data, NotFoundError | TimeoutError>;
declare function handleNotFound(): void;
declare function handleTimeout(): void;

// FIX with Result:
declare function process(input: string): Result<Data, NotFoundError | TimeoutError>;
// Returns specific error variant

if (!result.ok) {
  switch (result.error.kind) {
    case "NotFound": handleNotFound(); break;
    case "Timeout": handleTimeout(); break;
    default: assertNever(result.error); // Compile error if new variant added
  }
}
```

## Source anchors

- [TypeScript Handbook — Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)
- [TypeScript Handbook — `never` type](https://www.typescriptlang.org/docs/handbook/2/functions.html#never)
- [TypeScript Handbook — Discriminated unions](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)
- [fp-ts `Either` documentation](https://gcanti.github.io/fp-ts/modules/Either.ts.html)
- [Parse, don't validate — Alexis King](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)
