# Effect Tracking (via Result and the ? Operator)

Since: Rust 1.0 (`Result`); Rust 1.13 (`?` operator); Rust 1.39 (`async`/`await`)

## What it is

Rust exposes selected properties in a function signature. An API can return `Result<T, E>` for a recoverable error. Calling an `async fn` creates a future. Calling an `unsafe fn` in safe code requires an `unsafe` block and a caller who upholds its safety contract.

## What constraint it enforces

**A caller that needs a `T` from a `Result<T, E>` must account for the wrapper. A caller that needs the output of an async function must drive its future.**

- Matching distinguishes `Ok` from `Err`. The `?` operator propagates a compatible residual to the caller, and `unwrap()` can panic.
- An unused `Result` or future normally produces a warning. `let _ = result` discards a result explicitly. Dropping an unpolled future from an `async fn` skips its body.
- Ordinary functions can perform I/O or panic. Passing a `Clock` or a writer as a parameter exposes that dependency to the caller. Keeping all effects behind those parameters is a design rule. [Rust diagnostic attributes](https://doc.rust-lang.org/reference/attributes/diagnostics.html#the-must_use-attribute)

## Minimal snippet

```rust
use std::fs;
use std::io;

fn read_config(path: &str) -> Result<String, io::Error> {
    let content = fs::read_to_string(path)?;  // ? propagates io::Error
    Ok(content.trim().to_owned())
}

fn main() {
    match read_config("config.toml") {
        Ok(cfg)  => println!("config: {cfg}"),
        Err(e)   => eprintln!("error: {e}"),
    }
}
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Null safety (Option)** [-> catalog/T13](T13-null-safety.md) | `Option<T>` and `Result<T, E>` share combinators (`map`, `and_then`, `?`). `opt.ok_or(err)` converts between them. |
| **Pattern matching** [-> catalog/T14](T14-type-narrowing.md) | `match result { Ok(v) => ..., Err(e) => ... }` narrows `Result` into its success or error type. |
| **Never type** [-> catalog/T34](T34-never-bottom.md) | A `Result<T, Infallible>` cannot contain an `Err` value. A function with this return type can still panic. |
| **Traits** [-> catalog/T05](T05-type-classes.md) | The `Error` trait standardizes error types. `From` impls enable `?` to convert between error types automatically. |
| **Derive macros** [-> catalog/T06](T06-derivation.md) | `#[derive(thiserror::Error)]` generates `Display` and `Error` impls, reducing error-type boilerplate. |

## Gotchas and limitations

1. **Early return.** A function can use `?` when its return type accepts the residual. Examples include `Result`, `Option`, and `ControlFlow`.

2. **Error conversion.** When `?` propagates an `Err`, the destination error type must implement `From` for the source error. Use `map_err` for other conversions.

3. **`unwrap()` hides the effect.** Calling `.unwrap()` on a `Result` converts it from "may fail" to "panics on failure." This masks the effect and should be avoided in production code.

4. **No checked effects for panics.** Panics (`panic!`, array out-of-bounds) are not tracked in the type system. A function with return type `T` may still panic. This is a deliberate trade-off for ergonomics.

5. **Deferred execution.** A synchronous caller can create or return a future. An executor can poll it to completion.

6. **Safety contracts.** An unsafe block permits specific operations with extra proof obligations. Rust still checks types, ownership, and borrows inside it.

## Beginner mental model

Use `match` when the caller can recover, `?` when the caller should receive the error, and an explicit policy when the operation may be abandoned.

## Example A -- Error propagation with ? and From

```rust
use std::num::ParseIntError;

#[derive(Debug)]
enum AppError {
    Parse(ParseIntError),
    OutOfRange,
}

impl From<ParseIntError> for AppError {
    fn from(e: ParseIntError) -> Self { AppError::Parse(e) }
}

fn parse_port(s: &str) -> Result<u16, AppError> {
    let n: u16 = s.parse()?;           // ? converts ParseIntError -> AppError
    if n == 0 { return Err(AppError::OutOfRange); }
    Ok(n)
}

fn main() {
    println!("{:?}", parse_port("8080"));   // Ok(8080)
    println!("{:?}", parse_port("abc"));    // Err(Parse(...))
    println!("{:?}", parse_port("0"));      // Err(OutOfRange)
}
```

## Example B -- Async effect tracking

```rust
async fn fetch_data(url: &str) -> Result<String, reqwest::Error> {
    let body = reqwest::get(url).await?.text().await?;
    Ok(body)
}

// One way to drive the future:
// #[tokio::main]
// async fn main() {
//     match fetch_data("https://example.com").await {
//         Ok(body) => println!("{}", body.chars().take(80).collect::<String>()),
//         Err(e)   => eprintln!("fetch failed: {e}"),
//     }
// }
```

The `async` keyword and `Result` return type make both effects (asynchrony and fallibility) visible in the signature.

For a caller that polls a future directly, see [Pinning and polling a future](../usecases/UC11-effect-tracking.md#pinning-and-polling-a-future).

## Example C -- A narrow interface in place of ambient authority

`timed` reads the time two times, so one time value is not sufficient. It gets a one-method `Clock` trait in place of a direct call to `Instant::now()`. The caller chooses the clock, and a test passes a fake clock. Through `clock`, `timed` can read the time, but it cannot open a file or a socket.

```rust
use std::cell::Cell;
use std::time::{Duration, Instant};

trait Clock {
    fn now(&self) -> Instant;
}

struct SystemClock;

impl Clock for SystemClock {
    fn now(&self) -> Instant { Instant::now() }
}

/// A test clock that moves forward by `step` at each read.
struct StepClock { next: Cell<Instant>, step: Duration }

impl Clock for StepClock {
    fn now(&self) -> Instant {
        let time = self.next.get();
        self.next.set(time + self.step);
        time
    }
}

fn timed<T>(clock: &impl Clock, work: impl FnOnce() -> T) -> (T, Duration) {
    let start = clock.now();
    let value = work();
    (value, clock.now().duration_since(start))
}

fn main() {
    let clock = StepClock { next: Cell::new(Instant::now()), step: Duration::from_millis(5) };
    assert_eq!(timed(&clock, || 2 + 2), (4, Duration::from_millis(5)));
    let (_, _elapsed) = timed(&SystemClock, || "work");
}
```

The trait does not prevent a direct call to `Instant::now()` in `timed`. Keep each clock read behind the parameter, and check this rule in review.

## Use-case cross-references

- [Error handling](../usecases/UC08-error-handling.md) shows how to return or recover from a typed error.

## Recommended libraries

| Library | Description |
|---------|-------------|
| [anyhow](https://docs.rs/anyhow) | Application-level error handling with context chaining and type-erased errors |
| [thiserror](https://docs.rs/thiserror) | Derive macro for custom error types with `Display` and `From` impls |
| [tokio](https://docs.rs/tokio) | Async runtime for driving `Future`-based code — the standard executor for async Rust |
| [color-eyre](https://docs.rs/color-eyre) | Colorized error reports with `SpanTrace` and `BackTrace` support for diagnostics |

## Release history

`Result<T, E>` was stable in Rust 1.0 (2015). Rust 1.13 (2016) added the `?` operator for early return on error. Rust 1.39 (2019) added `async` and `await`, which can be combined with `Result` to track an asynchronous operation's typed failure. [Result stability record](https://doc.rust-lang.org/std/result/enum.Result.html) [Rust 1.13 announcement](https://blog.rust-lang.org/2016/11/10/Rust-1.13/) [Rust 1.39 announcement](https://blog.rust-lang.org/2019/11/07/Rust-1.39.0/)

## Source anchors

- `book/src/ch09-02-recoverable-errors-with-result.md`
- `book/src/ch09-03-to-panic-or-not-to-panic.md`
- `rust-reference/src/expressions/operator-expr.md` -- question mark operator
- `std::result` module documentation
- `book/src/ch17-01-futures-and-syntax.md` -- async/await
