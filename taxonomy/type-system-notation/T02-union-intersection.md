# T02 · Union and intersection types

A message can be text or a number. A log entry must have both a name and a timestamp. These are different conditions on the argument.

```text
Γ ⊢ x : A                 Γ ⊢ y : A     Γ ⊢ y : B
───────────────           ─────────────────────────
Γ ⊢ x : A ∪ B             Γ ⊢ y : A ∩ B
```

`∪` admits either alternative. `∩` requires one value to meet both requirements. A tagged sum introduces a constructor for each alternative. A pair stores two values and need not give either value both capabilities.

## What must the caller supply for each operation?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | `\|` and `&` | A union accepts a string. An intersection exposes members from both parents. | [Scala 3 T02](../../plugin/skills/scala3/catalog/T02-union-intersection.md) |
| Python | Union and composite protocol | The union accepts text. The protocol requires both operations on one object. | [Python T02](../../plugin/skills/python/catalog/T02-union-intersection.md) |
| Rust | Enum and trait bounds | The enum wraps each alternative. The two bounds apply to the same receiver. | [Rust T02](../../plugin/skills/rust/catalog/T02-union-intersection.md) |
| Lean 4 | `Sum` and structure inheritance | `Sum.inl` injects the text. An `Entry` carries both fields. | [Lean 4 T02](../../plugin/skills/lean/catalog/T02-union-intersection.md) |
| TypeScript | `\|` and `&` | A single-field object fails the intersection parameter check. | [TypeScript T02](../../plugin/skills/typescript/catalog/T02-union-intersection.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
trait Named { def name: String }
trait Timed { def time: Long }

def message(x: String | Int): String = x.toString
def label(x: Named & Timed): (String, Long) = (x.name, x.time)
val sample = message("ready")
```

### Python

```python
from typing import Protocol

class Named(Protocol):
    def name(self) -> str: ...

class Timed(Protocol):
    def time(self) -> int: ...

class Entry(Named, Timed, Protocol):
    pass

def message(x: str | int) -> str:
    return str(x)

def label(x: Entry) -> tuple[str, int]:
    return x.name(), x.time()
```

### Rust

```rust
enum Message { Text(String), Number(i32) }
trait Named { fn name(&self) -> &str; }
trait Timed { fn time(&self) -> u64; }

fn label<T: Named + Timed>(x: &T) -> (&str, u64) {
    (x.name(), x.time())
}
```

### Lean 4

```lean
structure Named where
  name : String
structure Timed where
  time : Nat
structure Entry extends Named, Timed

def message : Sum String Nat := .inl "ready"
def label (x : Entry) := (x.name, x.time)
```

### TypeScript

```typescript
type Entry = { name: string } & { time: number };
function message(x: string | number): string { return String(x); }
function label(x: Entry): string { return x.name; }

message("ready");
label({ name: "start", time: 0 });
label({ name: "start" }); // error[TS2345]
```

</details>

[Type System Notation](README.md)
