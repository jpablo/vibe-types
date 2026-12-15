# Compile-Time Concurrency Constraints

## The constraint

Threaded code should only compile when transfer and sharing are safe.

## Feature toolkit

- [-> T50](../catalog/T50-send-sync.md)
- [-> T05](../catalog/T05-type-classes.md)
- [-> T24](../catalog/T24-smart-pointers.md)

## Patterns

A worker API can transfer its join handle to the caller. The caller observes the result or a worker panic with `join`. Dropping this handle detaches the thread.

```rust
use std::thread::{self, JoinHandle};

fn run_in_thread<T: Send + 'static>(value: T) -> JoinHandle<T> {
    thread::spawn(move || value)
}

let job = run_in_thread(String::from("ready"));
assert_eq!(job.join().unwrap(), "ready");
```

- Pattern B: shared ownership with synchronization wrappers.
```rust
use std::sync::{Arc, Mutex};
let n = Arc::new(Mutex::new(0));
```

## Waiting for async tasks

A Tokio `JoinSet` owns its tasks. `join_next` observes a completed task or its `JoinError`. `abort_all` requests cancellation. Drain the set when the caller needs to know that cancellation has finished.

```rust
use tokio::task::JoinSet;

#[tokio::main(flavor = "current_thread")]
async fn main() {
    let mut tasks = JoinSet::new();
    tasks.spawn(async { 7u8 });
    assert_eq!(tasks.join_next().await.unwrap().unwrap(), 7);

    tasks.spawn(std::future::pending::<u8>());
    tasks.abort_all();
    let error = tasks.join_next().await.unwrap().unwrap_err();
    assert!(error.is_cancelled());
    assert!(tasks.is_empty());
}
```

When individual results are unnecessary, `tasks.shutdown().await` requests cancellation and waits for the set to empty. For native threads that borrow local data, `std::thread::scope` joins all scoped threads before it returns. [Tokio JoinSet](https://docs.rs/tokio/latest/tokio/task/struct.JoinSet.html) · [Scoped threads](https://doc.rust-lang.org/std/thread/fn.scope.html)

## Cleanup errors

A cleanup failure is also an outcome. `Drop::drop` returns `()`, so a cleanup in `drop` discards its error. A dropped `BufWriter` flushes its buffer and ignores a write error. Call `flush()?` or `into_inner()` before the end of the scope, so that the caller gets the error.

```rust
use std::io::{self, BufWriter, Write};

/// A sink that rejects each write.
struct FullDisk;

impl Write for FullDisk {
    fn write(&mut self, _: &[u8]) -> io::Result<usize> { Err(io::Error::other("disk full")) }
    fn flush(&mut self) -> io::Result<()> { Ok(()) }
}

fn save(out: impl Write, data: &[u8]) -> io::Result<()> {
    let mut writer = BufWriter::new(out);
    writer.write_all(data)?; // The bytes stay in the buffer.
    writer.flush()?;         // The write error comes back here.
    Ok(())
}

assert!(save(FullDisk, b"report").is_err());

let mut dropped = BufWriter::new(FullDisk);
assert!(dropped.write_all(b"report").is_ok()); // The buffer accepts the bytes.
drop(dropped); // The flush in `drop` fails, and the error is lost.
```

`into_inner()` flushes and returns the inner writer, or an `IntoInnerError` that holds the error. A `File` also closes in `drop` and ignores a close error. Call `sync_all()?` when the caller must know that the data is on the disk.

## Tradeoffs

- Safety constraints may require additional wrapper types.
- Some ownership patterns that work single-threaded (`Rc`, `RefCell`) fail for multithreading.

## When to use which feature

- Use `Send`/`Sync` bounds at API boundaries.
- Choose pointer/wrapper types based on sharing semantics.

## Source anchors

- `book/src/ch16-03-shared-state.md`
- `book/src/ch16-04-extensible-concurrency-sync-and-send.md`
- `book/src/ch15-04-rc.md`
- `book/src/ch15-05-interior-mutability.md`
