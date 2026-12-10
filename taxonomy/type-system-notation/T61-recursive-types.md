# T61 · Recursive types

A tree contains a leaf or a branch with two subtrees. Its type refers back to itself. An implementation must also choose a representation that can store finite nodes.

```text
Tree ≅ Leaf(Nat) + Branch(Tree × Tree)
Γ ⊢ l : Tree       Γ ⊢ r : Tree
──────────────────────────────────────
Γ ⊢ Branch(l, r) : Tree
```

`+` denotes a tagged choice and `×` a pair. Unfolding the equation exposes one layer. A pointer or managed reference can connect layers. Lean also checks positivity for recursive occurrences in an inductive declaration.

## How can a node contain children of its own type?

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Recursive enum | Each branch stores two references to trees. | [Scala 3 T61](../../plugin/skills/scala3/catalog/T61-recursive-types.md) |
| Python | Recursive alias and classes | The alias describes a closed union for the checker. The annotations allow child nodes of either class. | [Python T02](../../plugin/skills/python/catalog/T02-union-intersection.md) |
| Rust | Recursive enum with `Box` | Each boxed child has a fixed-size pointer representation in the parent. | [Rust T61](../../plugin/skills/rust/catalog/T61-recursive-types.md) |
| Lean 4 | Inductive type | The recursive fields are positive. Lean rejects a second declaration whose constructor puts a recursive occurrence to the left of an arrow. | [Lean 4 T61](../../plugin/skills/lean/catalog/T61-recursive-types.md) |
| TypeScript | Recursive union | The tag selects the fields. Both children have the same recursive alias. | [TypeScript T61](../../plugin/skills/typescript/catalog/T61-recursive-types.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
enum Tree:
  case Leaf(n: Int)
  case Branch(left: Tree, right: Tree)
def size(t: Tree): Int = t match
  case Tree.Leaf(_) => 1
  case Tree.Branch(l, r) => 1 + size(l) + size(r)
```

### Python

```python
from __future__ import annotations
from dataclasses import dataclass

@dataclass
class Leaf:
    n: int

@dataclass
class Branch:
    left: Tree
    right: Tree

type Tree = Leaf | Branch
tree: Tree = Branch(Leaf(1), Leaf(2))
```

### Rust

```rust
enum Tree {
    Leaf(u32),
    Branch(Box<Tree>, Box<Tree>),
}
let tree = Tree::Branch(Box::new(Tree::Leaf(1)), Box::new(Tree::Leaf(2)));
```

### Lean 4

```lean
inductive Tree where
  | leaf (n : Nat)
  | branch (left right : Tree)
def size : Tree → Nat
  | .leaf _ => 1
  | .branch l r => 1 + size l + size r

inductive BadTree where -- error: non positive occurrence
  | branch : (BadTree → Nat) → BadTree
```

### TypeScript

```typescript
type Tree = { tag: "leaf"; n: number } | { tag: "branch"; left: Tree; right: Tree };
const leaf: Tree = { tag: "leaf", n: 1 };
const tree: Tree = { tag: "branch", left: leaf, right: leaf };
```

</details>

[Type System Notation](README.md)
