# Async Concurrency Safety

## The Constraint

A `Promise<T>` describes a fulfilled value. TypeScript permits discarding a promise and passing an async function to a `() => void` callback. Use the type-aware `@typescript-eslint/no-floating-promises` and `no-misused-promises` rules to check these call sites. Use a typed result when callers need to inspect failures.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| **Effect tracking** | `Promise<T>` encodes an async effect; `Task<A>` and `TaskEither<E, A>` from fp-ts make the error channel typed and explicit | [-> T12](../catalog/T12-effect-tracking.md) |
| **Callable types** | `async function f(): Promise<T>` is a typed callable contract — the return type is part of the function's interface | [-> T22](../catalog/T22-callable-typing.md) |
| **`infer` / `Awaited<T>`** | Extract the resolved type of a `Promise` without repeating the annotation; compose with `ReturnType<>` | [-> T49](../catalog/T49-associated-types.md) |
| **Null safety** | `Promise<User \| null>` forces callers to handle the absent case after awaiting — optionality is tracked through the async boundary | [-> T13](../catalog/T13-null-safety.md) |
| **fp-ts Task / TaskEither** | Composable typed async with an explicit, typed error channel; integrates with `pipe` and `chain` | [-> T54](../catalog/T54-functor-applicative-monad.md) |
| **Concurrency combinators** | `Promise.all`, `Promise.allSettled`, `Promise.race`, `Promise.any` — each has a distinct typed signature that reflects its failure semantics | [-> T12](../catalog/T12-effect-tracking.md) |
| **Async iterables** | `AsyncGenerator<T, R, N>` and `AsyncIterable<T>` type streaming sequences; `for await...of` consumes them with full type inference | [-> T64](../catalog/T64-async-iteration.md) |

## Patterns

### Pattern A — Type the fulfilled value

Await the promise and narrow its result before reading a field.

```typescript
import { z } from "zod";

declare function fetch(input: string): Promise<{ ok: boolean; status: number; json(): Promise<unknown> }>;
const userSchema = z.object({ id: z.string(), name: z.string(), email: z.email() });
type User = z.output<typeof userSchema>;

async function findUser(id: string): Promise<User | null> {
  const res = await fetch("/api/users/" + id);
  if (res.status === 404) return null;
  if (!res.ok) throw Error("HTTP " + res.status);
  return userSchema.parse(await res.json());
}

async function main() {
  const pending = findUser("u1");
  console.log(pending.name); // error[TS2339]: the promise has no name property
  const user = await pending;
  console.log(user.name); // error[TS18047]: the user may be absent
  console.log(user?.name ?? "unknown");
}
```

### Pattern B — `Awaited<ReturnType<typeof fn>>` for derived types

`Awaited<T>` recursively unwraps nested `Promise<Promise<T>>` to `T`. Combined with `ReturnType<>`, it derives the resolved value type of any async function without duplicating the annotation — changes to the function's return type propagate automatically.

```typescript
import { z } from "zod";

type ReadProfile = (url: string) => Promise<{ json(): Promise<unknown> }>;
declare const fetch: ReadProfile;
const profileSchema = z.object({
  id: z.string(), displayName: z.string(), avatarUrl: z.string().nullable(),
  joinedAt: z.iso.datetime({ offset: true }).pipe(z.coerce.date()),
});
async function fetchUserProfile(id: string, read: ReadProfile = fetch) {
  const res = await read("/api/profiles/" + id);
  return profileSchema.parse(await res.json());
}

// Derive the resolved type — no manual duplication:
type UserProfile = Awaited<ReturnType<typeof fetchUserProfile>>;
// { id: string; displayName: string; avatarUrl: string | null; joinedAt: Date }

// Use in wrapper, cache, or test helpers:
function cacheProfile(id: string, profile: UserProfile): void {
  console.log(`Cached ${profile.displayName} (${id})`);
}

// Awaited unwraps multiple layers:
type Nested = Awaited<Promise<Promise<Promise<number>>>>;
// number — fully unwrapped

// Works with any async function — including third-party ones:
declare function externalFetch(): Promise<{ data: string; ts: number }>;
type ExternalResult = Awaited<ReturnType<typeof externalFetch>>;
// { data: string; ts: number }

async function processExternal() {
  const result: ExternalResult = await externalFetch(); // type checked
  console.log(result.data.toUpperCase()); // OK
}
```

### Pattern C — Map failures into a typed error channel

A `TaskEither<E, A>` runs on demand. Convert each failure to a member of `E` before composing the tasks.

```typescript
import { pipe } from "fp-ts/lib/function.js";
import * as TE from "fp-ts/lib/TaskEither.js";
import * as E from "fp-ts/lib/Either.js";
import { z } from "zod";

type Read = (url: string) => Promise<{ ok: boolean; status: number; json(): Promise<unknown> }>;
declare const fetch: Read;
type AppError =
  | { tag: "NotFound"; id: string }
  | { tag: "NetworkError"; message: string }
  | { tag: "ParseError"; message: string };
const user = z.object({ id: z.string(), teamId: z.string() });
const team = z.object({ id: z.string(), name: z.string() });

function request<T>(url: string, id: string, decode: (raw: unknown) => T, read: Read): TE.TaskEither<AppError, T> {
  return async () => {
    let res: Awaited<ReturnType<Read>>;
    try { res = await read(url); }
    catch (cause) { return E.left({ tag: "NetworkError", message: String(cause) }); }
    if (res.status === 404) return E.left({ tag: "NotFound", id });
    if (!res.ok) return E.left({ tag: "NetworkError", message: "HTTP " + res.status });
    try { return E.right(decode(await res.json())); }
    catch (cause) { return E.left({ tag: "ParseError", message: String(cause) }); }
  };
}

function buildProfile(id: string, read: Read = fetch) {
  return pipe(
    request("/api/users/" + id, id, raw => user.parse(raw), read),
    TE.chain(u => pipe(
      request("/api/teams/" + u.teamId, u.teamId, raw => team.parse(raw), read),
      TE.map(t => ({ user: u, team: t })),
    )),
  );
}

function describe(error: AppError): string {
  switch (error.tag) {
    case "NetworkError": return "Request failed: " + error.message;
    case "NotFound": return "Missing: " + error.id;
    case "ParseError": return "Invalid response: " + error.message;
    default: return error satisfies never;
  }
}
```

### Pattern D — Accept a signal and a decoder

The caller supplies a signal. The operation must pass it to the resource that can cancel the work. A decoder establishes the response type.

```typescript
import { z } from "zod";

// Minimal browser declarations for the ES2022 reference project.
declare class AbortSignal { readonly aborted: boolean; throwIfAborted(): void; }
declare class AbortController { readonly signal: AbortSignal; abort(reason?: unknown): void; }
declare function fetch(url: string, init: { signal: AbortSignal }): Promise<{
  ok: boolean; status: number; json(): Promise<unknown>;
}>;
declare function setTimeout(handler: () => void, ms: number): number;
declare function clearTimeout(id: number): void;

async function fetchWithTimeout<T>(url: string, signal: AbortSignal, decode: (raw: unknown) => T): Promise<T> {
  const res = await fetch(url, { signal });
  if (!res.ok) throw Error("HTTP " + res.status);
  return decode(await res.json());
}

const user = z.object({ id: z.string(), name: z.string() });
async function fetchUserWithTimeout(id: string) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  try {
    return await fetchWithTimeout("/api/users/" + id, controller.signal, raw => user.parse(raw));
  } finally {
    clearTimeout(timer);
  }
}

function invalidSignal() {
  // @ts-expect-error TS2345 — the caller must supply an AbortSignal
  return fetchWithTimeout("/api/users/1", "cancel", raw => user.parse(raw));
}
```

### Pattern E — Parse, don't validate — async parsers return typed results

An async function that parses external data should return `Promise<Result<T, E>>` instead of throwing. The caller handles the error at the type level — there is no invisible `try/catch` and no `any`-typed `catch (e)`.

```typescript
import { z } from "zod";

// DOM is not in scope here (lib ES2022); stub the browser fetch + Response:
type Response = { ok: boolean; status: number; json(): Promise<unknown> };
declare function fetch(input: string): Promise<Response>;

const UserSchema = z.object({
  id:    z.string().uuid(),
  name:  z.string().min(1),
  email: z.string().email(),
});

type User        = z.infer<typeof UserSchema>;
type ParseError  = { tag: "ParseError";  issues: z.ZodIssue[] };
type NetworkError = { tag: "NetworkError"; status: number };
type FetchError  = ParseError | NetworkError | { tag: "InvalidJson"; message: string };

type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };

// Returns a typed Result — no throwing, no any-typed catch:
async function fetchAndParseUser(id: string): Promise<Result<User, FetchError>> {
  let res: Response;
  try {
    res = await fetch(`/api/users/${id}`);
  } catch {
    return { ok: false, error: { tag: "NetworkError", status: 0 } };
  }

  if (!res.ok) {
    return { ok: false, error: { tag: "NetworkError", status: res.status } };
  }

  let raw: unknown;
  try { raw = await res.json(); }
  catch (cause) { return { ok: false, error: { tag: "InvalidJson", message: String(cause) } }; }
  const parsed = UserSchema.safeParse(raw);

  if (!parsed.success) {
    return { ok: false, error: { tag: "ParseError", issues: parsed.error.issues } };
  }

  return { ok: true, value: parsed.data };
}

// Inspect the discriminant before reading the success value or error:
async function main() {
  const result = await fetchAndParseUser("u1");

  if (result.ok) {
    const user = result.value; // User — fully typed
    console.log(`Hello, ${user.name}`);
  } else {
    const err = result.error; // FetchError — exhaustive
    if (err.tag === "ParseError") {
      console.error("Invalid response shape:", err.issues.map(i => i.message));
    } else if (err.tag === "InvalidJson") {
      console.error(err.message);
    } else {
      console.error(`Network failure: HTTP ${err.status}`);
    }
  }

  // Trying to use value without checking is a compile error:
  result.value; // error[TS2339]: Property 'value' does not exist on type '{ ok: false; error: FetchError }'
}
```

### Pattern F — Typed concurrency combinators

TypeScript infers a distinct return type for each `Promise` combinator, reflecting its different failure semantics. The differences are load-bearing: switching from `Promise.all` to `Promise.allSettled` changes both the runtime behaviour and the shape callers must handle.

```typescript
// Browser declarations used by the timeout example.
declare function setTimeout(handler: () => void, ms: number): number;
declare function clearTimeout(id: number): void;
declare class AbortSignal { readonly aborted: boolean; addEventListener(type: "abort", fn: () => void, options: { once: boolean }): void; }
declare class AbortController { readonly signal: AbortSignal; abort(reason?: unknown): void; }

type User  = { id: string; name: string };
type Order = { id: string; total: number };
type Tag   = string;

declare function fetchUser(id: string):   Promise<User>;
declare function fetchOrders(id: string): Promise<Order[]>;
declare function fetchTags(id: string):   Promise<Tag[]>;

// --- Promise.all ---
// Resolves when ALL succeed; rejects on the first failure.
// TypeScript infers a tuple — each position keeps its own type:
async function loadDashboard(userId: string) {
  const [user, orders, tags] = await Promise.all([
    fetchUser(userId),
    fetchOrders(userId),
    fetchTags(userId),
  ]);
  // user: User, orders: Order[], tags: Tag[]  — no overlap, no union
  return { user, orders, tags };
}

// --- Promise.allSettled ---
// Never rejects; resolves with a PromiseSettledResult<T> for every input.
// Callers must inspect .status to access the value — partial failures are typed.
// A failure keeps its cause. It does not become null or [].
type Loaded<T> = { kind: "loaded"; value: T } | { kind: "unavailable"; cause: unknown };
function loaded<T>(result: PromiseSettledResult<T>): Loaded<T> {
  return result.status === "fulfilled"
    ? { kind: "loaded", value: result.value }
    : { kind: "unavailable", cause: result.reason }; // the standard library declares reason as any
}

async function loadBestEffort(userId: string) {
  const results = await Promise.allSettled([
    fetchUser(userId),
    fetchOrders(userId),
  ]);
  // results: [PromiseSettledResult<User>, PromiseSettledResult<Order[]>]

  const [userResult, ordersResult] = results;
  return { user: loaded(userResult), orders: loaded(ordersResult) }; // Loaded<User>, Loaded<Order[]>
}

// The deadline signals cancellation. The owner returns after its task settles.
// The task can still succeed after the deadline, so the timeout error keeps its late outcome.
class TimeoutError<T> extends Error {
  constructor(ms: number, readonly late: PromiseSettledResult<T>) { super("Timed out after " + ms + "ms"); }
}

async function withTimeout<T>(start: (signal: AbortSignal) => Promise<T>, ms: number): Promise<T> {
  const owner = new AbortController();
  const task = Promise.resolve().then(() => start(owner.signal));
  const expired = Symbol("expired");
  let timer: number | undefined;
  const deadline = new Promise<typeof expired>(resolve => {
    timer = setTimeout(() => {
      resolve(expired);
      owner.abort(Error("Timed out after " + ms + "ms"));
    }, ms);
  });
  try {
    const first = await Promise.race([task, deadline]);
    if (first !== expired) return first;
    const [late] = await Promise.allSettled([task]);
    throw new TimeoutError(ms, late);
  } finally {
    if (timer !== undefined) clearTimeout(timer);
  }
}
// A task that ignores cancellation can delay the owner's return.

// --- Promise.any ---
// Resolves with the first fulfillment; rejects with AggregateError only if ALL reject.
// Return type is the union of all input value types:
async function firstAvailable(userId: string): Promise<User | Order[]> {
  return Promise.any([fetchUser(userId), fetchOrders(userId)]);
  // Promise<User | Order[]> — whichever resolves first
}

// --- Sequential vs parallel: a common type-safe pitfall ---
// These two snippets are type-identical but have very different performance:

// SEQUENTIAL — each await blocks before starting the next:
async function sequential(userId: string) {
  const user   = await fetchUser(userId);   // starts, waits
  const orders = await fetchOrders(userId); // starts after user resolves
  return { user, orders };
}

// PARALLEL — both start immediately; total time ≈ max(t_user, t_orders).
// If one fails, Promise.all does not stop the other. To cancel and join it, use runPair below.
async function parallel(userId: string) {
  const [user, orders] = await Promise.all([
    fetchUser(userId),
    fetchOrders(userId),
  ]);
  return { user, orders };
}
// TypeScript cannot warn about the sequential case — it is a semantic choice,
// not a type error. The discipline is yours; the types are the same either way.
```

### Own two tasks until both settle

`Promise.all` rejects when one input rejects. Its sibling can still be running. This owner asks the sibling to stop and waits for its cleanup before it propagates the first failure. If the sibling also fails, the owner reports both errors in an `AggregateError`. Each task must cooperate with the signal.

```typescript,run
export {};
declare class AbortSignal {
  readonly aborted: boolean;
  addEventListener(type: "abort", handler: () => void, options: { once: boolean }): void;
}
declare class AbortController { readonly signal: AbortSignal; abort(reason?: unknown): void; }
type Task<T> = (signal: AbortSignal) => Promise<T>;

async function runPair<A, B>(first: Task<A>, second: Task<B>): Promise<[A, B]> {
  const owner = new AbortController();
  const tasks = [
    Promise.resolve().then(() => first(owner.signal)),
    Promise.resolve().then(() => second(owner.signal)),
  ] as const;
  try {
    return await Promise.all(tasks);
  } catch (cause) {
    owner.abort(cause);
    const settled = await Promise.allSettled(tasks);
    const late: unknown[] = settled.flatMap(s => s.status === "rejected" && s.reason !== cause ? [s.reason] : []);
    if (late.length > 0) throw new AggregateError([cause, ...late], "both tasks failed");
    throw cause;
  }
}

// Use two gates to allow cancellation now and cleanup later.
function gate() {
  let open!: () => void;
  const promise = new Promise<void>(resolve => { open = resolve; });
  return { promise, open };
}
const stopped = gate();
const allowCleanup = gate();
const failure = Error("first task failed");
let cleaned = false;
const outcome = runPair(
  async () => { throw failure; },
  async signal => {
    if (!signal.aborted) {
      await new Promise<void>(done => signal.addEventListener("abort", done, { once: true }));
    }
    stopped.open();
    await allowCleanup.promise;
    cleaned = true;
  },
).then(
  () => { throw Error("expected failure"); },
  cause => { if (!cleaned) throw Error("owner returned before cleanup"); return cause; },
);
await stopped.promise;
allowCleanup.open();
if (await outcome !== failure) throw Error("lost the original failure");
const pair = await runPair(async () => 1, async () => "two");
if (pair[0] !== 1 || pair[1] !== "two") throw Error("wrong result order");
const cleanupFailure = Error("cleanup failed");
const both = await runPair(async () => { throw failure; }, async () => { throw cleanupFailure; })
  .then(() => undefined, (cause: unknown) => cause);
if (!(both instanceof AggregateError) || !both.errors.includes(failure) || !both.errors.includes(cleanupFailure))
  throw Error("lost a late error");
```

### Pattern G — Typed async generators and `AsyncIterable<T>`

`async function*` returns `AsyncGenerator<T, R, N>`. The first type parameter is the yielded element type — `for await...of` iterates with full inference. Async iterables are the right model for paginated APIs, streaming reads, or any sequence that arrives over time.

The second type parameter is the return value. This generator returns how the pages ended: done, at the page limit, or at a repeated cursor. A `for await` loop discards the return value, so a consumer that must handle the limit reads it with `next()`.

```typescript
import { z } from "zod";
// DOM is not in scope here (lib ES2022); stub the browser fetch + AbortSignal:
interface AbortSignal { readonly aborted: boolean }
declare function fetch(input: string, init?: { signal?: AbortSignal }): Promise<{
  ok: boolean;
  status: number;
  json(): Promise<unknown>;
}>;

type Page<T> = { items: T[]; nextCursor: string | null };
const post = z.object({ id: z.string(), title: z.string(), body: z.string() });
const postPage = z.object({ items: z.array(post), nextCursor: z.string().nullable() });
type Post = z.output<typeof post>;

type PagesEnd =
  | { kind: "done" }
  | { kind: "limitReached"; pages: number }
  | { kind: "repeatedCursor"; cursor: string };

// Async generator: yields Post, returns PagesEnd, receives nothing via next()
async function* paginatePosts(
  endpoint: string,
  signal:   AbortSignal,
  maxPages = 100,
): AsyncGenerator<Post, PagesEnd, undefined> {
  const seen = new Set<string>();
  let cursor: string | null = null;

  for (let pages = 1; pages <= maxPages; pages++) {
    const url = cursor ? `${endpoint}?cursor=${cursor}` : endpoint;
    const res = await fetch(url, { signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const page: Page<Post> = postPage.parse(await res.json());
    yield* page.items;          // yields each Post individually
    cursor = page.nextCursor;
    if (cursor === null) return { kind: "done" };
    if (seen.has(cursor)) return { kind: "repeatedCursor", cursor }; // the server sent this cursor before
    seen.add(cursor);
  }
  return { kind: "limitReached", pages: maxPages };
}

// Consumer — step.value is inferred as Post, and then as PagesEnd at the end:
async function printAllPosts(signal: AbortSignal): Promise<PagesEnd> {
  const posts = paginatePosts("/api/posts", signal);
  for (let step = await posts.next(); ; step = await posts.next()) {
    if (step.done) return step.value;
    console.log(`[${step.value.id}] ${step.value.title}`);
  }
}

// Typed transformation utilities work with any AsyncIterable<T>:
async function* take<T>(
  source: AsyncIterable<T>,
  n:      number,
): AsyncGenerator<T, void, undefined> {
  let count = 0;
  for await (const item of source) {
    if (count++ >= n) break;
    yield item;
  }
}

async function* map<T, U>(
  source:    AsyncIterable<T>,
  transform: (item: T) => U | Promise<U>,
): AsyncGenerator<U, void, undefined> {
  for await (const item of source) {
    yield await transform(item);
  }
}

// Compose: take the first 5 posts, map to their titles:
async function firstFiveTitles(signal: AbortSignal): Promise<string[]> {
  const titles: string[] = [];
  const posts = take(paginatePosts("/api/posts", signal), 5);
  for await (const title of map(posts, (p) => p.title)) {
    titles.push(title); // title: string — inferred through the chain
  }
  return titles;
}

// Functions that accept any async sequence use AsyncIterable<T>:
async function collect<T>(source: AsyncIterable<T>): Promise<T[]> {
  const items: T[] = [];
  for await (const item of source) items.push(item);
  return items;
}
// Works with paginatePosts, ReadableStream, or any other AsyncIterable<T>.
// It discards the return value, so it does not report the PagesEnd of paginatePosts.
```

## JavaScript / pre-TypeScript Comparison

| Technique | JavaScript | TypeScript |
|---|---|---|
| Async return contract | `async function fetchUser(id)` — resolved type is `any`; callers learn the shape by convention or docs | `async function fetchUser(id: string): Promise<User>` — resolved type is checked at every call site |
| Forgot to await | `promise.name` silently reads `undefined` on the Promise object | `promise.name` — compile error: property does not exist on `Promise<User>` |
| Error handling | `try/catch (e)` — `e` is `any`; error shape is undocumented and unchecked | `Promise<Result<T, E>>` or `TaskEither<E, A>` — error type is explicit and exhaustively checkable |
| Derived async types | Manually write out the resolved type wherever needed — drifts when the function changes | `Awaited<ReturnType<typeof fn>>` — single source of truth; updates automatically |
| Cancellation | Pass a flag or callback by convention; no type enforcement | `signal: AbortSignal` parameter — callers who omit it get a compile error |
| Concurrency combinators | `Promise.all`, `Promise.allSettled` etc. return untyped arrays; callers must cast | Each combinator has a precise generic signature; tuple positions, settled statuses, and union types are all inferred |
| Streaming sequences | Async generators yield `any`; consumers have no contract on the element type | `AsyncGenerator<T, R, N>` / `AsyncIterable<T>` — element type, return type, and `next()` argument are all checked |

## When to Use Which Feature

**`Promise<T>` with explicit return types** (Pattern A) is the right default. It is built into the language, costs nothing at runtime, and gives callers and linters full visibility into the resolved shape. Always annotate return types on `async` functions — do not let them widen to `Promise<any>`.

**`Awaited<ReturnType<typeof fn>>`** (Pattern B) eliminates type duplication in wrappers, caches, test helpers, and HOF utilities. Use it any time you derive a type from an existing async function rather than repeating the annotation.

**fp-ts `TaskEither<E, A>`** (Pattern C) pays off when you chain three or more async operations each of which can fail with a specific typed error. The `pipe` + `TE.chain` pattern eliminates nested `try/catch` blocks and keeps the error union growing automatically. Adopt it only if the team is comfortable with functional style and the codebase already uses fp-ts.

**`AbortSignal` parameters** (Pattern D) make cancellation an explicit, typed contract. Add them to any long-running or user-cancellable operation — HTTP calls, streaming reads, polling loops. Compose controllers with `AbortSignal.any()` (TypeScript 5.3+) for multi-source cancellation.

**Parse, don't validate async parsers** (Pattern E) apply at any async boundary that ingests external data — API responses, webhook payloads, file reads. Combining Zod (or io-ts) with a typed `Result` return exposes the error path to a caller that inspects the result.

**Typed concurrency combinators** (Pattern F) are the right choice whenever you fan out to multiple async operations. Prefer `Promise.all` when all operations must succeed; switch to `Promise.allSettled` when partial failure is acceptable and callers need to inspect each result individually. For a timeout, cancel the work and clear the timer as in Pattern F. `Promise.any` returns the first fulfillment. Note that TypeScript cannot detect sequential `await` chains that should be parallelised — that discipline rests with the author.

**Async generators and `AsyncIterable<T>`** (Pattern G) model any sequence that arrives over time: paginated APIs, file streams, WebSocket messages, server-sent events. Write transformation utilities (`take`, `map`, `filter`) against `AsyncIterable<T>` so they compose with any source. Pass `AbortSignal` into generators for cooperative cancellation — the generator checks the signal on each iteration boundary.

## When to Use

| Scenario | Technique |
|---|---|
| Single async operation with known output shape | `Promise<T>` with explicit return type |
| Deriving resolved type from an existing async function | `Awaited<ReturnType<typeof fn>>` |
| Chaining 3+ async ops with distinct typed errors | `TaskEither<E, A>` with `pipe` |
| Long-running or user-cancellable operations | `AbortSignal` parameter |
| Parsing external data (APIs, webhooks, files) | `Promise<Result<T, E>>` return (parse, don't validate) |
| Fanning out independent async ops | `Promise.all` (all-or-nothing) or `Promise.allSettled` (best-effort) |
| Timeout with cleanup | Race the work against a deadline, cancel the owned task, and wait for cleanup |
| First-success behavior with fallbacks | `Promise.any` with multiple sources |
| Paginated/streaming sequences | `AsyncGenerator<T, R, N>` and `AsyncIterable<T>` |

### Concrete thresholds

- **3+ async steps with distinct error types** → `TaskEither` (nested `try/catch` becomes verbose and untyped).
- **2+ independent async ops** → `Promise.all` (sequential `await` adds linear latency). If a failure must cancel and join the other tasks, use `runPair`.
- **Pagination or streaming** → async generators (no need to buffer full response in memory).
- **Human-facing timeouts** → `AbortSignal` + `Promise.race` (graceful cancellation vs silent error).

## When NOT to Use

| Technique | Avoid when |
|---|---|
| `TaskEither<E, A>` | Single async step; team unfamiliar with fp-ts; no need for error chaining |
| `Promise.allSettled` | All operations must succeed (prefer `Promise.all` for clarity and brevity) |
| `Promise.any` | All sources share the same failure mode (no redundancy benefit) |
| Async generators | Small, known-size datasets (array return is simpler and more composable) |
| `AbortSignal` parameter | Sync helper functions or trivial ops (< 10ms, no user impact) |
| `Result<T, E>` return | Internal functions where throwing is caught and logged at a known boundary |

### Concrete counterexamples

```typescript
import { z } from "zod";
// DOM is not in scope here (lib ES2022); stub the browser fetch + helpers:
declare function fetch(input: string): Promise<{ json(): Promise<unknown> }>;
type User  = { id: string; name: string };
type Order = { id: string; total: number };
const post = z.object({ id: z.string(), title: z.string() });
type Post  = z.output<typeof post>;
declare function fetchUser(id: string):   Promise<User>;
declare function fetchOrders(id: string): Promise<Order[]>;

// NOT TaskEither: single step is fine with native Promise
async function getUserId(id: string): Promise<string> {
  return (await fetchUser(id)).id;
}

// NOT allSettled: all-or-nothing is clearer
async function loadProfile(userId: string) {
  const [user, orders] = await Promise.all([
    fetchUser(userId),
    fetchOrders(userId),
  ]);
  return { user, orders };
}

// NOT async generator: array is simpler for known sizes
async function fetchTop3Posts(): Promise<Post[]> {
  const r = await fetch("/api/posts?limit=3");
  return z.array(post).parse(await r.json());
}
```

## Antipatterns When Using This Technique

### A1 — Sequential `await` instead of parallel `Promise.all`

```typescript
declare function fetchUser(id: string):   Promise<{ id: string }>;
declare function fetchOrders(id: string): Promise<{ id: string }[]>;
declare function fetchTags(id: string):   Promise<string[]>;

// Antipattern: linear latency, type-safe but slow
async function getUserData(userId: string) {
  const user   = await fetchUser(userId);
  const orders = await fetchOrders(userId);
  const tags   = await fetchTags(userId);
  return { user, orders, tags };
}
```

```typescript
declare function fetchUser(id: string):   Promise<{ id: string }>;
declare function fetchOrders(id: string): Promise<{ id: string }[]>;
declare function fetchTags(id: string):   Promise<string[]>;

// Fix: parallel execution
async function getUserData(userId: string) {
  const [user, orders, tags] = await Promise.all([
    fetchUser(userId),
    fetchOrders(userId),
    fetchTags(userId),
  ]);
  return { user, orders, tags };
}
// Latency: max(t_user, t_orders, t_tags) vs sum of all
```

### A2 — `Promise.all` when partial failure is acceptable

```typescript
declare function fetchUser(id: string): Promise<{ id: string }>;
declare function fetchWidgetA(): Promise<{ a: number }>;
declare function fetchWidgetB(): Promise<{ b: number }>;

// One rejection prevents the aggregate from returning the other results. Siblings keep running.
async function loadDashboard(userId: string) {
  const [user, widgetA, widgetB] = await Promise.all([
    fetchUser(userId),
    fetchWidgetA(),
    fetchWidgetB(),
  ]);
  // If widgetA fails, user and widgetB are lost
}
```

```typescript
declare function fetchUser(id: string): Promise<{ id: string }>;
declare function fetchWidgetA(): Promise<{ a: number }>;
declare function fetchWidgetB(): Promise<{ b: number }>;

// Fix: allSettled for best-effort loading. Each failure keeps its cause.
type Loaded<T> = { kind: "loaded"; value: T } | { kind: "unavailable"; cause: unknown };
function loaded<T>(result: PromiseSettledResult<T>): Loaded<T> {
  return result.status === "fulfilled"
    ? { kind: "loaded", value: result.value }
    : { kind: "unavailable", cause: result.reason };
}

async function loadDashboard(userId: string) {
  const [userR, widgetAR, widgetBR] = await Promise.allSettled([
    fetchUser(userId),
    fetchWidgetA(),
    fetchWidgetB(),
  ]);

  return {
    user:    loaded(userR),
    widgetA: loaded(widgetAR),
    widgetB: loaded(widgetBR),
  };
}
```

### A3 — Throwing inside `TaskEither` without proper error mapping

```typescript
import * as TE from "fp-ts/TaskEither";
// DOM is not in scope here (lib ES2022); stub the browser fetch:
declare function fetch(input: string): Promise<{ ok: boolean; status: number; json(): Promise<any> }>;
type NetworkError = { tag: "NetworkError"; status: number };
type User = { id: string; name: string };

// Antipattern: error type is `unknown`, breaks exhaustiveness
function fetchUser(id: string): TE.TaskEither<NetworkError, User> {
  return TE.tryCatch(
    async () => {
      const res = await fetch(`/api/users/${id}`);
      if (!res.ok) throw new Error("Failed"); // Error, not NetworkError
      return res.json();
    },
    (e) => e as NetworkError, // unsafe cast
  );
}
```

```typescript
import * as TE from "fp-ts/TaskEither";
import { z } from "zod";
declare function fetch(input: string): Promise<{ ok: boolean; status: number; json(): Promise<unknown> }>;
const user = z.object({ id: z.string(), name: z.string() });
type LoadError = { tag: "LoadError"; message: string };

function fetchUser(id: string): TE.TaskEither<LoadError, z.output<typeof user>> {
  return TE.tryCatch(
    async () => {
      const res = await fetch("/api/users/" + id);
      if (!res.ok) throw Error("HTTP " + res.status);
      return user.parse(await res.json());
    },
    cause => ({ tag: "LoadError", message: String(cause) }),
  );
}
```

### A4 — Memory leak with uncanceled `AbortSignal`

```typescript
// DOM/timer globals are not in scope here (lib ES2022); stub what we use:
interface AbortSignal { readonly aborted: boolean }
declare class AbortController { readonly signal: AbortSignal; abort(): void }
declare function fetch(input: string, init?: { signal?: AbortSignal }): Promise<{ json(): Promise<any> }>;
type SearchResult = { id: string; score: number };

// Antipattern: signal created but never aborted
async function search(query: string): Promise<SearchResult[]> {
  const controller = new AbortController();
  const res = await fetch(`/api/search?q=${query}`, { signal: controller.signal });
  // No way to cancel; controller forgotten -> leak if operation interrupted
  return res.json();
}
```

```typescript
import { z } from "zod";
// DOM/timer globals are not in scope here (lib ES2022); stub what we use:
interface AbortSignal { readonly aborted: boolean }
declare class AbortController { readonly signal: AbortSignal; abort(): void }
declare function fetch(input: string, init?: { signal?: AbortSignal }): Promise<{ json(): Promise<unknown> }>;
declare function setTimeout(handler: () => void, ms: number): number;
declare function clearTimeout(id: number): void;
const searchResult = z.object({ id: z.string(), score: z.number() });
type SearchResult = z.output<typeof searchResult>;

// Fix: wire cancellation to user action or timeout
async function search(query: string): Promise<SearchResult[]> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const res = await fetch(`/api/search?q=${query}`, { signal: controller.signal });
    return z.array(searchResult).parse(await res.json());
  } finally {
    clearTimeout(timeout);
  }
}
```

### A5 — Nested async generators without `yield*`

```typescript
type Page<T> = { items: T[]; nextCursor: string | null };
type Post    = { id: string; title: string };
declare function fetchPage(n: number): Promise<Page<Post>>;

// Antipattern: yields arrays instead of individual items
// (element type is Post[], not Post — the wrong granularity leaks into the type)
async function* badGenerator(): AsyncGenerator<Post[], void> {
  const page1 = await fetchPage(1);
  const page2 = await fetchPage(2);
  yield page1.items; // yields an array
  yield page2.items; // yields an array
}

// Fix: use yield* to flatten
async function* goodGenerator(): AsyncGenerator<Post, void> {
  const page1 = await fetchPage(1);
  const page2 = await fetchPage(2);
  yield* page1.items; // yields each Post
  yield* page2.items; // yields each Post
}
```

## Antipatterns With Other Techniques (Where This Technique Helps)

### B1 — Callback pyramids (pre-async/await)

```typescript
// Callback-style APIs carry no type information — params below are all `any`:
declare const id: string;
declare function getUser(id: any, cb: (err: any, user: any) => void): void;
declare function getOrders(id: any, cb: (err: any, orders: any) => void): void;
declare function getTags(id: any, cb: (err: any, tags: any) => void): void;
declare function handleError(err: any): void;
declare function render(data: any): void;
declare function fetchUser(id: string):   Promise<{ id: string }>;
declare function fetchOrders(id: string): Promise<{ id: string }[]>;
declare function fetchTags(id: string):   Promise<string[]>;

// Callback hell: error-prone, no type tracking
getUser(id, (err, user) => {
  if (err) return handleError(err);
  getOrders(user.id, (err, orders) => {
    if (err) return handleError(err);
    getTags(user.id, (err, tags) => {
      if (err) return handleError(err);
      render({ user, orders, tags });
    });
  });
});

// Async/await with Promise.all: flat, typed, parallel
async function loadData(id: string) {
  const user = await fetchUser(id);
  const [orders, tags] = await Promise.all([
    fetchOrders(user.id),
    fetchTags(user.id),
  ]);
  render({ user, orders, tags });
}
```

### B2 — Dropping information in a catch block

```typescript
// DOM is not in scope here (lib ES2022); stub the browser fetch:
declare function fetch(input: string): Promise<{ ok: boolean; status: number; json(): Promise<any> }>;
type User = { id: string; name: string };

// Replacing the caught value loses the original cause.
async function fetchUser(id: string): Promise<User> {
  try {
    const res = await fetch(`/api/users/${id}`);
    return res.json();
  } catch (e) {
    console.error(e); // e is unknown under --strict
    throw new Error("Failed"); // loses original error details
  }
}
```

```typescript
import { z } from "zod";
declare function fetch(input: string): Promise<{ ok: boolean; status: number; json(): Promise<unknown> }>;
const user = z.object({ id: z.string(), name: z.string() });
type Result<T> = { ok: true; value: T } | { ok: false; message: string };

async function fetchUser(id: string): Promise<Result<z.output<typeof user>>> {
  try {
    const res = await fetch("/api/users/" + id);
    if (!res.ok) return { ok: false, message: "HTTP " + res.status };
    return { ok: true, value: user.parse(await res.json()) };
  } catch (cause) {
    return { ok: false, message: String(cause) };
  }
}

async function main() {
  const r = await fetchUser("u1");
  if (r.ok) console.log(r.value.name);
  else console.error(r.message);
}
```

### B3 — Manual polling without cancellation

```typescript
// DOM/timer globals are not in scope here (lib ES2022); stub what we use:
declare function setTimeout(handler: (...args: any[]) => void, ms: number): number;
declare function fetch(input: string): Promise<{ json(): Promise<any> }>;
type JobResult = { id: string; output: string };

// Polling with hardcoded sleep: can't cancel, memory leak
async function pollForCompletion(jobId: string): Promise<JobResult> {
  let attempts = 0;
  while (attempts < 50) {
    await new Promise(r => setTimeout(r, 1000));
    const res = await fetch(`/api/jobs/${jobId}`);
    const job = await res.json();
    if (job.status === "complete") return job.result;
    attempts++;
  }
  throw new Error("Job timed out");
}
```

```typescript
import { z } from "zod";
// DOM/timer globals are not in scope here (lib ES2022); stub what we use:
interface AbortSignal { readonly aborted: boolean; throwIfAborted(): void }
declare class AbortController { readonly signal: AbortSignal; abort(): void }
declare function setTimeout(handler: (...args: any[]) => void, ms: number): number;
declare function clearTimeout(id: number): void;
declare function fetch(input: string, init?: { signal?: AbortSignal }): Promise<{ json(): Promise<unknown> }>;
const jobResult = z.object({ id: z.string(), output: z.string() });
const status = z.discriminatedUnion("status", [
  z.object({ status: z.literal("pending") }), z.object({ status: z.literal("failed") }),
  z.object({ status: z.literal("complete"), result: jobResult }),
]);
type JobResult = z.output<typeof jobResult>;
type PollResult = { kind: "complete"; result: JobResult } | { kind: "limitReached"; attempts: number };

// Polling with AbortSignal and an attempt limit: cancellable, bounded, clean shutdown
async function pollForCompletion(
  jobId:  string,
  signal: AbortSignal,
  maxAttempts = 50,
): Promise<PollResult> {
  const interval = 1000;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    signal.throwIfAborted(); // check cancellation
    await new Promise(r => setTimeout(r, interval));
    const res = await fetch(`/api/jobs/${jobId}`, { signal });
    const job = status.parse(await res.json());
    if (job.status === "complete") return { kind: "complete", result: job.result };
    if (job.status === "failed") throw new Error("Job failed");
  }
  return { kind: "limitReached", attempts: maxAttempts }; // the caller must handle this result
}

// Caller cancels on timeout
async function runJob(id: string) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  try {
    return await pollForCompletion(id, controller.signal);
  } finally {
    clearTimeout(timer);
  }
}
```

### B4 — Event emission without backpressure

```typescript
type Item = { id: string; payload: string };
declare const largeBatch: Item[];
declare function processSlowly(item: Item): Promise<void>;

// Event emitter: unbounded buffer, no flow control
class EventEmitterProcessor {
  on(event: string, cb: (data: any) => void) { /* ... */ }
  handle(item: Item) { /* ... */ }
  process(data: Item[]) {
    data.forEach(item => {
      this.on('item', (item) => this.handle(item)); // fires synchronously
    });
  }
}

// Async generator: natural backpressure via iteration
async function* processItems(items: Item[]): AsyncGenerator<Item, void> {
  for (const item of items) {
    yield item; // consumer controls pace
  }
}

async function consume() {
  for await (const item of processItems(largeBatch)) {
    await processSlowly(item); // consumer pace determines throughput
  }
}
```
