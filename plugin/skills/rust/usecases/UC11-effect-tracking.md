# Effect Tracking

## The constraint

A `Result` makes a recoverable error visible to the caller. An async function returns a future. The caller can discard either value. I/O and panics can also occur in ordinary functions. Use explicit dependencies to keep effects at a chosen boundary.

## Feature toolkit

- [-> T12](../catalog/T12-effect-tracking.md) — Result, async, unsafe as effects
- [-> T13](../catalog/T13-null-safety.md) — Option for absence
- [-> T05](../catalog/T05-type-classes.md) — Error trait, From conversions

## Patterns

- Pattern A: `Result<T, E>` tracks fallibility.
```rust
struct Config { port: u16 }
enum ConfigError { InvalidPort(std::num::ParseIntError) }

fn parse_config(s: &str) -> Result<Config, ConfigError> {
    let port: u16 = s.parse().map_err(ConfigError::InvalidPort)?;
    Ok(Config { port })
}
// Caller cannot reach the Config without going through the Result — match, ?, or a combinator
```

- Pattern B: calling an async function creates a future.
```rust
async fn fetch(url: &str) -> Result<String, reqwest::Error> {
    let body = reqwest::get(url).await?.text().await?;
    Ok(body)
}
// Nothing runs until the caller .awaits or spawns — the async effect is visible in the type
// (dropping the Future without polling it is legal and does no work)
```

- Pattern C: `unsafe` as an effect boundary.
```rust
/// # Safety
/// `ptr` must be valid and aligned for `T`.
unsafe fn deref_raw<T>(ptr: *const T) -> T
where T: Copy
{
    // SAFETY: the caller guarantees `ptr` is valid and aligned (see doc contract above).
    unsafe { *ptr }
}

let val = 42;
// Must opt in to the unsafe effect:
let copied = unsafe { deref_raw(&val as *const i32) };
```

- Pattern D: combining effects — async + fallible.
```rust,ignore
async fn save_user(db: &Pool, user: &User) -> Result<(), DbError> {
    let conn = db.acquire().await?;    // async + fallible
    conn.execute("INSERT ...").await?; // async + fallible
    Ok(())
}
```

- Pattern E: a pure decision that gets the time from the boundary. `decide` reads no clock, so the same inputs give the same `Action` in a test.
```rust
use std::time::{Duration, SystemTime};

#[derive(Debug, PartialEq, Eq)]
enum Action { Wait(Duration), SendReminder, Escalate }

fn decide(now: SystemTime, due: SystemTime) -> Action {
    match now.duration_since(due) {
        Err(early) => Action::Wait(early.duration()),
        Ok(late) if late < Duration::from_secs(86_400) => Action::SendReminder,
        Ok(_) => Action::Escalate,
    }
}

let due = SystemTime::UNIX_EPOCH + Duration::from_secs(1_000_000);
assert_eq!(decide(due - Duration::from_secs(60), due), Action::Wait(Duration::from_secs(60)));
assert_eq!(decide(due + Duration::from_secs(60), due), Action::SendReminder);
assert_eq!(decide(due + Duration::from_secs(2 * 86_400), due), Action::Escalate);

// The boundary reads the clock, calls `decide`, and applies the action.
let _action = decide(SystemTime::now(), due);
```

## Pinning and polling a future

`Future::poll` takes `Pin<&mut Self>`. This async block can be polled in place with `pin!`. It completes on its first poll, so a no-op waker suffices here.

```rust
use std::future::Future;
use std::pin::pin;
use std::task::{Context, Poll, Waker};

let mut future = pin!(async { 7 });
let mut context = Context::from_waker(Waker::noop());
assert_eq!(future.as_mut().poll(&mut context), Poll::Ready(7));
```

`Pin::new(&mut value)` requires `Unpin` for the pointee. This compiler-generated future lacks that bound.

```rust,compile_fail,E0277
let mut future = async { 7 };
let _pinned = std::pin::Pin::new(&mut future);
```

Use `.await` in ordinary async code. Use `pin!` for a local pinned value or `Box::pin` when the pinned value needs an owning handle. [Rust pinning](https://doc.rust-lang.org/std/pin/)

## Tradeoffs

| Effect | Mechanism | Strength | Weakness |
|--------|-----------|----------|----------|
| Error | `Result<T, E>` | Explicit, composable with `?` | Verbose for deeply nested call chains |
| Absence | `Option<T>` | Eliminates null | Double-wrapping (`Option<Option<T>>`) can confuse |
| Async | `async fn` → `Future` | Visible in signature, zero-cost | Function coloring — async propagates upward |
| Unsafe | `unsafe` blocks/fns | Narrows audit surface | Caller must uphold the operation's safety requirements |

## When to use which feature

- Return `Result` for any operation that can fail; avoid `panic!` in library code.
- Return `Option` for lookups that may not find a value.
- Use an async API for work that can yield. Blocking I/O in an async function still blocks the executor thread.
- Confine `unsafe` to the smallest possible block and document invariants.
- Read the clock at the boundary, and pass the time to the decision function (Pattern E).

## Source anchors

- `book/src/ch09-02-recoverable-errors-with-result.md`
- `book/src/ch17-01-futures-and-syntax.md` — async/await
- `book/src/ch20-01-unsafe-rust.md`
- `rust-reference/src/expressions/operator-expr.md` — ? operator
