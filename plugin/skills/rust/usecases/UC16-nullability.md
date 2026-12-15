# Null Safety via Option

## The constraint

Rust references always point to valid values. Use `Option<T>` to represent an absent value. Match `Some` and `None` when both cases matter. Calling `unwrap()` on `None` panics. A raw pointer can be null, including one created by safe code.

## Feature toolkit

- [-> T13](../catalog/T13-null-safety.md)
- [-> T01](../catalog/T01-algebraic-data-types.md)
- [-> T14](../catalog/T14-type-narrowing.md)

## Patterns

- Pattern A: basic `Option` with pattern matching.
```rust
fn find_user(id: u64) -> Option<String> {
    if id == 1 { Some("Alice".into()) } else { None }
}

match find_user(1) {
    Some(name) => println!("Found: {name}"),
    None       => println!("Not found"),
}
```

- Pattern B: the `?` operator for early return on `None`.
```rust
fn full_name(first: Option<&str>, last: Option<&str>) -> Option<String> {
    let f = first?;  // returns None if first is None
    let l = last?;
    Some(format!("{f} {l}"))
}
```

- Pattern C: combinators for concise transformations. Port 0 is an error, not a value to repair. The result tells the caller when the code applied the default port.
```rust
use std::num::NonZeroU16;

#[derive(Debug, PartialEq, Eq)]
enum PortSource { Config, Default }

fn address(port: Option<u16>) -> Result<(String, PortSource), &'static str> {
    let port = port
        .map(|p| NonZeroU16::new(p).ok_or("port: 0 is not a valid port"))
        .transpose()?;                                  // Option<Result> -> Result<Option>
    let (p, source) = port.map_or((80, PortSource::Default), |p| (p.get(), PortSource::Config));
    Ok((format!("127.0.0.1:{p}"), source))
}

assert_eq!(address(Some(8080)), Ok(("127.0.0.1:8080".into(), PortSource::Config)));
assert_eq!(address(None), Ok(("127.0.0.1:80".into(), PortSource::Default)));
assert!(address(Some(0)).is_err());
```

- Pattern D: `unwrap_or` and `unwrap_or_default` for documented defaults. Record each default that the code applies, so that the caller can report it.
```rust
let config_timeout: Option<u64> = None;
let retries: Option<u32> = None;

let defaulted: Vec<&str> = [("timeout", config_timeout.is_none()), ("retries", retries.is_none())]
    .into_iter()
    .filter_map(|(field, absent)| absent.then_some(field))
    .collect();
let timeout = config_timeout.unwrap_or(30);        // 30
let r = retries.unwrap_or_default();                // 0 (u32::default())
assert_eq!((timeout, r, defaulted), (30, 0, vec!["timeout", "retries"]));
```

- Pattern E: converting between `Option` and `Result`.
```rust
fn parse_port(s: &str) -> Result<u16, String> {
    s.parse::<u16>()
        .ok()                           // Result -> Option
        .filter(|&p| p > 0)
        .ok_or_else(|| format!("invalid port: {s}"))  // Option -> Result
}
```

## Tradeoffs

- `Option<T>` is zero-cost when `T` has a niche (`&T`, `Box<T>`, `NonZero*` — `Option<&T>` is the same size as a raw pointer); without a niche it costs a discriminant (`Option<u64>` is 16 bytes vs 8). Either way it adds syntactic overhead compared to nullable references in other languages.
- Combinators like `map`/`and_then`/`filter` are concise but can be harder to debug than explicit `match`.
- `unwrap()` / `expect()` panic on `None`; prefer `?`, `unwrap_or`, or `match` in production code.

## When to use which feature

- Use `Option<T>` for any value that may be absent — function returns, struct fields, lookups.
- Use `?` in functions returning `Option` to propagate absence concisely.
- Use `unwrap_or` / `unwrap_or_default` when the contract documents the default. Report each default that can change what the caller does.
- Reserve `unwrap()` / `expect()` for cases where `None` is a logic error (with a clear message).

## Source anchors

- `book/src/ch06-01-defining-an-enum.md`
- `book/src/ch06-02-match.md`
- `book/src/ch09-02-recoverable-errors-with-result.md`
- `rust-by-example/src/std/option.md`
- `rust-by-example/src/error/option_unwrap.md`
