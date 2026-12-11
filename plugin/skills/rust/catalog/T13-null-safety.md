# Null Safety via Option

Since: Rust 1.0

## What it is

Rust references (`&T` and `&mut T`) are non-null. Raw pointers can be null, including a pointer created by safe `std::ptr::null::<u8>()`. For an optional reference in a safe API, use `Option<&T>`.

## What constraint it enforces

**`Option<T>` and `T` are different types. A caller must extract a value to use the inner `T`.**

- A `match` can cover both `Some(value)` and `None`. `if let` and `let ... else` bind a value on the matching path.
- `unwrap()` and `expect()` check the variant at runtime and panic on `None`. Returning `Option<T>` also permits propagating absence with `?`.
- When a function returns normally with `&T`, the reference is valid. A function returning `*const T` can return a null pointer. [Rust raw pointers](https://doc.rust-lang.org/std/ptr/fn.null.html)

## Minimal snippet

```rust
fn find_user(id: u64) -> Option<String> {
    if id == 1 { Some("Alice".into()) } else { None }
}

fn main() {
    // Must handle both cases -- compiler enforces this
    match find_user(1) {
        Some(name) => println!("found: {name}"),
        None       => println!("not found"),
    }
}
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Pattern matching / type narrowing** [-> catalog/T14](T14-type-narrowing.md) | `if let Some(v) = opt` and `let Some(v) = opt else { return }` are the primary ways to narrow an `Option<T>` to its inner `T`. |
| **Algebraic data types** [-> catalog/T01](T01-algebraic-data-types.md) | `Option<T>` is itself an enum. Nesting enums with `Option` (e.g., `Option<Payment>`) composes cleanly. |
| **Effect tracking (Result)** [-> catalog/T12](T12-effect-tracking.md) | `Option<T>` and `Result<T, E>` share the same combinator API (`map`, `and_then`, `?`). Converting between them is trivial: `opt.ok_or(err)`, `res.ok()`. |
| **Never type** [-> catalog/T34](T34-never-bottom.md) | `Option<Infallible>` can only ever be `None` (the `!` never type in generic position, e.g. `Option<!>`, is still unstable). On stable, exhaustiveness still requires the `Some` arm -- write `Some(x) => match x {}` to dismiss it. |
| **Derive macros** [-> catalog/T06](T06-derivation.md) | `Option<T>` implements `Default` (defaults to `None`), making it useful in derived `Default` impls for structs with optional fields. |

## Gotchas and limitations

1. **`unwrap()` is a hidden panic.** It compiles but crashes at runtime on `None`. Use `expect("context")` at minimum, or prefer `?`, `unwrap_or`, `unwrap_or_default`, or pattern matching.

2. **Double-wrapping: `Option<Option<T>>`.** APIs that return `Option` composed with other `Option`-returning methods can produce nested options. Use `flatten()` or `and_then()` to collapse them.

3. **`Option<&T>` vs `&Option<T>`.** These are different types with different semantics. `Option<&T>` borrows conditionally; `&Option<T>` always borrows the outer enum. Use `.as_ref()` to convert `&Option<T>` to `Option<&T>`.

4. **Niche optimization.** `Option<Box<T>>`, `Option<&T>`, and `Option<NonZeroU32>` are the same size as the inner type because the compiler uses the null/zero bit pattern to represent `None`. This is invisible in safe code but relevant for FFI and layout guarantees.

5. **No implicit truthiness.** Unlike languages where `null` is falsy, you cannot write `if opt { ... }`. You must use `if let Some(v) = opt` or `if opt.is_some()`.

## Beginner mental model

For a lookup returning `Option<&User>`, the `Some(user)` arm binds `user: &User`. The `None` arm can return a fallback or pass the absence to the caller.

## Example A -- Using combinators instead of matching

```rust
fn parse_port(s: &str) -> Option<u16> {
    s.strip_prefix("port=")
        .and_then(|num| num.parse().ok())
}

fn main() {
    let port = parse_port("port=8080").unwrap_or(3000);
    println!("listening on :{port}");  // :8080

    let fallback = parse_port("invalid").unwrap_or(3000);
    println!("listening on :{fallback}");  // :3000
}
```

## Example B -- let-else for early return on None

```rust
fn greet(name: Option<&str>) {
    let Some(n) = name else {
        println!("no name provided");
        return;
    };
    println!("hello, {n}!");
}

fn main() {
    greet(Some("Alice"));  // hello, Alice!
    greet(None);           // no name provided
}
```

## Use-case cross-references

- [-> UC-01](../usecases/UC01-invalid-states.md) -- `Option` eliminates null-related invalid states by making absence explicit in the type.

## Recommended libraries

`Option<T>` and its combinators are in the standard library.

## Release history

Rust 0.7 (2013) already documented an optimization for `Option` holding an owned pointer. The modern `Option<T>` API and its `Some` and `None` variants were stable in Rust 1.0 (2015). [Rust 0.7 release notes](https://doc.rust-lang.org/releases.html#version-07-2013-07-03) [Option stability record](https://doc.rust-lang.org/std/option/enum.Option.html)

## Source anchors

- `book/src/ch06-01-defining-an-enum.md` -- Option definition
- `book/src/ch06-02-match.md` -- matching on Option
- `rust-by-example/src/std/option.md`
- `rust-reference/src/types/enum.md`
- `std::option` module documentation
