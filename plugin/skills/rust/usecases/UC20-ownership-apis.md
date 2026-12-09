# Ownership-Safe APIs

## The constraint

APIs must encode ownership transfer, borrowing, and lifetime relationships explicitly.

## Feature toolkit

- [-> T10](../catalog/T10-ownership-moves.md)
- [-> T11](../catalog/T11-borrowing-mutability.md)
- [-> T48](../catalog/T48-lifetimes.md)
- [-> T24](../catalog/T24-smart-pointers.md)

## Patterns

- Pattern A: move ownership into constructors/builders.
```rust
pub struct Job(String);
impl Job {
    pub fn new(payload: String) -> Self { Self(payload) }
}
```
- Pattern B: borrow for read-only views with explicit lifetime ties.
```rust
fn head<'a>(s: &'a str) -> &'a str {
    s.split(':').next().unwrap_or(s)
}
```

### A move prevents a second handoff

```rust,compile_fail,E0382
fn enqueue(_: String) {}
let job = String::from("compile");
enqueue(job);
enqueue(job);
```

### A live borrow protects the borrowed element

```rust,compile_fail,E0502
let mut queue = vec![String::from("first")];
let first = &queue[0];
queue.push(String::from("next"));
assert_eq!(first, "first");
```

## Returning an iterator independent of a borrow

This function appends two jobs and returns their indices. The range contains two owned integers. In edition 2024, `impl Iterator` captures the input lifetime by default. Keeping that iterator for later use extends the borrow at the call site.

```rust,compile_fail,E0499
fn append(queue: &mut Vec<u8>) -> impl Iterator<Item = usize> {
    let start = queue.len();
    queue.extend([10, 20]);
    start..queue.len()
}

let mut queue = vec![0];
let added = append(&mut queue);
queue.push(30);
assert_eq!(added.count(), 2);
```

Use `+ use<>` when the returned opaque type captures none of the function's generic parameters. The caller can then use the queue before it consumes the range.

```rust
fn append(queue: &mut Vec<u8>) -> impl Iterator<Item = usize> + use<> {
    let start = queue.len();
    queue.extend([10, 20]);
    start..queue.len()
}

let mut queue = vec![0];
let added = append(&mut queue);
queue.push(30);
assert_eq!(added.collect::<Vec<_>>(), vec![1, 2]);
```

For a generic batch, give the input type a name. On Rust 1.90, a capture list must include every type and const parameter in scope. Here `use<I>` includes the batch type and leaves out the queue lifetime. [Rust Reference on precise capture](https://doc.rust-lang.org/reference/types/impl-trait.html#precise-capturing)

```rust
fn append<I: IntoIterator<Item = u8>>(
    queue: &mut Vec<u8>,
    batch: I,
) -> impl Iterator<Item = usize> + use<I> {
    let start = queue.len();
    queue.extend(batch);
    start..queue.len()
}

let mut queue = vec![0];
let added = append(&mut queue, [10, 20]);
queue.push(30);
assert_eq!(added.collect::<Vec<_>>(), [1, 2]);
```

## Tradeoffs

- Signatures become more explicit, but call sites gain predictable ownership behavior.
- Borrowing minimizes allocations, while move-based APIs simplify lifecycle ownership.

## When to use which feature

- Prefer borrowing for non-owning access.
- Prefer ownership transfer for resource handoff.

## Source anchors

- `book/src/ch04-01-what-is-ownership.md`
- `book/src/ch04-02-references-and-borrowing.md`
- `book/src/ch10-03-lifetime-syntax.md`
- `rust-by-example/src/scope/move.md`
- `rust-by-example/src/scope/borrow.md`
