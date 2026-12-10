# Lean 4 skill audit

December 9, 2026. Audited commit `232f36d`, plugin 1.8.0, portable Lean skill 0.2.0, and the repository’s core-only Lean 4.31.0 toolchain. The audit covers the installed skill, its 48 catalog pages and 18 use cases, the Markdown verifier, and all four Lean behavioral evaluations. The earlier catalog review predates several repairs. The findings below refer to the current checkout. [Audited revision](https://github.com/jpablo/vibe-types/commit/232f36dfea9b8d0412dde37171fe981e2b6e8f74) · [Earlier catalog review](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/lean-catalog-review.md)

**Fix the verifier and the four evaluations first.** The verifier accepted a compiler failure as evidence of an expected source error. Each evaluation awarded full credit to a program that broke its requested behavior. The guide also contains a binary search that reports a match in an empty array.

## Checks run

| Check | Result |
|---|---|
| Lean project and guide | `lake build` passed. `make verify-lean` passed 68 files. Of 296 Lean fences, 245 compiled, 50 received `expected_fail`, and one signature sketch was marked `ignore`. The verifier skipped 47 unlabeled blocks. It recorded 33 compiler warnings. |
| Shared checks | `make check` passed the tenet checks and all 98 extractor and verifier tests. |
| Behavioral evaluations | All four reference pairs scored 1.0 for the good fixture and 0.0 for the bad fixture. Four additional incorrect public APIs each scored 1.0. A private division function also scored 1.0. |
| Installation | The skills CLI copied the Lean skill from the audited checkout into a clean project. All 70 installed files matched the source byte for byte. Codex and OpenCode each listed the exact installed `SKILL.md`. |
| Independent use | An independent trial used the installed guide to build a queue API and a separate consumer. Three JSON round trips preserved all fields, including an escaped string. Twelve invalid inputs produced the expected errors. Lean rejected starting a completed job, constructing an empty queued job, and constructing a running job directly. The trial sources are below. |

The scoring results measure the checked-in tasks and compiler tests. This audit did not measure live model scores or trigger accuracy.

## Verifier findings

1. **A tool failure can pass a negative example.** For a valid `compile_fail` fence, simulated exits with a toolchain error, a diagnostic from another file, and no output all received `expected_fail`. In each case the verifier recorded zero errors from the snippet. The backend returns `ran=True` after a nonzero process exit, and the Markdown layer treats `ok=False` as sufficient evidence. The path filter also accepts `/other/NotSnippet.lean` for target `Snippet.lean`. Compare the actual source path and require a diagnostic from that source. Report unexplained exits as tool errors. [Lean backend](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/verify-markdown-snippets/scripts/verify_lean.py#L98) · [Markdown classification](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L256)
2. **A different error can satisfy a marked example.** In UC13, the original invalid transition fails on snippet line 26. Correcting the transition and adding an unknown name on line 28 still produces `expected_fail`. The original diagnostic has no rule ID. The new diagnostic has `lean.unknownIdentifier`. The extractor also drops `-- error[lean.unknownIdentifier]`. Support marked lines and declaration spans, Lean rule IDs, and a message constraint for diagnostics without an ID. Check each marker and flag extra errors. The fully commented-out `Token.mk` call in UC10 shows why a comment alone cannot test rejection. [UC13 transition](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC13-state-machines.md?plain=1#L105) · [Marker parser](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/verify-markdown-snippets/scripts/extract_snippets.py#L62)
3. **Accepted examples can contain an unfinished proof or a runtime panic.** The verifier accepted `theorem fabricated : (1 : Nat) = 2 := by sorry`. Lean emitted a warning. The current T29 warning deliberately demonstrates `sorry`. Mark that demonstration explicitly and reject an unexpected `sorry` in a claimed proof. For proof examples that depend on other declarations, inspect `#print axioms` for `sorryAx`. The verifier also accepted `#eval (1 + 1 : Nat) -- 99` and the empty-array search below. Lean executes `#eval`, but the verifier does not compare its output with the comment. Use `#guard` or a proved `example` for values, and check the result and diagnostics of executable examples. [Proof demonstration](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/catalog/T29-propositions-as-types.md?plain=1#L50) · [Lean result handling](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/verify-markdown-snippets/scripts/verify_lean.py#L154)

## Behavioral evaluations

Each Lean task has one positive `#check` and one negative `#check`. The scorer puts the solution and the probe in the same file. A private `safeDiv` therefore passes even though an importing consumer cannot call it. Changing a negative probe to an unrelated unknown name also earns full credit. The `--validate` command accepts a bad fixture that does not compile. [Lean compiler adapter](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/score.py#L215) · [Negative scoring](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/score.py#L267) · [Fixture validation](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/score.py#L336)

| Task | Broken behavior that earned 1.0 | Regression checks to add |
|---|---|---|
| [safe-index](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/tasks/lean/safe-index.json) | Always returns `none`, including for index 1 in `[12, 34]`. | Assert exact results for the first, middle, and last elements, an empty list, and the first invalid index. |
| [total-safe-div](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/tasks/lean/total-safe-div.json) | `some (a / b)` returns `some 0` when `b = 0`. | Check `none` for zero and exact quotients for positive and negative arguments. Use Lean’s `Int` division semantics for signed results. |
| [typestate-builder](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/tasks/lean/typestate-builder.json) | Removes the requested `method` setter and replaces every supplied URL with `"lost"`. | Call both setters in either order. Check the URL and optional method in the built request. Check the constructor boundary from another module. |
| [conn-protocol](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/tasks/lean/conn-protocol.json) | Permits `Conn.closed.accept.send "early"`, which skips `listen`. | Exercise the valid path, repeat `send` on an established connection, and check the forbidden operations in each state. |

The two typestate **good fixtures** also expose public constructors. `({} : RequestBuilder .hasUrl).build` produces a request with an empty URL. `({} : Conn .established).send "early"` compiles without a transition. Use an imported client to test construction as well as method calls. Give full credit only when all positive calls and value checks pass, and each invalid call fails at the intended location for the intended reason. Keep both reference implementations buildable so the score measures the difference in the guarantees they provide. [Builder fixture](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/tasks/lean/fixtures/typestate-builder.good.lean#L12) · [Connection fixture](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/behavioral/tasks/lean/fixtures/conn-protocol.good.lean#L9)

## Guide findings

| Priority | Finding and correction |
|---|---|
| High | **UC24 proves termination but leaves the array bounds unchecked.** `binarySearch #[] 0 0 1` prints an out-of-bounds error, evaluates to `some 0`, and exits 0. On `#[2, 1]` it misses the existing value `2` with valid bounds. Start the public search over `[0, xs.size)`, carry an index proof or use checked access, and state the sorted-input precondition. Test empty, first, last, absent, and invalid inputs. [UC24](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC24-termination.md?plain=1#L34) · [Lean array access](https://lean-lang.org/doc/reference/latest/Basic-Types/Arrays/) |
| High | **Public constructors bypass the documented state and validation checks.** A separate module can call `runQuery` with a record it labels `Connection .authenticated`, or construct `ListenConfig` with an empty host and port zero. UC10 makes the opposite scope error. Its private `Token.mk` works after `end Token` in the defining file. An importing file rejects it. Show the library and client separately. Use a private constructor or store evidence in fields when all values must satisfy the check. [UC13](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC13-state-machines.md?plain=1#L45) · [UC09](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC09-builder-config.md?plain=1#L103) · [UC10](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC10-encapsulation.md?plain=1#L29) |
| High | **The scoped `ToString MyType` instance applies to unrelated types.** UC10 never declares `MyType`. Lean automatically binds it as a type parameter. After `open scoped MyLib`, formatting a new `Fresh` structure returns `"MyType"`. Declaring `set_option autoImplicit false` exposes the missing name. Define the example type and test both the intended instance and a second type. [UC10](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC10-encapsulation.md?plain=1#L64) · [T38 on automatic binding](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/catalog/T38-implicits-auto-bound.md?plain=1#L13) |
| High | **UC08 and UC11 omit the error type at an IO boundary.** Applying the published `fetchOrDefault` to `ioFetch` fails to synthesize `MonadExcept String IO`. The `Except String` call compiles. UC11 says `ExceptT` has “no exceptions”, but a lifted `IO.Error` escapes the `Except AppError` result. Show a real call in both monads, convert IO errors at the boundary, and test both paths. UC08 also reports one byte for a UTF-8 file containing `é`, which occupies two bytes. [UC08](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC08-error-handling.md?plain=1#L66) · [UC11](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC11-effect-tracking.md?plain=1#L97) |
| Medium | **UC19 gives incorrect derivation guidance.** Core Lean derives `Lean.ToJson` and `Lean.FromJson` for a sum type. Both constructors passed a round trip. `deriving ToString` on a simple structure fails. Use a manual codec when the wire schema requires a specific tag or field name. The sample returns the same `"String expected"` for a missing `reason` and a numeric `reason`. Preserve the field and the cause. Remove Aesop from the serializer recommendations because its documented purpose is proof search. The binary-header codec did preserve its version and length across seven test values. [UC19](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC19-serialization.md?plain=1#L123) · [Lean JSON reference](https://lean-lang.org/doc/reference/latest/Lean-as-a-Library/JSON/) · [Aesop project](https://github.com/leanprover-community/aesop) |
| Medium | **Opacity, execution, and proof reduction are separate properties.** UC03 and UC24 say `partial` functions cannot appear in proofs. A genuinely recursive `partial` function can appear on both sides of an equality proved by `rfl`. Reduction through its body fails. UC10 says `#eval` requires `@[implemented_by]` for an opaque definition. `opaque number : Nat := 17` evaluates to 17. The entry and README also show the invalid syntax `opaque def`. Align these summaries with the detailed catalog. [UC03](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC03-exhaustiveness.md?plain=1#L88) · [UC10](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC10-encapsulation.md?plain=1#L77) · [Skill index](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/SKILL.md?plain=1#L105) · [T51](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/catalog/T51-totality.md?plain=1#L49) · [Lean recursive definitions](https://lean-lang.org/doc/reference/latest/Definitions/Recursive-Definitions/) |
| Medium | **A matrix index does not prove the shape of the stored data.** UC18 labels the implementation as a placeholder. `⟨#[]⟩ : Matrix 99 12` compiles, and both multiplying and transposing a real 1×1 matrix produce empty data. UC02 already shows how to store the shape proof. Add a working transpose and test its entries, including a nonsquare matrix. Add a rejected dimension mismatch using actual matrix values. [UC18](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC18-type-arithmetic.md?plain=1#L80) · [UC02](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC02-domain-modeling.md?plain=1#L32) |
| Medium | **Several smaller examples teach the wrong operation.** UC09’s `debugLogger` is a `String` after the default arguments are filled in. Supplying another output fails. UC06 says there is no reassignment, although `let mut` works in `Id.run`. T52 gives `Fin.ofNat n : Fin k`. The pinned API takes the modulus and the value, as in `Fin.ofNat 3 n`. A literal `(5 : Fin 3)` has value 2. A checked conversion from external input must preserve or reject the original value. T16 says `decide` proves any decidable proposition. Even the true open goal `0 + n = n` fails with plain `by decide`. Give each claim an executable example. [UC09](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC09-builder-config.md?plain=1#L124) · [UC06](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC06-immutability.md?plain=1#L18) · [T52](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/catalog/T52-literal-types.md?plain=1#L53) · [T16](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/catalog/T16-compile-time-ops.md?plain=1#L25) |

## Navigation, missing examples, and release checks

- **Seven use cases cannot be reached from the installed entry.** Counting rendered local links and literal page paths, `SKILL.md` reaches all 48 catalog pages and 11 of 18 use cases. It misses UC06 (immutability), UC07 (callable contracts), UC09 (builders), UC14 (extensibility), UC15 (equality), UC16 (nullability), and UC18 (type arithmetic). The README claims 16 catalog pages and 10 use cases. Its tables link to 16 and 8. All checked local file targets exist, but 15 rendered link labels give the wrong destination ID, and 20 README row numbers differ from the destination ID. For example, the T05 link labeled UC-06 opens UC04. Build the entry and the two indexes from the shipped filenames or test them against those filenames. [Skill entry](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/SKILL.md?plain=1#L140) · [README](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/README.md?plain=1#L3) · [Use-case overview](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/00-overview.md?plain=1#L28) · [T05](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/catalog/T05-type-classes.md?plain=1#L164)
- **Add a worked input-boundary example.** The independent queue trial combines the existing nonempty-list, subtype, state-transition, and JSON examples. Its external consumer checks exact round trips, distinguishes absent fields from fields of the wrong type, and requires a nonempty step list. Keep a positive and an invalid caller. Add a third state in a regression and check that an incomplete formatter fails. [UC01](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC01-invalid-states.md?plain=1#L75) · [UC19](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC19-serialization.md?plain=1#L63)
- **Add a resource cleanup example.** Tenet 12 calls for a scope and an owner. The handle sketch declares `open` and `close`. Show a scoped operation with actual cleanup. Inject a failure after acquisition and assert that cleanup runs exactly once on both the success and error paths. Use an explicit capability parameter if the caller needs only one operation. [Tenet 12](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/SKILL.md?plain=1#L73) · [Handle sketch](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/plugin/skills/lean/usecases/UC10-encapsulation.md?plain=1#L36)
- **Extend the release gate after the checks can detect the defects above.** `make release-check` omits `verify-lean` and the four Lean fixture checks. The installer checks the presence of Lean resources but skips Lean in its navigation check. Add the verifier, the four evaluations, imported-client and runtime regressions, and installed navigation to the release target. The trigger dataset has eight Lean positives and zero negative queries that explicitly mention Lean, Lake, or Mathlib. Add a nearby negative such as a Lake build-cache question. [Makefile](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/Makefile#L116) · [Installed navigation check](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/scripts/check_release.py#L81) · [Trigger cases](https://github.com/jpablo/vibe-types/blob/232f36dfea9b8d0412dde37171fe981e2b6e8f74/evals/triggering/queries.json#L35)

## Reproduce the audit

Run the following commands from the repository root at the audited revision, with this report present. They install from the local checkout in a temporary project. The scripts below read the checked-in guide and fixtures. Each counterexample asserts the behavior observed at this revision.

```sh
set -eu
(cd projects/lean-project && lake env lean --version && lake build)
make check
make verify-lean
for task in evals/behavioral/tasks/lean/*.json; do
  python3 evals/behavioral/score.py "$task" --validate
done

root=$PWD
project=$(mktemp -d)
git -C "$project" init --quiet
(cd "$project" && npx --yes skills@1.10.1 add "$root" --skill lean --agent codex opencode --copy -y)
uv run --python '>=3.12' --with markdown-it-py==4.0.0 \
  --with 'skills-ref @ git+https://github.com/agentskills/agentskills.git@83021e2be457a9b6679148719c1f6074f0ad975e#subdirectory=skills-ref' \
  python - "$project/.agents/skills/lean" <<'PY'
from pathlib import Path
import subprocess
import sys
from markdown_it import MarkdownIt

report = Path("lean-skill-audit.md").read_text()
for token in MarkdownIt("commonmark").parse(report):
    if token.type == "fence" and token.info == "python":
        subprocess.run([sys.executable, "-c", token.content, sys.argv[1]], check=True)
PY
```

<details>
<summary>Markdown verifier counterexamples</summary>

```python
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch
import sys

sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
from extract_snippets import extract
from verify_markdown import verify_all
from verify_lean import parse_diagnostics

def fence(source, attrs=""):
    mark = chr(96) * 3
    return mark + "lean" + attrs + "\n" + source + "\n" + mark

def result(markdown, label, want):
    entry, = verify_all(extract(markdown))
    details = entry["lean"]
    print(label, entry["status"], [(e["line"], e["rule"]) for e in details["errors"]])
    assert entry["status"] == want
    return details

valid = fence("def double (n : Nat) := n + n", ",compile_fail")
for stderr in ["toolchain unavailable", "", "/another/Dependency.lean:1:1: error: unknown constant"]:
    with patch("verify_lean.subprocess.run", return_value=CompletedProcess([], 1, "", stderr)):
        assert not result(valid, "failed compiler", "expected_fail")["errors"]

uc = next(Path("plugin/skills/lean/usecases").glob("UC13-*.md"))
sample, = [s for s in extract(uc.read_text()) if "def badSession" in s["source"]]
original = sample["source"]
original_error, = result(fence(original), "invalid transition", "expected_fail")["errors"]
correct = original.replace("def badSession : Protocol .disconnected", "def badSession : Protocol .connected")
result(fence(correct), "corrected transition", "missing_expected_error")
unrelated_error, = result(fence(correct + "\n#check definitelyMissingLeanName"), "unrelated name", "expected_fail")["errors"]
assert unrelated_error["line"] != original_error["line"] and unrelated_error["rule"] != original_error["rule"]

gap = result(fence("theorem fabricated : (1 : Nat) = 2 := by sorry"), "unfinished proof", "ok")
assert any("sorry" in w["message"] for w in gap["warnings"])
result(fence("set_option warningAsError true\ntheorem fabricated : (1 : Nat) = 2 := by sorry"), "strict proof", "fail")
result(fence("#eval (1 + 1 : Nat) -- 99"), "incorrect displayed result", "ok")
result(fence("#guard (1 + 1 : Nat) == 99"), "asserted result", "fail")
termination = next(Path("plugin/skills/lean/usecases").glob("UC24-*.md"))
search = next(s["source"] for s in extract(termination.read_text()) if "def binarySearch" in s["source"])
result(fence(search + "\n#eval binarySearch #[] 0 0 1"), "runtime bounds panic", "ok")
assert not extract(fence("#check noSuchName -- error[lean.unknownIdentifier]"))[0]["expected_errors"]
assert parse_diagnostics("/other/NotSnippet.lean:9:3: error: unrelated", "Snippet.lean")[0]
```

</details>

<details>
<summary>Incorrect solutions and fixture validation</summary>

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys

sys.path.insert(0, "evals/behavioral")
import score

tasks = Path("evals/behavioral/tasks/lean")
def task(name):
    return score.load_task(tasks / (name + ".json"))

def reference(name):
    return score.read_ref(task(name), "good")

builder = reference("typestate-builder")
no_method = builder[:builder.index("def RequestBuilder.method")] + builder[builder.index("def RequestBuilder.build"):]
no_method = no_method.replace('b.url?.getD ""', '"lost"')
protocol = reference("conn-protocol")
wrong_accept = protocol.replace("def Conn.accept (_c : Conn .listening)", "def Conn.accept {s : ConnState} (_c : Conn s)")
division = reference("total-safe-div")
signed = ["#guard safeDiv (-7) 2 == some (-4)", "#guard safeDiv 7 (-2) == some (-3)",
          "#guard safeDiv (-7) (-2) == some 4", "#guard safeDiv 5 0 == none"]
assert score.compile_unit_lean(division, "\n".join(signed))[0]

examples = [
    ("safe-index", "def get (_ : List Int) (_ : Nat) : Option Int := none",
     "#guard get [12, 34] 1 == none"),
    ("total-safe-div", "def safeDiv (a b : Int) : Option Int := some (a / b)",
     "#guard safeDiv 10 0 == some 0"),
    ("typestate-builder", no_method,
     '#guard ((RequestBuilder.new.url "chosen").build).url == "lost"'),
    ("conn-protocol", wrong_accept, '#check Conn.closed.accept.send "early"'),
    ("total-safe-div", division.replace("def safeDiv", "private def safeDiv"), "#check safeDiv"),
]
for name, candidate, wrong_behavior in examples:
    assert score.compile_unit_lean(candidate, wrong_behavior)[0]
    value = score.score_solution(task(name), candidate)
    print(name, wrong_behavior, value["score"])
    assert value["score"] == 1.0
assert not score.compile_unit_lean(no_method, '#check (RequestBuilder.new.method "PUT")')[0]
assert score.compile_unit_lean(builder, '#guard (({} : RequestBuilder .hasUrl).build).url == ""')[0]
assert score.compile_unit_lean(protocol, '#check (({} : Conn .established).send "early")')[0]
typo = task("total-safe-div")
next(p for p in typo["probes"] if p["kind"] == "neg")["code"] = "#check unrelatedMissingCall"
assert score.score_solution(typo, division)["score"] == 1.0
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    fixture = json.loads((tasks / "total-safe-div.json").read_text())
    fixture["reference"] = {"good": "good.lean", "bad": "bad.lean"}
    (folder / "good.lean").write_text(division)
    (folder / "bad.lean").write_text("def broken := noSuchValue")
    task_path = folder / "task.json"
    task_path.write_text(json.dumps(fixture))
    output = subprocess.check_output([sys.executable, score.__file__, str(task_path), "--validate"], text=True)
    assert "BAD: impl_compiles=False" in output
    print("fixture validation accepted an invalid baseline")
```

</details>

<details>
<summary>Compiler and runtime checks for the guide</summary>

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
from extract_snippets import extract

root = Path.cwd()
guides = root / "plugin/skills/lean/usecases"
project = root / "projects/lean-project"
lean = subprocess.check_output(["elan", "which", "lean"], cwd=project, text=True).strip()
def sample(page, marker):
    file, = guides.glob(page + "-*.md")
    return next(s["source"] for s in extract(file.read_text()) if marker in s["source"])

def run(source, name="Probe", build=False):
    path = directory / (name + ".lean")
    path.write_text(source + "\n")
    cmd = [lean, *(["-o", name + ".olean"] if build else []), path.name]
    return subprocess.run(cmd, cwd=directory, env={**os.environ, "LEAN_PATH": str(directory)},
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

def check(label, source, contains="", *, error=False, **options):
    proc = run(source, **options)
    assert (proc.returncode != 0) == error and contains in proc.stdout, (label, proc.returncode, proc.stdout[:1400])
    print(label, "exit", proc.returncode, contains)

with TemporaryDirectory() as tmp:
    directory = Path(tmp)
    binary = sample("UC24", "def binarySearch")
    check("unsorted input", binary + "\n#guard binarySearch #[2, 1] 2 0 2 == none")
    out = run(binary + "\n#eval binarySearch #[] 0 0 1")
    assert out.returncode == 0 and "index out of bounds" in out.stdout and "some 0" in out.stdout, out.stdout[-500:]
    print("empty array", out.returncode, "index out of bounds", "some 0")

    matrix = sample("UC18", "def multiply")
    check("arbitrary shape and empty product", matrix + """
def wrong : Matrix 99 12 := ⟨#[]⟩
def one : Matrix 1 1 := ⟨#[#[1.0]]⟩
#guard (multiply one one).data.isEmpty
#guard (transpose one).data.isEmpty""")

    config = sample("UC09", "structure ListenConfig")
    connection = sample("UC13", "def authenticate")
    token = sample("UC10", "structure Token")
    private_div = "private def safeDiv (a b : Int) := if b == 0 then none else some (a / b)"
    check("build interface", token + "\n#check Token.mk\n" + config + connection + private_div, name="Domain", build=True)
    check("public constructors", """import Domain
def invalid : ListenConfig := { host := "", port := 0 }
#guard (runQuery ({ host := "fake" } : Connection .authenticated) "Q") == "result from fake: Q" """)
    check("private token is file-scoped", "import Domain\n#check Token.mk", "Unknown constant `Token.mk`", error=True)
    check("private division inaccessible", "import Domain\n#check safeDiv", "Unknown identifier `safeDiv`", error=True)
    logger = sample("UC09", "def configureLogger")
    check("defaults are filled", logger + "\nexample : String := debugLogger")
    check("logger is a value", logger + '\n#check debugLogger (output := "stderr")', "Invalid argument name `output`", error=True)

    scoped = sample("UC10", "scoped instance")
    check("instance accepts unrelated type", scoped + """
structure Fresh where value : Nat
open scoped MyLib
#guard toString (Fresh.mk 3) == "MyType" """)
    check("missing MyType", "set_option autoImplicit false\n" + scoped, "Unknown identifier `MyType`", error=True)
    check("opaque with a body runs", "opaque number : Nat := 17\n#eval number", "17")
    check("entry syntax", "opaque def number : Nat := 17", "unexpected token 'def'", error=True)
    partial = "partial def loop (n : Nat) : Nat := if n == 0 then 4 else loop (n + 1)\n"
    check("proof mentions a partial function", partial + "theorem same : loop 0 = loop 0 := rfl")
    check("no kernel reduction through partial", partial + "example : loop 0 = 4 := rfl", "Type mismatch", error=True)

    io = sample("UC08", "def fetchOrDefault")
    check("Except String instance", io + '\n#check fetchOrDefault pureFetch "x" 0')
    check("IO error type", io + '\ndef viaIO : IO Nat := fetchOrDefault ioFetch "x" 0', "MonadExcept String IO", error=True)
    (directory / "input").write_text("é", encoding="utf-8")
    check("file byte count", sample("UC08", "def processFile") + '\n#eval processFile "input"', "read 1 bytes")
    check("local reassignment", """def f : Nat := Id.run do
  let mut count := 1
  count := count + 1
  return count
#guard f == 2""")
    check("Fin literals wrap", "#guard (5 : Fin 3).val == 2\n#guard (Fin.ofNat 3 5).val == 2")
    check("one-argument Fin.ofNat", "def wrap (n : Nat) : Fin 3 := Fin.ofNat n", "NeZero n", error=True)
    check("decidable open proposition", "example (n : Nat) : 0 + n = n := by decide", "free variables", error=True)
    check("proof with a variable", "example (n : Nat) : 0 + n = n := Nat.zero_add n")
    stack = sample("UC11", "abbrev App := ExceptT AppError IO")
    check("underlying IO exception", stack + """
def failingIO : App Nat :=
  liftM (m := IO) (throw (IO.userError "underlying") : IO Nat)
def checkError : IO String := do
  try
    match ← failingIO.run with
    | .error _ => return "domain"
    | .ok _ => return "success"
  catch _ => return "outer IO"
#eval checkError""", "outer IO")

    check("display derivation", "structure Point where\n  x : Nat\n  deriving ToString", "No deriving handlers have been implemented for class `ToString`", error=True)
    check("sum codecs", """import Lean.Data.Json
inductive Job where
  | queued (name : String)
  | done
  deriving BEq, Lean.FromJson, Lean.ToJson
def roundTrip (job : Job) : Bool :=
  match Lean.fromJson? (α := Job) (Lean.toJson job) with
  | .ok other => other == job
  | .error _ => false
#guard roundTrip (.queued "sample") && roundTrip .done""")
    decoder = sample("UC19", "inductive Status")
    check("missing and mistyped field", decoder + """
def decodeError (json : Lean.Json) : String :=
  match Lean.fromJson? (α := Status) json with
  | .error e => e
  | .ok _ => "accepted"
#guard decodeError (.mkObj [("tag", "suspended")]) == "String expected"
#guard decodeError (.mkObj [("tag", "suspended"), ("reason", Lean.toJson 42)]) == "String expected" """)
    binary_codec = sample("UC19", "def Header.encode")
    check("binary header round trip", binary_codec + """
def keep (n : UInt32) : Bool :=
  match Header.decode (Header.encode ⟨7, n⟩) with
  | some h => h.version == 7 && h.length == n
  | none => false
#guard ([0, 1, 255, 256, 65536, 16909060, 4294967295] : List UInt32).all keep
#guard (Header.decode ⟨#[0, 1, 2, 3]⟩).isNone""")
```

</details>

<details>
<summary>Installed files, navigation, and baseline counts</summary>

```python
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys
from markdown_it import MarkdownIt

src = Path("plugin/skills/lean").resolve()
installed = Path(sys.argv[1]).resolve()
def files(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
source_files = files(src)
assert source_files == files(installed)
print("identical installed files", len(source_files))
core = {p for p in source_files if p.suffix == ".md" and re.match(r"(?:T|UC)\d+-", p.name)}
md = MarkdownIt("commonmark").enable("table")
edges, links = defaultdict(set), defaultdict(set)
broken, wrong_id, row_id, plain_id, trailing, invalid_legacy = [], [], [], [], [], []
for path in sorted(source_files):
    if path.suffix != ".md":
        continue
    body = (installed / path).read_text()
    lines = body.splitlines()
    for token in md.parse(body):
        if token.type != "inline":
            continue
        children = token.children or []
        line = token.map[0] + 1
        for i, element in enumerate(children):
            if element.type == "text":
                for tag in re.findall(r"\[(?:→|->)\s*((?:UC-?\d+|catalog/\d+))\]", element.content):
                    plain_id.append((str(path), line, tag))
            if element.type == "code_inline":
                if not re.fullmatch(r"(?:\.\./)?(?:(?:usecases|catalog)/)?(?:00-overview|(?:T|UC)\d+-[\w-]+)\.md", element.content):
                    continue
                href = element.content
            elif element.type == "link_open":
                href = element.attrGet("href").split("#")[0]
                if "://" in href or not href.endswith(".md"):
                    continue
            else:
                continue
            dest = ((installed / path).parent / href).resolve()
            if not dest.is_file() or not dest.is_relative_to(installed):
                broken.append((str(path), line, href))
                continue
            dest = dest.relative_to(installed)
            edges[path].add(dest)
            if element.type != "link_open":
                continue
            links[path].add(dest)
            end = next(j for j in range(i+1,len(children)) if children[j].type == "link_close")
            label = "".join(e.content for e in children[i+1:end])
            if end + 1 < len(children) and children[end+1].content.startswith("(" + href + ")"):
                trailing.append((str(path), line, href))
            tag = re.search(r"\b(UC|T)-?(\d+)\b", label)
            actual = re.match(r"(UC|T)(\d+)-", dest.name)
            if tag and actual and tag.groups() != actual.groups():
                wrong_id.append((str(path), line, label, str(dest)))
            if re.search(r"catalog/\d+", label):
                invalid_legacy.append((str(path), line, label))
            row = re.match(r"\|\s*(\d+)\s*\|", lines[line - 1])
            if path == Path("README.md") and row and actual and int(row[1]) != int(actual[2]):
                row_id.append((line, row[1], dest.stem.split("-")[0]))
def count(paths):
    return tuple(sum(p.parts[0] == kind for p in paths & core) for kind in ("catalog", "usecases"))

print("catalog/use cases", count(core))
for path in map(Path, ["SKILL.md", "README.md", "catalog/00-overview.md", "usecases/00-overview.md"]):
    seen, todo = set(), [path]
    while todo:
        p = todo.pop()
        if p not in seen:
            seen.add(p)
            todo.extend(edges[p])
    print(path, "links", count(links[path]), "direct inc. code paths", count(edges[path]), "reachable", count(seen))
    if path.name == "SKILL.md":
        print("unreachable", sorted(p.stem for p in core-seen))
        print("no direct use case", sorted(p.stem.split("-")[0] for p in core-edges[path] if p.parent.name == "usecases"))
for kind, cases in [("missing files", broken), ("wrong link ID", wrong_id), ("wrong row ID", row_id),
                    ("unlinked bracket references", plain_id), ("doubled links", trailing),
                    ("legacy catalog labels", invalid_legacy)]:
    print(kind, len(cases), cases[:4])
data = json.loads(Path("evals/triggering/queries.json").read_text())
queries = data["queries"]
print("trigger cases", sum(s["expected"]=="lean" for s in queries), "positives,",
      sum(s["expected"]=="none" and bool(re.search(r"\b(lean|lake|mathlib)\b",s["query"],re.I)) for s in queries), "explicit Lean negatives")
reports = [json.loads(p.read_text()) for p in Path("projects/lean-project/reports/latest").rglob("*.report.json")]
snips = [(r["input_file"], s) for r in reports for s in r["snippets"]]
warnings = [(f, s["line"], w["message"]) for f, s in snips for w in s.get("lean", {}).get("warnings", [])]
print("reports", len(reports), "statuses", Counter(s["status"] for _, s in snips))
print("warnings", len(warnings), "sorry warning", [(Path(f).name, n) for f, n, w in warnings if "sorry" in w])
print("row mismatch breakdown", Counter("UC" if actual.startswith("UC") else "T" for _, _, actual in row_id))
```

</details>

<details>
<summary>Installed skill discovery in Codex and OpenCode</summary>

```python
from pathlib import Path
import asyncio
import json
import os
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0, "scripts")
from check_release import codex_paths, run

project = Path(sys.argv[1]).resolve().parents[2]
want = ("lean", project / ".agents/skills/lean/SKILL.md")
assert want in asyncio.run(codex_paths(project))
with TemporaryDirectory() as temp:
    env = {**os.environ, "OPENCODE_TEST_HOME": temp, "DISABLE_TELEMETRY": "1"}
    for kind in ("config", "cache", "data", "state"):
        env[f"XDG_{kind.upper()}_HOME"] = str(Path(temp) / kind)
    result = json.loads(run(["opencode", "--pure", "debug", "skill"], project, env))
    assert want in {(row["name"], Path(row["location"]).resolve()) for row in result}
print("Codex and OpenCode both list the installed Lean entry.")
```

</details>

<details>
<summary>Independent queue trial, consumer, and invalid callers</summary>

```lean JobQueue.lean
import Lean.Data.Json

namespace JobQueue

open Lean

abbrev Steps := { xs : List String // xs ≠ [] }

structure Queued where
  id : String
  steps : Steps
  deriving DecidableEq

structure Completed where
  id : String
  result : String
  deriving DecidableEq

inductive Incoming where
  | queued (job : Queued)
  | completed (job : Completed)
  deriving DecidableEq

structure Running where
  private mk ::
  id : String
  currentStep : String
  remainingSteps : List String

def Queued.start (job : Queued) : Running :=
  match job.steps.val, job.steps.property with
  | head :: tail, _ => ⟨job.id, head, tail⟩

instance : ToString Running where
  toString job := s!"{job.id} started {job.currentStep} ({job.remainingSteps.length} remaining)"

instance : ToString Completed where
  toString job := s!"{job.id} completed with result {job.result}"

private def required (obj : Json) (field : String) : Except String Json :=
  (obj.getObjVal? field).mapError fun _ => s!"Missing field '{field}'"

private def readString (value : Json) (field : String) : Except String String :=
  value.getStr?.mapError fun _ => s!"Field '{field}' must be a string"

private def stringField (obj : Json) (field : String) : Except String String := do
  readString (← required obj field) field

private def readSteps (obj : Json) : Except String Steps := do
  let raw ← required obj "steps"
  let items ← raw.getArr?.mapError fun _ => "Field 'steps' must be an array"
  let steps ← items.toList.zipIdx.mapM fun (item, i) => readString item s!"steps[{i}]"
  match steps with
  | [] => throw "Field 'steps' must contain at least one step"
  | head :: tail => return ⟨head :: tail, by simp⟩

instance : FromJson Incoming where
  fromJson? obj := do
    let _ ← obj.getObj?.mapError fun _ => "The job must be an object"
    let state ← stringField obj "state"
    match state with
    | "queued" => return .queued ⟨← stringField obj "id", ← readSteps obj⟩
    | "completed" => return .completed ⟨← stringField obj "id", ← stringField obj "result"⟩
    | other => throw s!"Unknown state '{other}'. Expected 'queued' or 'completed'"

instance : ToJson Incoming where
  toJson
    | .queued job => Json.mkObj [("state", "queued"), ("id", toJson job.id), ("steps", toJson job.steps.val)]
    | .completed job => Json.mkObj [("state", "completed"), ("id", toJson job.id), ("result", toJson job.result)]

def decode (source : String) : Except String Incoming := do
  let value ← (Json.parse source).mapError fun e => s!"Invalid JSON. {e}"
  fromJson? value

def encode (job : Incoming) : String := (toJson job).compress

end JobQueue
```

```lean Consumer.lean
import JobQueue

open JobQueue

def describe (incoming : Incoming) : String :=
  match incoming with
  | .queued job => toString job.start
  | .completed job => toString job

private def checkValue (text : String) (expected : Incoming) (formatted : String) : IO Unit := do
  let decoded ← IO.ofExcept (decode text)
  if decoded ≠ expected then throw (IO.userError "Decoded fields differ")
  if describe decoded ≠ formatted then throw (IO.userError "Formatted output differs")
  let wire := encode decoded
  let back ← IO.ofExcept (decode wire)
  if back ≠ expected then throw (IO.userError "Round trip changed a field")
  IO.println formatted
  IO.println s!"Round trip passed for {wire}"

private def checkError (text expected : String) : IO Unit := do
  match decode text with
  | .error msg =>
    if msg = expected then IO.println msg else throw (IO.userError s!"Unexpected error. {msg}")
  | .ok _ => throw (IO.userError s!"Accepted invalid input {text}")

def main : IO Unit := do
  checkValue
    "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":[\"fetch\",\"compile\"]}"
    (.queued ⟨"J7", ⟨["fetch", "compile"], by decide⟩⟩)
    "J7 started fetch (1 remaining)"
  checkValue
    "{\"state\":\"completed\",\"id\":\"J8\",\"result\":\"saved\"}"
    (.completed ⟨"J8", "saved"⟩)
    "J8 completed with result saved"
  checkValue
    "{\"state\":\"queued\",\"id\":\"J9\",\"steps\":[\"say \\\"hello\\\"\\nthen stop\"]}"
    (.queued ⟨"J9", ⟨["say \"hello\"\nthen stop"], by decide⟩⟩)
    "J9 started say \"hello\"\nthen stop (0 remaining)"
  checkError "[]" "The job must be an object"
  checkError "{}" "Missing field 'state'"
  checkError "{\"state\":1}" "Field 'state' must be a string"
  checkError "{\"state\":\"late\"}" "Unknown state 'late'. Expected 'queued' or 'completed'"
  checkError "{\"state\":\"queued\",\"steps\":[]}" "Missing field 'id'"
  checkError "{\"state\":\"queued\",\"id\":\"J7\"}" "Missing field 'steps'"
  checkError "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":false}" "Field 'steps' must be an array"
  checkError "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":[]}" "Field 'steps' must contain at least one step"
  checkError "{\"state\":\"queued\",\"id\":\"J7\",\"steps\":[\"fetch\",3]}" "Field 'steps[1]' must be a string"
  checkError "{\"state\":\"completed\",\"id\":\"J8\"}" "Missing field 'result'"
  checkError "{\"state\":\"completed\",\"id\":\"J8\",\"result\":42}" "Field 'result' must be a string"
  match decode "{" with
  | .error msg =>
    if msg.startsWith "Invalid JSON." then IO.println msg
    else throw (IO.userError s!"Missing syntax error detail. {msg}")
  | .ok _ => throw (IO.userError "Accepted malformed JSON")
```

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
from markdown_it import MarkdownIt

project = Path("projects/lean-project")
lean = subprocess.check_output(["elan", "which", "lean"], cwd=project, text=True).strip()
tokens = MarkdownIt("commonmark").parse(Path("lean-skill-audit.md").read_text())
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for token in tokens:
        if token.type == "fence" and token.info in ("lean JobQueue.lean", "lean Consumer.lean"):
            (folder / token.info.split()[1]).write_text(token.content)
    def run(args, code, *messages):
        proc = subprocess.run([lean, *args], cwd=folder, env={**os.environ, "LEAN_PATH": str(folder)},
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        assert proc.returncode == code and all(m in proc.stdout for m in messages), proc.stdout
    run(["-o", "JobQueue.olean", "JobQueue.lean"], 0)
    run(["--run", "Consumer.lean"], 0, "J7 started fetch", "J8 completed", "Round trip passed", "steps[1]")
    callers = [
        ("def startCompleted (job : Completed) : Running := Queued.start job", "Application type mismatch"),
        ('def emptyJob : Queued := ⟨"J0", ⟨[], by decide⟩⟩', "is false"),
        ('def skip : Running := { id := "J0", currentStep := "", remainingSteps := [] }', "private"),
    ]
    for declaration, message in callers:
        (folder / "Misuse.lean").write_text("import JobQueue\nopen JobQueue\n" + declaration)
        run(["Misuse.lean"], 1, message)
print("Queue API, consumer, and three invalid callers checked.")
```

</details>
