# Functor, Applicative, and Monad

> **Since:** fp-ts library (not native TypeScript); built-in analogues — `Array.map` ES5, `Promise` ES2015, `Array.flatMap` ES2019

> **Note:** TypeScript has no native higher-kinded types or type-class dispatch. The full abstraction hierarchy requires fp-ts or Effect. However, TypeScript's built-in types encode these patterns without naming them explicitly.

## What It Is

**Functor**, **Applicative**, and **Monad** form a hierarchy of abstractions for working with values in a computational context (`F<A>`).

- A **Functor** provides `map`: transform the value inside a context without changing the context's shape.
- An **Applicative** extends Functor with `pure` (lift a plain value into the context) and `ap` (apply a function inside a context to a value inside a context). Crucially, Applicative allows *independent* computations — it can accumulate errors rather than short-circuiting.
- A **Monad** extends Applicative with `flatMap` / `chain`: sequence computations where each step depends on the previous result, short-circuiting on failure.

TypeScript cannot directly express higher-kinded types (HKT) — you cannot write `Functor<F>` where `F` is itself a type constructor. The **fp-ts** library works around this with URI-based defunctionalisation (`URIS` + a `URItoKind` registry + `Kind<F, A>`); the newer **Effect** library uses a different encoding based on type lambdas (`TypeLambda`). This machinery is mostly invisible to end users: you work with concrete types like `Option<A>`, `Either<E, A>`, `Task<A>`, and `TaskEither<E, A>`, and compose them with `pipe` and combinators like `map`, `chain`, `ap`, and `fold`.

Built-in TypeScript types already encode these patterns without naming them:
- `Array.prototype.map` / `Array.prototype.flatMap` — Functor and Monad over sequences
- `Promise.prototype.then` — Monad over async computations (`then` is both `map` and `flatMap`)
- Optional chaining (`?.`) — approximates `Option.map` / `Option.flatMap` inline

## What Constraint It Lets You Express

**~Achievable — via fp-ts or Effect, compose effectful computations (optional values, typed errors, async) in a type-safe, chainable pipeline; the compiler tracks the error channel and the success channel separately throughout the composition.**

- `map` transforms the success value while leaving the error channel untouched; the error type is preserved exactly.
- `chain` (flatMap) sequences computations that may themselves fail. Note fp-ts's `chain` is invariant in the error channel — both steps must share one error type. Use the widening variant `chainW` when you want the union of two different error types.
- `ap` combines independent computations; with `Validated`/`These`, errors accumulate rather than short-circuiting.
- `fold` / `match` forces handling of both the success and failure cases before extracting a plain value.
- The compiler rejects using a raw `A` where `Option<A>` is expected, preventing accidental null-like access.

## Beginner Mental Model

Think of `F<A>` as a **container or context**: `Option<A>` is a box that might be empty, `Either<E, A>` is a box holding either a value or an error, `Task<A>` is a box containing a deferred async computation.

- **Functor (`map`)**: transform the value inside without opening the box manually — if the box is empty/failed, `map` is a no-op.
- **Applicative (`ap`, `pure`)**: combine multiple *independent* boxes — run both sides, collect both errors.
- **Monad (`chain`/`flatMap`)**: chain steps where each step *depends on* the previous result — any failure short-circuits the rest.

`pipe` from fp-ts is the syntactic glue: it applies a sequence of transformations left-to-right, replacing nested function calls with a flat, readable chain.

Coming from `async/await`: `await` is essentially `flatMap` for Promises. `then` on a Promise is `map` when you return a plain value, and `flatMap` when you return another Promise. `async/await` is TypeScript's built-in do-notation for the Promise monad.

## Minimal Snippet

```typescript
import * as O from "fp-ts/Option";
import * as E from "fp-ts/Either";
import * as TE from "fp-ts/TaskEither";
import { pipe } from "fp-ts/function";

// (ambient fetch — the snippet compiles with lib ES2022, which omits DOM)
declare function fetch(url: string): Promise<{ text(): Promise<string> }>;

// --- Option: safe nullable alternative ---
const maybeUser: O.Option<string> = O.some("Alice");
const missing:   O.Option<string> = O.none;

const greeting = pipe(
  maybeUser,
  O.map(name => `Hello, ${name}`),            // Functor: transforms the value if present
  O.getOrElse(() => "Hello, stranger"),        // extract with fallback
);
// greeting: string

const noGreeting = pipe(
  missing,
  O.map(name => `Hello, ${name}`),            // map is a no-op on none
  O.getOrElse(() => "Hello, stranger"),        // fallback fires
);
// noGreeting: "Hello, stranger"

// --- Either: typed error channel ---
type ParseError = { kind: "ParseError"; message: string };

function parseIntSafe(s: string): E.Either<ParseError, number> {
  const n = Number(s);
  return isNaN(n)
    ? E.left({ kind: "ParseError", message: `"${s}" is not a number` })
    : E.right(n);
}

const doubled = pipe(
  parseIntSafe("21"),
  E.map(n => n * 2),             // Functor: transforms success value
  E.mapLeft(err => err.message), // Functor over the error channel
);
// doubled: Either<string, number>

// --- TaskEither: async with typed errors ---
type HttpError = { status: number; body: string };

function fetchData(url: string): TE.TaskEither<HttpError, string> {
  return TE.tryCatch(
    () => fetch(url).then(r => r.text()),
    (e): HttpError => ({ status: 500, body: String(e) }),
  );
}

const program = pipe(
  fetchData("https://api.example.com/data"),
  TE.map(text => text.trim()),
  TE.mapLeft(err => `HTTP ${err.status}: ${err.body}`),
  TE.fold(
    errMsg => async () => { console.error(errMsg); return ""; },
    data   => async () => { console.log(data); return data; },
  ),
);
// program: Task<string>  — error channel fully handled, result is plain async
```

## Interaction with Other Features

| Feature | How it composes |
|---|---|
| **Effect Tracking** [-> T12](T12-effect-tracking.md) | fp-ts `TaskEither` and Effect's `Effect<A, E, R>` type track effects (async, error) in the type; a `Task<A>` is a thunk (`() => Promise<A>`), so it cannot be used as a plain `A` — you must invoke it *and* await the resulting promise (`await t()`; `await t` just yields the function). |
| **Callable Typing** [-> T22](T22-callable-typing.md) | `pipe` and combinators like `map`, `chain` are higher-order functions; their types rely on precise callable typing and generic inference to compose correctly without losing type information. |
| **Variance & Subtyping** [-> T08](T08-variance-subtyping.md) | The error channel `E` in `Either<E, A>` is covariant; TypeScript's structural subtyping means `Either<NetworkError, A>` is assignable to `Either<AppError, A>` when `NetworkError extends AppError`. |
| **Generics & Bounds** [-> T04](T04-generics-bounds.md) | You cannot write `map<F, A, B>(fa: F<A>, …)` directly, because `F<A>` is not valid syntax. fp-ts recovers this via defunctionalisation: `<F extends URIS>(F: Functor1<F>) => <A, B>(fa: Kind<F, A>, f: (a: A) => B): Kind<F, B>` genuinely works for any registered functor. |
| **Null Safety** [-> T13](T13-null-safety.md) | `Option<A>` is a type-safe alternative to `T \| null \| undefined`; optional chaining (`?.`) is the inline equivalent of `Option.flatMap` but doesn't compose as cleanly. |

## Gotchas and Limitations

1. **No native HKT support** — fp-ts's URI encoding does let you write code generic over any functor/monad, but with three costs: `F` must be a URI registered in `URItoKind`, so third-party or ad-hoc type constructors need registration; there is no implicit resolution, so you pass the `Functor1<F>`/`Monad1<F>` dictionary by hand at every call; and each arity needs its own family (`Kind`/`Kind2`, `URIS`/`URIS2`).

2. **Applicative vs Monad** — `Applicative` allows independent computations that can be parallelized or accumulate errors; `Monad` implies sequencing that short-circuits. Using `chain`/`flatMap` when `ap` suffices over-constrains your code. Note `E.bind` is defined in terms of `chain` and short-circuits like it; error accumulation comes from the validation applicative, `E.getApplicativeValidation(semigroup)`. (`fp-ts/These` is the analogue of cats' `Ior` — it can carry a value *and* errors — not of `Validated`.)

3. **No automatic Applicative error accumulation** — `chain` short-circuits on the first `left`, and so does the default `E.Applicative`: `sequenceS(E.Applicative)` still stops at the first error. Accumulation requires the validation applicative explicitly — `sequenceS(E.getApplicativeValidation(S))` or `apS` applied to it, where `S` is a semigroup for the error type.

4. **Learning curve** — the `pipe`-centric style and the sheer number of combinators (`chainFirst`, `apSecond`, `sequenceArray`, …) has a steep learning curve for developers coming from imperative TypeScript.

5. **Bundle size** — fp-ts is tree-shakeable but large projects importing many modules will see non-trivial bundle additions; the Effect library is even larger.

6. **Interop with `async`/`await`** — `Task<A>` is a thunk `() => Promise<A>`; mixing `async`/`await` style with fp-ts pipelines is awkward and requires careful discipline to avoid leaking `Promise` without the error channel.

7. **Error union growth** — sequencing many `TaskEither` computations with different error types can produce deeply nested or wide error unions; `mapLeft` is needed frequently to normalise them.

8. **Law compliance is not enforced by the compiler** — nothing prevents writing an `Option`-like type whose `map` violates the identity law. fp-ts provides `fp-ts-laws` for testing law compliance, but it is opt-in.

9. **Effect (effect-ts) vs fp-ts** — Effect offers a richer type (`Effect<A, E, R>`: success, error, then the context/dependency layer `R`) and better ergonomics but is a larger commitment; fp-ts is smaller and more established. Watch the parameter order — Effect 3.x puts the success type first, the reverse of the older `Effect<R, E, A>` convention.

## `pipe` + `chain` as Do-Notation

Scala's for-comprehensions and Lean's `do`-notation both desugar to `flatMap`/`bind`. TypeScript has no such syntax for arbitrary monads, but two patterns serve as equivalents:

**1. `async/await` — built-in do-notation for Promise**

```typescript
type Order = { total: number };
type Payment = { id: string };
type Receipt = { ref: string };
declare function findOrder(id: string): Promise<Order>;
declare function chargeCard(amount: number): Promise<Payment>;
declare function generateReceipt(order: Order, payment: Payment): Promise<Receipt>;

// This async/await block:
async function processOrder(orderId: string): Promise<Receipt> {
  const order   = await findOrder(orderId);   // flatMap
  const payment = await chargeCard(order.total); // flatMap
  const receipt = await generateReceipt(order, payment); // map
  return receipt;
}

// Is equivalent to:
function processOrderChained(orderId: string): Promise<Receipt> {
  return findOrder(orderId)
    .then(order => chargeCard(order.total)
      .then(payment => generateReceipt(order, payment)));
}
```

`async`/`await` is TypeScript's do-notation for the Promise monad. Each `await` is a monadic bind — an unhandled rejection short-circuits the chain, exactly like `None` short-circuits `Option.chain`.

**2. `pipe` + `chain` — explicit do-notation for fp-ts types**

```typescript
import * as TE from "fp-ts/TaskEither";
import { pipe } from "fp-ts/function";

type DbError = { kind: "DbError" };
type User = { id: string; name: string };
type Profile = { bio: string };
type EnrichedProfile = { summary: string };
declare const userId: string;
declare function findUser(id: string): TE.TaskEither<DbError, User>;
declare function fetchProfile(id: string): TE.TaskEither<DbError, Profile>;
declare function enrich(p: Profile): TE.TaskEither<DbError, EnrichedProfile>;

// Monadic pipeline using pipe + chain:
const result = pipe(
  findUser(userId),                         // TE.TaskEither<DbError, User>
  TE.chain(user => fetchProfile(user.id)),  // flatMap: User -> TE<..., Profile>
  TE.chain(profile => enrich(profile)),     // flatMap: Profile -> TE<..., EnrichedProfile>
  TE.map(enriched => enriched.summary),    // map: EnrichedProfile -> string
);

// Equivalent desugaring (what pipe + chain expand to). Note a TaskEither is a
// *thunk* — () => Promise<Either<E, A>> — so there is no .then on it directly;
// you invoke it first, and each step returns another thunk:
// () => findUser(userId)()
//   .then(userResult => userResult._tag === "Left" ? userResult : fetchProfile(userResult.right.id)())
//   .then(profileResult => profileResult._tag === "Left" ? profileResult : enrich(profileResult.right)())
//   ...
```

Unlike `async/await`, `pipe`+`chain` keeps the error channel typed throughout. Use `TE.Do` + `TE.bind` for a style closer to for-comprehensions when results of multiple steps are needed together:

```typescript
import * as TE from "fp-ts/TaskEither";
import { pipe } from "fp-ts/function";

type DbError = { kind: "DbError" };
type User = { id: string; name: string };
type Profile = { bio: string };
declare const userId: string;
declare function findUser(id: string): TE.TaskEither<DbError, User>;
declare function fetchProfile(id: string): TE.TaskEither<DbError, Profile>;

const program = pipe(
  TE.Do,
  TE.bind("user",    () => findUser(userId)),
  TE.bind("profile", ({ user }) => fetchProfile(user.id)),
  TE.map(({ user, profile }) => `${user.name}: ${profile.bio}`),
);
```

## Built-In Functor / Monad Patterns

TypeScript's standard library already encodes these patterns without naming them:

```typescript
// (ambient fetch + sample data — lib ES2022 omits DOM)
declare function fetch(url: string): Promise<{ json(): Promise<{ name: string }> }>;
declare const user: { address?: { city?: string } } | undefined;

// Array as Functor and Monad
const doubled = [1, 2, 3].map(n => n * 2);           // Functor
const flat    = [[1, 2], [3, 4]].flatMap(xs => xs);  // Monad (flatten)
const pairs   = [1, 2].flatMap(a => [10, 20].map(b => a + b)); // [11, 21, 12, 22]

// Promise as Monad (then = map + flatMap)
const result = fetch("/api/data")
  .then(r => r.json())           // flatMap (then flattens Promises automatically)
  .then(data => data.name)      // map (plain value, not a Promise)
  .catch(err => "fallback");    // handles the error channel

// Optional chaining as inline Option.flatMap
const city = user?.address?.city ?? "unknown";
// Equivalent fp-ts:
// pipe(optUser, O.chain(u => u.address), O.chain(a => a.city), O.getOrElse(() => "unknown"))
```

## Example A — Applicative Validation (Error Accumulation)

Unlike `chain` (which short-circuits), Applicative combinators can accumulate multiple errors. fp-ts's `sequenceS` runs independent validations and collects all failures:

```typescript
import * as E from "fp-ts/Either";
import { sequenceS } from "fp-ts/Apply";

type ValidationError = string;
type V<A> = E.Either<ValidationError[], A>;

function validateName(name: string): V<string> {
  return name.length >= 2
    ? E.right(name)
    : E.left([`Name too short: "${name}"`]);
}

function validateAge(age: number): V<number> {
  return age >= 0 && age <= 150
    ? E.right(age)
    : E.left([`Age out of range: ${age}`]);
}

const applicativeValidation = E.getApplicativeValidation({
  concat: (a: ValidationError[], b: ValidationError[]) => [...a, ...b],
});

const result = sequenceS(applicativeValidation)({
  name: validateName(""),    // fails
  age:  validateAge(200),   // also fails
});
// Left(["Name too short: \"\"", "Age out of range: 200"])
// Both errors accumulated — unlike chain, which would stop at the first

const ok = sequenceS(applicativeValidation)({
  name: validateName("Alice"),
  age:  validateAge(30),
});
// Right({ name: "Alice", age: 30 })
```

## Example B — Generic Monadic Pipeline

A function can be made generic over any registered monad by taking its `Monad1<F>` dictionary as a parameter (`<F extends URIS>(M: Monad1<F>) => (fa: Kind<F, A>, …)`). The simpler pattern below stays with one concrete type and injects the *operations* instead — less machinery, and usually enough when only one monad is in play:

```typescript
import * as O from "fp-ts/Option";
import * as E from "fp-ts/Either";
import { pipe } from "fp-ts/function";

// Generic pipeline over Option
function parseAndHalve(
  parse: (s: string) => O.Option<number>,
  halve: (n: number) => O.Option<number>,
) {
  return (input: string): O.Option<number> =>
    pipe(input, parse, O.chain(halve));
}

const parseNat = (s: string): O.Option<number> => {
  const n = parseInt(s, 10);
  return isNaN(n) ? O.none : O.some(n);
};
const halve = (n: number): O.Option<number> =>
  n % 2 === 0 ? O.some(n / 2) : O.none;

const transform = parseAndHalve(parseNat, halve);
console.log(transform("42"));  // Some(21)
console.log(transform("7"));   // None (odd)
console.log(transform("abc")); // None (parse failure)
```

Effect takes a different route: rather than abstracting over type constructors, it *monomorphises* the common cases into one `Effect<A, E, R>` so most code needs only `Effect.flatMap`. It still ships `Option` and `Either` modules with their own `flatMap`, and its own HKT encoding (`TypeLambda`) is separate from fp-ts's URI registry.

## When to Use It

- **Form validation with multiple independent fields** — `Applicative` with `sequenceS` accumulates all errors instead of stopping at the first.
- **Chained async operations with typed errors** — `TaskEither` keeps error types explicit through the pipeline.
- **Optional/nested data access** — `Option` avoids deep `?.` chains that become unreadable.
- **Operations that short-circuit on failure** — `Monad` chains skip downstream work when an earlier step fails.

```typescript
import * as E from "fp-ts/Either";
import { sequenceS } from "fp-ts/Apply";

declare const input: { email: string; password: string; age: number };
declare function validateEmail(s: string): E.Either<string[], string>;
declare function validatePassword(s: string): E.Either<string[], string>;
declare function validateAge(n: number): E.Either<string[], number>;

// ✅ Validation: collect all form errors
const validErrors = E.getApplicativeValidation<string[]>({
  concat: (a, b) => [...a, ...b],
});
const result = sequenceS(validErrors)({
  email: validateEmail(input.email),
  password: validatePassword(input.password),
  age: validateAge(input.age),
});
// Left(["Invalid email", "Password too weak", "Age invalid"])
```

## When Not to Use It

- **Simple null checks** — `user?.name` is clearer than `pipe(user, O.map(u => u.name))` for one-liners.
- **Quick prototypes** — imperative code is faster to write when types aren't critical.
- **Performance-sensitive hot paths** — abstraction adds calls; profile before optimizing.
- **Teams unfamiliar with FP** — steep learning curve can slow development.

```typescript
// ❌ Overkill for simple case
import * as O from "fp-ts/Option";
import { pipe } from "fp-ts/function";

declare const optUser: O.Option<{ address: { city: string } }>;
const city = pipe(optUser, O.map(u => u.address), O.map(a => a.city), O.getOrElse(() => ""));
```

```typescript
// ✅ Simpler:
declare const user: { address?: { city?: string } } | undefined;
const city = user?.address?.city ?? "";
```

## Antipatterns When Using It

### 1. **Using `chain` for independent computations**
`chain` short-circuits; use `ap` or `sequenceS` to run all validations.

```typescript
import * as E from "fp-ts/Either";
import { sequenceS } from "fp-ts/Apply";
import { pipe } from "fp-ts/function";

declare const email: string;
declare const password: string;
declare const phone: string;
declare function validateEmail(s: string): E.Either<string[], string>;
declare function validatePassword(s: string): E.Either<string[], string>;
declare function validatePhone(s: string): E.Either<string[], string>;

// ❌ Stops at first error
pipe(
  validateEmail(email),
  E.chain(() => validatePassword(password)), // skipped if email fails
  E.chain(() => validatePhone(phone)),       // skipped if email/password fails
);

// ✅ Runs all, collects all errors
sequenceS(E.getApplicativeValidation<string[]>({ concat: (a, b) => [...a, ...b] }))({
  email: validateEmail(email),
  password: validatePassword(password),
  phone: validatePhone(phone),
});
```

### 2. **Premature `.fold()` extraction**
Forcing out of the monad too early breaks chaining; keep in `F<A>` as long as possible.

```typescript
import * as E from "fp-ts/Either";
import { pipe } from "fp-ts/function";

type User = { name: string };
declare const input: string;
declare function parseUserId(s: string): E.Either<string, number>;
declare function getUser(id: number): E.Either<string, User>;
declare function showErr(err: string): string;
declare function render(name: string): string;

// ❌ Loses type safety mid-pipeline
const userId = pipe(
  parseUserId(input),
  E.getOrElse(() => -1), // ← now a plain number
);
// Later errors can't propagate through a -1 userId

// ✅ Keep in Either until final output
const result = pipe(
  parseUserId(input),
  E.chain(getUser),
  E.map(u => u.name),
  E.fold(err => showErr(err), name => render(name)), // extract once at end
);
```

### 3. **Mixing `async/await` with fp-ts monads**
Mixing styles leaks plain `Promise` and loses error tracking.

```typescript
type User = { name: string };
declare function parseUserId(s: string): Promise<number>;
declare function getUser(id: number): Promise<User>;

// ❌ Error channel lost
async function process(input: string): Promise<User> {
  const userId = await parseUserId(input); // now just a Promise
  return getUser(userId);                  // no typed error channel
}
```

```typescript
import * as TE from "fp-ts/TaskEither";
import { pipe } from "fp-ts/function";

type User = { name: string };
declare const input: string;
declare function parseUserId(s: string): Promise<number>;
declare function getUser(id: number): TE.TaskEither<Error, User>;

// ✅ Consistent TaskEither
const process: TE.TaskEither<Error, User> = pipe(
  TE.tryCatch(() => parseUserId(input), (e): Error => e as Error),
  TE.chain(getUser),
);
```

## Antipatterns Where This Technique Is Better

### 1. **Callback hell with Promises**

```typescript
type Post = { id: string };
type Fetched = { body: string };
type User = { posts: Post[] };
declare const id: string;
declare function fetchUser(id: string): Promise<User>;
declare function fetchPost(id: string): Promise<Fetched>;
declare function format(f: Fetched): string;
declare function render(xs: string[]): void;
declare function handleError(e: unknown): void;

// ❌ Nested callbacks
fetchUser(id)
  .then(u => u.posts.map(p => fetchPost(p.id)))
  .then(posts => Promise.all(posts))
  .then(fetched => fetched.map(format))
  .then(render)
  .catch(handleError);
```

```typescript
import * as TE from "fp-ts/TaskEither";
import * as T from "fp-ts/Task";
import { pipe } from "fp-ts/function";

type Post = { id: string };
type Fetched = { body: string };
type User = { posts: Post[] };
declare const id: string;
declare function fetchUser(id: string): Promise<User>;
declare function fetchPost(id: string): Promise<Fetched>;
declare function format(f: Fetched): string;
declare function render(xs: readonly string[]): T.Task<void>;
declare function handleError(e: Error): T.Task<void>;

// ✅ Monad chain
pipe(
  TE.tryCatch(() => fetchUser(id), (e): Error => e as Error),
  TE.chain(u =>
    TE.traverseArray((p: Post) =>
      TE.tryCatch(() => fetchPost(p.id), (e): Error => e as Error),
    )(u.posts),
  ),
  TE.map(posts => posts.map(format)),
  TE.fold(handleError, render),
);
```

### 2. **Deep `?.` chains that fail silently**

```typescript
// ❌ Failures silent, hard to diagnose
declare const user:
  | { address?: { building?: { room?: { lock?: { key?: string } } } } }
  | undefined;
const result = user?.address?.building?.room?.lock?.key;
```

```typescript
import * as O from "fp-ts/Option";
import { pipe } from "fp-ts/function";

type Lock = { key: string };
type Room = { lock: O.Option<Lock> };
type Building = { room: O.Option<Room> };
type Address = { building: O.Option<Building> };
declare const user: { address?: Address } | undefined;

// ✅ Explicit failure handling
const result = pipe(
  O.fromNullable(user?.address),
  O.chain(a => a.building),
  O.chain(b => b.room),
  O.chain(r => r.lock),
  O.map(l => l.key),
  O.fold(() => "No access", key => `Key: ${key}`),
);
```

### 3. **Error handling with try/catch for non-exceptional flow**

```typescript
type Order = { items: unknown[]; shipping: unknown };
declare function computeTotal(order: Order): number;
declare function logError(e: unknown): void;

// ❌ Exceptions for control flow
function process(order: Order) {
  try {
    if (!order.items.length) throw new Error("No items");
    if (!order.shipping) throw new Error("No shipping");
    return computeTotal(order);
  } catch (e) {
    logError(e);
    return 0;
  }
}
```

```typescript
import * as E from "fp-ts/Either";
import { pipe } from "fp-ts/function";

type Order = { items: unknown[]; shipping: unknown };
declare function computeTotal(order: Order): number;

// ✅ Error channel tracked by type
const process = (order: Order): E.Either<string, number> =>
  pipe(
    order.items.length > 0 ? E.right(order) as E.Either<string, Order> : E.left("No items"),
    E.chain(() => order.shipping ? E.right(order) as E.Either<string, Order> : E.left("No shipping")),
    E.map(() => computeTotal(order)),
  );
```

## Recommended Libraries

- [-> UC-01](../usecases/UC01-invalid-states.md) Monadic chaining in `Option`/`Either` prevents operating on absent or invalid values
- [-> UC-08](../usecases/UC08-error-handling.md) Type-safe error handling with typed error channels instead of thrown exceptions
- [-> UC-21](../usecases/UC21-concurrency.md) Composing async computations with tracked error types and lazy evaluation

## Source Anchors

- [fp-ts documentation](https://gcanti.github.io/fp-ts/)
- [fp-ts Option module](https://gcanti.github.io/fp-ts/modules/Option.ts.html)
- [fp-ts Either module](https://gcanti.github.io/fp-ts/modules/Either.ts.html)
- [Effect documentation](https://effect.website/docs/getting-started/introduction)
- *Functional design: combinators* — Giulio Canti's blog series on fp-ts patterns

## Release history

JavaScript gained `Array.prototype.map` in ECMAScript 5 (2009), `Promise` in ECMAScript 2015, and `Array.prototype.flatMap` in ECMAScript 2019. The abstractions in fp-ts follow that library's release history. Version 1.0.0 was published in 2018. [ECMA-262 edition history](https://ecma-international.org/publications-and-standards/standards/ecma-262/) [ECMAScript 5.1 array methods](https://262.ecma-international.org/5.1/#sec-15.4.4.19) [ECMAScript 2015 Promise specification](https://262.ecma-international.org/6.0/#sec-promise-objects) [ECMAScript 2019 array methods](https://262.ecma-international.org/10.0/#sec-array.prototype.flatmap) [fp-ts 1.0.0 package](https://www.npmjs.com/package/fp-ts/v/1.0.0)
