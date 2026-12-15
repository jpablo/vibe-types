# The Never Type and Bottom

Since: Rust 1.0 (`-> !`), Rust 1.34 (`Infallible`), and Rust 1.100 (`!` in all type positions).

## What it is

The **never type** `!` represents computations that never produce a value -- they diverge. Expressions like `loop {}`, `panic!()`, `return`, `break`, and `continue` all have type `!`. Because a value of type `!` can never exist, the compiler allows it to **coerce to any type**, which is why `panic!()` can appear in a branch that expects `i32`, or `continue` can fill an `Option<T>` arm.

Rust 1.100 lets you name `!` in any type position. Starting with that release, `Infallible` is an alias for `!`. The examples use `Infallible` in generic positions to support earlier compilers.

**Empty enums** (`enum Void {}`) follow the same principle: no variants means no values, and `match` on an empty enum requires zero arms, making exhaustiveness trivially satisfied.

## What constraint it enforces

**A function returning `!` or `Infallible` is guaranteed by the compiler to never return normally. Code after a diverging expression is unreachable.**

- The compiler proves that all paths through a `-> !` function diverge (loop, panic, process exit).
- `Result<T, Infallible>` signals to callers that the operation cannot fail -- `.unwrap()` is safe because `Err` can never be constructed.
- `!` coerces to any type, enabling diverging expressions in any type context.

## Minimal snippet

```rust
fn forever() -> ! {
    loop {
        // never returns
    }
}

// The helper returns the error. Only `main` decides to exit.
fn parse_int(s: &str) -> Result<i32, std::num::ParseIntError> {
    s.parse::<i32>()
}

fn main() {
    let n = match parse_int("42") {
        Ok(n) => n,
        Err(e) => {
            eprintln!("invalid integer: {e}");
            std::process::exit(1)   // returns !, coerces to i32
        }
    };
    println!("{n}");
}
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Pattern matching** [-> catalog/T14](T14-type-narrowing.md) | Diverging arms in `match` coerce to the expected type. `Err(e) => panic!("{e}")` satisfies any return type, but it makes the function partial. |
| **Null safety (Option)** [-> catalog/T13](T13-null-safety.md) | `Option<Infallible>` can only be `None` because no value can inhabit the `Some` variant. Rust 1.100 and later also accept `Option<!>`. |
| **Effect tracking (Result)** [-> catalog/T12](T12-effect-tracking.md) | `Result<T, Infallible>` indicates infallible operations — the `Err` arm is statically uninhabited, so `.unwrap()` can never panic. (There is no blanket `impl From<Infallible> for E`, so `?` does not auto-convert an `Infallible` error into other error types.) |
| **Algebraic data types** [-> catalog/T01](T01-algebraic-data-types.md) | Empty enums are sum types with zero variants -- the type-level encoding of "impossible." |
| **Compile-time ops** [-> catalog/T16](T16-compile-time-ops.md) | `const` panics become compile errors, which is `!` at compile time -- the computation never produces a value. |

## Gotchas and limitations

1. **Minimum compiler version.** To support Rust 1.34 through 1.99, use `Infallible` in generic positions such as `Result<T, Infallible>`.

2. **Implementations can overlap.** Starting with Rust 1.100, `fn() -> Infallible` and `fn() -> !` have the same type. A trait cannot have separate implementations for them.

3. **Unreachable code warnings.** Code after a diverging expression triggers `warning: unreachable expression`. This is usually correct -- if you see it unexpectedly, a branch is diverging when you did not intend it to.

4. **`!` in trait impls.** Starting with Rust 1.100, you can implement a local trait for `!` on stable Rust. This allows generic code to meet the trait bound for an uninhabited type.

5. **Empty enums need `match` with no arms.** `match void {}` is valid and exhaustive when `void` is of an empty enum type. Beginners may not realize a zero-arm match is legal.

6. **An arm that diverges makes a function partial.** A `panic!` or `process::exit` arm gives no result for that input, so the caller cannot handle the failure. Return a `Result` from a helper. Call `exit` only in `main`.

## Beginner mental model

Think of `!` as a **black hole** in the type system. A function returning `!` is a one-way street: execution enters but never comes back. Because the value can never exist, the compiler lets you pretend it is any type you need -- a `!` value would satisfy any obligation if it could exist, and since it cannot, there is no contradiction.

## Example A -- Infallible conversion with Result

```rust
use std::convert::Infallible;

fn always_works(s: &str) -> Result<String, Infallible> {
    Ok(s.to_uppercase())
}

fn main() {
    // Safe to unwrap -- Err(Infallible) can never be constructed
    let val = always_works("hello").unwrap();
    println!("{val}");  // HELLO

    // Or use into_ok() on nightly:
    // let val = always_works("hello").into_ok();
}
```

## Example B -- Empty enum as proof of impossibility

```rust
enum Void {}

fn handle_void(v: Void) -> i32 {
    match v {}  // zero arms -- exhaustive because Void has no variants
}

// This function signature guarantees it never returns an error
fn infallible_parse(n: u32) -> Result<String, Void> {
    Ok(n.to_string())
}

fn main() {
    match infallible_parse(42) {
        Ok(s) => println!("{s}"),
        Err(v) => match v {},  // unreachable but type-safe
    }
}
```

## Use-case cross-references

- [-> UC-01](../usecases/UC01-invalid-states.md) -- `!` and empty enums make certain error states literally unrepresentable at the type level.
- [-> UC-04](../usecases/UC04-generic-constraints.md) -- `Result<T, Infallible>` satisfies `Result`-based trait bounds while communicating infallibility.

## Release history

The Rust 0.1 reference (2012) already documented `-> !` on functions that never return. The return type was stable in Rust 1.0 (2015). Rust 1.34 (2019) stabilized the empty enum `Infallible`. Rust 1.100 (2026) stabilized `!` in all type positions and changed `Infallible` to an alias for it. [Rust 0.1 reference](https://github.com/rust-lang/rust/blob/release-0.1/doc/rust.md#diverging-functions) [Rust 1.0 book on diverging functions](https://github.com/rust-lang/rust/blob/1.0.0/src/doc/trpl/functions.md) [Infallible stability record](https://doc.rust-lang.org/std/convert/type.Infallible.html) [Rust 1.100 announcement](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/)

## Source anchors

- `book/src/ch19-04-advanced-types.md` -- "The Never Type that Never Returns"
- `rust-reference/src/types/never.md`
- `std::convert::Infallible` documentation
- `nomicon/src/exotic-sizes.md` -- empty types
