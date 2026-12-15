# Serialization Safety

## The Constraint

Accept external data as `unknown` and parse it before use. A schema can check a UUID, email, or date at runtime. A structural output type describes the fields. Use branded scalar fields or a private representation when an API requires that evidence to survive later edits.

## Feature Toolkit

| Feature | Role | Link |
|---|---|---|
| **Schema derivation** | Infer a TypeScript type from a runtime schema (Zod `z.infer<>`, io-ts `TypeOf<>`) — one definition drives both compile-time and runtime | [-> T06](../catalog/T06-derivation.md) |
| **Record types** | Schemas describe object shapes; record and object types express the serialized and domain representations | [-> T31](../catalog/T31-record-types.md) |
| **Recursive types** | Nested and self-referential schemas; `z.lazy()` in Zod / recursive `io-ts` codecs | [-> T61](../catalog/T61-recursive-types.md) |
| **Mapped types** | Transform between serialized (wire) and domain shapes — e.g., `Date` → `string` for JSON | [-> T62](../catalog/T62-mapped-types.md) |
| **Branded / opaque types** | Mark a value as "already parsed" — the parser is the only way to produce the branded type | [-> T03](../catalog/T03-newtypes-opaque.md) |

## Patterns

### Pattern A — Zod schema + `z.infer<>`

Derive the field types from the schema. Keep the parsed data inside a class with a private field when callers need a value that stays valid after parsing. A brand on an object can survive a spread that replaces its fields.

```typescript,run
import { z } from "zod";

const UserSchema = z.object({
  id: z.uuid(), email: z.email(), role: z.enum(["admin", "member", "viewer"]),
  createdAt: z.iso.datetime({ offset: true }).pipe(z.coerce.date()),
  profile: z.object({ displayName: z.string().min(1).max(100), avatarUrl: z.url().optional() }).readonly(),
});
type UserData = z.output<typeof UserSchema>;

class User {
  readonly #data: UserData;
  private constructor(data: UserData) { this.#data = data; Object.freeze(this); }

  static parse(raw: unknown): User { return new User(UserSchema.parse(raw)); }
  static safeParse(raw: unknown) {
    const result = UserSchema.safeParse(raw);
    return result.success ? { success: true as const, data: new User(result.data) } : result;
  }

  get id() { return this.#data.id; }
  get email() { return this.#data.email; }
  get role() { return this.#data.role; }
  get profile() { return this.#data.profile; }
  get createdAt() { return new Date(this.#data.createdAt.getTime()); }
}

function greetUser(u: User): string { return "Hello, " + u.profile.displayName; }
const raw: unknown = JSON.parse('{"id":"f47ac10b-58cc-4372-a567-0e02b2c3d479","email":"alice@example.com","role":"admin","createdAt":"2024-01-15T10:00:00Z","profile":{"displayName":"Alice"}}');
const user = User.parse(raw);
if (greetUser(user) !== "Hello, Alice") throw Error("lost display name");
const originalTime = user.createdAt.getTime();
user.createdAt.setTime(NaN);
if (user.createdAt.getTime() !== originalTime) throw Error("stored date changed");

function invalidEdits(value: User): void {
  // @ts-expect-error TS2540 — the getter has no setter
  value.email = "invalid";
  // @ts-expect-error TS2345 — spreading drops the private field
  greetUser({ ...value, email: "invalid" });
}
```

### Parse a job, retain its value, and format every variant

A queued job needs a first step. A completed job needs a nonnegative finite duration. Zod validates each field, copies the parsed data, and freezes the marked objects. The caller gets a typed error with a field path if parsing fails.

```typescript,run
import { z } from "zod";

const queued = z.object({
  status: z.literal("queued"), id: z.string(),
  steps: z.tuple([z.string()], z.string()).readonly().brand<"ParsedSteps">(),
});
const completed = z.object({
  status: z.literal("completed"), id: z.string(),
  duration: z.number().nonnegative().brand<"Duration">(),
});
const jobSchema = z.discriminatedUnion("status", [queued, completed]).readonly().brand<"ParsedJob">();
type Job = z.output<typeof jobSchema>;

function parseJob(input: unknown) { return jobSchema.safeParse(input); }

function formatJob(job: Job): string {
  switch (job.status) {
    case "queued": return job.id + ": " + job.steps[0];
    case "completed": return job.id + ": " + job.duration;
    default: return job satisfies never;
  }
}

function lookupJob(jobs: readonly Job[], id: string): Job | undefined {
  return jobs.find(job => job.id === id);
}

const original = { status: "queued", id: "a", steps: ["compile"] };
const result = parseJob(original);
if (!result.success) throw result.error;
original.steps.length = 0;
if (formatJob(result.data) !== "a: compile") throw Error("parsed steps changed");
if (lookupJob([result.data], "absent") !== undefined) throw Error("unexpected match");
const invalid = parseJob({ status: "queued", id: "b", steps: [] });
if (invalid.success || invalid.error.issues[0]?.path[0] !== "steps") throw Error("expected a steps error");
```

### Pattern B — io-ts codec with `Either<Errors, A>` error reporting

io-ts codecs encode both the runtime decoder and the TypeScript type. Decoding returns `Either<Errors, A>` — callers handle success and failure branches explicitly with no exceptions thrown.

```typescript
import * as t from "io-ts";
import { pipe } from "fp-ts/function";
import * as E from "fp-ts/Either";
import { PathReporter } from "io-ts/PathReporter";

// Codec = runtime decoder + TypeScript type in one definition
const UserCodec = t.type({
  id:    t.string,
  email: t.string,
  role:  t.union([t.literal("admin"), t.literal("member"), t.literal("viewer")]),
  age:   t.number,
});

// Derive the TypeScript type — identical to manual interface:
type User = t.TypeOf<typeof UserCodec>;

// Decode returns Either<Errors, User> — no throwing
const result = UserCodec.decode(JSON.parse('{"id":"1","email":"a@b.com","role":"admin","age":30}'));

pipe(
  result,
  E.fold(
    (errors) => {
      // PathReporter formats errors as human-readable strings:
      console.error(PathReporter.report(E.left(errors)).join("\n"));
    },
    (user: User) => {
      console.log(`Welcome, ${user.email}`); // type-safe — decoded and narrowed
    },
  ),
);

// Compose codecs for nested structures:
const AddressCodec = t.type({
  street: t.string,
  city:   t.string,
});

const OrderCodec = t.type({
  orderId: t.string,
  user:    UserCodec,    // nest — types compose
  address: AddressCodec,
  total:   t.number,
});

type Order = t.TypeOf<typeof OrderCodec>;
// { orderId: string; user: User; address: { street: string; city: string }; total: number }
```

### Pattern C — Mapped type for serialization transform

For plain records, tuples, and arrays, apply a conditional type to each value. A bare type parameter distributes over a union such as `Date | null`. The encoder must implement the same mapping. Validate external wire data before constructing dates or big integers.

Put a version in each message. The consumer decodes each version that a producer can still send, and rejects an unknown version.

```typescript,run
import { z } from "zod";

type Serialized<T> = T extends Date | bigint ? string
  : T extends object ? { [K in keyof T]: Serialized<T[K]> } : T;

type DomainEvent = {
  occurredAt: Date;
  amount: bigint;
  history: Date[];
  expiresAt?: Date | null;
};
// Version 2 added expiresAt. The producer writes version 2.
type WireEvent = { v: 2 } & Serialized<DomainEvent>;

const timestamp = z.iso.datetime({ offset: true });
const v1 = z.object({
  v: z.literal(1), occurredAt: timestamp, amount: z.string().regex(/^-?\d+$/), history: z.array(timestamp),
});
const v2 = v1.extend({ v: z.literal(2), expiresAt: timestamp.nullable().optional() });
const wireSchema = z.discriminatedUnion("v", [v1, v2]);

function toWire(event: DomainEvent): WireEvent {
  const wire: WireEvent = {
    v: 2, occurredAt: event.occurredAt.toISOString(), amount: event.amount.toString(),
    history: event.history.map(d => d.toISOString()),
  };
  if (event.expiresAt !== undefined) wire.expiresAt = event.expiresAt?.toISOString() ?? null;
  return wire;
}

function fromWire(input: unknown): DomainEvent {
  const wire = wireSchema.parse(input);
  const event: DomainEvent = {
    occurredAt: new Date(wire.occurredAt), amount: BigInt(wire.amount),
    history: wire.history.map(s => new Date(s)),
  };
  if (wire.v === 2 && wire.expiresAt !== undefined) {
    event.expiresAt = wire.expiresAt === null ? null : new Date(wire.expiresAt);
  }
  return event;
}

const now = new Date("2024-01-01T00:00:00Z");
const wire = toWire({ occurredAt: now, amount: 42n, history: [now], expiresAt: null });
const restored = fromWire(JSON.parse(JSON.stringify(wire)));
if (restored.amount !== 42n || restored.expiresAt !== null ||
    restored.history[0]?.getTime() !== now.getTime()) throw Error("incomplete round trip");

// This consumer decodes a message from a version 1 producer, and rejects an unknown version.
const old = fromWire({ v: 1, occurredAt: "2024-01-01T00:00:00Z", amount: "7", history: [] });
if (old.amount !== 7n || "expiresAt" in old) throw Error("lost a version 1 message");
if (wireSchema.safeParse({ ...wire, v: 3 }).success) throw Error("accepted an unknown version");
```

### Pattern E — Discriminated union (tagged variant) serialization

Zod's `z.discriminatedUnion()` validates and narrows a union based on a literal discriminant field. This is the TypeScript equivalent of Rust's `#[serde(tag = "type")]` — the tag field drives which variant's schema is applied.

```typescript
import { z } from "zod";

// Each variant has a literal "kind" field — the discriminant
const ClickEventSchema = z.object({
  kind: z.literal("click"),
  x:    z.number(),
  y:    z.number(),
});

const KeyPressEventSchema = z.object({
  kind: z.literal("keypress"),
  key:  z.string(),
  ctrl: z.boolean().default(false),
});

const ScrollEventSchema = z.object({
  kind:  z.literal("scroll"),
  delta: z.number(),
});

// Discriminated union — Zod uses "kind" to pick the right schema:
const UIEventSchema = z.discriminatedUnion("kind", [
  ClickEventSchema,
  KeyPressEventSchema,
  ScrollEventSchema,
]);

type UIEvent = z.infer<typeof UIEventSchema>;
// { kind: "click"; x: number; y: number }
// | { kind: "keypress"; key: string; ctrl: boolean }
// | { kind: "scroll"; delta: number }

// Parse incoming events — the tag selects the branch:
const raw = JSON.parse('{"kind":"click","x":10,"y":20}');
const event = UIEventSchema.parse(raw);

// TypeScript narrows the discriminated union after a switch:
switch (event.kind) {
  case "click":    console.log(event.x, event.y); break;  // x, y available
  case "keypress": console.log(event.key);         break;  // key available
  case "scroll":   console.log(event.delta);       break;  // delta available
}

// Serialize back to JSON — the discriminant field is part of the type:
function toWireEvent(e: UIEvent): string {
  return JSON.stringify(e); // kind field is present; round-trips cleanly
}

// Unrecognized tag produces a ZodError — not silent undefined:
UIEventSchema.parse({ kind: "drag", dx: 5, dy: 5 });
// ZodError: Invalid discriminator value. Expected 'click' | 'keypress' | 'scroll'
```

### Pattern F — Field-level control: rename, defaults, omit null

Use Zod transforms and schema combinators to control how fields are named and shaped on the wire vs in the domain, and to omit null/undefined values before serializing.

```typescript
import { z } from "zod";

// Field renaming: wire uses snake_case, domain uses camelCase
const ApiUserSchema = z
  .object({
    user_name:    z.string(),        // wire field name
    display_name: z.string(),
    created_at:   z.iso.datetime({ offset: true }).pipe(z.coerce.date()),
    avatar_url:   z.string().url().nullable().optional(),
  })
  .transform((raw) => ({
    userName:    raw.user_name,      // camelCase in the domain
    displayName: raw.display_name,
    createdAt:   raw.created_at,
    avatarUrl:   raw.avatar_url ?? undefined,  // null → undefined
  }));

type ApiUser = z.infer<typeof ApiUserSchema>;
// { userName: string; displayName: string; createdAt: Date; avatarUrl?: string }

// Declare the shape with no defaults. strictObject rejects an unknown key, such as a misspelled "prot".
const ConfigSchema = z.strictObject({
  host:    z.string(),
  port:    z.number().int(),
  debug:   z.boolean(),
  timeout: z.number(),
});

type Config = z.infer<typeof ConfigSchema>;

// Partial update schema — every field optional for PATCH payloads.
// No field has a default, so a PATCH does not reset the fields that it omits.
const PartialConfigSchema = ConfigSchema.partial();
type PartialConfig = z.infer<typeof PartialConfigSchema>;
// { host?: string; port?: number; debug?: boolean; timeout?: number }
PartialConfigSchema.parse({ port: 9000 });          // { port: 9000 }
PartialConfigSchema.safeParse({ prot: 9000 }).success; // false — unrecognized key "prot"

// Default values: apply them in one function, and return the keys that it filled
const defaults: Config = { host: "localhost", port: 8080, debug: false, timeout: 30_000 };
function withDefaults(input: PartialConfig): { config: Config; filled: (keyof Config)[] } {
  const config: Config = {
    host:    input.host    ?? defaults.host,
    port:    input.port    ?? defaults.port,
    debug:   input.debug   ?? defaults.debug,
    timeout: input.timeout ?? defaults.timeout,
  };
  const filled = (["host", "port", "debug", "timeout"] as const).filter(key => input[key] === undefined);
  return { config, filled };
}

const { config: cfg, filled } = withDefaults(PartialConfigSchema.parse({}));  // {} — all fields missing
// cfg: { host: "localhost", port: 8080, debug: false, timeout: 30000 }; filled: all four keys

// Reject unknown fields before persisting. strip() removes them with no report.
const StrictSchema = z.object({ id: z.string(), name: z.string() }).strict();
StrictSchema.safeParse({ id: "1", name: "Alice", extra: "x" }).success;
// false — the error names the unrecognized key "extra"
```

### Pattern G — Custom per-type serializer (transform and toJSON)

For domain types that cannot be expressed directly in JSON (e.g., `URL`, `Temporal.Instant`, custom value objects), use Zod's `.transform()` for parsing and override `toJSON()` on the class for serialization. This is the TypeScript analogue of Rust's custom `Serialize`/`Deserialize` impl.

```typescript
import { z } from "zod";

// Value object with a custom wire representation
class Money {
  private constructor(
    readonly amount:   bigint,
    readonly currency: string,
  ) {}

  // Called automatically by JSON.stringify
  toJSON(): { amount: string; currency: string } {
    return { amount: this.amount.toString(), currency: this.currency };
  }

  // The constructor is private, so this schema is the only way to make a Money.
  static readonly schema = z
    .object({
      amount:   z.string().regex(/^\d+$/),
      currency: z.string().length(3),
    })
    .transform((raw) => new Money(BigInt(raw.amount), raw.currency));
}

// Zod schema for the wire format, transformed to the domain type:
const MoneySchema = Money.schema;

type MoneyInput = z.input<typeof MoneySchema>;   // { amount: string; currency: string }
type MoneyOutput = z.output<typeof MoneySchema>; // Money

// Parse from wire:
const price = MoneySchema.parse({ amount: "1099", currency: "USD" });
price instanceof Money; // true

// Serialize back — toJSON handles it:
JSON.stringify({ price }); // '{"price":{"amount":"1099","currency":"USD"}}'

// JSON.parse reviver pattern for in-place coercion. The schema checks each value:
const reviver = (key: string, value: unknown): unknown => {
  const money = MoneySchema.safeParse(value);
  return money.success ? money.data : value;
};

// JSON.parse returns any. Parse the result in place of a cast:
const Recovered = z.object({ price: z.custom<Money>(value => value instanceof Money) });
const recovered = Recovered.parse(JSON.parse(
  '{"price":{"amount":"1099","currency":"USD"}}',
  reviver,
));

recovered.price instanceof Money; // true
```

### Pattern D — Branded deserialized type

For records of scalar fields, brand each validated value. A spread retains the evidence for fields it copies. Replacing a field with a plain string loses that field’s evidence.

```typescript
import { z } from "zod";
const account = z.object({
  id: z.uuid().brand<"AccountId">(),
  email: z.email().brand<"Email">(),
  age: z.number().int().min(0).max(150).brand<"Age">(),
}).readonly();
type ParsedAccount = z.output<typeof account>;

function createAccount(user: ParsedAccount) { return "Account created for " + user.email; }
const parsed = account.parse({ id: "f47ac10b-58cc-4372-a567-0e02b2c3d479", email: "a@b.com", age: 30 });
createAccount(parsed);
createAccount({ ...parsed, email: "bad" }); // error[TS2322]: a plain string has no Email brand
```

## Tradeoffs

| Approach | Strength | Weakness |
|---|---|---|
| **Zod** (Pattern A) | Ergonomic API; detailed field-level errors; `safeParse` avoids try/catch; tree-shakeable | Runtime overhead; not zero-cost; not format-agnostic |
| **io-ts** (Pattern B) | Bidirectional codecs; `Either`-typed errors compose with fp-ts pipelines | Verbose; steep learning curve; slower parse than Zod |
| **Mapped types** (Pattern C) | Library-free; compile-time only; tracks domain changes automatically | No runtime enforcement — must pair with a runtime validator |
| **Discriminated union** (Pattern E) | Exhaustive, compile-time exhaustiveness checking; tag-driven narrowing | Requires a literal discriminant field in every variant |
| **`toJSON` / reviver** (Pattern G) | Uses built-in JSON primitives; no library needed | No compile-time validation; easy to forget `toJSON` when adding fields |
| **TypeBox** | Generates JSON Schema alongside TS types; ideal for OpenAPI | Heavier setup; JSON Schema vocabulary limits expressiveness |
| **Binary (protobuf / msgpack)** | Compact wire size; strongly-typed schemas; schema evolution built-in | Requires proto compilation or codec library; not human-readable |

### A note on binary serialization

TypeScript projects that need compact wire formats or explicit schema evolution (adding fields without breaking old decoders) typically use:

- **`protobufjs`** or **`@bufbuild/protobuf`** — compile `.proto` files to typed TS classes; `encode`/`decode` produce `Uint8Array`
- **`msgpack-lite`** or **`@msgpack/msgpack`** — MessagePack over `Uint8Array`; TS types are manual or schema-derived
- **`flatbuffers`** — zero-copy reads from a `ByteBuffer`; generated TS builder/accessor classes

Unlike Lean's manual `ByteArray` encoding, these libraries handle field tagging, wire-type encoding, and backward compatibility. Use them when JSON payload size or parse latency is a bottleneck, or when you need cross-language schema contracts.

## JavaScript / pre-TypeScript Comparison

| Technique | JavaScript | TypeScript |
|---|---|---|
| Parse API response | `const user = JSON.parse(body)` — any property access; silent `undefined` if shape changes | `UserSchema.parse(body)` returns a typed `User`; accessing missing fields is a compile error |
| Runtime + compile-time contract | Two separate definitions (JSDoc and runtime check) that can drift | Schema-derived types (`z.infer<>`, `t.TypeOf<>`) — type derived from one definition, eliminating the manual duplication that causes drift |
| Error reporting | `try/catch (e)` — `e` is `any`; field-level info lost | Zod `ZodError` or io-ts `Either<Errors, A>` — structured, field-path error messages with types |
| Date serialization | Manual `new Date(raw.createdAt)` sprinkled everywhere; easy to forget | `z.coerce.date()` in schema or `Serialized<T>` mapped type — transformation is part of the type contract |
| Validated value vs raw string | Same type — caller may forget to validate | A private representation or per-field brands keep validation evidence in the domain API |

## Recommended Libraries

| Library | Role | Link |
|---|---|---|
| **Zod** | Schema + type inference, tree-shakeable, best-in-class DX | https://zod.dev |
| **io-ts** | Bidirectional codecs with `Either`-based error composition | https://github.com/gcanti/io-ts |
| **arktype** | TypeScript-native runtime types with set-theoretic syntax | https://arktype.io |
| **TypeBox** | JSON Schema + TypeScript codegen, ideal for OpenAPI interop | https://github.com/sinclairzx81/typebox |

## When to Use Which Feature

**Zod** (Pattern A) is the right default for most projects. Its API is ergonomic, it is tree-shakeable, errors are detailed, and `safeParse` removes the need for try/catch. Use it for request body validation, API response parsing, and environment variable validation.

**io-ts** (Pattern B) fits codebases already using fp-ts. The `Either`-based decoding composes cleanly with `pipe` and `chain` across multiple validation steps, and the explicit error type in the `Left` channel integrates naturally with typed error channels (see UC08).

**Mapped types** (Pattern C) are the right tool when you need a reusable, library-free transformation between a domain type and a wire type. Prefer them over manual parallel type definitions — they automatically track domain changes.

**Branded deserialized types** (Pattern D) apply at security-sensitive or domain-critical boundaries where you need the compiler to enforce that every value has been validated before entering the domain layer. Combine with Zod or io-ts for the runtime half; the brand adds the compile-time half.

**TypeBox** is preferred when your project already consumes or produces JSON Schema (e.g., OpenAPI spec), since it generates both the schema and the TypeScript type from a single definition and the JSON Schema output can be shared with non-TypeScript consumers.

**Discriminated unions** (Pattern E) are the right model for any union where each variant has a literal tag field. Prefer `z.discriminatedUnion()` over `z.union()` — it is faster (O(1) tag lookup), produces clearer errors, and gives TypeScript the narrowing information it needs.

**Field-level control** (Pattern F) — use `.transform()` for renaming between wire and domain representations. Use `.partial()` on a shape with no defaults for PATCH payloads. Apply the defaults in one function that reports the keys it filled. Use `.strict()` or `z.strictObject` to reject unknown keys before persistence.

**Custom serializers** (Pattern G) — reach for `toJSON()` + a Zod `.transform()` schema when a domain class has a non-trivial wire representation (e.g., `Money`, `URL`, `Temporal.Instant`). Keep `toJSON` and the parse schema in the same file to prevent drift.

**Binary formats** — use `@bufbuild/protobuf` or `msgpack` when payload size or cross-language schema contracts matter. Protobuf's field tagging provides backward compatibility that hand-written JSON schemas do not.

## When to Use

### Use serialization safety when:

**You have untrusted input** — API requests, file uploads, environment config. The runtime validator acts as a security boundary.

```typescript
import { z } from "zod";

type Request = { query: unknown };

// Boundary: validate before trusting
const QuerySchema = z.object({
  limit:  z.number().int().min(1).max(100).default(10),
  filter: z.string().regex(/^[a-z0-9-]+$/).optional(),
});

function handleRequest(req: Request) {
  const query = QuerySchema.parse(req.query); // trust only after this line
  // ... use query safely
  console.log(query.limit);
}
```

**You need round-trip preservation** — complex nested types with `Date`, `bigint`, or custom types.

```typescript
// Same distributive transform as Pattern C.
type Serialized<T> = T extends Date | bigint ? string
  : T extends object ? { [K in keyof T]: Serialized<T[K]> } : T;
type Order = { createdAt: Date; amount: bigint };
type WireOrder = Serialized<Order>; // Date → string, bigint → string

declare const db: { save(s: string): void; get(): string };
declare function toWire(o: Order): WireOrder;
declare function fromWire(input: unknown): Order; // validates before decoding

function save(o: Order): void { db.save(JSON.stringify(toWire(o))); }
function load(): Order { return fromWire(JSON.parse(db.get())); }
```

**You want exhaustiveness checking** — discriminated unions with literal tags.

```typescript
import { z } from "zod";

const EventSchema = z.discriminatedUnion("kind", [
  z.object({ kind: z.literal("created"), createdAt: z.iso.datetime({ offset: true }).pipe(z.coerce.date()) }),
  z.object({ kind: z.literal("deleted"), deletedAt: z.iso.datetime({ offset: true }).pipe(z.coerce.date()) }),
]);
const raw: unknown = { kind: "created", createdAt: "2024-01-15T10:00:00Z" };

// Adding an event or removing a case now leaves a value at the never check.
const e = EventSchema.parse(raw);
switch (e.kind) {
  case "created": console.log(e.createdAt); break; // e has createdAt
  case "deleted": console.log(e.deletedAt); break; // e has deletedAt
  default: e satisfies never;
}
```

**You need to prevent unvalidated values** — branded types ensure the parser is the only gate.

```typescript
import { z } from "zod";

declare const __parsed: unique symbol;
type Parsed<T> = T & { readonly [__parsed]: unique symbol };

type Email = Parsed<string>;

function validateEmail(s: string): Email {
  return z.string().email().parse(s) as Email;
}

function sendTo(email: Email) { /* ... */ }
// @ts-expect-error — a raw string is not assignable to the branded Email type
sendTo("not-an-email"); // compile error
sendTo(validateEmail("user@example.com")); // OK
```

## When Not to Use

### Avoid serialization safety when:

**Input is already trusted** — internal data structures with no external input.

```typescript
// Redundant: no external input
type InternalState = { count: number; active: boolean };

// No need for schema — just use the type
function updateState(s: InternalState): InternalState {
  return { ...s, count: s.count + 1 };
}
```

**Performance-critical hot path** — every parse adds runtime overhead.

```typescript
import { z } from "zod";

const NumberSchema = z.number();
const raw: unknown[] = [];

// Bottleneck: parsing 100k times/sec
loop: for (let i = 0; i < 1_000_000; i++) {
  const x = NumberSchema.parse(raw[i]); // slow
  console.log(x);
}

// Better: parse once at boundary, use trusted values in loop
const numbers = raw.map((n) => NumberSchema.parse(n));
for (let i = 0; i < numbers.length; i++) {
  const x = numbers[i]; // fast: no parse here
  console.log(x);
}
```

**Schema changes frequently** — heavy validation logic adds to maintenance burden.

```typescript
import { z } from "zod";

// Bad: schema changes weekly, validation logic bloats
const FormSchema = z.object({
  field1: z.string().min(3).max(50).regex(/foo/),
  field2: z.number().int().positive().finite(),
  // ... 100 more fields
});
```

**Simple primitives** — no need for validation.

```typescript
import { z } from "zod";

declare const rawId: string;

// Overkill for primitives
const id = z.string().uuid().parse(rawId); // just use: const id: string = rawId;
```

## Antipatterns

### Serialization antipatterns:

**Double validation** — parsing at boundary AND inside domain functions.

```typescript
import { z } from "zod";

const UserSchema = z.object({ email: z.string().email() });
declare const req: { body: unknown };

// Wrong: parsing twice
const user = UserSchema.parse(req.body); // parse 1 (boundary)
const email = z.string().email().parse(user.email); // parse 2 (domain)
console.log(email);
```

```typescript
import { z } from "zod";

const UserSchema = z.object({ email: z.string().email() });
declare const req: { body: unknown };
declare function sendEmail(to: string): void;

// Right: parse once at boundary
const user = UserSchema.parse(req.body);
sendEmail(user.email); // no re-parse here
```

**Ignoring parse errors** — `.parse()` with no error handling.

```typescript
import { z } from "zod";

const Schema = z.object({ id: z.string() });
declare const req: { body: unknown };

// Wrong: crash on invalid input
const data = Schema.parse(req.body); // throws → 500
console.log(data);
```

```typescript
import { z } from "zod";

const Schema = z.object({ id: z.string() });
declare const req: { body: unknown };
declare function respond(status: number, body: unknown): unknown;

function handler() {
  // Right: safeParse with proper error response
  const result = Schema.safeParse(req.body);
  if (!result.success) return respond(400, result.error);
}
```

**Mixing raw and parsed types** — treating unvalidated data as validated.

```typescript
// Wrong: raw data bypasses validation
function createOrder(raw: { id: string; amount: number }) {
  return { id: raw.id, amount: raw.amount }; // no parse!
}
```

```typescript
import { z } from "zod";

const OrderSchema = z.object({ id: z.string(), amount: z.number() });

// Right: enforce validation first
function createOrder(raw: unknown) {
  const order = OrderSchema.parse(raw); // validation required
  return order;
}
```

**Schema in wrong layer** — validation in domain or persistence, not boundary.

```typescript
import { z } from "zod";

const OrderSchema = z.object({ amount: z.number() });
type Order = z.infer<typeof OrderSchema>;
declare const req: { body: unknown };

// Wrong: deep in domain logic
function calculateTax(order: Order) {
  const validated = OrderSchema.parse(order); // shouldn't be here
  return validated.amount * 0.1;
}

// Right: validate at API boundary only
const order = OrderSchema.parse(req.body);
calculateTax(order); // clean, no validation needed
```

**Overly strict schemas** — blocking valid data.

```typescript
import { z } from "zod";

// Wrong: rejects valid inputs
const PhoneSchema = z.string().regex(/^\+\d{3}-\d{3}-\d{4}$/); // too rigid
```

```typescript
import { z } from "zod";

// Right: allow multiple formats
const PhoneSchema = z.string().regex(/^\+?\d[\d\s\-()]{6,}$/);
```

### Antipatterns replaced by serialization:

**Manual type guards** — error-prone runtime checks instead of schema validation.

```typescript
import { z } from "zod";

const UserSchema = z.object({ id: z.string(), email: z.string() });
type User = z.infer<typeof UserSchema>;
declare const raw: unknown;

// Wrong: manual checks everywhere
function isUser(obj: unknown): obj is User {
  return obj !== null &&
         typeof obj === "object" &&
         "id" in obj && typeof obj.id === "string" &&
         "email" in obj && typeof obj.email === "string";
}
if (isUser(raw)) { /* ... */ }

// Right: schema handles all checks
const user = UserSchema.parse(raw); // single source of truth
console.log(user.email);
```

**Partial validation** — checking some fields, missing others.

```typescript
import { z } from "zod";

const UserSchema = z.object({ id: z.string(), email: z.string(), age: z.number() });
declare const raw: { id: unknown; email: unknown; age: unknown };

// Wrong: partial validation
if (typeof raw.email === "string") {
  /* process */ // id, age not checked!
}

// Right: full schema validation
const user = UserSchema.parse(raw); // all fields validated
console.log(user.age);
```

**JSON.stringify assumptions** — assuming types serialize correctly.

```typescript
type Serialized<T> = {
  [K in keyof T]: T[K] extends Date ? string : T[K];
};

type Order = { createdAt: Date };

// Gotcha: a Date becomes a string the receiver must re-parse, not a Date
const order: Order = { createdAt: new Date() };
// createdAt becomes "2024-01-15T10:00:00.000Z" — an ISO string via Date.prototype.toJSON()
JSON.stringify(order); // {"createdAt":"2024-01-15T10:00:00.000Z"} — the static type still says Date

// Right: mapped type + transform
type WireOrder = Serialized<Order>;
function toWire(o: Order): WireOrder {
  return { ...o, createdAt: o.createdAt.toISOString() };
}
```

**Forgetting to update parallel types** — drift between wire and domain types.

```typescript
// Wrong: two definitions that drift
type User = { id: string; email: string; age: number };
interface ApiUser { id: string; email: string } // missing age!
```

```typescript
import { z } from "zod";

const UserSchema = z.object({ id: z.string(), email: z.string(), age: z.number() });

// Right: derive from single schema
type User = z.infer<typeof UserSchema>;
type WireUser = z.input<typeof UserSchema>; // both from schema
```

**No validation on JSON.parse** — trusting parsed JSON directly.

```typescript
declare const req: { body: string };
declare const database: { save(data: unknown): void };

// Wrong: JSON.parse + no validation
const data = JSON.parse(req.body);
database.save(data); // could save malicious data
```

```typescript
import { z } from "zod";

const UserSchema = z.object({ id: z.string() });
declare const req: { body: string };
declare const database: { save(data: unknown): void };

// Right: parse + validate
const data = UserSchema.parse(JSON.parse(req.body));
database.save(data); // validated
```
