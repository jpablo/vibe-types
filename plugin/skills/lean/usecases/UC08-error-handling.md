# Error Handling

## The constraint

Handle errors in a type-safe way so the compiler tracks which operations can fail and how. Choose between `Except` for typed error channels, `Option` for simple absence, and `MonadExcept` for polymorphic error propagation in `do` blocks.

## Feature toolkit

- [→ T05-type-classes](../catalog/T05-type-classes.md) — `MonadExcept` and `MonadExceptOf` define error handling as a type-class interface.
- [→ T01-algebraic-data-types](../catalog/T01-algebraic-data-types.md) — Inductive error types with exhaustive matching on error variants.
- [→ T31-record-types](../catalog/T31-record-types.md) — Structures carry error context alongside failure reasons.

## Patterns

### Pattern A — Except for typed error channels

`Except` is the standard pure error monad: `Except ε α` is either `.ok a` or `.error e`.

```lean
inductive AppError where
  | notFound (key : String)
  | unauthorized (user : String)
  | rateLimited (retryMs : Nat)

def lookupUser (id : String) : Except AppError String :=
  if id == "42" then .ok "Alice"
  else .error (.notFound id)

def requireAdmin (user : String) : Except AppError Unit :=
  if user == "Alice" then .ok ()
  else .error (.unauthorized user)

-- Compose with do notation — errors short-circuit:
def adminLookup (id : String) : Except AppError String := do
  let user ← lookupUser id
  requireAdmin user
  return s!"admin:{user}"
```

### Pattern B — Option vs Except

Use `Option` when the only failure mode is "absent." Use `Except` when the caller needs to know *why* something failed.

```lean
-- Option: simple absence
def findFirst (xs : List Nat) (p : Nat → Bool) : Option Nat :=
  xs.find? p

-- Convert between them:
def optionToExcept (msg : String) : Option α → Except String α
  | some a => .ok a
  | none   => .error msg

-- Except: informative failure. The result keeps the range proof.
abbrev Port := { n : Nat // 0 < n ∧ n < 65536 }

def parsePort (s : String) : Except String Port := do
  let n ← optionToExcept s!"not a number: {s}" s.toNat?
  if h : 0 < n ∧ n < 65536 then return ⟨n, h⟩
  else throw s!"port out of range: {n}"

#guard (parsePort "443").toOption.map (·.val) == some 443
#guard (parsePort "0").toOption.isNone
```

`parsePort` returns a `Port`, so the code that uses the port does not check the range again.

### Pattern C — MonadExcept for polymorphic error handling

Let the monad determine its error type. `IO` uses `IO.Error`, and `Except FetchError` uses `FetchError`. This caller applies the fallback only when the key is absent. The result tells the caller that the fallback applies. Each other error, for example an IO failure, goes to the caller unchanged.

```lean
inductive Fetched where
  | found (value : Nat)
  | defaulted (value : Nat)  -- the key is absent, so the fallback applies
  deriving BEq, Repr

def fetchOrDefault [Monad m] [MonadExcept ε m] (isAbsent : ε → Bool)
    (fetch : String → m Nat) (key : String) (fallback : Nat) : m Fetched :=
  tryCatch (.found <$> fetch key) fun e =>
    if isAbsent e then pure (.defaulted fallback) else throw e

inductive FetchError where
  | missing (key : String)
  | unavailable (reason : String)

def isMissing : FetchError → Bool
  | .missing _     => true
  | .unavailable _ => false

def pureFetch (key : String) : Except FetchError Nat :=
  if key == "a" then .ok 42
  else if key == "down" then .error (.unavailable "store offline")
  else .error (.missing key)

#guard (fetchOrDefault isMissing pureFetch "a" 7).toOption == some (.found 42)
#guard (fetchOrDefault isMissing pureFetch "b" 7).toOption == some (.defaulted 7)
#guard (fetchOrDefault isMissing pureFetch "down" 7).toOption == none  -- the error goes to the caller

def ioFetch (key : String) : IO Nat :=
  if key == "a" then pure 42 else throw (.noFileOrDirectory key 2 "no such key")

def ioAbsent : IO.Error → Bool
  | .noFileOrDirectory .. => true
  | _                     => false

#eval fetchOrDefault ioAbsent ioFetch "b" 0  -- => Fetched.defaulted 0
```

### Pattern D — try/catch in do blocks

Read the bytes directly to get the file size. Return the original IO error when the file cannot be read.

```lean
def processFile (path : System.FilePath) : IO (Except IO.Error Nat) := do
  try
    let bytes ← IO.FS.readBinFile path
    return .ok bytes.size
  catch e =>
    return .error e
```

### Pattern E — Custom error hierarchies

Combine inductive error types with `Except` for domain-specific error handling with exhaustive matching.

```lean
inductive DbError where
  | connectionFailed (host : String)
  | queryFailed (sql : String) (reason : String)
  | timeout (ms : Nat)

def handleDbError (e : DbError) : String :=
  match e with
  | .connectionFailed h  => s!"cannot connect to {h}"
  | .queryFailed sql r   => s!"query failed: {sql} ({r})"
  | .timeout ms          => s!"timed out after {ms}ms"
  -- removing any branch → "missing cases" error
```

### Pattern F — Outcomes of a remote write

A write to a remote service has more outcomes than success and failure. When no reply comes after the send, the write possibly occurred. Record that case as `unknown`, not as a failure. Keep an unrecognized reply with its raw data.

```lean
structure RequestId where
  value : String
  deriving BEq, Repr

inductive Reply where
  | status (code : Nat) (body : String)
  | timedOut  -- the client sent the request, but no reply came

inductive WriteOutcome where
  | applied
  | rejected (reason : String)
  | unknown (id : RequestId)                  -- the write possibly occurred
  | unrecognized (code : Nat) (raw : String)  -- keep the raw reply for review
  deriving BEq, Repr

-- The status codes come from the contract of the service.
def classify (id : RequestId) : Reply → WriteOutcome
  | .status 200 _    => .applied
  | .status 409 body => .rejected body
  | .status code raw => .unrecognized code raw
  | .timedOut        => .unknown id

structure Receiver where
  checksRequestId : Bool  -- the receiver keeps each ID for the full retry period
  hasStatusQuery  : Bool

inductive NextStep where
  | done
  | report (reason : String)
  | retry (id : RequestId)
  | queryStatus (id : RequestId)
  | reconcile (id : RequestId)  -- keep the outcome for a later check
  | escalate (code : Nat) (raw : String)
  deriving BEq, Repr

-- Retry an unknown write only when the receiver checks the request ID.
def nextStep (r : Receiver) : WriteOutcome → NextStep
  | .applied               => .done
  | .rejected reason       => .report reason
  | .unrecognized code raw => .escalate code raw
  | .unknown id =>
    if r.checksRequestId then .retry id
    else if r.hasStatusQuery then .queryStatus id
    else .reconcile id

#guard nextStep ⟨true, false⟩ (classify ⟨"r-1"⟩ .timedOut) == .retry ⟨"r-1"⟩
#guard nextStep ⟨false, false⟩ (classify ⟨"r-1"⟩ .timedOut) == .reconcile ⟨"r-1"⟩
#guard classify ⟨"r-1"⟩ (.status 503 "busy") == .unrecognized 503 "busy"
```

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| `Except` | Pure; typed error channel; composable | Must thread through all callers |
| `Option` | Simplest; no error details | No information on why it failed |
| `MonadExcept` | Polymorphic; works across monads | Extra type-class constraints in signatures |
| `try`/`catch` in `do` | Familiar syntax; concise | Only in monads supporting `MonadExcept` |

## When to use which feature

- **Simple absence** (lookup, find) → `Option`.
- **Typed error channels in pure code** → `Except ε α` with an inductive error type.
- **IO operations** → `IO` with `try`/`catch` (IO has `MonadExcept` for `IO.Error`).
- **Polymorphic libraries** → abstract over `MonadExcept` so callers choose the monad.
- **Exhaustive error handling** → inductive error type + pattern match.
- **Writes to a remote service** → an outcome type with an `unknown` case for a lost reply (Pattern F).

## Source anchors

- *Functional Programming in Lean* — "Error Handling", "do Notation"
- Lean 4 source: `Init.Control.Except`, `Init.Control.ExceptCps`
