# T61 · Recursive types

A **recursive type** refers to itself in its definition. The definition describes one layer of data and the places where the same type occurs again.

## Construct and inspect one layer

Let `L[X]` describe a layer whose recursive parts have type `X`. Write `T = μ X. L[X]` for the recursive type. Here `μ` binds the recursive occurrence, so one layer has type `L[T]`.

```text
T is a valid recursive type with layer L[T]
Γ ⊢ layer : L[T]
──────────────────────────────────────────────────────────  Construct one layer
Γ ⊢ roll(layer) : T

T is a valid recursive type with layer L[T]
Γ ⊢ t : T
──────────────────────────────────────────────────────────  Inspect one layer
Γ ⊢ unroll(t) : L[T]
```

Constructors and a case analysis can express these operations. Inspecting one layer exposes the children without traversing them. The language can require a finite layout or impose restrictions on where recursive occurrences appear. See [T28](T28-termination.md) for recursive evaluation.

## Example of a tree with two children per branch

Suppose a tree stores a number at each leaf and two subtrees at each branch. The tags are `Leaf` and `Branch`. One layer has the shape `Nat + (Tree × Tree)`. Construction of a branch requires two values of type `Tree`. Matching a branch gives two subtrees on which a size function can recurse.

Rust places each child behind a `Box` so the parent has a finite layout. Lean checks strict positivity for recursive constructors. Its `BadTree` declaration puts the recursive type in the input position of a function, which fails that check.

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

enum Unboxed { Leaf(u32), Branch(Unboxed) } // error[E0072]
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

## Origins and further reading

Rod Burstall, David MacQueen, and Donald Sannella's 1980 Hope paper shows data declarations in which a constructor takes an argument of the type being declared. Thierry Coquand and Christine Paulin studied inductively defined types in the Calculus of Constructions in a paper published in 1990. Such definitions support proofs and computations by induction on the constructors. [Hope: An Experimental Applicative Language](https://homepages.inf.ed.ac.uk/dts/pub/hope.pdf) · [Inductively Defined Types](https://doi.org/10.1007/3-540-52335-9_47)

In 1991, Roberto Amadio and Luca Cardelli studied subtyping for recursive types. Their 1993 journal paper explains how to compare types that can unfold to a shape containing the same type again. Their rules account for comparisons that revisit the same types after unfolding. [Subtyping Recursive Types](https://lucacardelli.name/Papers/SRT.A4.pdf)

[Type System Notation](README.md)
