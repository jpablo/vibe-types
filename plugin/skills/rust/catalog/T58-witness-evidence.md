# Witness and Evidence Types (via PhantomData and Marker Traits)

> **Since:** Rust 1.0 (PhantomData, marker traits); patterns evolved with sealed traits and typestate idioms

## What it is

A wrapper can use a state parameter to record that a check succeeded. A function can require the checked state in its argument type. A sealed trait can restrict which types implement an interface.

## What constraint it enforces

**The module that owns the wrapper controls how callers obtain its checked state.** Keep its fields private and expose a transition that checks the input. `PhantomData<S>` records the state without storing an `S`. Anyone who can name `S` can create `PhantomData<S>`, even if `S` has a private constructor. The wrapper's construction paths determine what its state proves.

## Minimal snippet

```rust
mod auth {
    use std::marker::PhantomData;

    pub struct Verified(());    // ZST — private field, so it cannot be constructed outside this module
    pub struct Unverified;

    pub struct Email<S> {
        addr: String,
        _state: PhantomData<S>,
    }

    impl Email<Unverified> {
        pub fn new(addr: String) -> Self {
            Email { addr, _state: PhantomData }
        }

        pub fn verify(self) -> Result<Email<Verified>, String> {
            if self.addr.contains('@') {
                Ok(Email { addr: self.addr, _state: PhantomData })
            } else {
                Err("invalid email".into())
            }
        }
    }

    pub fn send(email: &Email<Verified>, body: &str) {
        println!("Sending to {}: {}", email.addr, body);
    }
}

fn main() {
    let raw = auth::Email::new("alice@example.com".into());
    // auth::send(&raw, "hi");  // error: expected Email<Verified>, found Email<Unverified>

    let verified = raw.verify().unwrap();
    auth::send(&verified, "hi");  // OK — evidence of verification
}
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **PhantomData** [→ T27](T27-erased-phantom.md) | The marker records the type parameter. The wrapper controls access to the checked state. |
| **Newtypes** [-> catalog/T03](T03-newtypes-opaque.md) | A `ValidatedInput` value records validation when every public construction path checks the input. |
| **Ownership and moves** [-> catalog/T10](T10-ownership-moves.md) | A function can consume a token by value. To enforce one use per issued token, keep its constructor private and prevent copying or cloning. |
| **Sealed traits** [-> catalog/T21](T21-encapsulation.md) | `pub trait Sealed: private::Sealed {}` prevents external implementations. Only the crate can create evidence of the sealed trait. |
| **Trait objects** [-> catalog/T36](T36-trait-objects.md) | A `dyn` trait object preserves the declared trait bounds. A sealed trait still restricts which types can provide the evidence. |

## Gotchas and limitations

1. **No compiler-assisted evidence synthesis.** Unlike Scala's `summon` or Lean's tactics, Rust requires you to manually thread evidence values through function calls. There is no implicit resolution for evidence types.

2. **Protect the wrapper.** A public constructor such as `Token::<S>::new()` for arbitrary `S` would let the caller choose the checked state. Put unchecked constructors inside the module and expose only validated transitions.

3. **Sealed trait boilerplate.** The sealed trait pattern requires a private super-trait in a private module. This is idiomatic but verbose. There is no language-level `sealed` keyword in Rust.

4. **PhantomData construction noise.** Every struct literal must include `_marker: PhantomData`. Use constructor functions to hide this from API consumers.

5. **No negation evidence.** You cannot express "this type does NOT implement Trait" in Rust's type system. Negative trait bounds are unstable and not generally available.

## Beginner mental model

In the example, `Email::new` returns an unverified address. The only public path to `Email<Verified>` is `verify`. That state records exactly the predicate the example checks, the presence of an `@` character. It does not establish mailbox ownership.

## Example A -- Capability tokens for database access

```rust
mod db {
    use std::marker::PhantomData;

    pub struct ReadOnly;
    pub struct ReadWrite;

    pub struct Connection<Mode> {
        _mode: PhantomData<Mode>,
    }

    pub fn connect_ro() -> Connection<ReadOnly> {
        Connection { _mode: PhantomData }
    }

    #[derive(Debug)]
    pub enum AuthError { EmptyPassword }

    pub fn connect_rw(password: &str) -> Result<Connection<ReadWrite>, AuthError> {
        if password.is_empty() {
            return Err(AuthError::EmptyPassword);
        }
        Ok(Connection { _mode: PhantomData })
    }

    pub fn query<M>(_conn: &Connection<M>, sql: &str) -> Vec<String> {
        println!("SELECT: {sql}");
        vec![]
    }

    pub fn execute(_conn: &Connection<ReadWrite>, sql: &str) {
        println!("EXECUTE: {sql}");
    }
}

fn main() -> Result<(), db::AuthError> {
    let ro = db::connect_ro();
    db::query(&ro, "SELECT * FROM users");
    // db::execute(&ro, "DROP TABLE users");  // error: expected Connection<ReadWrite>

    let rw = db::connect_rw("secret")?;
    db::execute(&rw, "INSERT INTO users VALUES (1)");  // OK
    assert!(db::connect_rw("").is_err());
    Ok(())
}
```

## Use-case cross-references

- [-> UC-01](../usecases/UC01-invalid-states.md) -- Evidence tokens make unauthorized operations (sending unverified email, writing to a read-only connection) unrepresentable at the type level.
- [-> UC-13](../usecases/UC13-state-machines.md) -- Typestate with PhantomData evidence models state machines where transitions require proof of the current state.
- [-> UC-20](../usecases/UC20-ownership-apis.md) — Moving a token transfers its authority to the next owner.

## Release history

Stable Rust 1.0 (2015) included the features used in these evidence encodings. A trait supplies a bound that the compiler checks. A value of a marker or witness type can be passed to a function, and `PhantomData` can tie the witness to a type parameter without storing a value. [Rust 1.0 book on trait bounds](https://github.com/rust-lang/rust/blob/1.0.0/src/doc/trpl/traits.md) [Rust 1.0 book on unit structs](https://github.com/rust-lang/rust/blob/1.0.0/src/doc/trpl/structs.md) [PhantomData stability record](https://doc.rust-lang.org/std/marker/struct.PhantomData.html)

## Source anchors

- `std::marker::PhantomData` documentation
- `nomicon/src/phantom-data.md`
- "Typestate pattern in Rust" (Rust API Guidelines)
- `rust-reference/src/items/traits.md` -- sealed trait pattern
