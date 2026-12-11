# Monad Transformers (via Middleware and Layered Architecture)

> **Since:** tower 0.3+ (Layer/Service pattern); stable Rust

## What it is

Rust has no monad transformer types, but the same compositional pattern — layering cross-cutting concerns around a core computation — appears throughout the ecosystem as **middleware** and **service layers**. The canonical example is the **tower** crate's `Service` trait and `Layer` abstraction: a `Service` processes requests and produces responses (potentially async and fallible), and a `Layer` wraps a `Service` to add behavior (timeouts, retries, logging, authentication) without modifying the inner service.

This is structurally analogous to monad transformers: each `Layer` adds an "effect" (timeout = error, retry = state, logging = writer) to the service stack, and the types compose. The difference is that Rust's approach is object-oriented (trait objects or generics over `Service`) rather than monadic, and the composition is explicit rather than automatic.

Beyond tower, the same pattern appears in HTTP frameworks (axum middleware, actix-web middleware), async runtimes, and even synchronous pipelines (iterator adaptors wrapping inner iterators).

## What constraint it enforces

**Tower checks the bounds of each service and layer. `Retry` needs a cloneable policy and inner service. The policy decides whether it can produce another request.** A timeout wraps the service's future, which can complete immediately.

## Minimal snippet

A request can omit `Clone`. In this example, the policy declines to repeat it.

```rust
use std::convert::Infallible;
use std::future::{ready, Ready};
use tower::{retry::{Policy, Retry}, service_fn, Service};

struct Request;
#[derive(Clone)]
struct Once;

impl Policy<Request, (), Infallible> for Once {
    type Future = Ready<()>;
    fn retry(&mut self, _: &mut Request, _: &mut Result<(), Infallible>) -> Option<Ready<()>> { None }
    fn clone_request(&mut self, _: &Request) -> Option<Request> { None }
}

fn accepts_requests(_: impl Service<Request>) {}
let service = service_fn(|_: Request| ready(Ok::<(), Infallible>(())));
accepts_requests(Retry::new(Once, service));
```

A policy can also construct a new request from selected fields. Returning `None` from `clone_request` disables retries for that request. [Tower retry policy](https://docs.rs/tower/0.5.3/tower/retry/trait.Policy.html)

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Traits** [-> T05](T05-type-classes.md) | `Service<Request>` is a trait with associated types `Response`, `Error`, and `Future`. Middleware is generic over any `S: Service`. |
| **Generics and bounds** [-> T04](T04-generics-bounds.md) | Layers constrain the inner service with trait bounds: `S: Service<Request> + Clone` for retry, `S: Service<Request>` with `S::Future: Send` for async. |
| **Async/await** [-> T12](T12-effect-tracking.md) | `Service::call` returns a `Future`. Async middleware composes futures, similar to how monadic bind composes computations. |
| **Functor/Monad patterns** [-> T54](T54-functor-applicative-monad.md) | `ServiceExt::map_response` is Functor map; `ServiceExt::and_then` is monadic bind on the response. Iterator adaptors follow the same pattern. |
| **Ownership** [→ T10](T10-ownership-moves.md) | The service takes the request by value. A retry needs another request from its policy. |

## Gotchas and limitations

1. **Type complexity.** Composed tower services produce deeply nested types like `Retry<RetryPolicy, Timeout<RateLimit<MyService>>>`. Use `BoxService` or `BoxCloneService` to erase the type when it becomes unwieldy, at the cost of dynamic dispatch.

2. **No automatic lifting.** Unlike monad transformers where `MonadTrans` (`lift`) can lift operations into the stack, each tower layer must explicitly decide how to forward calls. The `Layer` trait's `layer` method is the manual composition point.

3. **Error type alignment.** Each layer may produce its own error type. Composing layers requires error types to align (via `Into` conversions) or be unified into a common error enum. This is analogous to the transformer stack ordering problem.

4. **Backpressure and readiness.** `Service::poll_ready` introduces a readiness protocol that middleware must correctly propagate. Incorrectly implementing `poll_ready` in a custom layer can cause deadlocks or dropped requests.

5. **Not a general-purpose abstraction.** Tower's `Service`/`Layer` pattern is specific to request-response workflows. It does not generalize to arbitrary effect composition the way monad transformers do in Scala or Lean.

## Beginner mental model

Each layer wraps an inner service. A timeout adds a deadline to its future. A retry can call the service again if its policy supplies another request. Type erasure can hide the stack's concrete type.

## Example A -- Custom middleware layer

```rust
use std::task::{Context, Poll};
use std::pin::Pin;
use std::future::Future;
use tower::Service;

// Logging middleware that wraps any service
struct LogService<S> {
    inner: S,
    prefix: String,
}

impl<S, Req> Service<Req> for LogService<S>
where
    S: Service<Req>,
    Req: std::fmt::Debug,
{
    type Response = S::Response;
    type Error = S::Error;
    type Future = S::Future;

    fn poll_ready(&mut self, cx: &mut Context<'_>) -> Poll<Result<(), Self::Error>> {
        self.inner.poll_ready(cx)
    }

    fn call(&mut self, req: Req) -> Self::Future {
        println!("{}: {:?}", self.prefix, req);
        self.inner.call(req)
    }
}
```

## Example B -- Iterator adaptors as functor/monad composition

```rust
fn process_data(input: &[&str]) -> Vec<i32> {
    input.iter()
        .filter_map(|s| s.parse::<i32>().ok())  // OptionT-like: filter + map
        .map(|n| n * 2)                          // Functor: transform values
        .filter(|n| *n > 10)                     // MonadPlus: guard
        .collect()                               // realize the lazy stack
}

fn main() {
    let data = vec!["5", "abc", "10", "3", "20"];
    println!("{:?}", process_data(&data)); // [20, 40]
}
```

## Use-case cross-references

- [-> UC-01](../usecases/UC01-invalid-states.md) -- Middleware layers ensure required cross-cutting concerns (auth, validation) are always applied.
- [-> UC-08](../usecases/UC08-error-handling.md) -- Error-handling layers (retry, fallback) compose with the service stack for resilient error recovery.
- [-> UC-13](../usecases/UC13-state-machines.md) -- Service readiness (`poll_ready`) encodes a two-state machine (ready/not-ready) in the API.
- [Ownership-safe APIs](../usecases/UC20-ownership-apis.md) explains the transfer of request ownership.

## Release history

Stable Rust 1.0 (2015) supplied the traits and generics used by the middleware encoding. Rust 1.36 (2019) stabilized the standard `Future` trait, and 1.39 (2019) added `async` and `await`. Tower's `Layer` and `Service` APIs are library features. Tower 0.3.0, which used both traits, was published in 2019. [Rust 1.0 book on traits](https://github.com/rust-lang/rust/blob/1.0.0/src/doc/trpl/traits.md) [Rust 1.36 announcement](https://blog.rust-lang.org/2019/07/04/Rust-1.36.0/) [Rust 1.39 announcement](https://blog.rust-lang.org/2019/11/07/Rust-1.39.0/) [Tower 0.3.0 crate](https://docs.rs/crate/tower/0.3.0)

## Source anchors

- [tower crate documentation](https://docs.rs/tower)
- [tower Service trait](https://docs.rs/tower/latest/tower/trait.Service.html)
- [tower Layer trait](https://docs.rs/tower/latest/tower/trait.Layer.html)
- [axum middleware guide](https://docs.rs/axum/latest/axum/middleware/index.html)
