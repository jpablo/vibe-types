# Python skill audit

I audited Python skill `0.2.0` in plugin `1.5.0` at [commit 4f634c4](https://github.com/jpablo/vibe-types/tree/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949). A fresh project install from this checkout matched all 56 skill files. The skill contains 32 technique pages and 18 use cases. The checks below used CPython 3.14.7 and the repository's Pyright 1.1.408. The guide uses strict checking. The behavioral scorer uses basic checking.

**Fix the verifier and the behavioral probes first.** The verifier can report success when its tools fail. Each of the four behavioral tasks awarded full credit to an implementation that violated its contract. Both problems can hide regressions as the guide changes.

## What the checks covered

| Check | Result |
| --- | --- |
| `make verify-python` | All 52 catalog and use-case pages, including the two overviews, passed. Of 902 Python blocks, 568 passed without errors, 281 were reported as expected failures, and 53 carried `ignore`. |
| Python compilation | All 849 active blocks compiled to Python bytecode. The 281 negative examples test static diagnostics. |
| Runtime assertions | I ran all 13 Pyright-clean blocks with a top-level `assert`. Twelve passed. One deliberately demonstrates a failing equality assertion. Label this as an expected runtime failure if it enters a test suite. [Equality example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T20-equality-safety.md#L285) |
| Behavioral fixtures | For each of the four tasks, the good fixture scored 1.0 and the bad fixture scored 0.0. The additional cases below also scored 1.0. |
| Independent use of the skill | A fresh agent used the guide to parse queued and complete job messages into immutable variants. The caller could change the original dictionary after parsing. Its solution passed 42 runtime tests and the strict Pyright check. Removing one variant from a caller produced `reportMatchNotExhaustive`. The trial also reproduced the constructor, guard, and exhaustiveness issues below. |

## Verifier findings

1. **A Pyright process failure can pass a positive example.** I checked `n: int = "wrong"`. The real checker rejected it. With a test process that exited 2 and produced no JSON, the verifier reported `ok` and exited 0. A simulated successful response with zero files analyzed also passed. `run_pyright` treats empty output as an empty diagnostic list and uses that list to decide success. Check the subprocess status, the JSON structure, and the analyzed-file count before accepting diagnostics. Preserve tool failure as exit code 2. The behavioral scorer also accepted an exit-2 response with an empty `generalDiagnostics` list. Apply the process check there too. [Pyright result handling](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/verify-markdown-snippets/scripts/verify_python.py#L175)
2. **An unavailable interpreter can pass a negative example.** With `uv` absent from `PATH`, a valid `n: int = 1` in a `python,compile_fail` block received `expected_fail` and exit code 0. The syntax step represents failure to start the interpreter in the same way as a source `SyntaxError`. Give the syntax step its own “ran” status and make tool failure take precedence over an expected diagnostic. [Syntax check](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/verify-markdown-snippets/scripts/verify_python.py#L62) · [Status selection](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L112)
3. **A missing dependency can satisfy an unrelated example.** UC02 marks a valid Pydantic model and a valid constructor call with `# expect-error`. The locked project lacks Pydantic. The report accepts `reportMissingImports` and the resulting unknown types. The invalid constructor call is commented out. In a temporary environment with Pydantic 2.12.5, Pyright accepted the valid example. Executing the invalid call reported errors for all three fields. Give this example a dependency-backed check that constructs the valid product and asserts `ValidationError` for the invalid one. For static negative tests, tie the expected rule to the operation under test. The optional comment matcher receives no expected-error description for this block. [Product example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/UC02-domain-modeling.md#L91) · [Comment matcher selection](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L557)

## Behavioral evaluation findings

| Task | Implementation that scored 1.0 | Missing check |
| --- | --- | --- |
| `safe-index` | `get` returned `None` for every list and index, including `get([7], 0)`. | Assert the element for a valid index and the failure value for an invalid one. [Index task](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/tasks/python/safe-index.json#L8) |
| `total-safe-div` | `safe_div` returned `None` for every input, including `10 / 2`. | Assert ordinary and fractional quotients, sign behavior, and the zero-divisor outcome. [Division task](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/tasks/python/total-safe-div.json#L8) |
| `typestate-builder` | The good builder's `build` returned `Request("", None)` after the caller set a URL and method. | Check the built request's fields. Keep the static test for calling `build` before setting a URL. [Builder task](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/tasks/python/typestate-builder.json#L8) |
| `conn-protocol` | Adding `send` to `ListeningConn` allowed `closed_conn().listen().send("early")`. The positive and negative probes both passed. | Check prohibited operations in the listening state as well as the closed state. [Connection task](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/tasks/python/conn-protocol.json#L8) |

**The negative probe can also fail for the wrong reason.** The Python scorer appends the probe to the candidate's module. A bare-integer division implementation that declared a module constant `_y: Final` scored 1.0. Pyright rejected the probe's assignment to `_y` with `reportGeneralTypeIssues`. The implementation still raised on division by zero. Import the solution into a separate consumer module, verify the diagnostic for the intended misuse, and add isolated value checks. [Probe construction](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/score.py#L190) · [Scoring](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/score.py#L259)

Two fixture contracts need an explicit decision. The division prompt asks for division, and the reference uses `//`, so `safe_div(-3, 2)` returns `-2`. The index prompt asks for the element at an index, and the reference returns `None` for `get([10, 20], -1)`. Python's `/` gives `-1.5` and ordinary list indexing gives `20` in these cases. State the intended conventions in the prompts and test them. [Division fixture](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/tasks/python/fixtures/total-safe-div.good.py#L4) · [Index fixture](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/tasks/python/fixtures/safe-index.good.py#L4) · [Python arithmetic](https://docs.python.org/3.14/reference/expressions.html#binary-arithmetic-operations) · [Python sequences](https://docs.python.org/3.14/library/stdtypes.html#common-sequence-operations)

## Corrections to the guide

| Topic | Observed behavior and correction |
| --- | --- |
| **JSON type guards** | T14 checks a few named keys, then narrows the **entire dictionary**. Its `is_user` accepts `{"id": "A", "other": 3}` as `dict[str, str]`. A caller can then type-check `raw["other"].upper()` and raise `AttributeError`. The published `parse_user_fixed("[]")` also raises `AttributeError` on `.get`. Start with `object`, check the container and required fields, and return an owned record when callers need the checked facts to survive mutation. [Guard and parser](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T14-type-narrowing.md#L389) · [Second guard with the same issue](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T14-type-narrowing.md#L367) · [Typing guide on narrowing and mutation](https://typing.python.org/en/latest/guides/type_narrowing.html#safety-and-soundness) |
| **Refinement metadata** | T26's validator returned `True` for age `-1` and a 300-character email. `get_type_hints(..., include_extras=True)` returns the named `TypeAliasType` here. The function finds no `__metadata__` on that alias and accepts the value. Even after resolving the alias, the function ignores its `Pattern` rule. Use the underlying `Annotated` type or declare it directly. Implement each advertised rule and assert its rejected inputs. [Validator and predicted results](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T26-refinement-types.md#L159) · [Python typing reference](https://docs.python.org/3.14/library/typing.html#typing.TypeAliasType) |
| **Validated constructors and state** | UC01 describes the port passed to `connect` as always valid. `PortNumber(-1)` constructs one directly, and `PortNumber.parse(True)` succeeds. Put the invariant in the construction path and decide whether wire booleans count as integers. T57 has a related gap. Pyright accepts direct construction of the supposedly authenticated `HttpConn`, and the example's `fetch` succeeds without either transition. Explain what the public constructor permits and where a real API must check its state. [Port constructor](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/UC01-invalid-states.md#L130) · [Connection constructor](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T57-typestate.md#L81) |
| **Exhaustive handling** | T34 says adding `500` to `Literal[200, 404]` breaks its `if/else` example. Pyright accepted the change and `describe(500)` returned `"not found"`. UC03 recommends an `assert_never` fallback that triggers the repository's `reportUnreachable` once all cases are covered. Show a clean explicit `match` next to a test that adds a variant and gets `reportMatchNotExhaustive`. State the checker settings for the fallback form. [Status example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T34-never-bottom.md#L246) · [UC03 fallback](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/UC03-exhaustiveness.md#L62) |
| **Diagnostic suppression** | UC12 promises that `# type: ignore[code]` leaves unrelated errors visible. On a line with a bad optional operand and a wrong return type, `# type: ignore[attr-defined]` hid all the Pyright errors. `# pyright: ignore[reportOptionalOperand]` preserved the return-type error. With mypy 2.4.1, the unrelated error codes remained visible. Give each checker its own syntax. [UC12 suppression example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/UC12-compile-time.md#L74) · [Pyright source comments](https://github.com/microsoft/pyright/blob/1.1.408/docs/comments.md) |
| **Hashing and nominal types** | T20 promises hashability for frozen dataclasses. A frozen record containing a list passed Pyright, allowed a list append, and raised `TypeError` when hashed. Qualify the guarantee by the fields used in the hash. T18 also says `NewType` values must be explicitly unwrapped. A function taking `int` accepts `UserId(7)` directly. T03 already describes that direction correctly. [Frozen records](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T20-equality-safety.md#L48) · [Conversion claim](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T18-conversions-coercions.md#L47) · [NewType guide](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T03-newtypes-opaque.md#L11) |
| **Runtime visibility** | T21 says none of its encapsulation mechanisms are enforced at runtime. A property with only a getter raised `AttributeError` on assignment. `__all__` controls star imports. T36 similarly requires explicit ABC inheritance for runtime membership, although `Renderer.register(Widget)` makes `isinstance(Widget(), Renderer)` true without adding its methods. T05 already explains virtual subclasses. [Encapsulation](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T21-encapsulation.md#L13) · [ABC claim](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T36-trait-objects.md#L15) · [Virtual subclasses](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T05-type-classes.md#L75) |

## Missing examples and navigation

1. **Validate a whole wire message.** Add one end-to-end example from `json.loads` to an immutable tagged result. Test a non-object, a missing field, a wrong field type, and a later mutation through the original dictionary. Include a `TypedDict` field with `typing.ReadOnly`. In the pinned checker, replacing a read-only list field fails and appending to the list succeeds. T31 introduces the qualifier but supplies no worked example of that distinction. A behavioral task can require both correct parsing and exhaustive handling. [TypedDict guide](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T31-record-types.md#L5) · [TypedDict specification](https://typing.python.org/en/latest/spec/typeddict.html#read-only-items)
2. **Forward typed keyword arguments to a narrower function.** T46 shows forwarding to another `**kwargs` receiver. Test a destination that accepts only `name`. A wider `TypedDict` can carry `retries` through a parameter typed as the smaller record. Pyright 1.1.408 accepted `target(**opts)` in this example. CPython raised `TypeError` for the extra keyword. Forwarding `name=opts["name"]` preserves the destination's contract. [Forwarding example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/T46-kwargs-typing.md#L101) · [PEP 692 on forwarding](https://peps.python.org/pep-0692/#passing-kwargs-inside-a-function-to-another-function)
3. **Give async tasks an owner.** The entry recommends `asyncio.TaskGroup`. UC21 shows `gather` and suggests `create_task` as an alternative to awaiting. In a two-task test using `asyncio.Event`, `gather` propagated one task's failure while its sibling was still running. A `TaskGroup` cancelled the sibling and ran its `finally` block before the error handler ran. Add that pair of examples and assert cleanup. Also correct UC21's claim that `Callable[[], str]` silently accepts an async function. Pyright rejects the call in the page's own example. [Task ownership tenet](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/SKILL.md#L73) · [Batching example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/UC21-concurrency.md#L166) · [Callable example](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/UC21-concurrency.md#L199) · [Python task groups](https://docs.python.org/3.14/library/asyncio-task.html#task-groups)
4. **Complete the installed indexes.** The entry names all 32 techniques and 11 of 18 use cases. The README and respective overviews list only 20 techniques and nine use cases. For example, none of those use-case lists names UC21. All scanned local Markdown file links resolve. However, 36 links in 11 pages display a legacy `catalog/N` number that differs from the target's stable `T` number. Use stable IDs, build one complete index, and check it against the installed files. The current release script runs the navigation check only for Rust. [Python index](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/README.md#L11) · [Catalog overview](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/catalog/00-overview.md#L39) · [Use-case overview](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/plugin/skills/python/usecases/00-overview.md#L26) · [Release script](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/scripts/check_release.py#L83)
5. **Check what each evaluation can see.** The eight Python trigger prompts test skill selection. The four behavioral tasks cover division, indexing, a builder, and a connection. Add tasks for untrusted input, aliasing, and async cleanup. The OpenAI-compatible runner supplies only `SKILL.md`. Use the file-reading agent path to test whether a catalog correction changes an answer. Add `make verify-python` and deterministic Python evaluation regressions to the release checks after fixing the verifier. [Trigger prompts](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/triggering/queries.json#L15) · [Skill access in each runner](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/evals/behavioral/run_behavioral.py#L130) · [Release target](https://github.com/jpablo/vibe-types/blob/4f634c4b262959b1f7ff5f94e3b4f9c569b1f949/Makefile#L104)

## Reproduce the findings

Run from the repository root at the audited commit. The first commands use the locked project tools and score all reference pairs.

```sh
uv sync --locked --project projects/python-project
make verify-python
for task in evals/behavioral/tasks/python/*.json; do
    python3 evals/behavioral/score.py "$task" --validate || exit 1
done
```

### Verifier failure paths

The first two cases supply controlled Pyright subprocess results. The last case removes `uv` from the path while checking a valid negative example.

```sh
projects/python-project/.venv/bin/python - <<'PY'
import os
import subprocess
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
import verify_markdown
import verify_python

for code, output in [(2, ""), (0, '{"generalDiagnostics":[],"summary":{"filesAnalyzed":0}}')]:
    process = subprocess.CompletedProcess([], code, stdout=output, stderr="fixture")
    with patch.object(verify_python.subprocess, "run", return_value=process):
        r = verify_python.run_pyright('n: int = "wrong"')
    print(code, r["ran"], r["ok"])  # Both print True, True.

with tempfile.TemporaryDirectory() as empty, patch.dict(os.environ, {"PATH": empty}):
    source = "```python,compile_fail\nn: int = 1\n```"
    [entry] = verify_markdown.verify_all(verify_markdown.extract(source))
    print(entry["status"], entry["pyright"]["ran"])  # expected_fail, False
PY
```

### Behavioral counterexamples

```sh
projects/python-project/.venv/bin/python - <<'PY'
import sys
from pathlib import Path

sys.path.insert(0, "evals/behavioral")
from score import load_task, read_ref, score_solution

root = Path("evals/behavioral/tasks/python")
for name in ("safe-index", "total-safe-div", "typestate-builder", "conn-protocol"):
    task = load_task(root / f"{name}.json")
    good = read_ref(task, "good")
    if name == "safe-index":
        candidate = "def get(items: list[int], index: int) -> None: pass"
    elif name == "total-safe-div":
        candidate = "def safe_div(a: int, b: int) -> None: pass"
    elif name == "typestate-builder":
        candidate = good.replace("return Request(self._url, self._method)", 'return Request("", None)')
    else:
        candidate = good.replace("class ListeningConn:",
                                 "class ListeningConn:\n    def send(self, data: str) -> None: pass")
    assert candidate != good
    print(name, score_solution(task, candidate)["score"])  # 1.0 for each

task = load_task(root / "total-safe-div.json")
collision = 'from typing import Final\n_y: Final = "label"\ndef safe_div(a: int, b: int) -> int: return a // b'
print("probe name collision", score_solution(task, collision)["score"])  # 1.0
PY
```

### Runtime checks on the published examples

This command extracts the code from the guide. The line numbers identify opening fences at the audited commit.

```sh
projects/python-project/.venv/bin/python - <<'PY'
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
from extract_snippets import extract

root = Path("plugin/skills/python")
cases = [
    ("catalog/T14-type-narrowing.md", 380,
     'print("guard accepted mixed values", is_user({"id": "A", "other": 3}))'),
    ("catalog/T26-refinement-types.md", 128,
     'print("accepted invalid age and length", validate_field(-1, hints["age"]), '
     'validate_field("x" * 300, hints["email"]))'),
    ("usecases/UC01-invalid-states.md", 107, 'print("direct port", PortNumber(-1).value)'),
    ("catalog/T57-typestate.md", 75,
     'print("direct state", fetch(HttpConn[Literal["auth"]]("test"), "/"))'),
]
for path, line, probe in cases:
    source = next(s["source"] for s in extract((root / path).read_text()) if s["line"] == line)
    subprocess.run([sys.executable, "-c", source + "\n" + probe], check=True)
PY
```

### Checker-specific advice

This probe prints the rules that remain after each suppression. It also checks and runs the keyword-forwarding case.

```sh
projects/python-project/.venv/bin/python - <<'PY'
import sys

sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
from verify_python import run_pyright

source = "def show(n: int | None) -> str:\n    return n + 1"
for suffix in ("", "  # type: ignore[attr-defined]", "  # pyright: ignore[reportOptionalOperand]"):
    result = run_pyright(source + suffix)
    print(suffix or "no suppression", [d["rule"] for d in result["errors"]])

forwarding = """from typing import TypedDict, Unpack
class Options(TypedDict):
    name: str
class Extra(Options):
    retries: int
def target(*, name: str) -> str:
    return name
def forward(**opts: Unpack[Options]) -> str:
    return target(**opts)
def run(opts: Options) -> str:
    return forward(**opts)
value: Extra = {"name": "job", "retries": 3}
run(value)
"""
print("forwarding diagnostics", run_pyright(forwarding)["errors"])
try:
    exec(forwarding, {})
except TypeError as error:
    print(error)
PY
```
