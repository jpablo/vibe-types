# Safe Effectful Programming

## The constraint

Track side effects via IO and monads; prevent untracked mutation. Pure functions cannot perform IO or modify state — the type signature declares exactly which effects a function uses.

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

### Pattern B — State tracking via StateT

```lean
abbrev Logged := StateT (List String) IO

def logMsg (msg : String) : Logged Unit :=
  modify (· ++ [msg])

def process : Logged Nat := do
  logMsg "starting"
  let result := 42
  logMsg s!"result: {result}"
  return result

def main : IO Unit := do
  let (result, logs) ← process.run []
  for log in logs do
    IO.println log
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

### Scoped cleanup

For a temporary directory, `IO.FS.withTempDir` removes the directory after the callback finishes or throws. For custom acquisition and release, put `try`/`finally` after successful acquisition. The owner can pass a single write operation to its client. Keep uses of that operation inside the callback, including any child tasks. Lean does not enforce that lifetime. [Scoped writer](../examples/ScopedWriter.lean) · [Cleanup client](../examples/CleanupClient.lean)

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| Plain IO | Simple; sufficient for scripts | No distinction between "reads" and "writes" |
| StateT | Explicit state threading; testable | Transformer stacking adds complexity |
| ExceptT | Explicit domain error channel | Underlying IO errors can still escape |
| Full stack | Maximum precision in effect tracking | Verbose types; `MonadLift` ceremony |

## When to use which feature

- **Simple scripts and CLI tools** → plain `IO`.
- **Stateful computations** (accumulators, counters) → `StateT`.
- **Operations that can fail** → `ExceptT` with a domain error type.
- **Large applications with multiple effects** → monad transformer stack with `abbrev`.

## Source anchors

- *Functional Programming in Lean* — "Monads" and "Monad Transformers"
- Lean 4 source: `Init.Control.Basic`, `Init.System.IO`
