# Serialization and Wire Contracts

## The constraint

JSON from another process has no type that the checker can see, because `json.loads` returns `Any`. Parse each
message at the boundary into a frozen value. Pass only that value to the rest of the program. Put a version in
the wire format, and check it first. State what the consumer does with an unknown field and with an unknown kind.

## Feature toolkit

| Feature | Role | Link |
|---|---|---|
| Frozen dataclasses | Decoded values that no assignment can change after the check | [T06](../catalog/T06-derivation.md) |
| Enum | A closed set of known message kinds, for an exhaustive `match` | [T01](../catalog/T01-algebraic-data-types.md) |
| Union results | Return the value, an unknown kind, or an error that names the field | [T02](../catalog/T02-union-intersection.md) |
| `isinstance` and `type(x) is int` | Narrow `object` to a checked type, one field at a time | [T14](../catalog/T14-type-narrowing.md) |
| TypedDict | Describes a shape for the checker, but checks nothing at run time | [T31](../catalog/T31-record-types.md) |

## Patterns

### A — Decode a versioned message into frozen values

The `WIRE` table is the one definition of the wire format. It gives the fields of each supported version. `decode`
applies the contract in this order:

1. Check the version first, because each later check depends on it. `True` is not a version, although `True == 1`.
2. Keep a message with an unknown `kind`, with its raw text. A newer producer can add a kind before each consumer
   knows it.
3. Reject an unknown field. A misspelled key must not become a silent default.
4. Check each value and its numeric range. Convert the version 1 amount to cents.

Each error names the field and the cause. `decode_all` reports each malformed line with its index, and drops no line.
The `object_pairs_hook` makes each JSON object a `JsonObject`, so `isinstance` gives `str` keys to the checker.

```python,run
import json
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Final

class JsonObject(dict[str, object]):
    """json.loads builds one for each JSON object, so isinstance gives typed keys."""

class Kind(Enum):
    DEPOSIT = "deposit"
    WITHDRAW = "withdraw"

@dataclass(frozen=True)
class Entry:
    kind: Kind
    account: str
    cents: int                  # 1..MAX_CENTS

@dataclass(frozen=True)
class UnknownKind:
    kind: str
    raw: str                    # the message text, kept for a later consumer

@dataclass(frozen=True)
class DecodeError:
    field: str
    cause: str

type Event = Entry | UnknownKind

# The wire contract: the fields of each supported version.
WIRE: Final[Mapping[int, frozenset[str]]] = {
    1: frozenset({"v", "kind", "account", "amount"}),   # amount in whole units
    2: frozenset({"v", "kind", "account", "cents"}),
}
MAX_CENTS: Final = 2**53 - 1    # a JavaScript consumer reads each JSON number as a float64

def decode(text: str, versions: Mapping[int, frozenset[str]] = WIRE) -> Event | DecodeError:
    try:
        data: object = json.loads(text, object_pairs_hook=JsonObject)
    except (ValueError, RecursionError):
        return DecodeError("message", "not valid JSON")
    if not isinstance(data, JsonObject):
        return DecodeError("message", "not a JSON object")
    version = data.get("v")
    if type(version) is not int or version not in versions:      # 1. the version, first
        return DecodeError("v", f"needs one of {sorted(versions)}, got {version!r}")
    name = data.get("kind")
    if not isinstance(name, str):
        return DecodeError("kind", "needs a string")
    try:
        kind = Kind(name)
    except ValueError:
        return UnknownKind(name, text)                            # 2. keep an unknown kind
    if unknown := sorted(data.keys() - versions[version]):
        return DecodeError(", ".join(unknown), "unknown field")   # 3. reject an unknown field
    account = data.get("account")
    if not isinstance(account, str) or not account:
        return DecodeError("account", "needs a non-empty string")
    field = "amount" if version == 1 else "cents"
    amount = data.get(field)
    if type(amount) is not int:
        return DecodeError(field, f"needs an integer, got {amount!r}")
    cents = amount * 100 if version == 1 else amount              # convert version 1
    if not 0 < cents <= MAX_CENTS:
        return DecodeError(field, f"out of range: {amount}")
    return Entry(kind, account, cents)

def encode(entry: Entry) -> str:
    """The producer writes version 2."""
    return json.dumps({"v": 2, "kind": entry.kind.value, "account": entry.account,
                       "cents": entry.cents})

def decode_all(lines: list[str]) -> tuple[list[Event], list[tuple[int, DecodeError]]]:
    """Report each malformed line with its index. Drop no line."""
    events: list[Event] = []
    errors: list[tuple[int, DecodeError]] = []
    for index, line in enumerate(lines):
        match decode(line):
            case DecodeError() as error:
                errors.append((index, error))
            case event:
                events.append(event)
    return events, errors

# The contract tests
entry = Entry(Kind.DEPOSIT, "A1", 500)
assert decode(encode(entry)) == entry                                  # a round trip
assert decode('{"v":1,"kind":"deposit","account":"A1","amount":5}') == entry  # an old producer
assert decode(encode(entry), {1: WIRE[1]}) == DecodeError("v", "needs one of [1], got 2")
assert decode('{"v":true,"kind":"deposit","account":"A1","cents":5}') == DecodeError(
    "v", "needs one of [1, 2], got True")
assert decode('{"v":2,"kind":"deposit","account":"A1","cent":5}') == DecodeError(
    "cent", "unknown field")
refund = '{"v":2,"kind":"refund","account":"A1","cents":5}'
assert decode(refund) == UnknownKind("refund", refund)
events, errors = decode_all([encode(entry), "{", '{"v":2,"kind":"deposit","account":"","cents":5}'])
assert events == [entry]
assert errors == [(1, DecodeError("message", "not valid JSON")),
                  (2, DecodeError("account", "needs a non-empty string"))]
```

The asserts at the end are the contract tests. Run them with real messages from each supported producer version:

- **A round trip.** `decode(encode(entry))` gives the same `Entry`.
- **An old producer.** The current consumer decodes a version 1 message into the same domain value.
- **An old consumer.** A consumer that knows only version 1 rejects a version 2 message at the version check. It
  does not misread the message.
- **Each rejection names the field.** The tests check `v`, `cent`, `message`, and `account`.

An old build and a new build of one program are also a producer and a consumer. Apply the same tests to them.
[Parse a job message](UC01-invalid-states.md#parse-a-job-message) shows a smaller parser without a version.

## Tradeoffs

| Approach | Strength | Weakness |
|---|---|---|
| Hand-written decoder (Pattern A) | Standard library only; each rule is visible; the checker narrows each field | More code for each field; `WIRE` and `decode` must change together |
| `TypedDict` and `json.loads` | No code at run time | Checks nothing; a wrong shape fails far from the boundary |
| A validation library, such as pydantic | Less code; an error for each field, with its location | A dependency; its models are mutable and ignore unknown fields by default |

## When to use which feature

- **Use a frozen dataclass** for each decoded value, so that no assignment changes it after the check.
- **Use an `Enum`** for the known kinds, and a separate `UnknownKind` value for each other kind.
- **Put a version field** in each message that crosses a process boundary, also between two builds of one program.
- **Use a validation library** when the format has many fields. With pydantic, set `ConfigDict(frozen=True,
  extra="forbid")`, and test the same contract.
- **Generate both sides from one schema**, for example a JSON Schema, when a program in another language reads the
  messages.

## When to use it

- Messages cross a process boundary: queues, files, HTTP bodies, and caches.
- A producer and a consumer can run different versions, for example during a gradual deploy.
- An error in a field can cause a wrong amount or a lost event.

## When not to use it

- The data stays in one process, and one version of the program writes and reads it.
- A short script reads a file that the same script wrote a moment before.

## Antipatterns when using it

### A — A `TypedDict` return in place of a parse

```python
import json
from typing import TypedDict

class EntryWire(TypedDict):
    v: int
    kind: str
    account: str
    cents: int

def decode_unchecked(text: str) -> EntryWire:
    return json.loads(text)  # ❌ json.loads returns Any, so the checker accepts each shape

entry = decode_unchecked('{"v": 2, "cents": "500"}')
# entry["cents"] is the str "500", and entry["kind"] raises KeyError at run time
```

Parse the value as `decode` does in Pattern A. A `TypedDict` describes the shape, but nothing checks it.

### B — A malformed item that disappears

```python
import json

def total_cents(lines: list[str]) -> int:
    total = 0
    for line in lines:
        try:
            total += int(json.loads(line)["cents"])
        except (ValueError, KeyError, TypeError):
            continue  # ❌ a malformed line disappears, and the total looks correct
    return total
```

Return the errors with the values, as `decode_all` does in Pattern A. The caller can then reject the batch or report
each line.

### C — A default for an absent version

```python
def version_of(message: dict[str, object]) -> object:
    return message.get("v", 1)  # ❌ a message with no version reads as version 1
```

Reject a message with no version, unless the contract documents a default. A silent default can make a new message
look old.

## Source anchors

- [Python docs — json](https://docs.python.org/3/library/json.html) — `object_pairs_hook`
- [Python docs — dataclasses](https://docs.python.org/3/library/dataclasses.html) — `frozen=True`
- [PEP 634 — Structural pattern matching](https://peps.python.org/pep-0634/)
- [PEP 589 — TypedDict](https://peps.python.org/pep-0589/)
- [RFC 8259 — JSON, section 6](https://www.rfc-editor.org/rfc/rfc8259#section-6) — number precision across implementations
