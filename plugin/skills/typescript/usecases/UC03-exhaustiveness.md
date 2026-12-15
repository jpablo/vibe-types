# Exhaustiveness Checking

## The Constraint

Use a `never` check in a switch or require every key in a dispatch map. Adding a variant then gives a compile error at each incomplete handler that uses that check. A bare switch can omit a case.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| **Discriminated unions** | Union of variants, each with a literal discriminant that drives narrowing | [-> T01](../catalog/T01-algebraic-data-types.md) |
| **Type narrowing** | Compiler tracks which variant is active inside each branch | [-> T14](../catalog/T14-type-narrowing.md) |
| **never / exhaustiveness** | After all variants are handled, the remaining type is `never`; assigning to `never` fails if any variant is unhandled | [-> T34](../catalog/T34-never-bottom.md) |
| **Literal discriminants** | `kind: "A" | "B" | "C"` fields that identify each variant uniquely | [-> T52](../catalog/T52-literal-types.md) |
| **User-defined type predicates** | `(x): x is T` return annotation lets custom logic participate in narrowing — useful when there is no discriminant field | [-> T14](../catalog/T14-type-narrowing.md) |

## Patterns

### Pattern A — switch with assertNever in the default branch

`assertNever` accepts `never`. After all variants are handled, the type of `x` is `never`; if a variant is missing, the type is not `never` and the call is a compile error.

```typescript
type Shape =
  | { kind: "Circle";    radius: number }
  | { kind: "Rectangle"; width: number; height: number }
  | { kind: "Triangle";  base: number; height: number };

function assertNever(x: never, message?: string): never {
  throw new Error(message ?? `Unhandled variant: ${JSON.stringify(x)}`);
}

function area(shape: Shape): number {
  switch (shape.kind) {
    case "Circle":
      return Math.PI * shape.radius ** 2;
    case "Rectangle":
      return shape.width * shape.height;
    case "Triangle":
      return 0.5 * shape.base * shape.height;
    default:
      return assertNever(shape); // error if a new variant is added and not handled above
  }
}

// If "Pentagon" is added to Shape and area() is not updated:
// Argument of type '{ kind: "Pentagon"; … }' is not assignable to parameter of type 'never'.
```

### Pattern B — Object dispatch map

Map each variant's discriminant to a handler function. The type annotation on the map ensures that every key of the union's discriminant is present; a missing key is a compile error. This pattern is data-driven and easy to extend.

```typescript
type NotificationKind = "Email" | "SMS" | "Push";

type Notification =
  | { kind: "Email"; address: string; subject: string; body: string }
  | { kind: "SMS";   phone: string; text: string }
  | { kind: "Push";  deviceToken: string; title: string; payload: unknown };

type NotificationHandlers = {
  [K in NotificationKind]: (n: Extract<Notification, { kind: K }>) => Promise<void>;
};

const handlers: NotificationHandlers = {
  Email: async (n) => { console.log(`Emailing ${n.address}: ${n.subject}`); },
  SMS:   async (n) => { console.log(`Texting ${n.phone}: ${n.text}`); },
  Push:  async (n) => { console.log(`Pushing to ${n.deviceToken}: ${n.title}`); },
  // error if any key is missing: Property 'Push' is missing
};

async function dispatch(n: Notification): Promise<void> {
  const handler = handlers[n.kind] as (n: Notification) => Promise<void>;
  await handler(n);
}
```

### Pattern C — if-else chain with never final branch

For cases where a switch is awkward (e.g., non-literal discriminants or complex conditions), an if-else chain followed by a `never` assertion achieves the same exhaustiveness guarantee.

```typescript
type LogLevel = "debug" | "info" | "warn" | "error";

type LogEntry =
  | { level: "debug"; message: string; context?: Record<string, unknown> }
  | { level: "info";  message: string }
  | { level: "warn";  message: string; code: number }
  | { level: "error"; message: string; code: number; stack: string };

function formatEntry(entry: LogEntry): string {
  if (entry.level === "debug") {
    return `[DEBUG] ${entry.message}${entry.context ? ` ${JSON.stringify(entry.context)}` : ""}`;
  } else if (entry.level === "info") {
    return `[INFO] ${entry.message}`;
  } else if (entry.level === "warn") {
    return `[WARN:${entry.code}] ${entry.message}`;
  } else if (entry.level === "error") {
    return `[ERROR:${entry.code}] ${entry.message}\n${entry.stack}`;
  } else {
    // entry has type never here — if a new level is added, this is a compile error
    const _: never = entry;
    throw new Error(`Unhandled log level: ${JSON.stringify(_)}`);
  }
}
```

### Pattern D — User-defined type predicates

When variants share no common discriminant field, or when the narrowing condition is not a simple equality check, a function with an `x is T` return type teaches the compiler how to narrow.

```typescript
// No discriminant field — structural distinction only
interface Cat   { meow: () => void }
interface Dog   { bark: () => void }
type Animal = Cat | Dog;

function isCat(a: Animal): a is Cat {
  return typeof (a as Cat).meow === "function";
}

function makeSound(a: Animal): string {
  if (isCat(a)) {
    a.meow();       // narrowed to Cat
    return "meow";
  } else {
    a.bark();       // narrowed to Dog — negative branch is also narrowed
    return "woof";
  }
}
```

A common variant: validating a container's contents, where `instanceof` does not reach inside the items.

```typescript
function isStringArray(val: unknown[]): val is string[] {
  return val.every((item) => typeof item === "string");
}

function joinWords(data: unknown[]): string {
  if (isStringArray(data)) {
    return data.join(", "); // narrowed to string[]
  }
  return "(mixed types)";
}
```

> **Limitation.** A type predicate is one-directional: if `isCat(a)` returns `false`, TypeScript narrows `a` to `Dog` only because `Animal = Cat | Dog` and `Cat` is eliminated. In more complex unions the negative branch may widen rather than narrow. Use discriminants when possible; fall back to predicates for structural or content-based checks.

### Pattern E — An unknown variant for open input

Sometimes you want to handle known variants but accept future ones gracefully — for example, consuming an external API that may add new event types. This is the TypeScript equivalent of Rust's `#[non_exhaustive]` or Scala's `@nowarn`.

Give the unknown input its own variant. Parse external data into the known variants or `{ kind: "unknown"; raw }`, and then use `assertNever`. A new kind from the API becomes the unknown variant and keeps its raw data. A new known variant without a case is still a compile error.

```typescript
import { z } from "zod";

const knownEvent = z.discriminatedUnion("kind", [
  z.object({ kind: z.literal("click"),   x: z.number(), y: z.number() }),
  z.object({ kind: z.literal("keydown"), key: z.string() }),
  z.object({ kind: z.literal("resize"),  width: z.number(), height: z.number() }),
]);
type DomEvent = z.output<typeof knownEvent>;
type UnknownEvent = { kind: "unknown"; raw: unknown };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

// A known kind must parse. Only a kind that this version does not know becomes UnknownEvent.
function parseEvent(raw: unknown): DomEvent | UnknownEvent {
  const { kind } = z.object({ kind: z.string() }).parse(raw);
  const known: readonly string[] = knownEvent.options.map(option => option.shape.kind.value);
  return known.includes(kind) ? knownEvent.parse(raw) : { kind: "unknown", raw };
}

function logEvent(e: DomEvent | UnknownEvent): void {
  switch (e.kind) {
    case "click":
      console.log(`click at (${e.x}, ${e.y})`);
      break;
    case "keydown":
      console.log(`key: ${e.key}`);
      break;
    case "resize":
      console.log(`resize: ${e.width}×${e.height}`);
      break;
    case "unknown":
      console.log("unrecognised event, ignoring", e.raw);
      break;
    default:
      assertNever(e); // compile error if DomEvent gains a case
  }
}

logEvent(parseEvent({ kind: "scroll", top: 10 })); // a future "scroll" event becomes UnknownEvent
```

If strict completeness matters locally but the union is shared and evolving, extract the exhaustive part into a helper:

```typescript
type DomEvent =
  | { kind: "click";   x: number; y: number }
  | { kind: "keydown"; key: string }
  | { kind: "resize";  width: number; height: number };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

// Exhaustive handler for variants known today — assertNever guards against drift.
function handleKnown(e: DomEvent): string {
  switch (e.kind) {
    case "click":   return "click";
    case "keydown": return "keydown";
    case "resize":  return "resize";
    default:        return assertNever(e); // compile error if DomEvent gains a case
  }
}
```

## JavaScript / pre-TypeScript Comparison

| Technique | JavaScript | TypeScript |
|---|---|---|
| switch statement | `default: console.warn('Unknown kind', x)` — silently drops unhandled variants | `default: assertNever(x)` — compile error if any variant is unhandled |
| Adding a variant | New variant silently falls through to `default`; no indication which handlers need updating | Compile error at every handler that lacks the new case — the compiler lists affected files |
| Dispatch map | Plain object with no key coverage check; missing keys cause `undefined` at runtime | Mapped type keyed on the union's discriminant; missing keys are compile errors |
| if-else chain | Final `else` either does nothing or logs; easy to forget in large chains | Final `else` assigns to `never`; type error if the branch is ever reachable |

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| `switch` + `assertNever` (A) | Standard and familiar; provides a runtime safety net via the thrown error | Requires the switch to live in one place; verbose for many-variant types |
| Object dispatch map (B) | Data-driven; easy to extend at runtime; natural parallel structure | Needs a cast at dispatch time; less idiomatic for control flow |
| if-else + `never` assertion (C) | Works for non-literal discriminants and multi-field conditions | Most verbose; easier to accidentally omit the final branch |
| User-defined type predicates (D) | Custom narrowing for structural checks and container validation | One-directional for complex unions; predicate must be kept in sync with the type |
| Unknown variant (E) | Forward-compatible; keeps the raw data of a new kind; `assertNever` still checks the known variants | Needs a parser that maps each unrecognized kind to the unknown variant |

## When to Use Which Feature

**Switch with assertNever** (Pattern A) is the standard pattern. Use it when the handling logic for each variant is substantially different and reads naturally as a series of cases. The `assertNever` helper should live in a shared utilities module.

---

## When to Use This Technique

Use exhaustiveness checking when:

- **Adding variants should be a breaking change** — you want the compiler to enforce that all handlers are updated when a new variant is added.
- **The union is closed (internal)** — you control the type definition and know all variants upfront.
- **Silent failures are unacceptable** — unhandled variants could cause data loss or incorrect behavior.

**Example: Payment processing (must handle all methods)**

```typescript
type PaymentMethod = "card" | "paypal" | "crypto";

type Payment =
  | { method: "card";   number: string; cvv: string }
  | { method: "paypal"; email: string }
  | { method: "crypto"; wallet: string };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function processPayment(p: Payment): void {
  switch (p.method) {
    case "card":    console.log(`Charging card ending ${p.number.slice(-4)}`); break;
    case "paypal":  console.log(`Charging PayPal ${p.email}`); break;
    case "crypto":  console.log(`Transferring to ${p.wallet}`); break;
    default: assertNever(p); // compiler error if new method added
  }
}
```

---

## When NOT to Use This Technique

Avoid exhaustiveness checking when:

- **The input is external or evolving** — third-party APIs may add variants you don't handle yet. Parse the input into the known variants and an unknown variant first (Pattern E). Then match the result with `assertNever`.
- **You want gradual rollout** — new variants should work even if handlers aren't ready.
- **Performance matters** — `assertNever` throws on unreachable code (removes in production but affects dev builds).
- **The type is effectively open** — e.g., user-defined enum values or plugin architectures.

**Example: Event listener (forward-compatible)**

```typescript
type WindowEvent =
  | { type: "click"; x: number; y: number }
  | { type: "scroll"; top: number }
  | { type: "resize"; width: number; height: number }
  | { type: "unknown"; raw: unknown }; // the parser puts each new event type here

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function handleEvent(e: WindowEvent): void {
  switch (e.type) {
    case "click": console.log(`click at ${e.x},${e.y}`); break;
    case "scroll": console.log(`scroll at ${e.top}`); break;
    case "resize": console.log(`resize to ${e.width}x${e.height}`); break;
    case "unknown": console.log(`Unhandled event: ${JSON.stringify(e.raw)}`); break;
    default: assertNever(e); // compile error if WindowEvent gains a case
  }
}
```

---

## Antipatterns When Using This Technique

### 1. Omitting the `assertNever` default

**Antipattern:**

```typescript
type Shape =
  | { kind: "Circle";    radius: number }
  | { kind: "Rectangle"; width: number; height: number }
  | { kind: "Triangle";  base: number; height: number };

function area(s: Shape): number {
  switch (s.kind) {
    case "Circle": return Math.PI * s.radius ** 2;
    case "Rectangle": return s.width * s.height;
    // forgot Triangle!
    default: return 0; // silent bug
  }
}
```

**Fix:**

```typescript
type Shape =
  | { kind: "Circle";    radius: number }
  | { kind: "Rectangle"; width: number; height: number }
  | { kind: "Triangle";  base: number; height: number };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function area(s: Shape): number {
  switch (s.kind) {
    case "Circle": return Math.PI * s.radius ** 2;
    case "Rectangle": return s.width * s.height;
    case "Triangle": return 0.5 * s.base * s.height;
    default: assertNever(s); // compiler catches omissions
  }
}
```

### 2. Using exhaustive pattern on open/evolving types

**Antipattern:**

```typescript
type ApiStatus = "idle" | "loading" | "success" | "error"; // external API

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function renderStatus(s: ApiStatus) {
  switch (s) {
    case "idle": return "Waiting...";
    case "loading": return "Loading...";
    case "success": return "Done";
    case "error": return "Failed";
    default: assertNever(s); // breaks when API adds "retrying"
  }
}
```

**Fix:**

```typescript
type ApiStatus = "idle" | "loading" | "success" | "error";
type Status = { kind: "known"; status: ApiStatus } | { kind: "unknown"; raw: string };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

const labels: Record<ApiStatus, string> = {
  idle: "Waiting...", loading: "Loading...", success: "Done", error: "Failed"
};
function isApiStatus(raw: string): raw is ApiStatus { return Object.hasOwn(labels, raw); }

// Parse the external value first. A future value such as "retrying" keeps its raw text.
function parseStatus(raw: string): Status {
  return isApiStatus(raw) ? { kind: "known", status: raw } : { kind: "unknown", raw };
}

function renderStatus(s: Status): string {
  switch (s.kind) {
    case "known":   return labels[s.status];
    case "unknown": return "Unknown status: " + s.raw;
    default:        return assertNever(s);
  }
}
```

### 3. AssertNever at wrong nesting level

**Antipattern:**

```typescript
type Action = { type: "push" | "pop" } | { type: "clear" };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function handle(a: Action) {
  if (a.type !== "clear") {
    switch (a.type) {
      case "push": console.log("push"); break;
      // @ts-expect-error 'a' is { type: "pop" } here, not never — the switch is incomplete
      default: assertNever(a); // error here but not at call site
    }
  }
}
```

**Fix:**

```typescript
type Action = { type: "push" | "pop" } | { type: "clear" };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function handle(a: Action) {
  switch (a.type) {
    case "push": console.log("push"); break;
    case "pop": console.log("pop"); break;
    case "clear": console.log("clear"); break;
    default: assertNever(a);
  }
}
```

---

## Antipatterns Where Exhaustiveness Wins

### 1. Default fallback instead of exhaustive switch

**Antipattern:**

```typescript
type Command = "start" | "stop" | "pause" | "resume";

function execute(cmd: Command): string {
  if (cmd === "start") return "▶️";
  if (cmd === "stop") return "⏹";
  if (cmd === "pause") return "⏸";
  return "?"; // forgot resume, silent bug
}
```

**Better with exhaustiveness:**

```typescript
type Command = "start" | "stop" | "pause" | "resume";

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function execute(cmd: Command): string {
  switch (cmd) {
    case "start": return "▶️";
    case "stop": return "⏹";
    case "pause": return "⏸";
    case "resume": return "⏯";
    default: assertNever(cmd);
  }
}
```

### 2. Magic string comparison instead of discriminated union

**Antipattern:**

```typescript
type OrderStatus = "pending" | "shipped" | "delivered";

function statusIcon(status: string): string {
  if (status === "pending") return "🕐";
  if (status === "shipped") return "🚚";
  return "❓"; // typo "shiped" passes silently
}
```

**Better with exhaustiveness:**

```typescript
type Order = { status: "pending" | "shipped" | "delivered" };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function statusIcon(o: Order): string {
  switch (o.status) {
    case "pending": return "🕐";
    case "shipped": return "🚚";
    case "delivered": return "✅";
    default: assertNever(o.status);
  }
}
```

### 3. Runtime `any` for extensible data

**Antipattern:**

```typescript
type ShapeData = { kind: string } & Record<string, unknown>;

function area(data: ShapeData): number {
  if (data.kind === "Circle" && "radius" in data)
    return Math.PI * (data as any).radius ** 2;
  if (data.kind === "Rectangle")
    return (data as any).width * (data as any).height;
  return 0; // loses all type safety
}
```

**Better with exhaustiveness:**

```typescript
type Shape =
  | { kind: "Circle"; radius: number }
  | { kind: "Rectangle"; width: number; height: number };

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function area(s: Shape): number {
  switch (s.kind) {
    case "Circle": return Math.PI * s.radius ** 2;
    case "Rectangle": return s.width * s.height;
    default: assertNever(s);
  }
}
```

### 4. Partial switch with fallback comment

**Antipattern:**

```typescript
type Admin     = { role: "admin" };
type Moderator = { role: "moderator" };
type Viewer    = { role: "viewer" };
type User = Admin | Moderator | Viewer;

function canBan(u: User): boolean {
  if (u.role === "admin") return true;
  // TODO: handle moderator
  return false; // incomplete, comment forgotten
}
```

**Better with exhaustiveness:**

```typescript
type Admin     = { role: "admin" };
type Moderator = { role: "moderator" };
type Viewer    = { role: "viewer" };
type User = Admin | Moderator | Viewer;

function assertNever(x: never): never {
  throw new Error(`Unhandled variant: ${JSON.stringify(x)}`);
}

function canBan(u: User): boolean {
  switch (u.role) {
    case "admin": return true;
    case "moderator": return true;
    case "viewer": return false;
    default: assertNever(u); // compiler enforces completeness
  }
}
```

**Object dispatch map** (Pattern B) is better when each handler has a uniform signature and the dispatch is data-driven — for example, when handlers are registered by plugins or loaded from configuration. The `[K in UnionKey]` mapped type provides compile-time completeness and is more amenable to runtime introspection.

**if-else chain** (Pattern C) is a last resort when the discriminant is not a simple literal (e.g., it is computed, or the condition checks multiple fields). The final `never` assignment preserves exhaustiveness guarantees even in this unstructured form.

**User-defined type predicates** (Pattern D) are the right tool when variants have no shared discriminant field, or when narrowing depends on the contents of a container rather than the container's own type. Prefer discriminants where possible; reach for predicates only when structural inspection is unavoidable.

**An unknown variant** (Pattern E) is appropriate when consuming external or versioned data where new variants may arrive at runtime. The parser puts each unrecognized kind into the unknown variant with its raw data. Handle that variant in its own case, and keep `assertNever` in the default branch.

## Source Anchors

- TypeScript Handbook — [Narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html)
- TypeScript Handbook — [Discriminated Unions](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#discriminated-unions)
- TypeScript Handbook — [Using type predicates](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#using-type-predicates)
- TypeScript Handbook — [The `never` type](https://www.typescriptlang.org/docs/handbook/2/narrowing.html#the-never-type)
