# Compile-Time Checking (via Static Type Checkers)

## The constraint

Errors that would surface only at runtime must be caught before execution by
running a static type checker (mypy, pyright) in strict mode. The checker
acts as a compile-time pass for Python.

## Feature toolkit

| Feature | Role | Link |
|---|---|---|
| Strict mode (`--strict`) | Disallow implicit `Any`, untyped defs, and other holes | [-> T47](../catalog/T47-gradual-typing.md) |
| `reveal_type()` | Inspect what the checker infers at a specific expression | [-> T47](../catalog/T47-gradual-typing.md) |
| `type: ignore` | Suppress a known false positive on a single line | [-> T47](../catalog/T47-gradual-typing.md) |
| `Final` | Prevent reassignment; checker folds the value at check time | [-> T32](../catalog/T32-immutability-markers.md) |
| `assert_never` | Enforce exhaustiveness — unreachable code is a type error | [-> T34](../catalog/T34-never-bottom.md) |

## Patterns

### A — Enabling strict mode

Strict mode turns off permissive defaults. In mypy, `--strict` enables flags
like `--disallow-untyped-defs`, `--disallow-any-generics`,
`--warn-return-any`, and `--no-implicit-optional`.

```toml
# pyproject.toml — mypy strict mode
[tool.mypy]
strict = true

# pyproject.toml — pyright strict mode
[tool.pyright]
typeCheckingMode = "strict"
```

```python
# expect-error
# With --strict, this is an error:
def add(a, b):        # error: Function is missing type annotations
    return a + b

# Must annotate:
def add(a: int, b: int) -> int:
    return a + b
```

### B — `reveal_type()` for debugging inferred types

`reveal_type()` is a special form that the checker interprets at check time.
Import it from typing on Python 3.11 or later. At runtime it returns the same
object and writes its runtime type to standard error. The checker reports its
static type during analysis.

```python
from typing import reveal_type

x = [1, 2, 3]
reveal_type(x)          # mypy and pyright both report: "list[int]"

d = {"a": 1, "b": "two"}
reveal_type(d)          # "dict[str, int | str]"

def fetch(url: str) -> bytes | None: ...

result = fetch("https://example.com")
reveal_type(result)     # "bytes | None"

if result is not None:
    reveal_type(result) # "bytes" — narrowed
```

### C — Suppress one diagnostic

For mypy, use the mypy error code, such as `# type: ignore[operator]`. For Pyright, use `# pyright: ignore[reportOptionalOperand]`. Pyright treats a `# type: ignore[...]` comment as a line-wide suppression when type-ignore comments are enabled.

The Pyright-specific comment below leaves the return-type error visible.

```python,compile_fail
def label(n: int | None) -> str:
    return n + 1  # pyright: ignore[reportOptionalOperand]  # error[reportReturnType]: expected str
```

**`cast` — the typed escape hatch.** When you know a value's real type but the
checker only sees a wider one, `cast` asserts it without a runtime check. Unlike
a bare assignment, it is explicit and greppable.

```python
# expect-error
from typing import cast

def load() -> object:             # object — the checker can't narrow it
    return "hello"

raw = load()
s: str = cast(str, raw)           # OK — cast is the typed escape hatch
s2: str = raw                     # error: "object" is not assignable to "str"
```

### D — Exhaustiveness at check time

Enable Pyright's `reportMatchNotExhaustive` to catch an omitted case. A
complete match also passes the repository's `reportUnreachable` check.

```python
from typing import Literal

type Direction = Literal["north", "south", "east", "west"]

def move(d: Direction) -> tuple[int, int]:
    match d:
        case "north": return (0, 1)
        case "south": return (0, -1)
        case "east":  return (1, 0)
        case "west":  return (-1, 0)
```

## Tradeoffs

| Tool | Strength | Weakness |
|---|---|---|
| **`--strict` mode** | Catches implicit `Any`, missing annotations, untyped defs | Noisy on legacy code; requires gradual migration |
| **`reveal_type()`** | Shows the inferred static type | Clutters code if left in; some linters warn |
| **`type: ignore`** | Unblocks genuine false positives | Suppresses real errors if overused; hides rot |
| **`assert_never`** | Guarantees exhaustiveness at check time | Requires explicit unreachable branch; slight boilerplate |

## When to use which feature

- **Enable `--strict` mode** from day one on new projects. For legacy code, enable incrementally with per-module overrides.
- **Use `reveal_type()`** during development to verify the checker sees what you expect. Remove before committing.
- Use the checker's own rule name and suppression syntax for a confirmed false positive.
- Use explicit cases for closed unions. See the [exhaustiveness examples](UC03-exhaustiveness.md).

## Source anchors

- [mypy — Command line: --strict](https://mypy.readthedocs.io/en/stable/command_line.html#cmdoption-mypy-strict)
- [pyright — Configuration: typeCheckingMode](https://microsoft.github.io/pyright/#/configuration?id=typecheckingmode)
- [PEP 484 — Type Hints](https://peps.python.org/pep-0484/)
- [Python docs — typing.reveal_type](https://docs.python.org/3/library/typing.html#typing.reveal_type)
- [Python docs — typing.assert_never](https://docs.python.org/3/library/typing.html#typing.assert_never)
- [mypy — Error codes](https://mypy.readthedocs.io/en/stable/error_codes.html)
