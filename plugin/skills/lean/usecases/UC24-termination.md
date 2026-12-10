# Safe Recursion and Termination

## The constraint

Lean checks termination for total recursive definitions. Use a structural argument or a decreasing measure. A `partial` definition can run without such a proof.

## Feature toolkit

- [→ T28-termination](../catalog/T28-termination.md) — Termination checker verifies structural or well-founded recursion.
- [→ T51-totality](../catalog/T51-totality.md) — `partial` opts out of termination checking for intentionally non-terminating code.
- [→ T30-proof-automation](../catalog/T30-proof-automation.md) — `omega` and `simp` discharge termination measure proofs.

## Patterns

### Pattern A — Structural recursion (automatic)

```lean
inductive Tree (α : Type) where
  | leaf : α → Tree α
  | node : Tree α → α → Tree α → Tree α

def sum : List Nat → Nat
  | []      => 0
  | x :: xs => x + sum xs  -- OK: xs is structurally smaller

def depth : Tree α → Nat
  | .leaf _     => 0
  | .node l _ r => 1 + max (depth l) (depth r)  -- OK: l, r are sub-terms
```

### Pattern B — Bounded binary search

The caller supplies an array sorted in ascending order. The public function sets the initial bounds. The recursive proof keeps the upper bound within the array. The return type carries the index bound. Sorting is a separate precondition.

```lean
-- The input must be sorted in ascending order.
def binarySearch (xs : Array Nat) (target : Nat) : Option (Fin xs.size) :=
  search 0 xs.size (Nat.le_refl _)
where
  search (lo hi : Nat) (bound : hi ≤ xs.size) : Option (Fin xs.size) :=
    if h : lo < hi then
      let mid := (lo + hi) / 2
      have inRange : mid < hi := by dsimp [mid]; omega
      let i : Fin xs.size := ⟨mid, Nat.lt_of_lt_of_le inRange bound⟩
      if xs[i] = target then some i
      else if xs[i] < target then search (mid + 1) hi bound
      else search lo mid (Nat.le_trans (Nat.le_of_lt inRange) bound)
    else none
  termination_by hi - lo
  decreasing_by all_goals dsimp [mid] at * <;> omega

#guard (binarySearch #[] 0).isNone
#guard (binarySearch #[2, 4, 9] 2).map Fin.val == some 0
#guard (binarySearch #[2, 4, 9] 9).map Fin.val == some 2
#guard (binarySearch #[2, 4, 9] 5).isNone
```

### Pattern C — Fuel-based recursion (workaround)

```lean
inductive Value where
  | int : Int → Value

inductive Expr where
  | lit : Value → Expr
  | app : Expr → Expr → Expr

def apply (_f _arg : Value) : Option Value := none  -- toy application

def eval (fuel : Nat) (expr : Expr) : Option Value :=
  match fuel with
  | 0     => none  -- ran out of fuel
  | n + 1 =>
    match expr with
    | .lit v     => some v
    | .app f arg => do
        let fv ← eval n f
        let av ← eval n arg
        apply fv av
-- Structural recursion on fuel — always terminates
-- Tradeoff: semantics change (may return none even for valid expressions)
```

### Pattern D — partial for genuinely infinite processes

```lean
partial def repl : IO Unit := do
  let line ← (← IO.getStdin).getLine
  if line.trim = "quit" then return
  IO.println s!"You said: {line.trim}"
  repl
-- Cannot prove termination (depends on user input)
-- The proof uses the same opaque action on both sides.
example : repl = repl := rfl
```

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| Structural recursion | Automatic; zero proof effort | Only works with visibly shrinking arguments |
| Well-founded + omega | Handles complex patterns | Requires writing termination_by and decreasing_by |
| Fuel-based | Always structurally recursive | Changes semantics; arbitrary fuel limit |
| `partial` | No proof needed | The kernel cannot reduce through the recursive implementation |

## When to use which feature

- **Simple list/tree recursion** → let structural recursion handle it (default).
- **Divide-and-conquer, search algorithms** → `termination_by` with a numeric measure + `omega`.
- **Interpreters, evaluators with unknown depth** → fuel parameter or `partial`.
- **Servers, REPLs, event loops** → `partial` (non-termination is the point).

## Source anchors

- *Functional Programming in Lean* — "Proving Termination"
- *Theorem Proving in Lean 4* — Ch. 8 "Recursion"
