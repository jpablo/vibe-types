# T57 · Typestate

Let `open : Door[Closed] → Door[Open]`. The signature says which state the caller must supply and which state it gets back. To tell whether the caller can open the same input twice, we also need a rule for the input variable.

```text
Γ, d : Door[Closed] ⊢ open(d) : Door[Open] ⊣ Γ                    (move)
Γ, d : Door[Closed] ⊢ open(d) : Door[Open] ⊣ Γ, d : Door[Closed]  (reuse)
```

Read the variables to the right of `⊣` as the ones the caller can still use. Here `Γ` contains the other locals. In the first rule, the move removes `d` from the usable variables. In the second, `d` still has its original type. Both rules give the result type `Door[Open]`.

## Try two different calls

Start with `d : Door[Closed]` and bind `first = open(d)`. All five examples accept this call. Each checker rejects `open(first)` because `first` is already open. Calling `open(d)` again gives a different result.

| Language | How the example restricts `open` | Second `open(d)` | Catalog |
|---|---|---|---|
| Scala 3 | The method requires evidence that `S =:= Closed`. | Accepted. The method returns a new door and `d` still has type `Door[Closed]`. | [Scala 3](../../plugin/skills/scala3/catalog/T57-typestate.md) |
| Python | Pyright checks a parameter of type `Door[Literal["closed"]]`. | Accepted. The function returns a new value. The type of `d` stays the same. | [Python](../../plugin/skills/python/catalog/T57-typestate.md) |
| Rust | `open(self)` takes a `Door<Closed>` by value. This door does not implement `Copy`. | Rejected with `E0382`. The first call moved `d`. | [Rust](../../plugin/skills/rust/catalog/T57-typestate.md) |
| Lean 4 | The input and result of `openDoor` have different state indices. | Accepted. The same input value can occur twice in a term. | [Lean 4](../../plugin/skills/lean/catalog/T57-typestate.md) |
| TypeScript | The `state` field makes the two door types structurally distinct. | Accepted. Calling the function leaves the original variable usable. | [TypeScript](../../plugin/skills/typescript/catalog/T57-typestate.md) |

The rule describes the caller's handle. If the handle refers to an external resource, its live state also depends on who else can change that resource.

<details>
<summary>Compiler examples</summary>

Each `twice` function opens the original `d` twice. To test the state requirement independently, pass the result of the first call to `open` again.

### Scala 3

```scala
sealed trait Closed
sealed trait Open

class Door[S]:
  def open(using S =:= Closed): Door[Open] = new Door[Open]

def twice(d: Door[Closed]): (Door[Open], Door[Open]) =
  (d.open, d.open)
```

### Python

```python
from typing import Literal

class Door[S]:
    def __init__(self, state: S) -> None:
        self.state = state

type ClosedDoor = Door[Literal["closed"]]
type OpenDoor = Door[Literal["open"]]

def open_door(d: ClosedDoor) -> OpenDoor:
    return Door("open")

def twice(d: ClosedDoor) -> tuple[OpenDoor, OpenDoor]:
    return open_door(d), open_door(d)
```

### Rust

```rust
struct Closed;
struct Open;
struct Door<S>(S);

impl Door<Closed> {
    fn open(self) -> Door<Open> { Door(Open) }
}

fn twice(d: Door<Closed>) -> (Door<Open>, Door<Open>) {
    let first = d.open();
    (first, d.open()) // error[E0382]
}
```

### Lean 4

```lean
inductive State where
  | closed
  | opened

inductive Door : State → Type where
  | shut : Door .closed
  | openDoor : Door .closed → Door .opened

def twice (d : Door .closed) : Door .opened × Door .opened :=
  (Door.openDoor d, Door.openDoor d)
```

### TypeScript

```typescript
type Door<S> = { readonly state: S };

function openDoor(d: Door<"closed">): Door<"open"> {
  return { state: "open" };
}

function twice(d: Door<"closed">) {
  return [openDoor(d), openDoor(d)] as const;
}
```

</details>

[Type System Notation](README.md)
