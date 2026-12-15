# Annotated and Type Metadata

> **Since:** Python 3.9 (PEP 593) | **Backport:** `typing_extensions` (Python 3.7+)

## What it is

`Annotated[T, metadata1, metadata2, ...]` wraps a base type `T` with arbitrary metadata objects that static type checkers see as `T` but runtime tools (Pydantic, beartype, attrs, FastAPI) can inspect via `typing.get_type_hints(include_extras=True)`. This creates a clean separation: the static checker enforces the type `T`, while runtime validators enforce the metadata constraints. It is the standard mechanism for embedding domain rules — value ranges, string patterns, custom validators — directly in type annotations without inventing new types.

## What constraint it enforces

**The static type checker treats `Annotated[T, ...]` exactly as `T`, enforcing all normal type constraints. The metadata is invisible to the checker but available at runtime for frameworks that perform additional validation. This means `Annotated` does not add static constraints — it adds a standardized channel for runtime constraints that coexist with static types.**

## Minimal snippet

```python
from typing import Annotated

type PositiveInt = Annotated[int, "must be > 0"]

def square(n: PositiveInt) -> int:
    return n * n

square(5)       # OK — int is compatible with Annotated[int, ...]
square("hi")    # error: "Literal['hi']" is not assignable to "int"
square(-3)      # OK to the static checker (it ignores the metadata)
                # but a runtime validator would reject this
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Basic annotations** [-> T13](T13-null-safety.md) | `Annotated` wraps any base type. `Annotated[int \| None, ...]` works as expected — the checker sees `int \| None`. |
| **TypedDict** [-> T31](T31-record-types.md) | TypedDict values can be `Annotated` to attach per-field metadata: `class User(TypedDict): age: Annotated[int, Gt(0)]`. |
| **Dataclasses** [-> T06](T06-derivation.md) | Dataclass fields with `Annotated` types let runtime validators (Pydantic dataclasses, beartype) enforce constraints on construction. |
| **Unpack / kwargs** [-> T46](T46-kwargs-typing.md) | `Annotated` can appear inside `Unpack[TypedDict]` field types, attaching metadata to individual keyword arguments. |

## Gotchas and limitations

1. **The static checker ignores all metadata.** `Annotated[int, Gt(0)]` is just `int` to mypy and pyright. If you expect the checker to reject `square(-3)`, it will not. Runtime validation is a separate step.

2. **Metadata objects must be immutable or at least hashable in practice.** While Python does not enforce this, mutable metadata leads to subtle bugs when frameworks cache or compare annotations.

3. **Nesting `Annotated` flattens.** `Annotated[Annotated[int, A], B]` is equivalent to `Annotated[int, A, B]`. The metadata is merged for directly nested annotations. A named alias can retain a separate layer. Example B resolves that layer before reading its rules.

4. **`get_type_hints()` strips metadata by default.** You must pass `include_extras=True` to preserve `Annotated` wrappers. This is a common source of bugs in custom framework code.

   ```python
   from typing import get_type_hints, Annotated

   class Cfg:
       x: Annotated[int, "meta"]

       def __init__(self) -> None:
           self.x = 0

   get_type_hints(Cfg)                          # {'x': int}  — metadata lost
   get_type_hints(Cfg, include_extras=True)     # {'x': Annotated[int, 'meta']}
   ```

5. **Not all frameworks interpret metadata the same way.** Pydantic, beartype, and cattrs each have their own metadata protocols. There is no universal standard for what metadata objects mean — only a standard for where they live.

6. **`Annotated` requires at least one metadata argument.** `Annotated[int]` is invalid and will raise a `TypeError` at runtime.

## Beginner mental model

Think of `Annotated` as a **sticky note attached to a type**. The type checker reads the type and ignores the sticky note. Runtime validators read the sticky note and enforce whatever rules it describes. This lets you write `Annotated[int, Gt(0)]` and get two layers of safety: the checker ensures it is an `int`, and Pydantic (or beartype, etc.) ensures it is positive.

## Example A — Pydantic model with Annotated field constraints

Pydantic applies these rules when it constructs a model. Both models can reuse the same annotated field types.

```python,run
from typing import Annotated
from pydantic import BaseModel, Field, ValidationError

type NonEmptyStr = Annotated[str, Field(min_length=1, max_length=100)]
type USD = Annotated[float, Field(gt=0)]
type BoundedCount = Annotated[int, Field(ge=0, le=10_000)]

class Product(BaseModel):
    name: NonEmptyStr
    price: USD
    quantity: BoundedCount

class Order(BaseModel):
    customer: NonEmptyStr
    total: USD
    item_count: BoundedCount

assert Product(name="Widget", price=9.99, quantity=50).quantity == 50
assert Order(customer="Ada", total=9.99, item_count=0).item_count == 0
try:
    Product(name="", price=-1, quantity=10_001)
except ValidationError as error:
    assert {item["loc"] for item in error.errors()} == {("name",), ("price",), ("quantity",)}
else:
    raise AssertionError("Expected the model to reject all three fields")
```

FastAPI uses the same pattern for request validation (requires `fastapi`):

```text
from typing import Annotated
from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items")
def list_items(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> list[dict[str, str]]:
    ...

# The static checker sees: skip: int, limit: int
# FastAPI enforces: skip >= 0, 1 <= limit <= 100
# OpenAPI docs are auto-generated from the metadata
```

## Example B — Custom validator metadata for domain rules

```python,run
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, TypeAliasType, get_args, get_origin, get_type_hints

@dataclass(frozen=True)
class Gt:
    value: int

@dataclass(frozen=True)
class MaxLen:
    value: int

@dataclass(frozen=True)
class Pattern:
    regex: str

type Email = Annotated[str, Pattern(r"[\w.+-]+@[\w-]+\.[\w.]+"), MaxLen(254)]
type Age = Annotated[int, Gt(0)]

@dataclass(frozen=True)
class UserProfile:
    email: Email
    age: Age

def field_errors(name: str, value: object, annotation: object) -> list[str]:
    if isinstance(annotation, TypeAliasType):
        annotation = annotation.__value__
    if get_origin(annotation) is not Annotated:
        raise ValueError("Expected an Annotated field")
    base, *rules = get_args(annotation)
    if type(value) is not base:
        return [f"{name}: expected {base.__name__}, got {type(value).__name__}"]
    errors: list[str] = []
    for rule in rules:
        match rule:
            case Gt(limit):
                if not isinstance(value, int) or value <= limit:
                    errors.append(f"{name}: must be > {limit}")
            case MaxLen(limit):
                if not isinstance(value, str) or len(value) > limit:
                    errors.append(f"{name}: longer than {limit}")
            case Pattern(regex):
                if not isinstance(value, str) or re.fullmatch(regex, value) is None:
                    errors.append(f"{name}: does not match the pattern")
            case _:
                raise ValueError(f"Unsupported rule {rule!r}")
    return errors

HINTS = get_type_hints(UserProfile, include_extras=True)

# Return the frozen value or each field error, not a bool that leaves only the raw input
def parse_profile(raw: Mapping[str, object]) -> UserProfile | list[str]:
    errors = [error for name, hint in HINTS.items()
              for error in (field_errors(name, raw[name], hint) if name in raw else [f"{name}: missing"])]
    if errors:
        return errors
    email, age = raw["email"], raw["age"]
    assert isinstance(email, str) and isinstance(age, int)  # field_errors checked both types
    return UserProfile(email, age)

valid = {"email": "a@example.org", "age": 25}
assert parse_profile(valid) == UserProfile("a@example.org", 25)
assert parse_profile(valid | {"age": 0}) == ["age: must be > 0"]
assert parse_profile(valid | {"age": True}) == ["age: expected int, got bool"]
assert parse_profile({"email": "missing-at-sign"}) == ["email: does not match the pattern", "age: missing"]
assert parse_profile(valid | {"email": "x" * 250 + "@example.org"}) == ["email: longer than 254"]
```

Combining with beartype for automatic runtime enforcement (requires `beartype`):

```text
from typing import Annotated
from beartype import beartype
from beartype.vale import Is

type Probability = Annotated[float, Is[lambda x: 0.0 <= x <= 1.0]]

@beartype
def log_odds(p: Probability) -> float:
    import math
    return math.log(p / (1 - p))

log_odds(0.8)    # OK at runtime
log_odds(1.5)    # beartype raises BeartypeCallHintParamViolation
# Static checker: no error in either case (it sees float)
```

## Common type-checker errors and how to read them

### No error when you expect one

The most common "error" with `Annotated` is the absence of a static error. Remember: the checker ignores metadata entirely. `Annotated[int, Gt(0)]` is just `int` to the checker. If you need static enforcement of value constraints, consider `Literal`, `NewType`, or an enum instead.

### `error: Argument 1 has incompatible type "str"; expected "int"`

This is a normal type error on the base type. `Annotated[int, ...]` is `int`, so passing a `str` is rejected. The metadata plays no role.

### `TypeError: Annotated needs at least two arguments` (runtime)

You wrote `Annotated[int]` without any metadata. Add at least one metadata argument: `Annotated[int, "some constraint"]`.

### `error: Type alias "X" is not valid as a type` (mypy, some versions)

Older mypy versions had limited support for `type` statement aliases involving `Annotated`. Use explicit `TypeAlias` or upgrade mypy.

### Metadata lost in `get_type_hints` output

You called `get_type_hints(cls)` without `include_extras=True`. The returned dict will show plain `int` instead of `Annotated[int, ...]`. Always pass `include_extras=True` when you need metadata.

## Use-case cross-references

- [-> UC02](../usecases/UC02-domain-modeling.md) — API boundary validation where Annotated bridges static types and runtime enforcement.
- [-> UC09](../usecases/UC09-builder-config.md) — Pydantic/FastAPI models that use Annotated for field constraints and OpenAPI schema generation.

## When to use

- **API boundaries** — validate untrusted input (HTTP requests, CLI args, config files) once at entry points, then pass validated values downstream
- **Domain primitives with invariants** — values like email addresses, ports, currency amounts, ISO codes that have specific validation rules
- **Public library APIs** — guarantee consumers cannot construct invalid state without going through your validated constructors

With Pydantic at the boundary (requires `pydantic`):

```text
from typing import Annotated
from pydantic import BaseModel, Field

# ✅ Validate at the API boundary, then pass the validated model downstream
type Email = Annotated[str, Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]

class User(BaseModel):
    email: Email  # validated by Pydantic at construction
```

## When not to use

- **High-frequency inner loops** — avoid runtime validation on hot paths; validate once upstream instead
- **Trusted internal values** — values constructed entirely within code that cannot produce invalid state
- **Transitory computed values** — temporary values where validation cost outweighs benefit

```python
from typing import Annotated

# ❌ Don't hang validation metadata on hot-loop internals
def process_numbers_bad(nums: list[Annotated[int, "ge=0"]]) -> int:
    total = 0
    for n in nums:
        total += n  # validation already happened upstream; metadata buys nothing here
    return total

# ✅ Validate once at the boundary, then use plain int
def process_numbers(nums: list[int]) -> int:
    return sum(nums)
```

## Antipatterns when using Annotated

### Re-validating already-validated values

`Annotated` metadata is for single validation at entry points, not repeated checks (requires `pydantic`). A Pydantic model is mutable by default, and it does not check an assignment. It also ignores an unknown field by default. Set `frozen=True` and `extra="forbid"`, so that the checked value stays true and a misspelled key is an error:

```text
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

type PositiveInt = Annotated[int, Field(gt=0)]

class Order(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    quantity: PositiveInt

# ❌ Double validation
def process_order(order: Order) -> None:
    if order.quantity <= 0:  # redundant — already validated by Pydantic
        raise ValueError
    ...

# ✅ Trust the type — validation already happened
def process_order_trusting(order: Order) -> None:
    # order.quantity is > 0: the model is frozen, so no assignment can change it
    total = order.quantity * 9.99
```

### Using metadata as a replacement for actual validation logic

Bare metadata enforces nothing by itself:

```python
from typing import Annotated

type MustBePositive = Annotated[int, "must be > 0"]

def process(n: MustBePositive) -> int:
    return n * 2

process(-5)  # ❌ No error, static or runtime — nothing enforces "must be > 0"
```

Pair the metadata with a validator that actually checks it (requires `pydantic`):

```text
from typing import Annotated
from pydantic import BaseModel, Field

type PositiveInt = Annotated[int, Field(gt=0)]

class Config(BaseModel):
    value: PositiveInt

Config(value=-5)  # ValidationError at runtime
```

### Bypassing the validator with raw values

The static checker cannot evaluate the constraint, so invalid raw values pass it silently — only validated construction catches them (requires `pydantic`):

```text
from typing import Annotated
from pydantic import BaseModel, Field

type Email = Annotated[str, Field(pattern=r".+@.+")]

class User(BaseModel):
    email: Email

# ❌ The checker sees a plain str and stays silent;
# the mistake only surfaces when Pydantic validates at construction
user = User(email="invalid")  # ValidationError at runtime

# ✅ Construct with valid data — validation happens once, here
user = User(email="valid@example.com")
```

### Over-using Annotated for semantic naming without constraints

```python
from typing import Annotated, NewType

# ❌ Bare metadata strings add no checking, static or runtime
type UserIdAnnotated = Annotated[str, "user id"]
type OrderIdAnnotated = Annotated[str, "order id"]

# ✅ Use NewType for a nominal distinction the checker enforces
UserId = NewType("UserId", str)
OrderId = NewType("OrderId", str)
```

## Antipatterns where Annotated + validation results in better code

### Repeated inline validation at every call site

```python
import re

# ❌ Validation repeated at every use site
def send_email(to: str) -> None:
    if not re.match(r"[^\s@]+@[^\s@]+\.[^\s@]+$", to):
        raise ValueError(f"Invalid email: {to}")
    ...

def add_recipient(email: str) -> None:
    if not re.match(r"[^\s@]+@[^\s@]+\.[^\s@]+$", email):
        raise ValueError(f"Invalid email: {email}")
    ...

def notify_admin(email: str) -> None:
    if not re.match(r"[^\s@]+@[^\s@]+\.[^\s@]+$", email):
        raise ValueError(f"Invalid email: {email}")
    ...
```

Better — validate once upstream, and pass the validated model downstream (requires `pydantic`). The checker sees an `Annotated` alias as plain `str`. Thus a function that takes `to: Email` also accepts a raw string that no code checked:

```text
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

type Email = Annotated[str, Field(pattern=r"[^\s@]+@[^\s@]+\.[^\s@]+$")]

# Validate once at the boundary
class Recipient(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    email: Email

def send_email(to: Recipient) -> None:
    ...  # no validation needed: to.email passed the check in Recipient

def add_recipient(to: Recipient) -> None:
    ...  # no validation needed

to = Recipient(email="user@example.com")  # validated once
send_email(to)                            # a raw str is a type error here
```

### Magic string constants without validation

Raw string literals can hide typos that nothing ever checks:

```text
# ❌ Magic strings — no static or runtime safety
ADMIN_EMAIL = "admin@example.com"
SUPPORT_EMAIL = "support@exampl.com"  # typo, no one catches this

# ✅ Validate the constants through a Pydantic model (requires pydantic)
from typing import Annotated
from pydantic import BaseModel, Field

type Email = Annotated[str, Field(pattern=r"[^\s@]+@[^\s@]+\.[^\s@]+$")]

class Config(BaseModel):
    admin_email: Email
    support_email: Email

config = Config(
    admin_email="admin@example.com",
    support_email="support@example.com",
)  # a typo'd address raises ValidationError right here
```

### Validity checks duplicated across functions

```python
# ❌ Every function re-checks the same invariant
type UserIdInput = str | None

def delete_user(id: UserIdInput) -> None:
    if not id or not id.strip():
        raise ValueError("Invalid user ID")

def archive_user(id: UserIdInput) -> None:
    if not id or not id.strip():
        raise ValueError("Invalid user ID")

def transfer_user(id: UserIdInput) -> None:
    if not id or not id.strip():
        raise ValueError("Invalid user ID")
```

Better — validate once, then pass the validated model (requires `pydantic`). A parameter of type `UserId` accepts each `str`, because the checker ignores the metadata:

```text
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

type UserId = Annotated[str, Field(min_length=1, pattern=r"^\w+$")]

class UserInput(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: UserId

def delete_user(user: UserInput) -> None: ...   # user.id passed the check
def archive_user(user: UserInput) -> None: ...  # user.id passed the check

input_data = UserInput(id="user123")  # validated once
delete_user(input_data)               # a raw str is a type error here
```

### Repeated range checks scattered through the code

```python
# ❌ The same range check at every location
def connect(host: str, port: int) -> None:
    if not (1 <= port <= 65535):
        raise ValueError("Invalid port")

def configure_server(port: int) -> None:
    if not (1 <= port <= 65535):
        raise ValueError("Invalid port")

def validate_config(port: int) -> None:
    if not (1 <= port <= 65535):
        raise ValueError("Invalid port")
```

Better — single validation at the boundary, and the validated model downstream (requires `pydantic`). The checker sees `Port` as `int`, so `connect` must take the model to keep the range check:

```text
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

type Port = Annotated[int, Field(ge=1, le=65535)]

class ServerConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    host: str
    port: Port

def connect(config: ServerConfig) -> None:
    ...  # config.port passed the range check when ServerConfig was built

config = ServerConfig(host="localhost", port=8080)  # validated once
connect(config)                                     # a raw int is a type error here
```

## Release history

Python 3.9 (2020) added `typing.Annotated`. It lets a library attach metadata to a type, such as a validation rule. Python's typing specification lets a checker use the underlying type when it has no rule for the metadata. [PEP 593 · Annotated type metadata](https://peps.python.org/pep-0593/)

## Source anchors

- [PEP 593 — Flexible function and variable annotations](https://peps.python.org/pep-0593/) — `Annotated`
- [typing spec — Annotated](https://typing.readthedocs.io/en/latest/spec/qualifiers.html#annotated)
- [Python docs — typing.Annotated](https://docs.python.org/3/library/typing.html#typing.Annotated)
- [Pydantic docs — Field](https://docs.pydantic.dev/latest/concepts/fields/) — Pydantic's `Annotated` + `Field` pattern
- [beartype docs — beartype.vale.Is](https://beartype.readthedocs.io/en/latest/api_vale/) — beartype's `Annotated` validators
