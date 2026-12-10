# T60 · Linear and affine use

An **affine** binding may be consumed at most once. A **linear** binding must be consumed exactly once. Count consuming uses along each execution path. Temporary borrowing has a separate access rule.

## Check consuming uses

```text
x has a resource type subject to affine use
each relevant path consumes x at most once
──────────────────────────────────────────────────────────  Affine use
the uses of x satisfy the consumption requirement

x has a resource type subject to linear use
each relevant path consumes x exactly once
──────────────────────────────────────────────────────────  Linear use
the uses of x satisfy the consumption requirement
```

Both disciplines reject two consuming uses on the same path. Two syntactic uses can pass if each is on a different path. A linear rule also requires a consuming operation on any path that would otherwise leave the binding unused.

## Example of returning or discarding a value

Suppose a caller owns a string. It can return it once or decide to discard it. Rust permits leaving the string unused and drops it at scope exit. The conditional example can borrow the string to read its length and then move it at the end of the branch. It takes only one branch. Constructing a pair by moving the same string twice fails at the second use. Duplicating an ordinary object reference can leave two ways to reach the same object.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Ordinary reference | Both pair components can refer to the same object. | [Scala 3 T57](../../plugin/skills/scala3/catalog/T57-typestate.md) |
| Python | Ordinary reference | The type checker accepts returning the same handle twice. | [Python T57](../../plugin/skills/python/catalog/T57-typestate.md) |
| Rust | Affine ownership | An unused `String` is dropped. The duplicate pair fails on the second move. | [Rust T60](../../plugin/skills/rust/catalog/T60-linear-affine.md) |
| Lean 4 | Unrestricted term variable | The same variable may appear in both components, or in neither. | [Lean 4 T57](../../plugin/skills/lean/catalog/T57-typestate.md) |
| TypeScript | Ordinary reference | The pair preserves the handle type and can contain the same object twice. | [TypeScript T57](../../plugin/skills/typescript/catalog/T57-typestate.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
class Handle
def duplicate(h: Handle): (Handle, Handle) = (h, h)
```

### Python

```python
class Handle: pass

def duplicate(h: Handle) -> tuple[Handle, Handle]:
    return h, h
```

### Rust

```rust
fn discard(_s: String) {}

fn choose(flag: bool, s: String) -> String {
    if flag {
        let _size = s.len();
        s
    } else {
        s
    }
}
fn duplicate(s: String) -> (String, String) {
    (s, s) // error[E0382]
}
```

### Lean 4

```lean
def duplicate {α : Type} (x : α) : α × α := (x, x)
def discard {α : Type} (_ : α) : Unit := ()
```

### TypeScript

```typescript
type Handle = { id: string };
function duplicate(h: Handle): [Handle, Handle] { return [h, h]; }
```

</details>

## Origins and further reading

Jean-Yves Girard presented linear logic in 1987. Its rules distinguish resources that can be copied or discarded from ones whose use is controlled. Philip Wadler applied linear types to functional programs in 1990 to allow updates that are safe when a resource has a single use. [Linear Logic](https://girard.perso.math.cnrs.fr/linear.pdf) · [Linear Types Can Change the World](https://homepages.inf.ed.ac.uk/wadler/topics/linear-logic.html)

In 2011, Jesse Tov and Riccardo Pucella presented Alms, a programming language with affine types. An affine value can be discarded or used once. Rust's move rules likewise prevent a second use of a moved non-`Copy` owner, and a value can be dropped. [Practical Affine Types](https://users.cs.northwestern.edu/~jesse/pubs/alms/tovpucella-alms.pdf) · [RustBelt](https://jhjourdan.mketjh.fr/pdf/jourdan2018rustbelt.pdf)

[Type System Notation](README.md)
