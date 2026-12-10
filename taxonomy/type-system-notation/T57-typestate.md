# T57 · Typestate

**Typestate** represents the state of a handle in its type. A transition specifies which state permits the operation and which state the result represents. The rules for ownership and passing values determine whether the original handle remains available.

## Check a transition

Let `Handle[S]` denote a handle at state `S`.

```text
step : Handle[S] → Handle[T]
Γ ⊢ h : Handle[S]
──────────────────────────────────────────────────────────  State transition
Γ ⊢ step(h) : Handle[T]
```

A call needs the input state in the transition signature. An operation can instead consume, preserve, or update the input binding according to its interface and language rules.

## Check the original binding

Let `Γ'` record the state of the bindings after a successful call.

```text
h : Handle[S] is available in Γ
step transfers ownership of h by value
the handle has move semantics
──────────────────────────────────────────────────────────  Consuming transition
Γ' marks h as moved

h : Handle[S] is available in Γ
the call returns a new handle without consuming or changing h
──────────────────────────────────────────────────────────  Reusable input
Γ' still has h : Handle[S]
```

See [T10](T10-ownership-moves.md) for the use-after-move check.

## Example of opening a door

Suppose a door can be closed or open. Opening needs a closed door and yields an open one. Give `open` type `Door[Closed] → Door[Open]`. Passing the returned door to `open` fails the state check. Calling `open` again on the original binding checks a different premise. Rust has moved that binding and rejects the use. The other examples can still use the original closed value.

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

Each `twice` function tries to open the original `d` twice. Each `reopen` function tries to pass an already open door to the transition.

### Scala 3

```scala
sealed trait Closed
sealed trait Open

class Door[S]:
  def open(using S =:= Closed): Door[Open] = new Door[Open]

def twice(d: Door[Closed]): (Door[Open], Door[Open]) =
  (d.open, d.open)

def reopen(d: Door[Open]): Door[Open] = d.open // error[E172]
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

def reopen(d: OpenDoor) -> OpenDoor:
    return open_door(d)  # error[reportArgumentType]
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

fn reopen(d: Door<Open>) -> Door<Open> {
    d.open() // error[E0599]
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

def reopen (d : Door .opened) : Door .opened :=
  Door.openDoor d -- error: application type mismatch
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

function reopen(d: Door<"open">): Door<"open"> {
  return openDoor(d); // error[TS2345]
}
```

</details>

## Origins and further reading

Robert Strom and Shaula Yemini described compile-time typestate checking in NIL in 1983 and developed the technique in a 1986 paper. A variable's type describes the operations that may be applicable. Its typestate identifies the operations that the program can perform at a particular point. NIL used the check for properties such as correct finalization of data. [NIL: An Integrated Language and System for Distributed Programming](https://research.ibm.com/publications/nil-an-integrated-language-and-system-for-distributed-programming) · [Typestate: A Programming Language Concept for Enhancing Software Reliability](https://research.ibm.com/publications/typestate-a-programming-language-concept-for-enhancing-software-reliability)

Rust can encode states in distinct types and transitions in methods that consume the old value. The Embedded Rust Book demonstrates that approach for interfaces to hardware. The example here likewise uses the state parameter to control the operation and ownership to prevent another transition through the old binding. [Typestate Programming in the Embedded Rust Book](https://docs.rust-embedded.org/book/static-guarantees/typestate-programming.html)

[Type System Notation](README.md)
