# Safe Effectful Programming

## The constraint

Track side effects via IO and monads; prevent untracked mutation. Pure functions cannot perform IO or modify state. A narrow monad such as `StateM σ` permits only its own effects. `IO` in a signature permits every effect, so it does not tell which effects the function uses.

## Feature toolkit

- [→ T12-effect-tracking](../catalog/T12-effect-tracking.md) — `IO`, `StateM`, `ExceptT`, and `do`-notation track and compose effects.

## Patterns

### Pattern A — IO containment

```lean
-- Pure function: no effects
def square (n : Nat) : Nat := n * n

-- Effectful function: IO in the type
def askAndSquare : IO Nat := do
  IO.println "Enter a number:"
  let line ← (← IO.getStdin).getLine
  match line.trim.toNat? with
  | some n => return square n
  | none   => throw (IO.userError "not a number")

-- Cannot call askAndSquare from pure code:
-- def bad : Nat := askAndSquare  -- error: type mismatch IO Nat vs Nat
```

### Pattern B — Track state with StateM

`Logged` has no `IO` layer, so `process` can change its log but cannot print or read a file.

```lean
abbrev Logged := StateM (List String)

def logMsg (msg : String) : Logged Unit :=
  modify (· ++ [msg])

def process : Logged Nat := do
  logMsg "starting"
  let result := 42
  logMsg s!"result: {result}"
  return result

#guard (process.run []).2 == ["starting", "result: 42"]

def main : IO Unit := do
  let (result, logs) := process.run []
  for log in logs do
    IO.println log
  IO.println s!"{result}"
```

### Pattern C — Error handling via ExceptT

`ExceptT AppError IO` adds a domain error channel. A lifted IO action can still raise `IO.Error`. Catch that error in IO and translate it when the public contract requires a domain error.

```lean
inductive AppError where
  | empty
  | io (message : String)
  deriving Repr

abbrev App := ExceptT AppError IO

def readConfig (read : IO String) : App String := ExceptT.mk do
  try
    let value ← read
    return if value.isEmpty then .error .empty else .ok value
  catch e => return .error (.io e.toString)

-- Translate IO.Error before returning from the IO action.
#eval (readConfig (pure "db")).run  -- => Except.ok "db"
```

### Pattern D — Monad transformer stack

```lean
structure Config where
  verbose : Bool := false

structure AppState where
  counter : Nat := 0

inductive AppError where
  | notFound (key : String)
  | invalid (msg : String)

abbrev AppM := ReaderT Config (StateT AppState (ExceptT AppError IO))

-- The type declares: this function reads config, modifies state,
-- may fail with AppError, and performs IO.
-- Pure code cannot call AppM functions.
```

### Pattern E — Pure decision, clock at the boundary

Pass the current time to the decision as an argument. A test can then choose the time, and the same inputs give the same action. Only the boundary reads the clock.

```lean
inductive Action where
  | wait (ms : Nat)
  | remind
  | escalate
  deriving BEq, Repr

-- Pure: the caller passes the current time.
def decide (now due : Nat) : Action :=
  if now < due then .wait (due - now)
  else if now < due + 60_000 then .remind
  else .escalate

#guard decide 1_000 5_000 == .wait 4_000
#guard decide 5_000 5_000 == .remind
#guard decide 70_000 5_000 == .escalate

-- Boundary: read the clock, then apply the decision.
def tick (due : Nat) : IO Unit := do
  match decide (← IO.monoMsNow) due with
  | .wait ms  => IO.println s!"next check in {ms} ms"
  | .remind   => IO.println "send a reminder"
  | .escalate => IO.println "escalate the task"
```

### Scoped cleanup

For a temporary directory, `IO.FS.withTempDir` removes the directory after the callback finishes or throws. For custom acquisition and release, run the release after successful acquisition, also when the callback throws. When the callback and the release both throw, keep both errors. The owner can pass a single write operation to its client. Keep each use of that operation inside the callback, also in child tasks. Lean does not enforce that lifetime. [Scoped writer](../examples/ScopedWriter.lean) · [Cleanup client](../examples/CleanupClient.lean)

### Scoped tasks

The scope that starts a task owns it. When the scope ends by success or by failure, request the cancellation, wait for the task, and return its outcome. Cancellation in Lean is cooperative, so the task must call `IO.checkCanceled`.

```lean
-- Return the outcome of the body and the outcome of the task.
def withTask (work : IO α) (body : Task (Except IO.Error α) → IO β) :
    IO (Except IO.Error β × Except IO.Error α) := do
  let task ← IO.asTask work
  let used ← (body task).toBaseIO
  IO.cancel task
  let outcome ← IO.wait task
  return (used, outcome)

-- The task checks for the cancellation at each step, and stops after 1000 steps.
def poll : IO Nat := do
  for i in [0:1000] do
    if ← IO.checkCanceled then return i
    IO.sleep 1
  return 1000

#eval do
  let (used, outcome) ← withTask poll fun _ => (throw (IO.userError "body failed") : IO Unit)
  return (used.isOk, outcome.isOk)  -- => (false, true)
```

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| Plain IO | Simple; sufficient for scripts | No distinction between "reads" and "writes" |
| StateM / StateT | Explicit state threading; testable; `StateM` excludes IO | Transformer stacking adds complexity |
| ExceptT | Explicit domain error channel | Underlying IO errors can still escape |
| Full stack | Maximum precision in effect tracking | Verbose types; `MonadLift` ceremony |

## When to use which feature

- **Simple scripts and CLI tools** → plain `IO`.
- **Stateful computations** (accumulators, counters) → `StateM`, or `StateT` over `IO` when the code also needs IO.
- **Decisions that depend on the time** → a pure function that receives the time from the boundary (Pattern E).
- **Operations that can fail** → `ExceptT` with a domain error type.
- **Large applications with multiple effects** → monad transformer stack with `abbrev`.

## Source anchors

- *Functional Programming in Lean* — "Monads" and "Monad Transformers"
- Lean 4 source: `Init.Control.Basic`, `Init.System.IO`
