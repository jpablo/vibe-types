# Typestate Pattern

> **Since:** TypeScript community pattern; phantom types via branded types

## 1. What It Is

The typestate pattern encodes **valid state transitions in the type system** using phantom type parameters. A generic type `Builder<State>` carries a phantom type parameter `State` that tracks which step of a protocol has been completed. Each method returns a *new* builder type with the phantom parameter advanced to the next state. Methods that are only valid in a particular state are simply absent from the type (or constrained to that state), so calling them in the wrong state is a compile-time error rather than a runtime exception. Because TypeScript uses structural typing, the phantom parameter must be **genuinely structurally distinct** to prevent accidental assignability across states — a bare type alias is not enough. The standard technique is to use branded types (an intersection with a unique `readonly _brand` property) or, for simplicity, an object type with a discriminant-like field that exists only in the type and not at runtime (erased phantom). The pattern is especially useful for builder APIs, connection lifecycle management, and multi-step workflows where skipping or repeating a step is a logic error.

## 2. What Constraint It Lets You Express

**~Achievable — the compiler prevents calling methods out of order and prevents skipping required steps; invalid sequences are type errors with no runtime overhead.**

- A `Connection<Closed>` value does not have a `query()` method in its type; calling it is an error.
- Advancing state is explicit: `connect()` returns `Connection<Open>`, and only `Connection<Open>` has `query()`.
- `send()` on an HTTP request builder is only accessible after `setUrl()` has been called, enforced structurally.

## 3. Minimal Snippet

```typescript
// Minimal no-DOM stubs (these docs compile with --lib ES2022, no DOM)
interface Response { readonly status: number }
declare function fetch(url: string): Promise<Response>;

// --- Phantom state brands (erased at runtime) ---
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// State markers — exist only at the type level
type Unset    = Brand<"Unset">;
type WithUrl  = Brand<"WithUrl">;
type WithBody = Brand<"WithBody">;
type Ready    = Brand<"Ready">;

// Request builder with phantom state parameter. State-specific methods are
// gated with an explicit `this:` parameter so they are only callable when the
// phantom State matches — calling them in the wrong state is a compile error.
class RequestBuilder<State> {
  // Phantom field: makes `State` structurally load-bearing so the checker can
  // distinguish RequestBuilder<Unset> from RequestBuilder<WithBody>. `declare`
  // means it is type-only and emits no runtime field.
  declare private readonly _state: State;
  private constructor(
    private readonly _url: string = "",
    private readonly _body: string = "",
  ) {}

  static create(): RequestBuilder<Unset> {
    return new RequestBuilder<Unset>();
  }

  // Only callable when State = Unset; returns a new type with WithUrl state
  setUrl(this: RequestBuilder<Unset>, url: string): RequestBuilder<WithUrl> {
    return new (RequestBuilder as unknown as new (u: string, b: string) => RequestBuilder<WithUrl>)(url, this._body);
  }

  // Only callable when State = WithUrl — adds the body
  setBody(this: RequestBuilder<WithUrl>, body: string): RequestBuilder<WithBody> {
    return new (RequestBuilder as unknown as new (u: string, b: string) => RequestBuilder<WithBody>)(this._url, body);
  }

  // Only callable when State = WithBody — fires the request
  send(this: RequestBuilder<WithBody>): Promise<Response> {
    return fetch(this._url);
  }
}

// Usage
const req = RequestBuilder.create()  // RequestBuilder<Unset>
  .setUrl("https://api.example.com") // RequestBuilder<WithUrl>
  .setBody('{"key":"value"}')        // RequestBuilder<WithBody>
  .send();                           // Promise<Response>  // OK

// const bad = RequestBuilder.create().send(); // error — send() not callable on RequestBuilder<Unset>
// const bad2 = RequestBuilder.create().setBody("x"); // error — setBody requires WithUrl state

// --- Simpler pattern: separate types per state ---
type DbClosed = { readonly _state: "closed" };
type DbOpen   = { readonly _state: "open"; query(sql: string): Promise<unknown[]> };

function openDb(): DbOpen {
  return { _state: "open", query: async (sql) => [] };
}

function closeDb(db: DbOpen): DbClosed {
  return { _state: "closed" };
}

const db = openDb();          // DbOpen
const result = db.query("SELECT 1"); // OK
const closed = closeDb(db);   // DbClosed
// closed.query("SELECT 1");  // error — query does not exist on DbClosed
```

## 4. Beginner Mental Model

Think of typestate as a **laminated badge system** in a building. A visitor with a `Lobby` badge cannot enter the server room — the method doesn't appear on their type. Handing the badge to security (`connect()`) swaps it for a `ServerRoom` badge. You can't enter the server room with the old badge, and you can't use the new badge where a `Lobby` badge is required. The compiler is the door scanner: it checks the badge type at every doorway. At runtime the badges are invisible — they cost nothing and leave no trace in the emitted JavaScript.

Coming from Rust: TypeScript has no ownership, so calling a transition method does **not** consume the old value. The old variable still exists with the old type in scope, and nothing prevents using it. Discipline (rebinding the variable) is required instead.

## 5. Interaction with Other Features

| Feature | How it composes |
|---|---|
| **Phantom / Erased Types** [-> T27](T27-erased-phantom.md) | Phantom type parameters are the mechanism that carries state information; they exist only in the type checker and are erased at runtime, adding zero overhead. |
| **Newtypes & Opaque Types** [-> T03](T03-newtypes-opaque.md) | Branded types (a technique from the newtype pattern) make phantom state parameters structurally distinct so TypeScript's structural typing cannot accidentally treat one state as another. |
| **Literal Types** [-> T52](T52-literal-types.md) | String literal types (e.g., `"open"`, `"closed"`) can serve as state tags when used as a discriminant field (`readonly _state: "open"`). They are simpler than brands but require a runtime-visible field. |
| **Generics and Bounds** [-> T04](T04-generics-bounds.md) | The state phantom is a generic parameter. `impl`-like specialization is done with overloaded interfaces or conditional types restricted to a particular state extends-bound. |
| **Type Narrowing** [-> T14](T14-type-narrowing.md) | After a state-transition function returns the new state type, the checker narrows the variable to the new state. Discriminated-union state models use narrowing directly; phantom-type models rely on the transition return type. |
| **Union / Intersection Types** [-> T02](T02-union-intersection.md) | A method that is valid in multiple states can accept a union: `db: Db<Connected \| Authenticated>`. Union state tags express "either state is acceptable" without duplicating the method. |
| **Callable Typing** [-> T22](T22-callable-typing.md) | State-dependent methods are expressed as method signatures that appear only on the type parameterized to a specific state; conditional availability is encoded in the type, not via runtime guards. |
| **Algebraic Data Types** [-> T01](T01-algebraic-data-types.md) | An alternative to phantom types: represent each state as a separate discriminated union variant, with state-specific methods implemented as freestanding functions that accept the correct variant. |

## 6. Gotchas and Limitations

1. **The phantom parameter must be *used*, not merely distinct** — two structurally identical state types (`type Closed = {}`, `type Open = {}`) are interchangeable, so brand them. But branding alone is not enough, and this is the failure that actually bites: a type parameter that appears nowhere in the type's members is ignored during structural comparison, so `Db<Closed>` and `Db<Open>` remain mutually assignable however distinct the brands are. Give the type a member that references the parameter — `declare private readonly _state: S`.
2. **No linear types — stale references survive transitions.** Unlike Rust, TypeScript has no ownership. After `const conn2 = conn.connect()`, the old `conn` still exists at its old type and its state-appropriate methods stay callable. Note that the obvious remedy does *not* work: `let conn = Db.open(); conn = conn.connect();` is rejected, because `conn` is inferred at the initial state and each state is a distinct type. Chain the transitions (`Db.open().connect().query(…)`) or scope each state to its own block, so the stale binding never outlives the transition.
3. **Interface merging trick is fragile** — the pattern of adding methods via `interface RequestBuilder<State extends ...>` relies on declaration merging; it is not always intuitive and can produce confusing error messages.
4. **No runtime enforcement** — typestate is purely a type-level fiction; a cast (`as any as RequestBuilder<WithBody>`) bypasses all safety. The pattern trusts that the API is not misused via unsound casts.
5. **Cannot store in homogeneous collections** — `Connection<Connected>` and `Connection<Authenticated>` are different types. A `Connection<Connected>[]` cannot hold authenticated connections. Use a discriminated-union wrapper or a base interface to hold mixed states, at the cost of losing state-specific method availability.
6. **Combinatorial state explosion** — multiple independent state dimensions (e.g., `Conn<Auth, Encrypted, Pooled>`) multiply the number of phantom type combinations. Prefer a single phantom union type or split state into separate helper builders when dimensions grow.
7. **Generic state parameters complicate type inference** — TypeScript sometimes widens the inferred state parameter; explicit type annotations at creation or cast-like helper functions (`as RequestBuilder<Unset>`) may be needed.
8. **Error messages are poor**, and which one you get depends on the encoding: `this:`-parameter gating (the technique used in this entry's examples) produces TS2684, "The 'this' context of type `RequestBuilder<Unset>` is not assignable to method's 'this' of type `RequestBuilder<WithBody>`", whereas a separate type per state produces TS2339, "Property 'query' does not exist on type 'DbClosed'". Neither says "you must call `setUrl` first"; documentation and naming conventions are essential.

## 7. Example A — File Handle with Read/Write Mode Enforcement

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

type ReadMode  = Brand<"read">;
type WriteMode = Brand<"write">;

class TypedFile<Mode> {
  // Phantom field — makes the Mode parameter structurally distinct
  declare private readonly _mode: Mode;
  private constructor(private readonly path: string) {}

  static openRead(path: string): TypedFile<ReadMode> {
    return new TypedFile<ReadMode>(path);
  }
  static openWrite(path: string): TypedFile<WriteMode> {
    return new TypedFile<WriteMode>(path);
  }

  // Mode-specific operations are gated by an explicit `this:` mode parameter
  readLine(this: TypedFile<ReadMode>): string {
    return "";
  }
  writeLine(this: TypedFile<WriteMode>, line: string): void {
    void this.path; void line;
  }
}

const rf = TypedFile.openRead("data.txt");
rf.readLine();         // OK
// rf.writeLine("x");  // error: writeLine not callable on TypedFile<ReadMode>

const wf = TypedFile.openWrite("out.txt");
wf.writeLine("hello"); // OK
// wf.readLine();       // error: readLine not callable on TypedFile<WriteMode>
```

## 8. Example B — Connection Protocol with Three-Phase Lifecycle

```typescript
declare const _state: unique symbol;
type StateTag<S extends string> = { readonly [_state]: S };

type Idle          = StateTag<"idle">;
type Connected     = StateTag<"connected">;
type Authenticated = StateTag<"authenticated">;

class HttpConn<S> {
  // Phantom field — makes the state parameter S structurally load-bearing
  declare private readonly _s: S;
  private constructor(private readonly host: string) {}

  static create(host: string): HttpConn<Idle> {
    return new HttpConn<Idle>(host);
  }

  // Each transition is gated by the `this:` state it requires
  connect(this: HttpConn<Idle>): HttpConn<Connected> {
    return new (HttpConn as unknown as new (h: string) => HttpConn<Connected>)(this.host);
  }
  authenticate(this: HttpConn<Connected>, token: string): HttpConn<Authenticated> {
    void token;
    return new (HttpConn as unknown as new (h: string) => HttpConn<Authenticated>)(this.host);
  }
  fetch(this: HttpConn<Authenticated>, path: string): Promise<string> {
    return Promise.resolve(this.host + path);
  }
  // disconnect is valid in either non-idle state — a union `this` type
  disconnect(this: HttpConn<Connected | Authenticated>): HttpConn<Idle> {
    return new (HttpConn as unknown as new (h: string) => HttpConn<Idle>)(this.host);
  }
}

// Valid sequence:
async function example() {
  const data = await HttpConn.create("api.example.com")
    .connect()
    .authenticate("tok-abc")
    .fetch("/users");
  void data;
  // HttpConn.create("x").fetch("/")  // error: fetch not callable on HttpConn<Idle>
}
```

## 9. Use-Case Cross-References

- [-> UC-01](../usecases/UC01-invalid-states.md) Prevent invalid states by making them unrepresentable in the type system
- [-> UC-08](../usecases/UC08-error-handling.md) Protocol violations become compile-time errors instead of runtime exceptions
- [-> UC-09](../usecases/UC09-builder-config.md) Builder APIs that enforce required configuration steps before building
- [-> UC-13](../usecases/UC13-state-machines.md) Encode state machine valid transitions so invalid transitions are compile errors

## 10. When to Use

- **Multi-step builders where order matters**: Form builders, query builders, HTTP request builders where methods must be called in specific order.
- **Resource lifecycle enforcement**: Database connections, file handles, network sockets where operations are only valid in certain states.
- **Protocol implementations**: TCP handshake, TLS negotiation, API authentication flows with strict state transitions.
- **Domain workflows**: Order processing (cart → checkout → paid), document approval pipelines, deployment stages.

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// Good fit: query builder with required .from() before .select()
type NoTable = Brand<"NoTable">;
type HasTable = Brand<"HasTable">;

class Query<State> {
  private fromTable: string = "";
  // Load-bearing: without a member that references State, Query<NoTable> and
  // Query<HasTable> are structurally identical and the ordering below is not enforced.
  declare private readonly _state: State;
  private constructor() {}
  static begin(): Query<NoTable> { return new Query<NoTable>(); }
}

declare function from<State>(q: Query<State>, table: string): Query<HasTable>;
declare function select<State extends HasTable>(q: Query<State>, columns: string[]): Query<HasTable>;

const result = select(from(Query.begin(), "users"), ["id", "name"]);

// @ts-expect-error — .select() before .from(): NoTable does not satisfy HasTable
const tooEarly = select(Query.begin(), ["id", "name"]);
```

## 11. When Not to Use

- **Simple state that doesn't affect API**: If state only changes internal behavior but method availability is the same.
- **Highly dynamic state**: When the number of states is unknown or user-defined at runtime.
- **Shared/collected resources**: Collections of the same resource in different states lose type safety or require unions.
- **Over-engineering 2-state cases**: A simple boolean property and runtime guard may be clearer than typestate.
- **Frequently changing state**: When the same value transitions between states repeatedly, reassigning variables becomes awkward.

```typescript
// Bad fit: simple toggle doesn't need typestate
class Bad {
  // No need for Open/Closed state types when methods are the same
}

// Better: just use a boolean
class Toggle {
  constructor(private readonly _opened: boolean) {}
  isOpen() { return this._opened; }
}
```

## 12. Antipatterns When Using Typestate

### A. Keeping stale references around

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };
type Closed = Brand<"closed">;
type Connected = Brand<"connected">;

// `_state` is what makes Conn<Closed> and Conn<Connected> distinct types;
// the `this:` parameters are what gate each method to its state.
interface Conn<S> {
  readonly _state: S;
  connect(this: Conn<Closed>): Conn<Connected>;
  close(this: Conn<Connected>): Conn<Closed>;
  query(this: Conn<Connected>, sql: string): Promise<unknown[]>;
}
declare const Db: { open(): Conn<Closed> };

// Antipattern: the old binding keeps its old type after the resource has moved on.
// TypeScript has no linear types, so nothing invalidates it.
async function stale(): Promise<void> {
  const conn = Db.open().connect();
  const closed = conn.close();
  void closed;
  // Still compiles — `conn` is still typed Conn<Connected> even though the
  // underlying connection is closed. The type system cannot see the transition.
  await conn.query("SELECT 1");
}
```

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };
type Closed = Brand<"closed">;
type Connected = Brand<"connected">;

interface Conn<S> {
  readonly _state: S;
  connect(this: Conn<Closed>): Conn<Connected>;
  close(this: Conn<Connected>): Conn<Closed>;
  query(this: Conn<Connected>, sql: string): Promise<unknown[]>;
}
declare const Db: { open(): Conn<Closed> };

// Fix: never give the intermediate a name that outlives it — chain the transitions,
// or scope each state to its own block.
//
// Reassigning a single `let` does NOT work, despite being the obvious guess:
//   let conn = Db.open();
//   conn = conn.connect();   // error — conn is Conn<Closed>, connect() returns Conn<Connected>
// The states are different types, which is precisely the point of the pattern.
async function scoped(): Promise<unknown[]> {
  return Db.open().connect().query("SELECT 1");
}
```

### B. Using plain type aliases instead of brands

```typescript
// Antipattern: structurally identical states, and an unused type parameter
type Closed = {};
type Open = {};
class Db<S> { }
declare let closed: Db<Closed>;
declare let open: Db<Open>;
closed = open; // compiles — nothing distinguishes the two states
```

```typescript
// Fix: BOTH halves are required, and the second is the one usually missed.
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// 1. Brand the markers so they are distinct types...
type Closed = Brand<"closed">;
type Open = Brand<"open">;

// 2. ...and reference the parameter in a member. An unused type parameter is ignored
//    during structural comparison, so Db<Closed> and Db<Open> would stay mutually
//    assignable however distinct the brands are.
class Db<S> {
  declare private readonly _state: S;
}

declare let closed: Db<Closed>;
declare let open: Db<Open>;
// @ts-expect-error — Db<Open> is not assignable to Db<Closed>
closed = open;
```

### C. Over-splitting states combinatorially

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// Antipattern: explosion of state combinations — one builder type per combination
type WithA = Brand<"a">;
type WithB = Brand<"b">;
type AB = Brand<"ab">;
type ABC = Brand<"abc">;

class BuilderA<S extends WithA> { }
class BuilderB<S extends WithB> { }
class BuilderAB<S extends AB> { }
class BuilderABC<S extends ABC> { }
```

```typescript
// Fix: encode dimension as a single union and one builder type
type Phase = "A" | "AB" | "ABC";
class Builder<S extends Phase> { }
```

## 13. Antipatterns Fixed by Typestate

### A. Runtime null checks for required initialization

```typescript
// no-DOM stub for fetch (these docs compile with --lib ES2022, no DOM)
interface Response { readonly status: number }
declare function fetch(url: string): Promise<Response>;

// Antipattern: runtime error if .url is undefined
class HttpBad {
  url: string | undefined;
  setUrl(url: string) { this.url = url; }
  send() {
    if (!this.url) throw new Error("url not set"); // runtime error
    return fetch(this.url);
  }
}
```

```typescript
interface Response { readonly status: number }
declare function fetch(url: string): Promise<Response>;

declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// Typestate fix: missing .url is a type error — send() is gated on HasUrl
type HasNoUrl = Brand<"noUrl">;
type HasUrl = Brand<"url">;

class Http<State> {
  declare private readonly _state: State; // phantom — makes State load-bearing
  private readonly _url = "";
  static begin(): Http<HasNoUrl> { return new Http<HasNoUrl>(); }

  setUrl(this: Http<HasNoUrl>, url: string): Http<HasUrl> {
    void url;
    return new (Http as unknown as new () => Http<HasUrl>)();
  }
  send(this: Http<HasUrl>): Promise<Response> {
    return fetch(this._url); // no null check needed
  }
}
```

### B. Invalid state transition via runtime guards

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// Antipattern: wrong order of calls caught at runtime
class StateMachineBad {
  private state = "idle";
  start() { if (this.state !== "idle") throw new Error(); this.state = "running"; }
  stop() { if (this.state !== "running") throw new Error(); this.state = "idle"; }
}
const m = new StateMachineBad();
m.stop(); // Throws runtime error

// Typestate fix: .stop() is only callable on the Running state
type Idle = Brand<"idle">;
type Running = Brand<"running">;

class StateMachine<S> {
  declare private readonly _s: S; // phantom — makes S load-bearing
  static idle(): StateMachine<Idle> { return new StateMachine<Idle>(); }

  start(this: StateMachine<Idle>): StateMachine<Running> {
    return new (StateMachine as unknown as new () => StateMachine<Running>)();
  }
  stop(this: StateMachine<Running>): StateMachine<Idle> {
    return new (StateMachine as unknown as new () => StateMachine<Idle>)();
  }
}

// StateMachine.idle().stop() // Type error: .stop() not callable on the Idle state
```

### C. Magic number or string state checks

```typescript
// Antipattern: error-prone string comparison
class Order {
  status: "pending" | "confirmed" | "shipped" = "pending";
  ship() {
    if (this.status === "confirmed") { // magic string, typos possible
      this.status = "shipped";
    }
  }
}
```

```typescript
declare const _brand: unique symbol;
type Brand<B> = { readonly [_brand]: B };

// Typestate fix: ship() is only callable on the Confirmed state
type Pending = Brand<"Pending">;
type Confirmed = Brand<"Confirmed">;
type Shipped = Brand<"Shipped">;

class Order<S> {
  declare private readonly _s: S; // phantom — makes S load-bearing
  static create(): Order<Pending> { return new Order<Pending>(); }

  confirm(this: Order<Pending>): Order<Confirmed> {
    return new (Order as unknown as new () => Order<Confirmed>)();
  }
  ship(this: Order<Confirmed>): Order<Shipped> {
    return new (Order as unknown as new () => Order<Shipped>)();
  }
}

// Order.create().ship() // error: ship() not callable on the Pending state
```

## Source Anchors

- [TypeScript Handbook — Declaration Merging](https://www.typescriptlang.org/docs/handbook/declaration-merging.html) (interface merging used for per-state methods)
- [TypeScript Handbook — Generics](https://www.typescriptlang.org/docs/handbook/2/generics.html)
- [TypeScript Deep Dive — Nominal Typing](https://basarat.gitbook.io/typescript/main-1/nominaltyping) (branded type technique)
- [Rust Design Patterns — Typestate](https://rust-unofficial.github.io/patterns/patterns/behavioural/typestate.html) (for comparison; same concept, stricter via ownership)

## Release history

The typestate pattern uses generic parameters, available in TypeScript 0.9 (2013), to carry a state through an API. String literal state tags became available in 1.8 (2016). TypeScript 2.0 (2016) added explicit `this` parameters, which allow a method to require a receiver in a particular state. [TypeScript 0.9 announcement](https://devblogs.microsoft.com/typescript/announcing-typescript-0-9/) [TypeScript 1.8 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-1-8.html) [TypeScript 2.0 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-0.html)
