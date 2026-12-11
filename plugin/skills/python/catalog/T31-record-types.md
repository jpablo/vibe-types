# TypedDict

## What it is

`TypedDict` lets you declare the shape of a dictionary: which keys must or may exist, and what type each value must have. Unlike a regular `dict[str, Any]`, a TypedDict annotation gives the type checker per-key type information, catching missing keys, extra keys, and wrong value types at check time. Python 3.8 (PEP 589) introduced the basic form; Python 3.11 (PEP 655) added `Required` and `NotRequired` markers for fine-grained control over individual keys; Python 3.13 (PEP 705) added `ReadOnly` for immutable fields.

**Since:** Python 3.8 (PEP 589); `Required`/`NotRequired` — Python 3.11 (PEP 655); `ReadOnly` — Python 3.13 (PEP 705)

## What constraint it enforces

**Dictionary keys, value types, and required/optional presence are verified statically; accessing an undeclared key or assigning a wrong-typed value is an error.**

The checker treats a TypedDict as a structural type: it knows exactly which keys exist, what types they hold, and whether each key is required or optional. This prevents the class of bugs where a key is misspelled, forgotten, or given a value of the wrong type — all of which would silently succeed with a plain `dict`.

## Minimal snippet

```python
# expect-error
from typing import TypedDict


class Point(TypedDict):
    x: float
    y: float


p: Point = {"x": 1.0, "y": 2.0}       # OK
p2: Point = {"x": 1.0}                  # error: Missing key "y"
p3: Point = {"x": 1.0, "y": 2.0, "z": 3.0}  # error: Extra key "z"
p["x"] = "hello"                        # error: Value of "x" has incompatible type "str"
```

## Interaction with other features

| Feature | How it composes |
|---------|-----------------|
| **Literal types** [-> T52](T52-literal-types.md) | `Literal` values often serve as discriminator keys in tagged-union patterns: `Union[SuccessResponse, ErrorResponse]` where each TypedDict has a `Literal["ok"]` or `Literal["error"]` type field. |
| **Annotated** [-> T26](T26-refinement-types.md) | `Annotated[str, MaxLen(100)]` can be used as a TypedDict value type to carry runtime validation metadata alongside the static type. |
| **Unpack / **kwargs** [-> T46](T46-kwargs-typing.md) | `**kwargs: Unpack[MyTypedDict]` (PEP 692) lets you type individual keyword arguments via a TypedDict. |
| **Union** [-> T02](T02-union-intersection.md) | TypedDicts are commonly used as members of a Union for structured variant types (e.g., different API response shapes). |
| **Protocol** [-> T07](T07-structural-typing.md) | TypedDict is itself a form of structural typing for dicts — it shares the "shape over name" philosophy with Protocols. |

### A read-only field and its mutable value

`ReadOnly` applies to the key in this view. Another reference can replace the field, and both references can change the list. Use an owned tuple if its contents must stay fixed.

```python,run
from typing import ReadOnly, TypedDict

class View(TypedDict):
    tags: ReadOnly[list[str]]

class Editable(TypedDict):
    tags: list[str]

def add_tag(view: View) -> None:
    view["tags"].append("checked")

def observe(view: View, owner: Editable) -> None:
    add_tag(view)
    assert owner["tags"] == ["checked"]
    owner["tags"] = ["new"]
    assert view["tags"] == ["new"]

owner: Editable = {"tags": []}
observe(owner, owner)
```

Pyright rejects both field operations on the read-only view.

```python,compile_fail
from typing import ReadOnly, TypedDict

class View(TypedDict):
    tags: ReadOnly[list[str]]

def replace(view: View) -> None:
    view["tags"] = []  # error[reportTypedDictNotRequiredAccess]: read-only key
    del view["tags"]  # error[reportGeneralTypeIssues]: read-only key
```

## Gotchas and limitations

1. **TypedDicts are not classes at runtime.** They are regular `dict` instances. You cannot add methods, use `isinstance` checks (`isinstance(x, Point)` raises `TypeError`), or use inheritance for logic. `typing.is_typeddict` (3.10+) only inspects *type objects* — it tells you whether a class was declared as a TypedDict, not whether a runtime dict matches the shape.

2. **`total=True` is the default.** All keys are required unless you use `total=False` (which makes *all* keys optional) or use per-key `Required`/`NotRequired` markers (3.11+). Mixing the two models is a common source of confusion.

3. **Recursive TypedDicts need a forward reference.** A TypedDict that references itself (e.g., a tree node whose `children` are nodes) is supported by both pyright and mypy (since mypy 0.990, on by default) — write the self-reference as the class name inside the class body, where it is a forward reference.

4. **Structural compatibility is loose.** A plain `dict[str, Any]` is *not* automatically compatible with a TypedDict, but a TypedDict *is* compatible with `Mapping[str, object]`. This asymmetry catches people off guard when passing dicts to functions that expect TypedDicts.

5. **Extra keys handling varies.** mypy rejects extra keys in TypedDict literals. pyright also rejects them in direct construction but may be more lenient in some assignment contexts. Neither checker prevents extra keys at runtime.

6. **Inheritance.** TypedDicts support inheritance to extend shapes, but multiple inheritance from TypedDicts with overlapping keys of different types is an error.

## Beginner mental model

Think of a TypedDict as a **form with labeled fields**. Each field has a name (the key), a required type for the value, and may be marked optional. The type checker acts like a form validator: it ensures every required field is filled in, no unknown fields are added, and every value has the correct type. At runtime, though, it is still just a regular Python dict — the form is a compile-time overlay.

## Example A — API response with required and optional fields

```python
# expect-error
from typing import NotRequired, TypedDict


class UserResponse(TypedDict):
    id: int
    username: str
    email: str
    bio: NotRequired[str]          # optional — may be absent
    avatar_url: NotRequired[str]   # optional


def display_user(user: UserResponse) -> str:
    # Required keys are always safe to access
    header = f"{user['username']} (#{user['id']})"     # OK

    # Optional keys need a .get() or `in` check
    bio = user.get("bio", "No bio provided")           # OK
    return f"{header}: {bio}"


def shout_bio(user: UserResponse) -> str:
    # Subscripting a NotRequired key directly is rejected by pyright
    # (reportTypedDictNotRequiredAccess); mypy allows it, but it can
    # raise KeyError at runtime.
    return user["bio"].upper()  # error: "bio" is not a required key in "UserResponse", so access may result in runtime exception


# Construction
valid: UserResponse = {
    "id": 1,
    "username": "alice",
    "email": "alice@example.com",
}  # OK — NotRequired fields can be omitted

invalid: UserResponse = {  # error: "email" is required in "UserResponse"
    "id": 1,
    "username": "alice",
}
```

## Example B — Configuration dict with NotRequired and defaults

```python
# expect-error
from typing import NotRequired, Required, TypedDict


class DBConfig(TypedDict, total=False):
    """All keys optional by default (total=False), except those marked Required."""
    host: Required[str]
    port: NotRequired[int]       # optional (explicit, redundant with total=False)
    database: Required[str]
    timeout_seconds: NotRequired[int]  # optional (explicit, redundant with total=False)
    ssl: NotRequired[bool]      # optional (explicit, redundant with total=False)


def connect(config: DBConfig) -> str:
    host = config["host"]                             # OK — Required
    port = config.get("port", 5432)                   # OK — has default
    db = config["database"]                           # OK — Required
    timeout = config.get("timeout_seconds", 30)       # OK — has default
    use_ssl = config.get("ssl", True)                 # OK — has default
    return f"{host}:{port}/{db}?timeout={timeout}&ssl={use_ssl}"


# Valid: only required keys
c1: DBConfig = {"host": "localhost", "database": "mydb"}  # OK

# Valid: all keys
c2: DBConfig = {
    "host": "localhost",
    "port": 5433,
    "database": "mydb",
    "timeout_seconds": 10,
    "ssl": False,
}  # OK

# Invalid: missing required key
c3: DBConfig = {"host": "localhost"}  # error: Missing key "database"
```

## Common type-checker errors and how to read them

### Missing key

```text
# mypy
error: Missing key "email" for TypedDict "UserResponse"

# pyright
error: "email" is missing from "UserResponse"
```

**Cause:** A required key was not provided in the TypedDict literal.
**Fix:** Add the missing key, or mark it `NotRequired` if it should be optional.

### Extra key

```text
# mypy
error: Extra key "z" for TypedDict "Point"

# pyright
error: "z" is not a valid key in "Point"
```

**Cause:** You included a key that is not declared in the TypedDict.
**Fix:** Remove the extra key, or add it to the TypedDict definition if it is intentional.

### Wrong value type

```text
# mypy
error: Incompatible types (expression has type "str", TypedDict item "x" has type "float")

# pyright
error: Type "str" is not assignable to type "float"
```

**Cause:** The value assigned to a key does not match the declared type.
**Fix:** Fix the value or update the type annotation.

### TypedDict not compatible with dict

```text
# mypy
error: Argument 1 to "f" has incompatible type "dict[str, int]";
       expected "MyTypedDict"

# pyright
error: "dict[str, int]" is not assignable to "MyTypedDict"
```

**Cause:** A plain dict cannot be assigned to a TypedDict parameter because the checker cannot verify its keys.
**Fix:** Construct the TypedDict explicitly, or cast with `cast(MyTypedDict, d)` if you are confident about the shape. Prefer explicit construction.

## Use-case cross-references

- [-> UC02](../usecases/UC02-domain-modeling.md) — Typed data pipelines: ensuring dict shapes through transformation stages.
- [-> UC09](../usecases/UC09-builder-config.md) — API response typing for REST clients.

## When to Use It

**Use TypedDict when:**

- You need to type dictionary shapes with known, fixed keys
- You want per-key type checking instead of `dict[str, Any]`
- You're modeling API responses, config objects, or structured data
- You want to leverage `Unpack` with `**kwargs` for typed functions
- You need required vs optional fields distinction

```python
from typing import TypedDict


class Employee(TypedDict):
    name: str
    age: int
    department: str


emp: Employee = {"name": "Alice", "age": 30, "department": "Engineering"}
```

## When Not to Use It

**Avoid TypedDict when:**

- You need dynamic dictionary keys (use `dict[str, V]` instead)
- You need class behavior like methods or inheritance for logic
- Keys are generated at runtime
- You need ordered key-value pairs with methods (use `dataclasses` or `NamedTuple`)
- Runtime isinstance checks are required

```python
from typing import TypedDict


# ❌ Bad: a TypedDict requires every key to be declared up front
class Tags(TypedDict):
    foo: str


t: Tags = {"foo": "bar"}
t["color"] = "red"  # error: "color" is not a defined key in "Tags"

# ✅ Better: use dict for dynamic keys
tags: dict[str, str] = {"foo": "bar", "color": "red"}
```

## Antipatterns When Using TypedDict

### Antipattern A: Overusing `| None` instead of proper optionality

```python
from typing import TypedDict


# ❌ Antipattern
class BadUser(TypedDict):
    name: str
    email: str | None  # Key always exists, value may be None


# ✅ Fix: use NotRequired
from typing import NotRequired


class GoodUser(TypedDict):
    name: str
    email: NotRequired[str]  # Key may not exist at all
```

### Antipattern B: Defining deeply nested shapes inline

```python
from typing import TypedDict


# ❌ Antipattern
class FormBad(TypedDict):
    user: dict[str, dict[str, str]]
    address: dict[str, str]


# ✅ Fix: compose with named TypedDicts
class Name(TypedDict):
    first: str
    last: str


class Address(TypedDict):
    street: str
    city: str


class FormGood(TypedDict):
    user: Name
    address: Address
```

### Antipattern C: Mixing `total=False` with `Required` inconsistently

```python
from typing import Required, TypedDict


# ❌ Antipattern: confusing model
class ConfusedConfig(TypedDict, total=False):
    host: str  # Is this required or not? Unclear to readers
    port: int


# ✅ Fix: be explicit with markers
class ClearConfig(TypedDict, total=False):
    host: Required[str]  # Explicitly required
    port: int            # Explicitly optional (due to total=False)
```

### Antipattern D: Using TypedDict for simple homogeneous maps

```python
from typing import TypedDict


# ❌ Antipattern: overkill for a homogeneous map — every key spelled out
class ScoreMap(TypedDict):
    alice: int
    bob: int
    charlie: int


# ✅ Fix: use dict[str, int]
scores: dict[str, int] = {"alice": 10, "bob": 20}
```

## Antipatterns Where TypedDict Is Better

### Antipattern A: Using `dict[str, Any]` without type checking

```python
from typing import Any


# ❌ Antipattern
def process_user_untyped(user: dict[str, Any]) -> str:
    return f"{user['name']} ({user['email']})"  # No type checking


# ✅ Fix: use TypedDict
from typing import TypedDict


class User(TypedDict):
    name: str
    email: str


def process_user(user: User) -> str:
    return f"{user['name']} ({user['email']})"  # Type checked
```

### Antipattern B: Manual key validation

```python
# ❌ Antipattern
def process_config_unchecked(data: dict[str, object]) -> None:
    assert "host" in data
    assert isinstance(data["host"], str)
    assert "port" in data
    assert isinstance(data["port"], int)


# ✅ Fix: TypedDict enforces at type-check time
from typing import TypedDict


class Config(TypedDict):
    host: str
    port: int


def process_config(data: Config) -> None:
    # No runtime checks needed
    print(data["host"], data["port"])
```

### Antipattern C: Duplicating shape definitions

```python
# ❌ Antipattern
from typing import Any


def create_user_dict(name: str, email: str) -> dict[str, Any]: ...
def update_user_dict(name: str, email: str) -> dict[str, Any]: ...
def get_user_dict() -> dict[str, Any]: ...  # Same shape, no single source of truth


# ✅ Fix: TypedDict as single source of truth
from typing import TypedDict


class User(TypedDict):
    name: str
    email: str


def create_user(name: str, email: str) -> User: ...
def update_user(name: str, email: str) -> User: ...
def get_user() -> User: ...
```

### Antipattern D: Using kwargs without type checking

```python
from typing import Any


# ❌ Antipattern: no type safety
def create_config_untyped(**kwargs: Any) -> None:
    pass


# ✅ Fix: typed kwargs with Unpack
from typing import TypedDict, Unpack


class Config(TypedDict):
    host: str
    port: int
    timeout: int


def create_config(**kwargs: Unpack[Config]) -> None:
    # Type-checked kwargs
    pass


create_config(host="localhost", port=8080, timeout=30)  # OK
create_config(host="localhost", port=8080, timeout=30, invalid_key=True)  # error: No parameter named "invalid_key"
```

## Release history

Python 3.8 (2019) added `TypedDict`. Python 3.11 (2022) added `Required` and `NotRequired` for individual keys. Python 3.13 (2024) added `ReadOnly` for items a caller may read but may not assign. [PEP 589 · TypedDict](https://peps.python.org/pep-0589/) · [PEP 655 · Required and optional items](https://peps.python.org/pep-0655/) · [PEP 705 · Read-only items](https://peps.python.org/pep-0705/)

## Source anchors

- [PEP 589 — TypedDict: Type Hints for Dictionaries with a Fixed Set of Keys](https://peps.python.org/pep-0589/)
- [PEP 655 — Marking individual TypedDict items as required or potentially-missing](https://peps.python.org/pep-0655/)
- [PEP 705 — TypedDict: Read-only items](https://peps.python.org/pep-705/)
- [typing spec — TypedDict](https://typing.readthedocs.io/en/latest/spec/typeddict.html)
- [mypy — TypedDict](https://mypy.readthedocs.io/en/stable/typed_dict.html)
