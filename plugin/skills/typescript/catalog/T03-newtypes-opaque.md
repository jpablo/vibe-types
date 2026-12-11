# Branded & Opaque Types

> **Since:** TypeScript community pattern; `unique symbol` available since TypeScript 2.7

## 1. What It Is

TypeScript has no native `newtype` or `opaque type` keyword. The **branded type pattern** is the idiomatic workaround: intersect a base type with a phantom object type carrying a `unique symbol` brand property that never exists at runtime. Because `unique symbol` creates a globally unique type that cannot be constructed without explicit typing, two branded types over the same base — `UserId` and `OrderId`, both wrapping `string` — are structurally incompatible even though their runtime representation is identical. A **smart constructor** is a function (or namespace function) that validates a raw value and returns the branded type, serving as the single creation point. Some codebases use string-literal brands (`{ readonly __brand: "UserId" }`) instead of `unique symbol`; this is simpler but allows accidental brand forgery with an explicit cast.

Contrast this with plain **type aliases** (`type UserId = string`), which create a transparent synonym: the compiler treats `UserId` and `string` as identical everywhere. Aliases are appropriate for readability; branded types are required when you need the compiler to reject accidental mixing. See [→ T23](T23-type-aliases.md).

## 2. What Constraint It Lets You Express

**Two values with the same runtime representation are incompatible at compile time; passing a raw value where a branded type is required is a compile error.**

- `UserId` and `OrderId` are both `string` at runtime, but `function getUser(id: UserId)` rejects a plain `string` or an `OrderId`.
- The brand can encode validation: `type NonEmptyString = string & { readonly __brand: unique symbol }` is only constructible via a smart constructor that checks `s.length > 0`.
- Brands compose: `type PositiveInt = number & Branded<"PositiveInt">` can be further intersected with other brands.
- The smart constructor is the single enforcement point: once the brand is applied there, it propagates through the type system automatically.

## 3. Minimal Snippet

```typescript
// Unique-symbol brand helper
declare const __brand: unique symbol;
type Brand<B> = { readonly [__brand]: B };
type Branded<T, B> = T & Brand<B>;

// Two branded string types — incompatible despite same base
type UserId  = Branded<string, "UserId">;
type OrderId = Branded<string, "OrderId">;

// Smart constructors — the only way to create branded values
function makeUserId(raw: string): UserId {
  if (!raw.startsWith("usr_")) throw new Error("Invalid UserId");
  return raw as UserId; // safe: validated above
}

function makeOrderId(raw: string): OrderId {
  if (!raw.startsWith("ord_")) throw new Error("Invalid OrderId");
  return raw as OrderId;
}

function getUser(id: UserId): string {
  return `User: ${id}`;
}

const uid  = makeUserId("usr_42");
const oid  = makeOrderId("ord_99");

getUser(uid);         // OK
// getUser(oid);      // error — Argument of type 'OrderId' is not assignable to 'UserId'
// getUser("usr_42"); // error — Argument of type 'string' is not assignable to 'UserId'

// Simpler string-literal brand (allows forgery via cast, but more readable)
type Email = string & { readonly __brand: "Email" };
const forged = "bad" as Email; // OK at compile time — brand is not enforced at runtime
```

## 4. Interaction with Other Features

| Feature | How it composes |
|---|---|
| **Type Aliases** [→ T23](T23-type-aliases.md) | Type aliases (`type UserId = string`) are transparent: the compiler treats them as identical to the base type. Branded types are the opaque end of the spectrum — use aliases for readability, branded types when you need compile-time separation. |
| **Phantom / Erased Types** [→ T27](T27-erased-phantom.md) | Brands are a specific application of phantom types: the brand property exists in the type system only, never at runtime. The `unique symbol` technique is one way to create an uninhabitable phantom field. |
| **Refinement Types** [→ T26](T26-refinement-types.md) | Branded types approximate refinement types by encoding a predicate in the brand name and enforcing it in the smart constructor; unlike true refinement types the compiler does not verify the predicate itself. |
| **Discriminated Unions & ADTs** [→ T01](T01-algebraic-data-types.md) | ADT variants can carry branded field types: `{ kind: "order"; id: OrderId }` ensures that even after narrowing, the ID cannot be confused with a user ID. |
| **Callable Typing** [→ T22](T22-callable-typing.md) | Smart constructors are often expressed as overloaded functions or as a namespace+type pair, using call signatures to make the construction point explicit and testable. |
| **Encapsulation** [→ T21](T21-encapsulation.md) | Module boundaries enforce the smart-constructor pattern: export the branded `type` but keep the raw cast unexported. Callers can use the type in signatures but cannot mint values without going through the constructor. |
| **Literal Types** [→ T52](T52-literal-types.md) | String-literal brands (`{ readonly __brand: "Email" }`) use TypeScript's literal type system. Unique-symbol brands are stronger: each `unique symbol` declaration is a singleton type that cannot be constructed outside its declaration site. |

## 5. Gotchas and Limitations

1. **No runtime enforcement** — the brand is entirely erased at runtime. If you bypass the smart constructor with `as`, the brand offers no protection. Smart constructors are the discipline that makes the pattern safe.
2. **String-literal brands can be forged** — `"anything" as Email` compiles without error when the brand is a string literal field. `unique symbol` brands are harder to forge accidentally but require a shared declaration.
3. **JSON round-trips erase brands** — deserializing JSON always yields unbranded `string`/`number`/etc. You must re-validate and re-brand at the deserialization boundary.
4. **`unique symbol` must be `declare const`** — the brand symbol must be declared with `declare const`, not `const`, to avoid emitting a runtime value.
5. **Type errors can be verbose** — when a branded type mismatch occurs, the error message includes the phantom brand field, which can confuse developers unfamiliar with the pattern.
6. **Libraries may not accept branded types** — third-party APIs typed as accepting `string` will accept a `UserId` (because `UserId` structurally extends `string`), but APIs returning `string` will not automatically produce a `UserId`; you need an explicit re-brand.
7. **Arithmetic erases the brand** — `UserId(1) + UserId(2)` does not exist in TypeScript as a type-level concept, but for branded numbers: `type Milliseconds = Branded<number, "Milliseconds">; const a: Milliseconds = ...; const b: Milliseconds = ...; const c = a + b;` — `c` is inferred as `number`, not `Milliseconds`. Re-wrap explicitly if the result should remain branded: `(a + b) as Milliseconds`.
8. **No automatic method delegation** — unlike Rust newtypes or Haskell's `newtype deriving`, branded types provide no mechanism to automatically expose the underlying type's methods under the new name. The brand is an intersection, so the base type's methods are directly available — which can undermine the abstraction if you want to prevent certain operations.

## 6. Beginner Mental Model

Think of a branded type as a **colored sticker on a value**. A `UserId` is a `string` with a "user-id" sticker. The type checker can see the sticker and will complain if you try to use a "user-id" sticker where an "order-id" sticker is expected. At runtime, the sticker does not exist — it is purely a compile-time label.

The smart constructor is the **sticker gun**: it validates the value and applies the sticker. Once applied, the sticker travels with the value through the type system. `as UserId` is a manual sticker application — valid inside the constructor where validation has already happened, but dangerous if scattered through the codebase.

Coming from other languages:
- Rust: `struct UserId(String)` with a private field ≈ a branded type plus module-level encapsulation. Rust's version has stronger runtime guarantees; TypeScript's is zero-cost.
- Python `NewType`: same semantic goal, same zero-runtime-cost. Python has `isinstance` limitations; TypeScript has the same runtime-erasure limitation.
- Scala `opaque type`: enforced at module scope by the compiler; TypeScript relies on the discipline of not using `as` outside smart constructors.
- Flow: had a native `opaque type` keyword. TypeScript's branded pattern is the community-standard substitute.

## 7. Module-Level Encapsulation Pattern

Export the type but keep the raw cast inside the module boundary. Callers can use `UserId` in type positions but cannot create values without going through `make`:

```typescript
// userId.ts
declare const __userIdBrand: unique symbol;
export type UserId = string & { readonly [__userIdBrand]: true };

export function makeUserId(raw: string): UserId {
  if (!/^usr_\w+$/.test(raw)) throw new Error(`Invalid UserId: ${raw}`);
  return raw as UserId; // the only `as UserId` in the codebase
}

export function unwrapUserId(id: UserId): string {
  return id; // UserId extends string, so this is safe and implicit
}
```

```typescript
// elsewhere.ts — (UserId / makeUserId imported from "./userId" above; inlined here so the snippet stands alone)
declare const __userIdBrand: unique symbol;
type UserId = string & { readonly [__userIdBrand]: true };
declare function makeUserId(raw: string): UserId;

// The constructor is the intended entry point:
const id = makeUserId("usr_42");

// Note what the module boundary does NOT buy you: `as UserId` needs only the
// exported *type*, never the symbol, so a determined caller still forges one.
const forged = "not-a-user-id" as UserId; // compiles — no error

```

This is the closest TypeScript gets to Lean's `private` constructor or Rust's private field, but it is weaker than either: the boundary is a *convention*, enforced by review and lint rules (`no-unnecessary-type-assertion`, a ban on `as UserId` outside the constructor), not by the compiler. What keeping the symbol unexported actually prevents is *accidental* construction — writing the brand field by hand — and collisions between two independently-declared brands that happen to share a name.

## 8. Example A — Swapped-argument bug prevention

```typescript
declare const __brand: unique symbol;
type Brand<B> = { readonly [__brand]: B };
type Branded<T, B> = T & Brand<B>;

type UserId  = Branded<string, "UserId">;
type OrderId = Branded<string, "OrderId">;

declare function makeUserId(s: string): UserId;
declare function makeOrderId(s: string): OrderId;

function cancelOrder(orderId: OrderId, cancelledBy: UserId): void {
  console.log(`Order ${orderId} cancelled by ${cancelledBy}`);
}

const user  = makeUserId("usr_1001");
const order = makeOrderId("ord_5042");

cancelOrder(order, user);   // OK
// cancelOrder(user, order); // error: Argument of type 'UserId' is not assignable to 'OrderId'
```

## 9. Example B — Sanitized HTML (security use case)

Branded types work for safety invariants beyond IDs. Here the type encodes "this string has been HTML-escaped":

```typescript
declare const __safeHtmlBrand: unique symbol;
type SafeHtml = string & { readonly [__safeHtmlBrand]: true };

function escapeHtml(raw: string): SafeHtml {
  return raw
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;") as SafeHtml;
}

function renderPage(title: string, body: SafeHtml): string {
  // title is unescaped — intentional (we control it)
  // body is guaranteed to be escaped by the type system
  return `<html><head><title>${title}</title></head><body>${body}</body></html>`;
}

const userInput = "<script>alert('xss')</script>";

// renderPage("Home", userInput);       // error: 'string' is not assignable to 'SafeHtml'
renderPage("Home", escapeHtml(userInput)); // OK — must go through the sanitizer

// SafeHtml is still a string — existing string operations work:
console.log(escapeHtml(userInput).length); // OK
const log: string = escapeHtml(userInput); // OK — SafeHtml extends string
```

## Common Type-Checker Errors

### Passing base type where branded type is expected

```
Argument of type 'string' is not assignable to parameter of type 'UserId'.
  Type 'string' is not assignable to type '{ readonly [__brand]: "UserId"; }'.
```

**Cause:** You passed a raw value without wrapping it.
**Fix:** Pass the value through the smart constructor: `makeUserId(raw)`.

### Swapping two branded types of the same base

```
Argument of type 'OrderId' is not assignable to parameter of type 'UserId'.
  Type 'OrderId' is not assignable to type '{ readonly [__brand]: "UserId"; }'.
```

**Cause:** Two branded types built on the same base are not interchangeable. Arguments are in the wrong order.
**Fix:** Check parameter order and use the correct branded value.

### Arithmetic result is no longer branded

```
Type 'number' is not assignable to type 'Milliseconds'.
```

**Cause:** `a + b` where both are `Branded<number, "Milliseconds">` returns `number`, not `Milliseconds`.
**Fix:** Re-wrap: `(a + b) as Milliseconds` inside a function that semantically validates this is correct.

## 10. Use-Case Cross-References

- [→ UC-01](../usecases/UC01-invalid-states.md) Prevent mixing of semantically distinct IDs or values with the same runtime type
- [→ UC-02](../usecases/UC02-domain-modeling.md) Model domain primitives (UserId, OrderId, Email) as incompatible types
- [→ UC-09](../usecases/UC09-builder-config.md) Smart constructors as the branded-type equivalent of validated builder steps

## 11. When to Use

Use branded types when you need compile-time separation of semantically distinct values that share the same runtime representation:

```typescript
// Different semantic meanings for same runtime type
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

type Celsius  = Branded<number, "Celsius">;
type Fahrenheit = Branded<number, "Fahrenheit">;

function convertToF(c: Celsius): Fahrenheit {
  return ((c * 9/5) + 32) as Fahrenheit;
}

function roomTemp(f: Fahrenheit): number { return f; }
// roomTemp(20);         // error: number is not Fahrenheit
// roomTemp(convertToF(20 as Celsius)); // OK
```

## 12. When Not to Use

**Don't use** for values that don't need compile-time enforcement. Simple type aliases are clearer:

```typescript
// Bad: overkill for simple naming
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

type StreetAddress = Branded<string, "StreetAddress">;
type ZipCode       = Branded<string, "ZipCode">;
```

```typescript
// Good: alias for readability
type StreetAddress = string;
type ZipCode       = string;

function mailTo(address: StreetAddress, zip: ZipCode) {
  // Runtime validation if needed
  if (zip.length !== 5) throw new Error("Invalid ZIP");
}
```

**Don't use** when the semantic difference is trivial and errors are easily caught by tests:

```typescript
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

// Unnecessary: "foo" and "bar" errors are obvious
type ButtonLabel = Branded<string, "ButtonLabel">;
type InputLabel  = Branded<string, "InputLabel">;
```

## 13. Antipatterns When Using Branded Types

### Antipattern 1: Scattering `as` casts instead of routing through the constructor

Forging a branded value takes one `as`, and no amount of hiding the brand symbol prevents it —
the cast needs only the exported type. So the discipline, not the encapsulation, is what holds:

```typescript
declare const __userBrand: unique symbol;
export type UserId = string & { readonly [__userBrand]: true };
export declare function makeUserId(raw: string): UserId;

// ❌ Bypasses validation — and compiles whether or not __userBrand is exported
const forged = "hacked" as UserId;
```

```typescript
declare const __userBrand: unique symbol;
export type UserId = string & { readonly [__userBrand]: true };
export declare function makeUserId(raw: string): UserId;

// ✅ One validated entry point; every other `as UserId` is a review/lint failure
const id = makeUserId("usr_42");
```

Keeping the symbol unexported is still worth doing — it stops callers writing the brand field by
hand, and keeps two libraries' `UserId` brands from colliding — but it is not a forgery barrier.

### Antipattern 2: Bypassing smart constructors

```typescript
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

type Age = Branded<number, "Age">;

// ❌ Scattered `as` casts
const age1 = 25 as Age;
const age2 = Math.floor(Math.random() * 100) as Age;

// ✅ Single validation point
function makeAge(n: number): Age {
  if (n < 0 || n > 150) throw new Error("Invalid age");
  return n as Age;
}
```

### Antipattern 3: Forgetting JSON deserialization

```typescript
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };
type UserId = Branded<string, "UserId">;
declare function makeUserId(raw: string): UserId;

// ❌ Re-branding parsed data without validating it
function loadUserBad(json: string): { id: UserId } {
  const data = JSON.parse(json);
  return { id: data.id as UserId }; // unsafe — the brand is a lie
}

// ✅ Re-validate at the deserialization boundary.
// Annotate as `unknown`: JSON.parse returns `any`, which would let an
// unvalidated `data.id` slide into makeUserId with no complaint.
function loadUserGood(json: string): { id: UserId } {
  const data: unknown = JSON.parse(json);
  if (typeof data !== "object" || data === null || !("id" in data) || typeof data.id !== "string") {
    throw new TypeError("malformed user");
  }
  return { id: makeUserId(data.id) };
}
```

## 14. Antipatterns Where Branded Types Fix Them

### Antipattern: Function with ambiguous parameters

```typescript
// ❌ Easy to swap arguments
function setPermissions(user: string, role: string): void {}

setPermissions("admin", "alice"); // reversed!
```

```typescript
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

// ✅ Branded types catch it
type Username  = Branded<string, "Username">;
type RoleName  = Branded<string, "RoleName">;

declare function makeUsername(s: string): Username;
declare function makeRoleName(s: string): RoleName;

function setPermissions(user: Username, role: RoleName): void {}
const u = makeUsername("alice");
const r = makeRoleName("admin");
// setPermissions(r, u); // error: types incompatible
```

### Antipattern: Magic numbers without units

```typescript
// ❌ What units? Milliseconds? Seconds?
function setDelay(delay: number): void {}
setDelay(1000); // 1 second? 1000 seconds?
```

```typescript
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

// ✅ Branded type encodes units
type Milliseconds = Branded<number, "Milliseconds">;
function setDelay(delay: Milliseconds): void {}

const TEN_SECONDS = 10 * 1000 as Milliseconds;
setDelay(TEN_SECONDS); // clear intent
// setDelay(1000); // error: number is not Milliseconds
```

### Antipattern: Unsafe HTML interpolation

```typescript
// ❌ XSS vulnerability
function render(userContent: string): string {
  return `<div>${userContent}</div>`; // vulnerable
}
render("<script>alert('xss')</script>");
```

```typescript
declare const __safeBrand: unique symbol;

// ✅ Requires sanitized content
type SafeHtml = string & { readonly [__safeBrand]: true };
function escape(s: string): SafeHtml {
  return s.replace(/</g, "&lt;") as SafeHtml;
}
function render(content: SafeHtml): string {
  return `<div>${content}</div>`; // safe
}
// render("<script>..."); // error: must escape first
```

### Antipattern: Enum values without type safety

```typescript
// ❌ Can pass invalid strings
enum Currency { USD = "USD", EUR = "EUR" }
function getPrice(currency: string): number {
  return 0;
}
getPrice("BTC"); // compiles, but runtime fails
```

```typescript
declare const __brand: unique symbol;
type Branded<T, B> = T & { readonly [__brand]: B };

// ✅ Branded enum
type Currency = Branded<"USD" | "EUR", "Currency">;
function makeCurrency(s: "USD" | "EUR"): Currency {
  return s as Currency;
}
function getPrice(currency: Currency): number {
  return 0;
}
// getPrice("BTC"); // error
getPrice(makeCurrency("USD")); // OK
```

## Release history

TypeScript 1.6 (2015) added intersections, which let an alias combine a base type with a brand. TypeScript 2.7 (2018) added `unique symbol`, so a declaration can supply a distinct symbol type for a brand. The branded type is an encoding built from these features. [TypeScript 1.6 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-1-6.html) [TypeScript 2.7 release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-7.html)
