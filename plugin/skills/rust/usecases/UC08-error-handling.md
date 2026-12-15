# Error Handling

## The constraint

Use `Result<T, E>` to expose a recoverable failure. The caller can inspect the error, propagate it, discard the result, or panic with `unwrap()`. An unused result normally produces a compiler warning.

## Feature toolkit

- [-> T12](../catalog/T12-effect-tracking.md) — Result, ? operator, effect tracking
- [-> T01](../catalog/T01-algebraic-data-types.md) — error enums as sum types
- [-> T06](../catalog/T06-derivation.md) — deriving Error with thiserror
- [-> T18](../catalog/T18-conversions-coercions.md) — From impls for ? conversion

## Patterns

- Pattern A: custom error enum with `thiserror`.
```rust
use thiserror::Error;

#[derive(Debug, Error)]
enum AppError {
    #[error("config not found: {0}")]
    ConfigMissing(String),
    #[error("invalid port: {0}")]
    BadPort(#[from] std::num::ParseIntError),
    #[error("cannot read {path}: {source}")]
    Io { path: String, source: std::io::Error },
}

fn load_port(path: &str) -> Result<u16, AppError> {
    // The error names the path. An absent file becomes `ConfigMissing`.
    let text = std::fs::read_to_string(path).map_err(|source| match source.kind() {
        std::io::ErrorKind::NotFound => AppError::ConfigMissing(path.to_owned()),
        _ => AppError::Io { path: path.to_owned(), source },
    })?;
    let port: u16 = text.trim().parse()?;             // ParseIntError -> AppError
    Ok(port)
}

assert!(matches!(load_port("no/such/app.conf"), Err(AppError::ConfigMissing(p)) if p == "no/such/app.conf"));
```

- Pattern B: `anyhow` for application-level error propagation.
```rust
use anyhow::{Context, Result};

fn setup() -> Result<()> {
    let cfg = std::fs::read_to_string("app.toml")
        .context("failed to read config")?;
    let port: u16 = cfg.trim().parse()
        .context("invalid port number")?;
    println!("listening on :{port}");
    Ok(())
}
```

- Pattern C: converting between `Option` and `Result`.
```rust
fn first_word(s: &str) -> Result<&str, &'static str> {
    s.split_whitespace().next().ok_or("empty string")
}
```

- Pattern D: the `?` chain — early return on error.
```rust
fn read_username() -> Result<String, std::io::Error> {
    let mut s = std::fs::read_to_string("username.txt")?;
    s.truncate(s.trim_end().len());
    Ok(s)
}
```

- Pattern E: the outcomes of a remote write. A timeout after the send does not tell whether the write occurred, so map it to `Unknown`. Retry `Unknown` only when the receiver checks the request ID. Otherwise, query the status or keep the outcome for reconciliation. Check the status codes against the service contract.
```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct RequestId(u64);

/// What the transport saw for one write request.
enum Reply {
    Status { code: u16, body: String },
    TimedOutAfterSend,
}

#[derive(Debug, PartialEq, Eq)]
enum WriteOutcome {
    Applied,
    Rejected { reason: String },
    /// The request went out, but no reply came back. The write can have occurred.
    Unknown { request_id: RequestId },
    /// The contract does not list this reply. Keep the raw data.
    Unrecognized { status: u16, raw: String },
}

fn classify(request_id: RequestId, reply: Reply) -> WriteOutcome {
    match reply {
        Reply::TimedOutAfterSend => WriteOutcome::Unknown { request_id },
        Reply::Status { code: 200 | 201, .. } => WriteOutcome::Applied,
        Reply::Status { code: 400 | 409 | 422, body } => WriteOutcome::Rejected { reason: body },
        Reply::Status { code, body } => WriteOutcome::Unrecognized { status: code, raw: body },
    }
}

/// What the service contract promises for a repeated request.
#[derive(Clone, Copy)]
enum Receiver {
    /// The receiver checks the request ID and applies a repeat at most once.
    ChecksRequestId,
    /// The service answers a status query for a request ID.
    HasStatusQuery,
    /// The contract gives neither guarantee.
    NoGuarantee,
}

#[derive(Debug, PartialEq, Eq)]
enum NextStep { Done, Report, Retry(RequestId), QueryStatus(RequestId), Reconcile(RequestId) }

fn next_step(outcome: &WriteOutcome, receiver: Receiver) -> NextStep {
    match outcome {
        WriteOutcome::Applied => NextStep::Done,
        WriteOutcome::Rejected { .. } | WriteOutcome::Unrecognized { .. } => NextStep::Report,
        WriteOutcome::Unknown { request_id } => match receiver {
            Receiver::ChecksRequestId => NextStep::Retry(*request_id),
            Receiver::HasStatusQuery => NextStep::QueryStatus(*request_id),
            Receiver::NoGuarantee => NextStep::Reconcile(*request_id),
        },
    }
}

let id = RequestId(42);
let lost = classify(id, Reply::TimedOutAfterSend);
assert_eq!(lost, WriteOutcome::Unknown { request_id: id });
assert_eq!(next_step(&lost, Receiver::NoGuarantee), NextStep::Reconcile(id));
let odd = classify(id, Reply::Status { code: 502, body: "<html>".into() });
assert_eq!(odd, WriteOutcome::Unrecognized { status: 502, raw: "<html>".into() });
```

## Tradeoffs

| Approach | Strength | Weakness |
|----------|----------|----------|
| Custom error enum | Callers can match on specific variants | Boilerplate for From impls (mitigated by thiserror) |
| `anyhow::Error` | Minimal boilerplate, context chaining | Erases concrete type — cannot match on variants |
| `Box<dyn Error>` | No external deps, type-erased; `Error::source()` chains still work | Awkward downcasting; no anyhow-style `.context()` or backtrace capture |
| `unwrap()` / `expect()` | Quick prototyping | Panics in production; hides the error effect |

## When to use which feature

- Use `thiserror` in libraries to define structured, matchable error types.
- Use `anyhow` in applications where callers only need to display or log errors.
- Use `?` everywhere to propagate errors — avoid `unwrap()` in production paths.
- Give a remote write an outcome type with a case for a lost reply (Pattern E).
- If a function cannot fail, return `T` directly — reserve `Infallible` for cases where a trait or generic API forces a `Result` signature (e.g., `TryFrom` impls that always succeed).

## Source anchors

- `book/src/ch09-02-recoverable-errors-with-result.md`
- `book/src/ch09-03-to-panic-or-not-to-panic.md`
- `rust-by-example/src/error/multiple_error_types.md`
- [thiserror documentation](https://docs.rs/thiserror)
- [anyhow documentation](https://docs.rs/anyhow)
