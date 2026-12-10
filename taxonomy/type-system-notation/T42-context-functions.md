# T42 · Context functions

A **context function** waits for a context argument. Its type records the requirement. A caller can supply that argument explicitly or let the language search for it.

## Form a context function

```text
Γ extended with context c : C ⊢ body : R
──────────────────────────────────────────────────────────  Context abstraction
Γ ⊢ contextual(c, body) : C ?→ R
```

The binder supplies `c` to the body. The function can be passed as a value while the requirement remains in its type.

## Apply a context function

```text
Γ ⊢ f : C ?→ R
the call supplies c : C explicitly or search in Γ selects it
──────────────────────────────────────────────────────────  Context application
Γ ⊢ applyContext(f, c) : R
```

## Example of deferring a greeting

Suppose a greeting needs a recipient's name from a configuration. A program can prepare the greeting function before it has the configuration. Its type `Config ?→ Text` records that dependency. In Scala, the two successful calls supply a configuration explicitly and by search. The call with neither source fails when it tries to obtain a string. Python, Rust, and TypeScript pass the configuration as an ordinary parameter. Lean uses an instance parameter.

| Language | Mechanism | Result in this example | Reference |
|---|---|---|---|
| Scala 3 | Context function | The value waits for a `Config`. Requesting a `String` without supplying or finding a context fails. | [Scala 3 T42](../../plugin/skills/scala3/catalog/T42-context-functions.md) |
| Python | Explicit callable | The function value takes the configuration as an ordinary argument. | [Python T22](../../plugin/skills/python/catalog/T22-callable-typing.md) |
| Rust | Explicit function pointer | The caller passes a borrowed configuration when invoking the stored function. | [Rust T22](../../plugin/skills/rust/catalog/T22-callable-typing.md) |
| Lean 4 | Instance argument | The body can use an instance-implicit configuration. `letI` supplies it locally. | [Lean 4 T42](../../plugin/skills/lean/catalog/T42-context-functions.md) |
| TypeScript | Explicit function type | The parameter records the required field and the caller supplies it. | [TypeScript T22](../../plugin/skills/typescript/catalog/T22-callable-typing.md) |

<details>
<summary>Compiler examples</summary>

### Scala 3

```scala
case class Config(name: String)
type Greeting = Config ?=> String
def greeting: Greeting = summon[Config].name
val deferred: Greeting = greeting
val result = deferred(using Config("Ada"))
def bySearch: String =
  given Config = Config("Ada")
  deferred
val missing: String = greeting // error[E172]
```

### Python

```python
from collections.abc import Callable
from dataclasses import dataclass

@dataclass
class Config:
    name: str

greeting: Callable[[Config], str] = lambda c: c.name
result = greeting(Config("Ada"))
```

### Rust

```rust
struct Config { name: String }
fn greeting(c: &Config) -> &str { &c.name }
let f: fn(&Config) -> &str = greeting;
```

### Lean 4

```lean
class Config where name : String
def greeting [c : Config] : String := c.name
def result : String :=
  letI : Config := ⟨"Ada"⟩
  greeting
```

### TypeScript

```typescript
type Config = { name: string };
type Greeting = (c: Config) => string;
const greeting: Greeting = c => c.name;
const result = greeting({ name: "Ada" });
```

</details>

[Type System Notation](README.md)
