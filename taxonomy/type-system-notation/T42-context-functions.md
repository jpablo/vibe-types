# T42 · Context functions

Build a greeting that requires a configuration. A context function records the dependency in its type. A normal function can also defer that dependency with an explicit parameter.

```text
Γ, implicit c : Config ⊢ body : Text
─────────────────────────────────────
Γ ⊢ contextual(body) : Config ?→ Text
```

`?→` marks a function whose context argument can be supplied by search. In the explicit encodings a caller must pass the configuration. The examples place the dependency in a callable value.

## Can a value defer its context requirement until use?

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
val result = greeting(using Config("Ada"))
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
