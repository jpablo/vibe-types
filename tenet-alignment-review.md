# Tenet alignment review of the language skills

Date: 2026-12-15. Tenet text: release 1.13.1 (`docs/core-tenets.md`).

## Scope and method

The "Core tenets" section of each language guide is current. `make tenets-check` passes. This review checks the
pages that the `→` links of each tenet point to (`docs/tenet-links.json`), and the rest of each `SKILL.md`.

Five reviews ran, one for each language. Each review read the linked pages in full. I checked the main findings of
each review against the pages. The reviews edited no files and did not run the snippet verifier.

IDs: `S` Scala 3, `R` Rust, `P` Python, `L` Lean, `TS` TypeScript. Each path is relative to
`plugin/skills/<language>/`, unless it starts with `docs/`.

Count: 71 findings, plus one note outside the linked pages. P16 comes from the list of unlinked tenets.

## 1. Effect outcomes (tenet 11): no page models a lost reply

Tenet 11 links to `usecases/UC08-error-handling.md` in all five languages. No UC08 page has an unknown outcome for a
lost reply, a rule for a safe retry, or a case for an unrecognized reply. A reader can retry a write that possibly
succeeded, and the write then occurs two times.

- **L2, R2, S4, TS3, P6** — `usecases/UC08-error-handling.md`. Add one pattern with the outcomes `Applied`,
  `Rejected(reason)`, `Unknown(requestId)`, and `Unrecognized(status, raw)`. Map a timeout after the send to
  `Unknown`. Retry `Unknown` only when the receiver checks the request ID; otherwise query the status or keep the
  outcome for reconciliation.
- **P9** (also tenet 6) — `usecases/UC21-concurrency.md:63-73`. `retry` repeats any callable on any `Exception`, with
  no time limit. Retry only one named transient error and only an idempotent call. Put a timeout on each attempt.
- **P7** (also tenet 13) — `usecases/UC11-effect-tracking.md:384-389`, `:177`; `catalog/T12-effect-tracking.md:644`.
  Only 404 is an error, so a 500 body becomes user data. `case _: pass` drops a malformed reply. Map other statuses to
  `Unexpected(status, body)`, and a malformed reply to `Malformed(raw)`.
- **Note outside the linked pages** — Rust `catalog/T01-algebraic-data-types.md:204` has
  `DatabaseError::Timeout => retry()`. This retries a timed-out operation with no idempotency guarantee.

## 2. Wire contracts (tenet 14): no version, and unknown fields disappear

- **S3** — `usecases/UC19-serialization.md:40`. `Config` has no version, and the derived circe decoder drops unknown
  fields. Add a `version` field and check it first. Use `ConfiguredCodec` with `withStrictDecoding`. Add a test where
  an extra field gives a `Left`.
- **R4** — `usecases/UC19-serialization.md:126`. No wire format has a version, and the page has no test between
  versions. Add a versioned envelope (`#[serde(tag = "v")]`) and a test where the new consumer decodes a V1 message.
  State the contract for an unknown `Event` variant.
- **R3** (also tenet 13) — `usecases/UC19-serialization.md:40-41`. `#[serde(default)] role: String` makes an absent or
  misspelled key into `""`. Serde also ignores unknown fields. Add `#[serde(deny_unknown_fields)]`, and use
  `role: Option<Role>` with a default that the boundary applies and reports.
- **TS4** — `usecases/UC19-serialization.md:181`. No wire format has a version. Add `v: z.literal(1)` and a
  `z.discriminatedUnion("v", …)` over two versions. Add a test where a v2 consumer decodes a v1 message.
- **TS1** (also tenet 13) — `usecases/UC19-serialization.md:309`, `:297-300`, `:314`, `:452`. `ConfigSchema.partial()`
  keeps the defaults, so a PATCH resets three fields. `.strip()` drops a misspelled key, and the default then applies
  with no report. Declare the shape with no defaults in `z.strictObject`. Apply the defaults in one function that
  returns the keys it filled. Replace the `.strip()` advice with `.strict()`.
- **L3** — `usecases/UC19-serialization.md:129-136`. `Header.decode` reads the version byte but accepts each value.
  Return `Except String Header`, and reject an unsupported version. Use `if h : bs.size ≥ 5` in place of `get!`.
- **L10** (also tenet 13) — `usecases/UC19-serialization.md:41-45`. The derived `FromJson` ignores unknown fields and
  accepts each `Nat` as a port. Add a gotcha, and show a range check in a custom instance.
- **P16** — Python has no serialization use case and no tenet 14 link. `usecases/UC02-*` section C types JSON as
  a `TypedDict` with no check. Add a new use case with a versioned message and a version check. Keep the raw
  data of each unknown variant. Test each pair of a producer version and a consumer version.

## 3. Defaults, repairs, and errors (tenet 13): silent fallbacks

- **S2** (also tenets 3, 6, 4) — `usecases/UC11-effect-tracking.md:90`, `:93`, `:121`. An absent `db.url` selects an
  in-memory database. `.toInt` throws on a bad value. Parse the map once at the boundary into `DbConfig` through
  `Either`, and name the key in each error.
- **L1** — `usecases/UC08-error-handling.md:68-69`. `catch _ => return fallback` turns each error, also an IO failure,
  into the fallback. Return the default as its own case, and catch only the "absent" error.
- **S5** — `usecases/UC08-error-handling.md:53`, `:135-137`. The error message becomes the success value. Return
  `Either[ValidationError, String]`. In `riskyOp`, catch `NonFatal(e)` and return `Left(e)`.
- **S6** (also tenet 6) — `catalog/T12-effect-tracking.md:138`. `LimitExceeded` becomes `-1.0`, a valid `Double`.
  Return `Either[LimitExceeded, Double]`.
- **S10** (also tenet 6) — `catalog/T34-never-bottom.md:127`, `:92`. The fix for a null name is `"unknown"`, and the
  other fix, `.nn`, throws. Suggest `.toRight("name: missing")`. Say that `Nothing` is for a branch that cannot run.
- **S11** — `usecases/UC01-invalid-states.md:157`, `:188`. The job parser stops at the first bad step. Collect all
  field errors with `Either[NonEmptyList[FieldError], A]`.
- **R12** — `usecases/UC08-error-handling.md:26-27`. `Io(#[from] io::Error)` does not name the path, and
  `ConfigMissing` is never used. Add the path to the error, and map `NotFound` to `ConfigMissing(path)`.
- **TS9** — `usecases/UC21-concurrency.md:663`, `:305-308`. A failed fetch becomes `null` or `[]`, and the cause is
  lost. Map a failure to `{ kind: "unavailable"; cause: unknown }`.
- **TS12** — `usecases/UC01-invalid-states.md:178`; `usecases/UC08-error-handling.md:210`. The email parser trims and
  lowercases the input with no report. Reject white space at the start or the end. Lowercase only the domain.
- **P12** — `usecases/UC01-invalid-states.md:211`. `Invalid("Invalid job fields")` names no field and no cause. Return
  `Invalid(field, cause)`, and add `UnknownKind(kind, raw)`.
- **L8** (also tenet 6) — `catalog/T28-termination.md:76`. "it may return a default when fuel runs out". Return
  `Option` or an `outOfFuel` case.

## 4. Total functions (tenet 6): wildcards, panics, and unbounded loops

- **R1** (also tenets 9, 13) — `usecases/UC13-state-machines.md:86`, `:126`. `(state, _) => state` ignores an illegal
  step with no report, and hides a new `Action`. Return `Result<Self, (Self, Action)>` and list the invalid pairs.
- **L9** — `usecases/UC01-invalid-states.md:28`. `| _ => throw …` over a closed set. Match each state explicitly.
- **TS7** — `usecases/UC03-exhaustiveness.md:166`, `:272`, `:290`, `:372`. A `default:` fallback over a closed union,
  with the advice "Do NOT use assertNever here". Parse external data into `Known | { kind: "unknown"; raw }`, and then
  use `assertNever`.
- **P11** — `usecases/UC03-exhaustiveness.md:228-229`, `:43`; `catalog/T12-effect-tracking.md:715`. `case _` over the
  closed union `WindowEvent`. Add an `UnknownEvent(type, raw)` variant and match it explicitly.
- **R9** (also tenet 3) — `usecases/UC01-invalid-states.md:23`, `:68`. `Guess::new` uses `assert!` and panics on bad
  input. Return `Result<Self, GuessError>`.
- **R11** (also tenet 3) — `catalog/T58-witness-evidence.md:99`. `connect_rw` panics on an empty password. Return
  `Result<Connection<ReadWrite>, AuthError>`.
- **R10** — `catalog/T34-never-bottom.md:35`, `:45`. A parse helper calls `process::exit(1)`. Return a `Result`, and
  call `exit` only in `main`. Say that a `!` arm makes a function partial.
- **P10** — `catalog/T12-effect-tracking.md:419-425` (also `:31`), `catalog/T34-never-bottom.md:24`, `:480-504`,
  `usecases/UC11-effect-tracking.md:41`, `catalog/T14-type-narrowing.md:23`, `usecases/UC03-exhaustiveness.md:56`.
  `"²".isdigit()` is true, and `int("²")` raises. `all([])` is true, so `data[0]` raises. T34 calls the function that
  returns `None` "BAD" and prefers a function that raises. Use `try: int(raw)` with `except ValueError`, check for
  empty input, and reverse the T34 verdict.
- **L6** — `catalog/T51-totality.md:32-35`, `:45`, `:83-87`; `catalog/T28-termination.md:20`, `:82`;
  `catalog/T12-effect-tracking.md:44`. `serve` puts each request back on the queue forever. `repl` loops at full CPU
  after EOF, because `getLine` returns `""`. Stop `repl` on an empty line, and add a bounded `serve` with a
  `.limitReached` case.
- **L7** (also tenet 13) — `catalog/T32-immutability-markers.md:24`, `:92`. The page says that `panic!` aborts. It
  prints a message and returns `default`, as `catalog/T34-never-bottom.md:58` says. Correct the text.
- **TS10** — `usecases/UC21-concurrency.md:902`, `:446-454`. The "fix" for the poll loop removes the attempt limit, and
  `paginatePosts` loops forever on a repeated cursor. Keep `maxAttempts`, add `maxPages` and a set of seen cursors,
  and return `{ kind: "limitReached" }`.
- **TS14** (link) — `docs/tenet-links.json`, key `typescript`.`6`. UC03 covers only case coverage. After TS10, add
  `usecases/UC21-concurrency.md`.

## 5. Parsed values (tenet 3): checks that a caller can bypass

- **S1** (also tenet 10) — `catalog/T58-witness-evidence.md:81`, `:53`. `given IsAdmin[Permission.Admin.type]` is
  global, and the trait is open, so each caller can make the proof. Use `final class IsAdmin private ()`, created only
  by `IsAdmin.check(user)`. Correct "You never forge badges yourself".
- **S12** — `catalog/T26-refinement-types.md:16`. Iron `assume` and refined `Refined.unsafeApply` skip the check. Add
  a gotcha.
- **R13** — `catalog/T03-newtypes-opaque.md:58`. A derived `Deserialize` skips `Email::parse`. Say so, and point to
  `#[serde(try_from = "String")]`.
- **L14** — `usecases/UC08-error-handling.md:55-58`. `parsePort` checks the range and returns a raw `Nat`. Return a
  subtype.
- **L13** (gap) — `catalog/T26-refinement-types.md:84`. No example parses runtime input. Add
  `parsePos (s : String) : Except String PosNat`.
- **TS8** — `usecases/UC08-error-handling.md:432`, `:102`. `parseInt` accepts "3xy" as 3 and gives `NaN` for "abc".
  Check `/^\d+$/` first, then use `Number(raw)`.
- **TS11** — `usecases/UC19-serialization.md:365`, `:373`; `usecases/UC08-error-handling.md:317`;
  `usecases/UC21-concurrency.md:592`. The reviver casts after only an `in` check, and two functions return `any` as
  typed values. Use `MoneySchema.safeParse` in the reviver, make the `Money` constructor private, and parse the other
  two values with a schema.
- **P1** — `catalog/T26-refinement-types.md:389`, `:457`, `:493`. The checker sees an `Annotated` alias as `str`, so a
  raw string reaches code that skips the check. Pass the validated model, or a frozen class that checks in its
  constructor.
- **P2** (also tenets 7, 13) — `catalog/T26-refinement-types.md:288`; `catalog/T03-newtypes-opaque.md:357-379`.
  Pydantic models are mutable by default and do not check an assignment, and `extra="ignore"` drops unknown fields.
  Add `ConfigDict(frozen=True, extra="forbid")`, and use `@dataclass(frozen=True)`.
- **P3** — `usecases/UC08-error-handling.md:208-216`; `usecases/UC01-invalid-states.md:312-318`;
  `catalog/T03-newtypes-opaque.md:525-544`. `Age(-5)`, `UserId("")`, and `CurrencyCode("BTC")` bypass the check, and
  `UserId.parse` checks the length before `strip`. Check the final value in `__post_init__` of a frozen dataclass. Say
  that a `NewType` cannot block a direct call.
- **P4** — `catalog/T26-refinement-types.md:148`; `catalog/T34-never-bottom.md:178`;
  `usecases/UC08-error-handling.md:235`; `catalog/T12-effect-tracking.md:642`. One validator returns only a boolean.
  Three functions return unchecked JSON as a typed dict. Return a frozen value or field errors.
- **P13** (tenet 2) — `usecases/UC01-invalid-states.md:642-644`, `:602-618`. The types accept a POST with no body, and
  `kind: str` accepts `Paid(kind="refunded")`. Remove the `body` default, and type `kind` as `Literal["paid"]`.

## 6. Immutable values (tenet 7): read-only views called immutable

- **R6** — `catalog/T32-immutability-markers.md:20`, `:66`. "Functions taking `&self` cannot modify the struct", but
  Example A at lines 80-81 does that through a `Cell`. Say that `&T` forbids a change only for a type with no interior
  mutability.
- **S9** — `catalog/T32-immutability-markers.md:47`, `:77`. The page does not say that `scala.collection.Seq`, `Map`,
  `Iterable`, and `Array` can be mutable. Line 77 is false for `List[ArrayBuffer[Int]]`. Add a gotcha, and recommend
  `scala.collection.immutable` types or `IArray` for fields.
- **TS5** — `usecases/UC06-immutability.md:542`, `:34`, `:252`, `:571`. The comment says that `item.price *= discount`
  is an error on `ReadonlyArray<Item>`, but it compiles. Use `ReadonlyArray<Readonly<Item>>` with a
  `@ts-expect-error` line. Change "true immutability" to "prevents writes through this reference". Also change
  `SKILL.md:116` ("prevent mutation after construction").
- **P15** (link, also tenet 8) — `catalog/T32-immutability-markers.md:277`, `:129-132`. "Use a frozen dataclass or
  frozenset for true immutability" calls a shallow freeze true immutability, and `_registry` has no owner. Correct the
  text, and add `usecases/UC06-immutability.md` and `catalog/T31-record-types.md` to the python key `7` in
  `docs/tenet-links.json`. Also change `SKILL.md:113`, which says that a frozen dataclass and `Final` values "cannot be
  modified after declaration".

## 7. Lifecycles (tenet 9): an old handle can still act

- **TS6** — `usecases/UC13-state-machines.md:391`, `:159`, `:209-218`, `:422`; `usecases/UC01-invalid-states.md:261`.
  TypeScript accepts a second `payOrder(pending, …)`, and the closed sockets and `File<S>` accept calls. State that
  TypeScript cannot prevent reuse. Keep one state cell for each resource and check it in each method. Let the owner
  reject a second payment for the same `orderId`.
- **P5** — `usecases/UC13-state-machines.md:613`, `:247`. "Cannot call edit after publish - type error at compile
  time" is false, because the caller keeps the old `EditorSafe[Draft]`. The `str` overload accepts `commit("none")`.
  Add a `_spent` flag that each transition checks and sets, and remove the `str` overloads.
- **S7** (gap) — `usecases/UC13-state-machines.md:81`. The page names the reuse risk but gives no runtime check. Add
  a generation number that the owner keeps and each operation checks.
- **L12** (gap) — `usecases/UC13-state-machines.md:37`. The same gap. Add an owner that keeps the state in an
  `IO.Ref`, and reject a stale handle.

## 8. Tasks and resources (tenet 12): lost cleanup errors

- **TS2** (also tenet 11) — `usecases/UC21-concurrency.md:384`, `:326`, `:349-356`, `:549`. `runPair` (the example
  that `SKILL.md:12` names) discards the outcomes of the sibling tasks. `withTimeout` throws "Timed out" even when the
  task succeeded. Report the late errors with `AggregateError`, attach the late result to the timeout error, and point
  `parallel` to `runPair`.
- **P8** — `usecases/UC21-concurrency.md:234-237`, `:161`. The "fix" with `gather` does not stop the other tasks
  after a failure, and it loses their errors. Use `asyncio.TaskGroup` with a `Semaphore`, and raise each outcome that is
  not `CancelledError`.
- **S8** — `usecases/UC21-concurrency.md:74`. In Cats Effect, an error in an `onCancel` finalizer goes only to
  `reportFailure`, so the owner does not see a failed cleanup. Complete a `Deferred` with `cleanup.attempt`, and let
  the owner read it. State the rule.
- **L4** — `examples/ScopedWriter.lean:6-7` (linked from `usecases/UC11-effect-tracking.md:95`). When `use` and
  `release` both throw, only the release error comes back. Keep both errors, and add a test where `release` throws.
- **L5** (gap) — `usecases/UC11-effect-tracking.md:95`. The page covers resources but not tasks. Add an
  `IO.asTask` example that cancels and waits for the task in `finally`, and reports its result.
- **R5** (link and gap) — `usecases/UC20-ownership-apis.md:5`. UC20 covers only memory ownership. Change the rust key
  `12` in `docs/tenet-links.json` to `usecases/UC21-concurrency.md`. Add to UC21 that `Drop` discards a cleanup error,
  and show an explicit `flush()?` or `into_inner()`.

## 9. Pure decisions and authority (tenets 4 and 10)

- **L11** — `catalog/T12-effect-tracking.md:13`, `:62`; `usecases/UC11-effect-tracking.md:5`, `:34`. "The type
  signature declares exactly which effects a function may use", but `IO` permits each effect. UC11 Pattern B logs in
  `StateT (List String) IO`. Correct the sentence, and use `StateM (List String)`.
- **S13** — `catalog/T12-effect-tracking.md:17`. The page does not say that `A -> B` still permits untracked global
  effects. Add a gotcha: capture checking tracks only capability values.
- **TS13** — `usecases/UC13-state-machines.md:132`, `:136`. The transitions read `Date.now()`. Pass `now` and
  `orderId` in from the boundary.
- **R7, L15, P14** (gaps) — `usecases/UC11-effect-tracking.md` (Rust, Lean, Python). No page shows a pure decision
  that gets the time from the boundary. Add one small example, for example `decide(now, due) -> Action`.
- **R8, P14** (gaps) — `catalog/T12-effect-tracking.md` (Rust, Python). No example passes a narrow interface in place
  of ambient authority. Add a one-method `Clock` trait or `Protocol` parameter.

## 10. Tenets with no linked page

| Tenet | Scala 3 | Rust | Python | Lean | TypeScript |
|-------|---------|------|--------|------|------------|
| 1 | none | none | none | partial (UC12, T29) | none |
| 4 | linked | linked | linked | linked | none |
| 5 | none | partial (T26 example) | none | partial (`examples/QueueClient.lean`) | none |
| 8 | partial (T12, UC21) | linked | none | none | none |
| 10 | linked | linked | linked | linked | none |
| 13 | partial (UC01 §6) | none (UC16 contradicts it) | none | linked, partial | none (UC16 has silent `??` defaults) |
| 14 | linked | linked | none | linked | linked |

Rust `usecases/UC16-nullability.md:39-52` repairs port 0 to 80 and applies `unwrap_or_default` with no report. These
pages are not linked, but they contradict tenet 13.
