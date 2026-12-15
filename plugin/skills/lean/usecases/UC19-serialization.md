# Serialization (Limited Built-in Support)

## The constraint

Convert values to and from external representations (strings, JSON, binary). Lean 4 has limited built-in serialization support -- `Repr`, `ToString`, and `Lean.Json` cover basic needs, but there is no general-purpose `Serialize`/`Deserialize` framework comparable to Rust's serde or Haskell's aeson. Custom serializers fill the gap.

## Feature toolkit

- [-> T06-derivation](../catalog/T06-derivation.md) -- `deriving Repr, BEq, Hashable` for automatic instance generation.
- [-> T05-type-classes](../catalog/T05-type-classes.md) -- `ToString`, `Repr`, `FromJson`, `ToJson` as type-class interfaces.
- [-> T31-record-types](../catalog/T31-record-types.md) -- Structures provide the named-field shape that serializers traverse.
- [-> T01-algebraic-data-types](../catalog/T01-algebraic-data-types.md) -- Inductive types require variant-aware serialization.

## Patterns

### Pattern A -- Repr and ToString for display

`Repr` produces a Lean-syntax representation (for `#eval` output). `ToString` produces a human-readable string. Core Lean can derive `Repr`. Implement `ToString` for the desired display.

```lean
structure Point where
  x : Float
  y : Float
  deriving Repr

#eval Point.mk 1.0 2.0  -- => { x := 1.000000, y := 2.000000 }

instance : ToString Point where
  toString p := s!"({p.x}, {p.y})"

#eval s!"{Point.mk 1.0 2.0}"   -- "(1.000000, 2.000000)"
```

### Pattern B -- Lean.Json for JSON serialization

Lean ships with `Lean.Json` and the `FromJson`/`ToJson` type classes. Derive them for structures.

```lean
import Lean.Data.Json

structure Config where
  host : String
  port : Nat
  ssl  : Bool
  deriving Lean.FromJson, Lean.ToJson

def runConfig : IO Unit := do
  let cfg := Config.mk "localhost" 8080 false
  let json := Lean.toJson cfg
  IO.println (toString json)
  -- {"host":"localhost","port":8080,"ssl":false}

  match Lean.Json.parse "{\"host\":\"x\",\"port\":443,\"ssl\":true}" with
  | .ok j =>
    match Lean.fromJson? j (α := Config) with
    | .ok c  => IO.println s!"parsed: {c.host}:{c.port}"
    | .error e => IO.println s!"decode error: {e}"
  | .error e => IO.println s!"parse error: {e}"
```

**Gotcha:** The derived `FromJson` ignores unknown fields, so a misspelled key such as `"sll"` disappears with no error. It also accepts each `Nat` as a port, for example `0` and `70000`. Write a custom instance when the contract forbids unknown fields or limits a range. Keep the checked range in the field type.

```lean
import Lean.Data.Json
open Lean

abbrev Port := { n : Nat // 0 < n ∧ n < 65536 }

structure Config where
  host : String
  port : Port
  ssl  : Bool

instance : FromJson Config where
  fromJson? j := do
    let fields ← j.getObj?
    for (key, _) in fields do
      unless ["host", "port", "ssl"].contains key do throw s!"unknown field '{key}'"
    let port ← j.getObjValAs? Nat "port"
    if h : 0 < port ∧ port < 65536 then
      return { host := ← j.getObjValAs? String "host", port := ⟨port, h⟩,
               ssl := ← j.getObjValAs? Bool "ssl" }
    else throw s!"field 'port' out of range: {port}"

def decode (text : String) : Except String Config := do
  fromJson? (← Json.parse text)

#guard (decode "{\"host\":\"x\",\"port\":443,\"ssl\":true}").isOk
#guard (decode "{\"host\":\"x\",\"port\":0,\"ssl\":true}").isOk == false
#guard (decode "{\"host\":\"x\",\"port\":443,\"ssl\":true,\"sll\":false}").isOk == false
```

```lean
import Lean.Data.Json

inductive JobState where
  | queued (name : String)
  | done
  deriving BEq, Lean.ToJson, Lean.FromJson

def roundTrip (s : JobState) := (Lean.fromJson? (α := JobState) (Lean.toJson s)).toOption == some s
#guard roundTrip (.queued "build") && roundTrip .done
```

### Pattern C -- Custom serializers for inductive types

Lean can derive codecs for structures and sum types. Use a custom instance for a wire schema with a fixed `tag` field.

```lean
import Lean.Data.Json

inductive Status where
  | active
  | suspended (reason : String)
  | deleted
  deriving BEq

instance : Lean.ToJson Status where
  toJson
    | .active      => .mkObj [("tag", "active")]
    | .suspended r => .mkObj [("tag", "suspended"), ("reason", r)]
    | .deleted     => .mkObj [("tag", "deleted")]

private def requiredString (obj : Lean.Json) (field : String) : Except String String := do
  let value ← (obj.getObjVal? field).mapError fun _ => s!"missing field '{field}'"
  value.getStr?.mapError fun _ => s!"field '{field}' must be a string"

instance : Lean.FromJson Status where
  fromJson? j := do
    let _ ← j.getObj?.mapError fun _ => "status must be an object"
    match ← requiredString j "tag" with
    | "active"    => return .active
    | "suspended" => return .suspended (← requiredString j "reason")
    | "deleted"   => return .deleted
    | other       => throw s!"unknown tag: {other}"

#guard (Lean.fromJson? (α := Status) (Lean.toJson (.suspended "wait" : Status))).toOption
  == some (.suspended "wait")
```

### Pattern D -- Binary-style serialization via ByteArray

For compact representations, serialize to `ByteArray` with manual encode/decode functions. Put a version byte first. The decoder rejects each version that it does not support, and each input that is too short.

```lean
structure Header where
  version : UInt8
  length  : UInt32

def Header.currentVersion : UInt8 := 1

def Header.encode (h : Header) : ByteArray :=
  let buf := ByteArray.empty
  let buf := buf.push h.version
  let buf := buf.append (ByteArray.mk #[
    (h.length >>> 24).toUInt8,
    (h.length >>> 16).toUInt8,
    (h.length >>> 8).toUInt8,
    h.length.toUInt8
  ])
  buf

def Header.decode (bs : ByteArray) : Except String Header :=
  if h : bs.size ≥ 5 then
    let version := bs[0]
    if version != Header.currentVersion then
      .error s!"unsupported header version: {version}"
    else
      let length := bs[1].toUInt32 <<< 24
        ||| bs[2].toUInt32 <<< 16
        ||| bs[3].toUInt32 <<< 8
        ||| bs[4].toUInt32
      .ok { version, length }
  else
    .error s!"header needs 5 bytes, got {bs.size}"

#guard (Header.decode (Header.encode ⟨1, 258⟩)).toOption.map (·.length) == some 258
#guard (Header.decode (Header.encode ⟨2, 0⟩)).toOption.isNone
```

## Tradeoffs

| Pattern | Strength | Weakness |
|---------|----------|----------|
| `Repr` / `ToString` | Derived `Repr` or custom `ToString` for display | Not round-trippable; not a serialization format |
| `Lean.Json` | Ships with Lean; derivable for structures and sum types | Derived field and constructor names determine the wire format |
| Custom serializers | Full control over format and error handling | Boilerplate; manual sync between encode and decode |
| `ByteArray` | Compact; suitable for binary protocols | Entirely manual; no schema evolution support |

## When to use which feature

- **Debugging and REPL output** -> `deriving Repr` and custom `ToString`.
- **JSON APIs and config files** -> `Lean.Json` with `FromJson`/`ToJson`.
- **Sum types** -> derive the codecs for the default representation. Define explicit instances for a published schema.
- **Binary protocols** -> manual `ByteArray` encode/decode; consider a codec combinator library if complexity grows.
- **Job queue input** -> decode the wire state and validate each step before constructing a job. [Queue API](../examples/JobQueue.lean) · [Consumer and round trips](../examples/QueueClient.lean)

## Source anchors

- Lean 4 source: `Lean.Data.Json`, `Lean.Data.Json.FromToJson`
- *Functional Programming in Lean* -- "Type Classes" (Repr, ToString)
