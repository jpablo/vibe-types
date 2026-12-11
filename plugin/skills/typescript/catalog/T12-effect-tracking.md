# Effect Tracking

> **Since:** TypeScript 1.4 (ES6 Promise declarations in 1.4.1). TypeScript 1.7 supported `async` functions for ES2015 targets.

## 1. What It Is

TypeScript has no native effect system. The language tracks one effect natively: **asynchrony**, via the `Promise<T>` return type and `async`/`await` syntax. Any function that performs I/O asynchronously must declare `Promise<T>` as its return type, which makes the effect visible at every call site. Note the compiler does not force you to consume it: discarding a `Promise` is not an error, and only *using* it as the unwrapped value is. Enforcing that callers await is a lint concern (`@typescript-eslint/no-floating-promises`). For richer effect tracking — side effects, error effects, environment dependencies, non-determinism — the community uses libraries such as **fp-ts** (which provides `IO<A>`, `Task<A>`, `TaskEither<E, A>`, `ReaderTaskEither<R, E, A>`) and **Effect** (the `Effect<A, E, R>` type). These encode effectful computations as values in the return type, making the effects visible to callers and composable via monadic chaining. The `Result<T, E>` / `Either<E, A>` pattern (also from fp-ts or hand-rolled) is the minimal form of error effect tracking.

## 2. What Constraint It Lets You Express

**Effectful computations are encoded in return types, so the effect is visible at every call site and cannot be consumed as a plain value without unwrapping it.** (Visibility, not obligation: a discarded `Promise`/`IO`/`Either` is not a compile error — see gotchas 1 and 6.)

- `async function fetchUser(): Promise<User>` cannot be called as if it returns `User`; forgetting `await` yields `Promise<User>`, which is incompatible with `User`.
- `type Task<A> = () => Promise<A>` defers execution; the type communicates that the computation is lazy and asynchronous.
- `TaskEither<E, A>` signals both asynchrony and the possibility of a typed error, forcing callers to handle both.
- `Effect<A, E, R>` (Effect library) encodes three orthogonal effects: success type `A`, typed error `E`, and required environment/dependencies `R`.

## 3. Minimal Snippet

```typescript
export {}; // make this a module so top-level `await` is allowed

// `fetch`/`Response` come from the DOM lib; declared here so the snippet
// type-checks standalone under a DOM-free lib.
declare function fetch(input: string): Promise<Response>;
interface Response { json(): Promise<any> }

// Native effect tracking: async/await with Promise<T>
async function fetchUser(id: string): Promise<{ name: string }> {
  const response = await fetch(`/users/${id}`);
  return response.json();
}

// Caller must await — ignoring the Promise gives Promise<{name:string}>, not {name:string}
const user = await fetchUser("42"); // OK

// Minimal hand-rolled Result type for error effects
type Result<T, E> =
  | { ok: true;  value: T }
  | { ok: false; error: E };

async function parseUser(raw: string): Promise<Result<{ name: string }, string>> {
  try {
    const parsed = JSON.parse(raw);
    if (typeof parsed.name !== "string") return { ok: false, error: "missing name" };
    return { ok: true, value: parsed };
  } catch {
    return { ok: false, error: "invalid JSON" };
  }
}

// fp-ts style: IO<A> — synchronous side-effectful computation as a value
type IO<A> = () => A;

const readLine: IO<string> = () => "input from console"; // deferred execution
const result: string = readLine(); // explicitly run

// fp-ts TaskEither pattern (abbreviated without library import)
type Task<A> = () => Promise<A>;
type Either<E, A> = { _tag: "Left"; left: E } | { _tag: "Right"; right: A };
type TaskEither<E, A> = Task<Either<E, A>>;

function fetchOrError(url: string): TaskEither<string, Response> {
  return async () => {
    try {
      const r = await fetch(url);
      return { _tag: "Right", right: r };
    } catch (e) {
      return { _tag: "Left", left: String(e) };
    }
  };
}
```

The commented caller above shows the success path. Forgetting `await` keeps the `Promise` wrapper, which is not assignable to the resolved type:

```typescript
declare function fetchUser(id: string): Promise<{ name: string }>;

// @ts-expect-error — Promise<{ name: string }> is not assignable to { name: string }
const user2: { name: string } = fetchUser("42");
```

## Beginner Mental Model

Think of `Promise<T>` as a **stamped envelope**. The stamp says "this isn't ready yet — you must `await` it before reading." Every function that touches the envelope must acknowledge the stamp. For errors, think of `Result<T, E>` as a **branching door**: either you walk through the `ok` door (success) or the `error` door — the compiler prevents you from acting as if only one door exists without checking first.

There is no `?` operator like Rust. Instead, TypeScript callers either use a `match`-like `if`/`switch` on the discriminant, or use combinator methods (`.map`, `.andThen`, `.chain`) provided by neverthrow or fp-ts to thread results through a pipeline without nested checks.

Coming from JavaScript: `Promise` already tracks asynchrony at runtime, but nothing prevents you from calling an async function and discarding the result. TypeScript's `Promise<T>` return type makes the async effect visible at compile time. Richer effect tracking (errors, environment) requires library support.

## Example A — Error propagation with Result and combinators

```typescript
import { ok, err, Result } from "neverthrow";

type ParseError = "empty" | "not-a-number" | "out-of-range";

function parsePort(raw: string): Result<number, ParseError> {
  if (!raw) return err("empty");
  const n = Number(raw);
  if (Number.isNaN(n)) return err("not-a-number");
  if (n < 1 || n > 65535) return err("out-of-range");
  return ok(n);
}

function buildUrl(host: string, rawPort: string): Result<string, ParseError> {
  return parsePort(rawPort).map((port) => `${host}:${port}`);
  // .map is only called on Ok — Err passes through untouched
}

const result = buildUrl("localhost", "8080");
if (result.isOk()) {
  console.log("Connecting to", result.value); // "Connecting to localhost:8080"
} else {
  console.error("Bad port:", result.error);   // narrowed to ParseError
}
```

Rust users: `.map` / `.andThen` fill the role of `?` — they thread success values through a pipeline and short-circuit on the first error.

## Example B — Combining async + error effects (TaskEither / Effect)

```typescript
// Using fp-ts TaskEither to stack async + error effects
import * as TE from "fp-ts/TaskEither";
import * as E from "fp-ts/Either";
import { pipe } from "fp-ts/function";

// `fetch` comes from the DOM lib; declared here so the snippet type-checks standalone.
declare function fetch(input: string): Promise<{ json(): Promise<unknown> }>;

type FetchError = { kind: "network"; message: string } | { kind: "decode"; message: string };

const fetchJson = (url: string): TE.TaskEither<FetchError, unknown> =>
  TE.tryCatch(
    () => fetch(url).then((r) => r.json()),
    (e) => ({ kind: "network", message: String(e) }),
  );

const decodeUser = (raw: unknown): E.Either<FetchError, { name: string }> => {
  if (typeof (raw as any)?.name === "string") return E.right(raw as { name: string });
  return E.left({ kind: "decode", message: "missing name field" });
};

// pipe sequences operations; errors short-circuit the chain
const getUser = (url: string): TE.TaskEither<FetchError, { name: string }> =>
  pipe(fetchJson(url), TE.chainEitherK(decodeUser));

// --- Alternative: Effect library, which stacks A / E / R explicitly ---
import { Effect, Context } from "effect";

// A service tag carries both the dependency type and its identity for injection.
class HttpClient extends Context.Tag("HttpClient")<
  HttpClient,
  { fetch(url: string): Effect.Effect<unknown, FetchError> }
>() {}

// Effect<{ name: string }, FetchError, HttpClient>
//   ↑ success      ↑ typed error    ↑ required dependency (injected at the edge)
const getUserEffect = (url: string): Effect.Effect<{ name: string }, FetchError, HttpClient> =>
  Effect.gen(function* () {
    const client = yield* HttpClient;
    const raw    = yield* client.fetch(url);
    if (typeof (raw as any)?.name !== "string")
      yield* Effect.fail<FetchError>({ kind: "decode", message: "missing name" });
    return raw as { name: string };
  });
```

The `Effect<A, E, R>` type encodes three orthogonal effects in one position. `R` is the environment (dependency injection), `E` is the typed error, and `A` is the success value. This mirrors Lean's `ReaderT`/`ExceptT`/`IO` monad transformer stack, but without manual stacking order decisions.

## Recommended Libraries

| Library | Role | Link |
|---|---|---|
| fp-ts | Full functional effect stack: `IO`, `Task`, `Either`, `TaskEither`, `ReaderTaskEither` | https://gcanti.github.io/fp-ts/ |
| Effect | Modern `Effect<A, E, R>` type with structured concurrency, dependency injection, and streaming | https://effect.website |
| neverthrow | Lightweight `Result<T, E>` type with chaining methods | https://github.com/supermacro/neverthrow |

## 4. Interaction with Other Features

| Feature | How it composes |
|---|---|
| **Callable Typing** [-> T22](T22-callable-typing.md) | `Task<A> = () => Promise<A>` is a zero-argument call signature; the effect is encoded in the return type of a callable. Generic call signatures express effectful higher-order functions. |
| **Variance & Subtyping** [-> T08](T08-variance-subtyping.md) | `Promise<T>` is covariant in `T`; `Awaited<T>` (TypeScript 4.5) recursively unwraps nested promises, used with `ReturnType` to infer the resolved type of an async function. |
| **Associated Types** [-> T49](T49-associated-types.md) | `Awaited<T>`, `ReturnType<T>`, and `Parameters<T>` are built-in conditional types that extract components of function types, including their effect wrappers. |
| **Functor / Applicative / Monad** [-> T54](T54-functor-applicative-monad.md) | fp-ts encodes `IO`, `Task`, and `Either` as functor/monad instances; `map`, `chain`, and `ap` are the composition operators that replace `await` chaining at the type level. |
| **Never / bottom** [-> T34](T34-never-bottom.md) | A function that always throws can return `never`, signaling to the checker that subsequent code is unreachable. `Result<T, never>` documents an infallible operation, though the compiler still makes you narrow: the `{ ok: false; error: never }` member is not reduced away, so reading `.value` without a check remains an error. |
| **Union types** [-> T02](T02-union-intersection.md) | `Result<T, E>` is a discriminated union; TypeScript's type narrowing on the `ok` discriminant (or `_tag`) gives exhaustiveness checking analogous to Rust's `match`. |

## 5. Gotchas and Limitations

1. **`Promise` is not tracked at the call site** — TypeScript does not warn if a `Promise` is returned by a function but never `await`ed or `.then()`ed; the `@typescript-eslint/no-floating-promises` lint rule fills this gap.
2. **`async` always returns `Promise`** — an `async` function that never `await`s and always returns synchronously still has return type `Promise<T>`. To allow either, drop `async` and return a union: `function get(): T | Promise<T>` expresses "sync or async" directly, and `await` accepts it.
3. **`Awaited<T>` flattens nested promises** — `Awaited<Promise<Promise<number>>>` is `number`, which matches runtime behavior but can surprise callers who expect `Promise<number>`.
4. **fp-ts has a steep learning curve** — the full monadic effect stack requires understanding functor/monad combinators; teams unfamiliar with FP often find `neverthrow` or a plain `Result` union more approachable.
5. **Effect library introduces a runtime dependency** — unlike fp-ts's nearly zero-cost abstractions, the Effect library has a runtime with a fiber scheduler; factor this into bundle-size considerations for browser code.
6. **No compiler enforcement of `IO` execution** — `IO<A>` is just `() => A`; the compiler cannot distinguish "this `IO` was run" from "this `IO` was not run". Discipline (or a more opaque type) is required.
7. **Async function coloring** — once a function is `async`, every caller that wants its result must also be `async` (or use `.then()` / `Promise.resolve().then()`). This propagates up the call stack; there is no way to call an async function synchronously without a blocking runtime primitive (which browsers do not expose). This is the same "function coloring" problem as in Rust.
8. **`as unknown as T` is an effect escape hatch** — type assertions bypass the type system entirely, analogous to Lean's `unsafe` or Rust's `unsafe`. Unlike those languages, TypeScript has no syntax to make the unsafe boundary visible at the call site. ESLint rules (`@typescript-eslint/no-explicit-any`, `@typescript-eslint/no-unsafe-*`) can enforce discipline here.
9. **No `?` operator for Result** — TypeScript has no built-in early-return sugar for `Result<T, E>`. Every call site needs explicit narrowing or library combinators. This is more boilerplate than Rust's `?` but keeps the propagation visible.

## Common TypeScript Errors

### `Type 'Promise<T>' is not assignable to type 'T'`

```
error TS2741: Property 'name' is missing in type 'Promise<{ name: string; }>' but
required in type '{ name: string; }'.
```

(With a primitive target you get the shorter TS2322 form instead:
`Type 'Promise<number>' is not assignable to type 'number'`.)

**Meaning:** You called an `async` function without `await`. Add `await` at the call site, or change the variable's type to `Promise<T>` and chain `.then()`.

### `Property 'value' does not exist on type 'Result<T, E>'`

```
Property 'value' does not exist on type '{ ok: false; error: E }'.
```

**Meaning:** You accessed `.value` without first narrowing the `ok` discriminant. Add `if (result.ok)` or a `switch` before accessing `.value`.

### `Object is possibly 'undefined'` inside an effect pipeline

```
Object is possibly 'undefined'.
```

**Meaning:** Often appears when mixing nullable returns with a `Result` pipeline. Ensure intermediate values are fully unwrapped (`ok()` / `err()`) before passing them into the next stage.

## 6. Use-Case Cross-References

- [-> UC-08](../usecases/UC08-error-handling.md) Typed error effects via `Result<T, E>`, `Either<E, A>`, or `TaskEither<E, A>`
- [-> UC-21](../usecases/UC21-concurrency.md) Async concurrency with `Promise<T>`, `Task<A>`, and structured effect types

## When To Use It

- **Asynchronous operations**: Any I/O (network, file system, timers) that doesn't complete immediately.
  ```typescript ignore
  // When waiting for external data
  async function getWeather(city: string): Promise<Temperature> { ... }
  ```

- **Operations that can fail**: Parsing, validation, or any logic with multiple failure modes.
  ```typescript ignore
  // When parsing might fail
  function parseJson(s: string): Result<Data, ParseError> { ... }
  ```

- **Chaining effectful operations**: When results feed into subsequent effectful calls.
  ```typescript
  export {}; // module scope so top-level `await` is allowed
  declare function fetchUser(id: string): Promise<{ name: string }>;
  declare function validateUser(u: { name: string }): { name: string };
  declare function saveUser(u: { name: string }): { name: string };
  declare const id: string;

  // When operations depend on previous results
  const user = await fetchUser(id).then(validateUser).then(saveUser);
  ```

- **Testable code with dependencies**: When you need to inject or mock side effects.
  ```typescript ignore
  // When testing requires swapping implementations
  function createUser(repo: UserRepo): Effect<User, RepoError, UserRepo> { ... }
  ```

## When NOT To Use It

- **Pure computations**: Simple transformations with no side effects or failure modes.
  ```typescript
  // When computation is pure and infallible
  function add(a: number, b: number): number { return a + b; } // Not Promise<number>
  
  // Not Result<T, never> just because
  function capitalize(s: string): string { return s.toUpperCase(); }
  ```

- **Throwing for truly exceptional cases**: When an error should crash rather than propagate.
  ```typescript
  // When this is a programmer bug, not a recoverable error
  function getFirst(arr: readonly any[]): any {
    if (arr.length === 0) throw new Error("unreachable - array should never be empty");
    return arr[0];
  }
  ```

- **Synchronous operations with no failure paths**: Overengineering simple cases.
  ```typescript
  import { ok, Result } from "neverthrow";

  // Not this:
  function isEven(n: number): Result<boolean, never> { return ok(n % 2 === 0); }
  ```

  ```typescript
  // Just this:
  function isEven(n: number): boolean { return n % 2 === 0; }
  ```

## Antipatterns When Using It

### 1. **Overwrapping pure values**

```typescript
import { ok } from "neverthrow";
import * as TE from "fp-ts/TaskEither";

// ❌ Adding effect types where none exist
const pureCalc = ok(2 + 2);          // Result<number, never>
const wrapped = TE.right(5 * 10);    // TaskEither<never, number>
```

```typescript
// ✅ Keep pure values pure
const result = 2 + 2;
```

### 2. **Nested effect types**

```typescript
import { ok, err, Result } from "neverthrow";
interface User { name: string }
declare function fetch(input: string): Promise<{ json(): Promise<any> }>;

// ❌ Promise<Result<Promise<User>, Error>> — nested effects, awkward to compose
async function getUser(id: string): Promise<Result<Promise<User>, Error>> {
  try {
    return ok((async () => await fetch(`/users/${id}`).then(r => r.json()))());
  } catch (e) {
    return err(e instanceof Error ? e : new Error(String(e)));
  }
}
```

```typescript
import * as TE from "fp-ts/TaskEither";
interface User { name: string }
declare function fetch(input: string): Promise<{ json(): Promise<any> }>;

// ✅ Flatten to TaskEither<Error, User> (fp-ts puts the error channel first)
function getUser(id: string): TE.TaskEither<Error, User> {
  return TE.tryCatch(
    () => fetch(`/users/${id}`).then(r => r.json()),
    (e) => (e instanceof Error ? e : new Error(String(e))),
  );
}
```

### 3. **Silent effect absorption**

```typescript
import { Result } from "neverthrow";
interface User { name: string }
declare function fetchUser(id: string): Result<User, Error>;
declare function logError(e: Error): void;
declare const id: string;

// ❌ Ignoring the error channel
fetchUser(id).map(user => console.log(user.name)); // Error cases silently ignored

// ✅ Handle both branches
fetchUser(id).match(
  user => console.log(user.name),
  e => logError(e),
);
```

### 4. **Breaking the type boundary with assertions**

```typescript
export {}; // module scope so top-level `await` is allowed
import * as E from "fp-ts/Either";
interface User { name: string }
declare function fetchUser(id: string): Promise<E.Either<Error, User>>;
declare const id: string;

// ❌ Bypassing effect tracking
// @ts-expect-error — an Either<Error, User> is not assignable to User
const user: User = await fetchUser(id); // fetchUser returns Either<Error, User>
// The escape hatch the compiler cannot reject: a double assertion through unknown.
// (A single `either as User` IS rejected — TS2352, the types do not overlap.)
declare const either: E.Either<Error, User>;
const data = either as unknown as User;
```

```typescript
export {}; // module scope so top-level `await` is allowed
import * as E from "fp-ts/Either";
interface User { name: string }
declare function fetchUser(id: string): Promise<E.Either<Error, User>>;
declare function handleLeft(e: Error): User;
declare const id: string;

// ✅ Respect the wrapper
const either = await fetchUser(id);
const user = either._tag === "Right" ? either.right : handleLeft(either.left);
```

### 5. **Async without await in fire-and-forget**

```typescript
declare function doWork(): Promise<void>;

// ❌ Lost errors, hard to track
async function scheduleTask(): Promise<void> {
  doWork(); // Floating promise, errors unhandled
}
```

```typescript
declare function doWork(): Promise<void>;
declare function logError(err: unknown): void;

// ✅ Explicit handling
async function scheduleTask(): Promise<void> {
  try {
    await doWork();
  } catch (err) {
    logError(err);
  }
}
```

## Antipatterns Where Effect Tracking Fixes Them

### 1. **Try-catch everywhere instead of type-based**

```typescript
interface User { name: string }
interface Validated { ok: true }
declare function getUsers(id: string): Promise<User>;
declare function validate(u: User): Validated;
declare function serialize(v: Validated): string;

// ❌ Without effect tracking: error-prone, easy to forget handling
async function processUser(id: string): Promise<string> {
  const user = await getUsers(id); // Could throw
  const validated = validate(user); // Could throw
  return serialize(validated); // Could throw
}
```

```typescript
import { Result } from "neverthrow";
interface User { name: string }
interface Validated { ok: true }
type Err = string;
declare function getUsers(id: string): Result<User, Err>;
declare function validate(u: User): Result<Validated, Err>;
declare function serialize(v: Validated): Result<string, Err>;

// ✅ With effect tracking: errors are explicit in the type
function processUser(id: string): Result<string, Err> {
  return getUsers(id)                  // Result<User, Err>
    .andThen(validate)                 // Result<Validated, Err>
    .andThen(serialize);               // Result<string, Err>
}
```

### 2. **Optional/undefined cascade instead of typed failures**

```typescript
interface User { profile?: Profile }
interface Profile { posts?: Post[] }
interface Post { id: string }
declare const id: string;

// ❌ Without effect tracking: undefined pollution
declare function getUser(id: string): User | undefined; // may return undefined
declare function getProfile(u: User | undefined): Profile | undefined; // more undefined
declare function getPosts(p: Profile | undefined): Post[] | undefined; // more undefined

// Result: need ternary chains or optional chaining at every step
const posts = getUser(id)?.profile?.posts || [];
```

```typescript
import { Result } from "neverthrow";
interface User { name: string }
interface Profile { id: string }
interface Post { id: string }
interface NotFound { kind: "not-found" }
interface NotAuthorized { kind: "not-authorized" }
interface InvalidProfile { kind: "invalid-profile" }
declare const id: string;

// ✅ With effect tracking: explicit error types
declare function getUser(id: string): Result<User, NotFound>;
declare function getProfile(u: User): Result<Profile, NotAuthorized>;
declare function getPosts(p: Profile): Result<Post[], InvalidProfile>;

// Result: error types accumulate, easy to handle at boundary
const result = getUser(id)
  .andThen(getProfile)
  .andThen(getPosts);
if (result.isOk()) { /* ... */ } else { /* handle specific error type */ }
```

### 3. **Callbacks or event-style APIs hiding errors**

```typescript
interface Data { value: string }
declare function fetch(input: string): Promise<{ json(): Promise<Data> }>;

// ❌ Without effect tracking: errors hidden in callbacks
function fetchData(callback: (data: Data) => void) {
  fetch("/api").then(r => r.json()).then(r => callback(r)).catch(e => {}); // Eaten error
}

fetchData(data => console.log(data)); // What if it fails?
```

```typescript
export {}; // module scope so top-level `await` is allowed
interface Data { value: string }
declare function fetch(input: string): Promise<{ json(): Promise<Data> }>;
declare function handleError(e: unknown): void;

// ✅ With effect tracking: Promise forces handling
function fetchData(): Promise<Data> {
  return fetch("/api").then(r => r.json()); // Error propagates
}

// Caller must handle
try {
  const data = await fetchData();
} catch (e) {
  handleError(e);
}
```

### 4. **Boolean flags instead of typed results**

```typescript
interface Input { name: string; email: string }
declare function isValidEmail(e: string): boolean;
declare const db: { save(input: Input): void };
declare const input: Input;

// ❌ Without effect tracking: lose error information
function createUser(input: Input): boolean {
  if (!input.name) return false;
  if (!isValidEmail(input.email)) return false;
  try { db.save(input); } catch { return false; }
  return true;
}

if (!createUser(input)) {
  console.error("Failed... but why? Network? Validation?");
}
```

```typescript
import { ok, err, Result } from "neverthrow";
interface Input { name: string; email: string }
interface User { name: string }
declare function isValidEmail(e: string): boolean;
declare const db: { save(input: Input): User };
declare const input: Input;

// ✅ With effect tracking: errors typed explicitly
type CreateUserError = "missing_name" | "invalid_email" | "db_error";
function createUser(input: Input): Result<User, CreateUserError> {
  if (!input.name) return err("missing_name");
  if (!isValidEmail(input.email)) return err("invalid_email");
  try { return ok(db.save(input)); }
  catch { return err("db_error"); }
}

const result = createUser(input);
if (result.isOk()) { /* ... */ }
else if (result.error === "invalid_email") { /* show validation message */ }
```

### 5. **Mixed synchronous/throwing with async**

```typescript
interface User { body: string }
declare function fetchUser(id: number): Promise<User>;
declare function parseJSON(data: string): unknown;

// ❌ Without effect tracking: inconsistent error handling
async function process(id: string) {
  const num = parseInt(id); // Returns NaN, no error
  if (isNaN(num)) throw new Error("not a number");
  const user = await fetchUser(num); // throws on error
  parseJSON(user.body); // throws silently if undefined
}
```

```typescript
import * as TE from "fp-ts/TaskEither";
import * as E from "fp-ts/Either";
import { pipe } from "fp-ts/function";

interface ParseError { kind: "not_a_number" }
interface NetworkError { kind: "network" }
interface DecodeError { kind: "decode" }
interface User { body: string }
interface Processed { value: unknown }

// ✅ With effect tracking: consistent, composable error handling
function parseIntSafe(s: string): E.Either<ParseError, number> {
  const n = parseInt(s);
  return isNaN(n) ? E.left({ kind: "not_a_number" }) : E.right(n);
}

declare function fetchUser(id: number): TE.TaskEither<NetworkError, User>;
declare function parseJSON(data: string): E.Either<DecodeError, Processed>;

// chainW widens the error channel so each stage's error type accumulates
const process = (id: string): TE.TaskEither<ParseError | NetworkError | DecodeError, Processed> =>
  pipe(
    parseIntSafe(id),
    TE.fromEither,
    TE.chainW(fetchUser),
    TE.chainW(u => TE.fromEither(parseJSON(u.body))),
  );
```

## Source Anchors

- TypeScript Handbook — [Promises and async/await](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-1.html)
- TypeScript 4.5 release notes — `Awaited<T>` utility type
- fp-ts documentation — `IO`, `Task`, `Either`, `TaskEither`, `ReaderTaskEither`
- Effect documentation — `Effect<A, E, R>` and the fiber runtime
- neverthrow README — `Result<T, E>` with `.map`, `.andThen`, `.mapErr`
- `@typescript-eslint/no-floating-promises` — ESLint rule for unhandled promises

## Release history

TypeScript 1.4.1 (2015) shipped `Promise<T>` declarations in its ES6 library. The runtime Promise protocol was standardized in ECMAScript 2015. TypeScript 1.6 (2015) previewed `async` functions, 1.7 supported them when targeting ES2015, and 2.1 (2016) added support for ES3 and ES5 targets with a Promise implementation. Libraries such as fp-ts, which published version 1.0.0 in 2018, supply the broader effect encodings. [TypeScript 1.4.1 package](https://www.npmjs.com/package/typescript/v/1.4.1) [ECMAScript 2015 Promise specification](https://262.ecma-international.org/6.0/#sec-promise-objects) [TypeScript 1.6 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-1-6.html) [TypeScript 1.7 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-1-7.html) [TypeScript 2.1 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-1.html) [fp-ts 1.0.0 package](https://www.npmjs.com/package/fp-ts/v/1.0.0)
