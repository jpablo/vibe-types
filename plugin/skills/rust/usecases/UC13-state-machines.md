# State Machines

## The constraint

State transitions must be enforced at compile time. An object in state A can only call methods valid for state A, and transitions produce a new type representing the target state. Invalid transitions do not compile.

## Feature toolkit

- [-> T27](../catalog/T27-erased-phantom.md) — PhantomData for zero-cost state tags
- [-> T01](../catalog/T01-algebraic-data-types.md) — enums for runtime state machines
- [-> T21](../catalog/T21-encapsulation.md) — private fields to prevent state forgery

## Patterns

- Pattern A: typestate pattern — each state is a distinct type.
```rust
use std::marker::PhantomData;

struct Draft;
struct Review;
struct Published;

struct Article<S> {
    title: String,
    body: String,
    _state: PhantomData<S>,
}

impl Article<Draft> {
    fn new(title: impl Into<String>) -> Self {
        Article { title: title.into(), body: String::new(), _state: PhantomData }
    }

    fn write(&mut self, text: &str) {
        self.body.push_str(text);
    }

    fn submit(self) -> Article<Review> {
        Article { title: self.title, body: self.body, _state: PhantomData }
    }
}

impl Article<Review> {
    fn approve(self) -> Article<Published> {
        Article { title: self.title, body: self.body, _state: PhantomData }
    }

    fn reject(self) -> Article<Draft> {
        Article { title: self.title, body: self.body, _state: PhantomData }
    }
}

impl Article<Published> {
    fn url(&self) -> String {
        format!("/articles/{}", self.title.to_lowercase().replace(' ', "-"))
    }
}

let draft = Article::<Draft>::new("Rust Typestates");
let published = draft.submit().approve();
assert_eq!(published.url(), "/articles/rust-typestates");
```

Only a published article has a URL. This separate example checks the method lookup on a draft.

```rust,compile_fail,E0599
struct Draft;
struct Published;
struct Article<State>(State);
impl Article<Published> { fn url(&self) -> &str { "/article" } }
let draft = Article(Draft);
let _ = draft.url();
```

- Pattern B: enum-based state machine — runtime transitions with an exhaustive match. The transition returns an illegal step as an `Err`. The match lists each invalid pair, so a new state or action is a compile error.
```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum DoorState { Open, Closed, Locked }

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Action { Open, Close, Lock, Unlock }

impl DoorState {
    /// Returns the next state, or the unchanged state and the rejected action.
    fn transition(self, action: Action) -> Result<Self, (Self, Action)> {
        match (self, action) {
            (DoorState::Closed, Action::Open)   => Ok(DoorState::Open),
            (DoorState::Open,   Action::Close)  => Ok(DoorState::Closed),
            (DoorState::Closed, Action::Lock)   => Ok(DoorState::Locked),
            (DoorState::Locked, Action::Unlock) => Ok(DoorState::Closed),
            (DoorState::Open, Action::Open | Action::Lock | Action::Unlock)
            | (DoorState::Closed, Action::Close | Action::Unlock)
            | (DoorState::Locked, Action::Open | Action::Close | Action::Lock) => Err((self, action)),
        }
    }
}

assert_eq!(DoorState::Closed.transition(Action::Lock), Ok(DoorState::Locked));
assert_eq!(DoorState::Locked.transition(Action::Open), Err((DoorState::Locked, Action::Open)));
```

- Pattern C: consuming `self` to prevent reuse of old states.
```rust
use std::marker::PhantomData;

struct Connection<S> { _state: PhantomData<S> }
struct Disconnected;
struct Connected;

impl Connection<Disconnected> {
    fn connect(self) -> Connection<Connected> {
        Connection { _state: PhantomData }
    }
}

impl Connection<Connected> {
    fn send(&self, _data: &[u8]) { /* ... */ }
    fn disconnect(self) -> Connection<Disconnected> {
        Connection { _state: PhantomData }
    }
}

// let c = Connection::<Disconnected> { _state: PhantomData };
// c.send(&[1, 2]); // error: no method `send` on Connection<Disconnected>
// let c = c.connect();
// c.send(&[1, 2]); // OK
```

## Tradeoffs

| Approach | Strength | Weakness |
|----------|----------|----------|
| Typestate (PhantomData) | Invalid transitions are compile errors, zero runtime cost | One type per state — verbose with many states |
| Enum state machine | All states in one type, easy to serialize | Invalid transitions only caught at runtime; return each one as an `Err` |
| Consuming `self` | Prevents using an object after a transition | Cannot keep a reference to the old state |

## When to use which feature

- Use typestate when the number of states is small and transitions must be compiler-enforced (protocols, connection lifecycles).
- Use enum state machines when states are dynamic, serializable, or there are many states.
- Always consume `self` on transitions to prevent use-after-transition bugs.

## Source anchors

- `book/src/ch18-03-oo-design-patterns.md` — state pattern
- `rust-by-example/src/generics/phantom.md`
- `rust-reference/src/special-types-and-traits.md` — PhantomData
