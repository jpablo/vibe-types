# Linear and Affine Types

> **Since:** Rust 1.0 (ownership, move semantics, `Copy` trait)

## What it is

Rust uses affine ownership. A non-`Copy` value can be borrowed many times. Once the value moves, the previous owner cannot consume it again unless that place receives a new value. The owner may also drop a value without using it.

The `Copy` trait opts a type out of move semantics: `Copy` types are implicitly duplicated on assignment, so the original remains valid. Types that manage resources (heap memory, file handles, sockets) are intentionally non-`Copy`, forcing the programmer to handle ownership explicitly.

This is Rust's signature feature reframed through type theory: what other languages achieve through garbage collection, reference counting, or manual memory management, Rust achieves through a substructural type system enforced entirely at compile time.

## What constraint it enforces

**Each non-`Copy` value has exactly one owner. Moving a value transfers ownership; the original binding becomes unusable. The compiler rejects any program that uses a value after it has been moved.**

- **At-most-once use (affine):** A value can be moved or dropped, but not used after being moved.
- **Destruction.** An initialized local normally drops at scope exit. `std::mem::forget` can skip its destructor. [Ownership and destruction](T10-ownership-moves.md)
- **No implicit aliasing:** Non-`Copy` types cannot be silently duplicated, preventing use-after-free and double-free at compile time.

## Minimal snippet

```rust
fn consume(s: String) {
    println!("consumed: {s}");
}   // s is dropped here

fn main() {
    let greeting = String::from("hello");
    consume(greeting);
    // println!("{greeting}");  // error[E0382]: borrow of moved value: `greeting`
}
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Ownership and moves** [-> catalog/T10](T10-ownership-moves.md) | Move semantics ARE affine typing in practice. T10 covers the mechanics; this entry provides the type-theoretic framing. |
| **Borrowing** [-> catalog/T11](T11-borrowing-mutability.md) | Borrowing (`&T`, `&mut T`) allows temporary access without consuming the value, extending affine types with controlled aliasing. |
| **Smart pointers** [-> catalog/T24](T24-smart-pointers.md) | `Rc<T>` and `Arc<T>` add reference counting, opting out of strict affine semantics for shared ownership. `Box<T>` preserves single-ownership affine behavior on the heap. |
| **PhantomData** [→ T27](T27-erased-phantom.md) | Consuming a token without a public copy or clone operation can enforce at most one use per issued token. |
| **Send / Sync** [-> catalog/T50](T50-send-sync.md) | Affine ownership enables safe concurrency: moving a value to another thread transfers exclusive access, and `Send` marks which types can cross thread boundaries. |

## Gotchas and limitations

1. **Affine, not linear.** Rust allows dropping values without using them. True linear types would require every value to be consumed exactly once. Rust's `#[must_use]` attribute provides a lint-level approximation but does not enforce linear usage.

2. **Moves apply to individual places.** For a struct without a `Drop` implementation, moving out one `String` field leaves its other fields accessible. A `Copy` field can still be read. The whole struct can be used again after its moved fields are reinitialized.

3. **Implicit drops can surprise.** Reassigning a variable drops the old value silently: `let mut x = expensive(); x = cheap();` drops the first value. Use `std::mem::drop(x)` for explicit, self-documenting destruction.

4. **Closures and move semantics.** A `move` closure takes ownership of captured variables. Forgetting `move` on a closure passed to `thread::spawn` causes lifetime errors because the closure would borrow from the enclosing scope.

5. **No "use exactly once" enforcement.** The type system does not reject code that creates a value and immediately drops it. For must-use semantics, combine `#[must_use]` with API design that makes the value necessary for a subsequent operation.

6. **Destructuring partially moves.** Pattern-matching a struct can move some fields and borrow others. After a partial move, you can access the un-moved fields but not the struct as a whole. This is useful but the error messages can be confusing.

## Beginner mental model

Think of ownership as a **physical object** -- a book. You can hold a book (own it), hand it to someone (move it), or let someone look at it while you still hold it (borrow). Once you hand the book away, your hands are empty -- you cannot read it anymore. The `Copy` trait is like a photocopier: `i32` is so cheap to copy that handing it over actually gives a photocopy, keeping your original.

An API can consume the owner at most once while permitting earlier borrows. Consuming the owner conveys no guarantee that the operation finished successfully.

## Example A -- Resource cleanup with affine ownership

```rust
use std::fs::File;
use std::io::Write;

fn write_and_close(mut file: File) {
    writeln!(file, "data").unwrap();
    // file is dropped here — OS handle closed automatically
}

fn main() {
    let f = File::create("/tmp/example.txt").unwrap();
    write_and_close(f);
    // f is moved — cannot use it here
    // writeln!(f, "more");  // error[E0382]: borrow of moved value
}
```

## Example B -- Single-use capability token

```rust
struct DeletePermission {
    _private: (),   // cannot be constructed outside this module
}

fn authorize(password: &str) -> Option<DeletePermission> {
    if password == "correct" {
        Some(DeletePermission { _private: () })
    } else {
        None
    }
}

fn delete_all(perm: DeletePermission) {
    // perm is consumed — cannot be reused
    drop(perm);   // explicit for clarity; happens at end of scope anyway
    println!("all records deleted");
}

fn main() {
    if let Some(perm) = authorize("correct") {
        delete_all(perm);
        // delete_all(perm);  // error[E0382]: use of moved value
    }
}
```

## Use-case cross-references

- [-> UC-01](../usecases/UC01-invalid-states.md) -- Affine types make double-use and use-after-free unrepresentable at the type level.
- [-> UC-13](../usecases/UC13-state-machines.md) -- Move semantics enforce that each state transition consumes the current state, preventing illegal re-entry.
- [-> UC-20](../usecases/UC20-ownership-apis.md) -- APIs designed around ownership transfer use affine typing to express resource lifecycle contracts.

## Release history

Rust 0.1 (2012) had unique pointers and move semantics. Rust 0.5 (2012) made moves implicit for values that could not be copied. Stable Rust 1.0 (2015) shipped ownership with implicit dropping and the `Copy` trait, the basis of the affine behavior in this entry. [Rust 0.1 release notes](https://doc.rust-lang.org/releases.html#version-01--2012-01-20) [Rust 0.5 release notes](https://doc.rust-lang.org/releases.html#version-05-2012-12-21) [Rust 1.0 book on ownership](https://github.com/rust-lang/rust/blob/1.0.0/src/doc/trpl/ownership.md) [Copy stability record](https://doc.rust-lang.org/std/marker/trait.Copy.html)

## Source anchors

- `book/src/ch04-01-what-is-ownership.md`
- `book/src/ch04-02-references-and-borrowing.md`
- `rust-reference/src/types/closure.md` -- move closures
- `nomicon/src/ownership.md`
- Walker, "Substructural Type Systems" (2005) -- theoretical foundation for affine/linear types
