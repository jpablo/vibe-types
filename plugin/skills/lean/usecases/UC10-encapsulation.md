# Encapsulation and Module Boundaries

## The constraint

Control what leaks across module boundaries. Internal implementation details should not be accessible to client code, while the public API remains typed and verifiable.

## Feature toolkit

- [→ T21-encapsulation](../catalog/T21-encapsulation.md) — `opaque` hides definition bodies from the kernel.
- [→ T31-record-types](../catalog/T31-record-types.md) — `private` constructors and fields restrict access.
- [→ T39-notation-attributes](../catalog/T39-notation-attributes.md) — `@[irreducible]` controls unfolding; `scoped` limits attribute visibility.

## Patterns

### Pattern A — Private constructors via structure

```lean
structure Token where
  private mk ::
  value : String

namespace Token

def create (s : String) : Option Token :=
  if s.length > 0 then some (Token.mk s) else none

end Token

-- The constructor is still visible here in the defining file.
def t := Token.create "hello"  -- OK: goes through validation
```

An importing module can call `Token.create` and read `Token.value`. It cannot use `Token.mk` or a record literal to bypass validation.

### Pattern B — Opaque definitions

```lean
opaque tokenVersion : Nat := 17
#eval tokenVersion  -- 17

-- Reflexivity can still use the same opaque term on each side.
example : tokenVersion = tokenVersion := rfl
```

### Pattern C — @[irreducible] for controlled unfolding

```lean
@[irreducible] def hashPassword (pw : String) : UInt64 :=
  -- implementation hidden from simp and automatic unfolding
  pw.foldl (fun acc c => acc * 31 + c.toNat.toUInt64) 0

-- Proofs about hashPassword require explicit `unfold hashPassword`
-- or lemmas you provide — the implementation doesn't leak into client proofs
```

### Pattern D — Scoped instances and attributes

```lean
namespace MyLib

structure MyType where
  label : String

scoped instance : ToString MyType where
  toString x := x.label

end MyLib

open scoped MyLib in
#guard toString (MyLib.MyType.mk "ready") == "ready"
```

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| `private` constructors | Simple; familiar access control | Fields can still be public |
| `opaque` | Complete abstraction; kernel can't unfold | Execution needs an implementation. A supplied body works with `#eval`. |
| `@[irreducible]` | Softer barrier; can be overridden when needed | Not a hard boundary — `unfold` can pierce it |
| `scoped` | Prevents namespace pollution | Only effective with disciplined `open` usage |

## When to use which feature

- **Validated smart constructors** → `private` constructor + validation function.
- **True abstract data types** → `opaque` (strongest barrier).
- **Library internals that shouldn't leak into proofs** → `@[irreducible]`.
- **Module-local instances and simp lemmas** → `scoped`.

## Source anchors

- Lean 4 documentation: "Declarations" (private, protected)
- Lean 4 source: `Lean.Elab.Declaration` (opaque, private)
