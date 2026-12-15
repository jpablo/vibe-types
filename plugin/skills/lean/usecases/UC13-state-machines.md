# Protocol State Machines

## The constraint

Enforce valid state transitions at compile time. The type system encodes which states exist and which transitions are legal, so that code attempting an invalid transition does not type-check.

## Feature toolkit

- [→ T01-algebraic-data-types](../catalog/T01-algebraic-data-types.md) — Indexed inductive types encode states as type indices.
- [→ T09-dependent-types](../catalog/T09-dependent-types.md) — Dependent functions restrict arguments based on the current state.
- [→ T29-propositions-as-types](../catalog/T29-propositions-as-types.md) — Prop-valued preconditions guard transitions with proofs.

## Patterns

### Pattern A — Indexed inductive for protocol states

Encode the protocol as an inductive type indexed by "before" and "after" states. Each constructor represents one valid transition.

```lean
inductive ConnState where
  | disconnected
  | connected
  | authenticated

inductive Step : ConnState → ConnState → Type where
  | connect    : String → Step .disconnected .connected
  | auth       : String → Step .connected .authenticated
  | query      : String → Step .authenticated .authenticated
  | disconnect : Step .authenticated .disconnected

-- Cannot construct: Step.auth token : Step .disconnected .authenticated
-- The indices don't match — this is a type error.
```

### Pattern B — Dependent functions for valid transitions

The state index restricts each operation. A private constructor makes importing clients enter an authenticated state through the credential check. Lean permits reuse of an earlier immutable connection value. Pattern E rejects such a reuse at run time.

```lean
inductive ConnState where
  | disconnected | connected | authenticated

structure Connection (s : ConnState) where
  private mk ::
  host : String

def connect (host : String) : Connection .connected := ⟨host⟩

-- This example uses a fixed credential. A service performs its real check here.
def authenticate (c : Connection .connected) (token : String)
    : Option (Connection .authenticated) :=
  if token == "demo" then some ⟨c.host⟩ else none

def runQuery (c : Connection .authenticated) (sql : String) : String :=
  s!"result from {c.host}: {sql}"

def disconnect (c : Connection .authenticated) : Connection .disconnected := ⟨c.host⟩

def session (token : String) : Option String := do
  let c ← authenticate (connect "db") token
  return runQuery c "SELECT 1"

#guard session "demo" == some "result from db: SELECT 1"
#guard session "" == none
```

### Pattern C — Protocol sequences as lists of steps

Chain protocol steps using a type-level guarantee that each step's output state matches the next step's input state.

```lean
inductive ConnState where
  | disconnected
  | connected
  | authenticated

inductive Step : ConnState → ConnState → Type where
  | connect    : String → Step .disconnected .connected
  | auth       : String → Step .connected .authenticated
  | query      : String → Step .authenticated .authenticated
  | disconnect : Step .authenticated .disconnected

inductive Protocol : ConnState → ConnState → Type where
  | done : Protocol s s
  | step : Step s mid → Protocol mid t → Protocol s t

def fullSession : Protocol .disconnected .disconnected :=
  .step (.connect "host")
    (.step (.auth "token")
      (.step (.query "SELECT 1")
        (.step .disconnect
          .done)))

-- Steps that don't chain are a type error: `auth` expects `.connected`, but
-- a protocol starting from `.disconnected` hands it the wrong input state.
def badSession : Protocol .disconnected .authenticated :=
  -- error: Application type mismatch: The argument
  .step (.auth "token") .done   -- ConnState mismatch — auth needs .connected, not .disconnected
```

### Pattern D — Propositions as transition guards

Use Prop-valued arguments to require proof that a transition is valid based on runtime data.

```lean
structure Door where
  isLocked : Bool

def unlock (d : Door) (h : d.isLocked = true) : Door :=
  { isLocked := false }

def open_ (d : Door) (h : d.isLocked = false) : String :=
  "door opened"

-- Must prove the door is locked before unlocking:
def doorDemo : String :=
  let d : Door := { isLocked := true }
  let d := unlock d rfl      -- rfl proves d.isLocked = true
  open_ d rfl                -- rfl proves d.isLocked = false
```

### Pattern E — An owner rejects a stale handle

A caller can keep an old handle and use it again. When that reuse can do harm, let one owner keep the current state in an `IO.Ref`. Each transition checks the generation of the handle, then the state. A successful transition gives a new handle, and the old handle becomes stale.

```lean
inductive ConnState where
  | disconnected | connected | authenticated
  deriving BEq, Repr

-- A handle names one generation of the connection.
structure Handle where
  private mk ::
  generation : Nat

inductive StepError where
  | stale (seen current : Nat)
  | wrongState (state : ConnState)

-- The owner keeps the only copy of the current state and its generation.
structure Conn where
  private mk ::
  cell : IO.Ref (ConnState × Nat)

def Conn.start : IO (Conn × Handle) := do
  return (⟨← IO.mkRef (.disconnected, 0)⟩, ⟨0⟩)

-- Pure decision: check the handle and the state, then advance the generation.
def advance (h : Handle) (expected next : ConnState) :
    ConnState × Nat → Except StepError Handle × (ConnState × Nat)
  | (state, gen) =>
    if h.generation != gen then (.error (.stale h.generation gen), (state, gen))
    else if state != expected then (.error (.wrongState state), (state, gen))
    else (.ok ⟨gen + 1⟩, (next, gen + 1))

-- `modifyGet` reads and writes the cell in one step.
def Conn.step (c : Conn) (h : Handle) (expected next : ConnState) :
    IO (Except StepError Handle) :=
  c.cell.modifyGet (advance h expected next)

def demo : IO (Bool × Bool) := do
  let (c, h0) ← Conn.start
  let first ← c.step h0 .disconnected .connected
  let again ← c.step h0 .disconnected .connected  -- h0 is stale now
  return (first.isOk, again matches .error (.stale 0 1))

#eval demo  -- => (true, true)
```

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| Indexed inductive | Strongest guarantee; compiler tracks state indices | Verbose type signatures; complex for many states |
| Dependent functions | Lightweight; no protocol GADT needed | States must be tracked manually through the call chain |
| Protocol sequences | Composable; entire protocols type-checked as a unit | Overhead of building the sequence data structure |
| Prop guards | Flexible; works with runtime-computed states | Requires constructing proofs at each call site |

## When to use which feature

- **Fixed protocols** (connect/auth/query/disconnect) → indexed inductive types (Pattern A).
- **Simple state-dependent APIs** → dependent functions (Pattern B).
- **Composable protocol scripts** → protocol sequences (Pattern C).
- **Runtime-dependent state guards** → Prop preconditions (Pattern D).
- **Callers that can keep an old handle** → an owner that checks the generation of each handle (Pattern E).

## Source anchors

- *Theorem Proving in Lean 4* — Ch. 7 "Inductive Types", Ch. 8 "Propositions and Proofs"
- *Functional Programming in Lean* — "Dependent Types"
