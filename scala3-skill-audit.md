# Scala 3 skill audit

Reviewed on December 9, 2026. The plugin was version **1.7.0** and the portable Scala 3 skill was **0.2.0**. The review covers the installed skill, its indexes, 47 catalog entries, 20 use cases, the Markdown verifier, and all four Scala behavioral evaluations. The previous catalog review predates several repairs. The findings below use the release that contains those repairs. [Audited commit](https://github.com/jpablo/vibe-types/commit/303e6bec1ce439a521629b733dd54a65ce9dce10) · [Earlier catalog review](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/scala-catalog-review.md)

**Fix the verifier and all four evaluations first.** The verifier accepted a compiler failure as an expected source error. Each evaluation gave full credit to a program that broke the requested API. The guide also teaches several guarantees that an ordinary Scala caller can break.

## Checks run

| Check | Result |
|---|---|
| Guide compilation | `make verify-scala` passed all 69 guide files. Of 251 Scala fences, 234 compiled, 12 produced an expected error, and 5 were marked `ignore`. The verifier skipped 30 unlabeled blocks. It recorded 76 warnings and used the `@main` retry for 66 blocks. |
| Shared tests | `make check` passed the tenet checks and all 90 extractor and verifier tests. |
| Behavioral evaluations | The four good fixtures each scored 1.0. The four bad fixtures each scored 0.0. Four additional broken implementations also scored 1.0. |
| Portable installation | `skills@1.10.1` copied the skill from this checkout into a clean project for Codex and OpenCode. All 71 files matched the source byte for byte. |
| Independent use | A separate trial built and ran a job service with the skill. It parsed two valid job states and reported ten field-specific input errors. It also tested a new state, compiler rejection of invalid values, shared mutation, scope, and cleanup. All 11 trial checks produced the expected result. |

Scala CLI 1.12.4 used **Scala 3.8.4** from the repository on JDK 21. The guide uses a relaxed set of flags and enables experimental features. The sbt build enables `-Werror`. The default guide verifier does not. The audit used the deterministic verifier and fixture scorer. It did not measure model-trigger rates or run the optional model-based diagnostic matcher. [Reference build](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/projects/scala-project/build.sbt#L20) · [Guide flags](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/verify-markdown-snippets/scripts/verify_scala.py#L55)

## Verifier findings

1. **A tool failure can pass a negative example.** When Scala CLI exits 1 without a diagnostic for the snippet, the verifier still sets `ran=True`. The Markdown checker treats `ok=False` as evidence for an expected error. A valid `val valid = 1` marked `compile_fail` received `expected_fail` with an injected dependency error and with empty output. Classify unexplained compiler exits as tool errors. Keep both output streams, and account for real warnings promoted to errors. [Compiler result](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/verify-markdown-snippets/scripts/verify_scala.py#L268) · [Markdown classification](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L220)
2. **The line and diagnostic code can both be wrong.** In the published T34 example, `val s: String = null` produces E007 on snippet line 4. I changed the value to `""`, kept its error marker, and added an unknown name on line 9. It still passed as `expected_fail` on E006. A fence requesting E172 also passed on E007. Require the intended line and code, or a message for a diagnostic without a code, and report unrelated errors. Only 12 active Scala blocks carry machine-readable error expectations. Six of those markers are on an adjacent line. Use one clear convention for them. At least 69 commented-out lines carry an error annotation. The compiler never checks those expressions. [T34 example](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/T34-never-bottom.md#L45) · [Scala classifier](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L220)
3. **The retry can change compiler settings.** A snippet with `//> using option "-Yexplicit-nulls"` and `val bad: String = null` failed with E007. Adding `println(bad)` triggered the top-level statement retry. That retry moved the directive inside `@main` and accepted the same assignment. Preserve leading Scala CLI directives when wrapping a snippet and map diagnostics back to the original lines. Test both forms with the same option. [Wrapper and retry](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/verify-markdown-snippets/scripts/verify_scala.py#L162)

## Behavioral evaluations

Each task has one positive compile probe and one negative compile probe. The scorer does not run Scala calls or locate the error in the caller. Fixture validation requires a positive score gap. These cases use the scorer's normal entry point. [Scala compiler adapter](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/score.py#L211) · [Probe scoring](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/score.py#L269) · [Fixture validation](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/score.py#L342)

| Task | Broken implementation that scored 1.0 | Regression to add |
|---|---|---|
| `safe-index` | `get` returns `None` for every index, including index zero on a nonempty list. | Read distinct values. Check an empty list, a negative index, and the index equal to the length. Compile a caller that handles the result and uses its integer value. [Task](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/tasks/scala3/safe-index.json#L7) |
| `total-safe-div` | `Some(a / b)` compiles. A zero divisor still throws `ArithmeticException`. | Run positive, negative, truncated, and zero-divisor cases. State what the API returns for `Int.MinValue / -1` and test that decision. Check the diagnostic on an unhandled result. [Task](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/tasks/scala3/total-safe-div.json#L7) |
| `typestate-builder` | A builder with no `method` setter returns `Request("discarded", None)` for every URL. Both probes pass. | Build two different URLs. Check both orders of the optional setter and the result when it is omitted. Keep a separate compile rejection for `build()` before the URL. [Task](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/tasks/scala3/typestate-builder.json#L7) |
| `conn-protocol` | Adding `send` to the listening state still scores 1.0. A separate caller compiled `Conn.closed().listen().send("early")`. | Check each forbidden operation in each state against the intended caller diagnostic. Run a valid flow with repeated sends. [Task](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/tasks/scala3/conn-protocol.json#L7) |

The current good fixtures all produced E008 at their invalid call. An unrelated compiler error also satisfies the Scala scorer’s negative check. A future check should accept documented alternatives when different valid API designs give different diagnostics.

**A valid macro can also lose credit.** The scorer places `object sol` and its caller in a single source file. A public inline macro returning `42` failed there because Scala forbids calling its implementation from the same source file. The identical solution and caller compiled in two files and printed `42`. Put the public caller in its own file. Check the diagnostic at the intended call and execute valid probes in an isolated JVM. Require good = 1.0 and bad = 0.0 once each fixture has several probes. [Source construction](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/behavioral/score.py#L211)

## Guide findings

| Priority | Finding and observed result | Change |
|---|---|---|
| High | **Builders and protocol order.** A caller created `new ServerBuilder[Yes, Yes]().build` and got an empty host and port 0. `new PersonBuilder[BuilderState.Complete]().build` returned `Person("", 0)`. The GADT example ran `Protocol.Query` as the first operation. | Hide the constructors. Start builders in one known state and avoid retagging the same mutable object. Pass a current-state handle to the interpreter or compose transitions so the output state must match the next input. Add external-caller checks. [Server builder](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC09-builder-config.md#L68) · [Person builder](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC13-state-machines.md#L34) · [Protocol interpreter](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC13-state-machines.md#L74) |
| High | **Resource lifetime and cleanup.** The UC13 example returned a closure from `withDb` that called `query` after the block exited. The connection it closes is also different from the one used for the query. In T12, a callback that threw skipped `FileOutputStream.close()`. A close counter stayed at zero. | Pass the acquired resource to the block. Show finalization on success and failure with `try/finally` or `Resource.use`. State the separate conditions for preventing an escaped handle from being used. [Scoped database](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC13-state-machines.md#L115) · [File owner](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/T12-effect-tracking.md#L20) · [Cats Effect Resource](https://typelevel.org/cats-effect/docs/std/resource) |
| High | **Array dimensions and immutability.** `new Vec[3](Array(2.0))` compiled and its `length: 3` returned 1. Dotting it with a three-element vector used only the first pair. Changing the original array changed the result. In a separate trial, clearing an `ArrayBuffer` alias invalidated a nonempty opaque value. | Validate the actual dimension at construction, own the storage, and hide mutable arrays. Use immutable elements and storage when a validated value must stay valid. Apply the same construction rule to T15’s matrix example. [Vector](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC18-type-arithmetic.md#L41) · [Matrix](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/T15-const-generics.md#L82) · [Opaque immutability claim](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/T32-immutability-markers.md#L40) |
| High | **Exhaustiveness.** Adding `Paused` to an enum produced E029 and exit 0 with the guide flags. Calling the formatter with it threw `MatchError`. Adding `-Werror` rejected the incomplete match. UC03’s `@nowarn` example compiled even with `-Werror` and threw on `Resize`. | State which flags enforce the guarantee. Give an ignored event an explicit result. Run the real formatter against a new variant and check both flag settings. [Skill entry](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/SKILL.md#L52) · [Suppressed match](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC03-exhaustiveness.md#L62) · [Scala E029](https://docs.scala-lang.org/scala3/reference/error-codes/E029.html) |
| High | **Serialization.** UC19’s `Write[String]` places quotes around the raw value. A host containing a quote produced `{"host":"a"b","port":80}`. A JSON parser rejected it. The page recommends a zero-allocation codec although its implementation constructs a `List[String]` and a result string. The decoder in Pattern 1 is explicitly a stub. | Supply a working round trip with an established JSON encoder and decoder. Test quotes, backslashes, control characters, and invalid fields. Describe the allocations in the example. [Codec stub](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC19-serialization.md#L26) · [Writer](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC19-serialization.md#L92) · [Allocation claim](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC19-serialization.md#L161) |
| High | **Concurrency.** Two Cats Effect fibers updated a shared `var` under `-Werror`. A controlled interleaving lost one increment. Two `Ref.update` calls preserved both. UC21’s explicit `ZIO[Scope, Throwable, String]` also made a `Task[String]` caller fail with E007 after `ZIO.scoped` had already supplied the scope. | Explain the role of atomic operations and resource ownership. Expose `Task[String]` for the scoped example. Demonstrate failure and a sibling that takes time to finish cleanup. [Concurrency claim](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC21-concurrency.md#L5) · [ZIO signature](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC21-concurrency.md#L38) · [ZIO Scope](https://zio.dev/reference/resource/scope/) |
| Medium | **Checked exceptions.** UC08 says dropping a catch branch does not cause a compile error. Removing the `NetworkError` case from its example produced E172 at the call to `process`, for missing `CanThrow[NetworkError]`. | Show the rejected call and the two valid alternatives, handling the exception locally or requiring the capability from the caller. [Checked exceptions](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC08-error-handling.md#L41) · [Scala CanThrow](https://docs.scala-lang.org/scala3/reference/experimental/canthrow.html) |
| Medium | **Nulls and inline code.** With explicit nulls enabled, the published `StripNull` example could not prove `StripNull[String \| Null] =:= String` (E172). The proof compiled with explicit nulls off, where `Null` is already a subtype of `String`. UC12 says an eliminated inline branch is never type-checked. A type mismatch in its `inline if false` branch produced E007. | Compile the null proof with its advertised flags. Show a narrowing helper with an explicit result type. Distinguish typing the inline definition from eliminating a branch during expansion. [StripNull](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC16-nullability.md#L99) · [Inline branch](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC12-compile-time.md#L43) · [Explicit nulls](https://docs.scala-lang.org/scala3/reference/experimental/explicit-nulls.html) |
| Medium | **Matchable.** T14 says every `equals(that: Any)` override that pattern-matches needs a cast. A direct match in such an override compiled under the guide flags. `-source:future` produced E165 as a warning. | State the source and fatal-warning settings, and show the diagnostic before recommending a cast. [Matchable claim](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/T14-type-narrowing.md#L99) |

## Installed navigation and missing checks

- The installed entry references all **47** catalog pages and **16 of 20** use cases. Following all local Markdown links and the paths given in the entry still leaves UC04 (generic constraints), UC05 (structural contracts), UC06 (immutability), and UC07 (callable contracts) unreachable. The README links directly to **23 of 47** catalog entries and **14 of 20** use cases. The catalog overview links to no local guide page. [Skill index](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/SKILL.md#L89) · [README](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/README.md#L31) · [Catalog overview](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/00-overview.md#L21)
- All rendered local Markdown links resolved to files. **81** rendered link labels give a different ID from the target filename. **110** links repeat their destination as literal text. A further **21** catalog and **12** use-case README rows use numbers that differ from the stable file ID. For example, the first catalog entry labels UC12 as UC-05. Another link on that page describes serialization but opens UC16 on nullability. Check the destination as well as the displayed ID, and check the installed link graph. Counts exclude fenced code and link examples printed inside code spans. [Example of an incorrect label](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/catalog/T01-algebraic-data-types.md#L98) · [Current installed navigation check](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/scripts/check_release.py#L83)
- **Add one input-boundary example.** Parse external fields into queued and completed jobs. Report the field and cause for missing or invalid data, preserve an immutable nonempty sequence, and compile the formatter after a third state is added. The trial got both states and ten failure cases working with an opaque nonblank string and `NonEmptyList`. The compiler rejected an empty list, an unparsed string, and a completed job passed to `firstStep`. [Existing parsing primitives](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC01-invalid-states.md#L127)
- **Add one ownership example.** Have one task fail after a sibling starts. Hold that sibling’s finalizer open and assert that its resource is still available. Release the finalizer, verify the resource closes once, and check that the caller receives the original error. The trial exercised this sequence with `Resource.use`, `Deferred`, and `parTupled`. [Existing concurrency examples](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/plugin/skills/scala3/usecases/UC21-concurrency.md#L56)
- **Extend the release and trigger checks.** Add the Scala guide, four evaluation pairs, counterexamples, and executable guide tests to `make release-check` once the checks above are reliable. Include Scala in installed navigation checks. The trigger dataset has eight Scala positives and a logging-library negative. Add a typed Cats Effect ownership question and a similar sbt or test-runner configuration question to measure routing on that boundary. [Release target](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/Makefile#L112) · [Trigger cases](https://github.com/jpablo/vibe-types/blob/303e6bec1ce439a521629b733dd54a65ce9dce10/evals/triggering/queries.json#L24)

## Reproduce the checks

Use the repository root at the audited revision with this report present. The following commands run the baseline, install the portable skill in a temporary project, and execute the four Python blocks below. Dependencies and compiler versions come from the repository. The Markdown parser counts rendered links, including links inside tables.

```sh
make check
make verify-scala
(set -e
 for task in evals/behavioral/tasks/scala3/*.json; do
   python3 evals/behavioral/score.py "$task" --validate
 done)

root=$PWD
project=$(mktemp -d)
git -C "$project" init --quiet
(cd "$project" && npx --yes skills@1.10.1 add "$root" --agent codex opencode --skill scala3 --copy -y)
diff -qr plugin/skills/scala3 "$project/.agents/skills/scala3"

uv run --with markdown-it-py==4.0.0 python - "$project/.agents/skills/scala3" <<'PY'
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
from extract_snippets import extract
report = Path("scala3-skill-audit.md").read_text()
for snippet in extract(report):
    if snippet["language"] == "python":
        subprocess.run([sys.executable, "-c", snippet["source"], sys.argv[1]], check=True)
PY
```

<details>
<summary>Verifier counterexamples</summary>

```python
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

sys.path.insert(0, "plugin/skills/verify-markdown-snippets/scripts")
from extract_snippets import extract
from verify_markdown import verify_all
import verify_scala

fence = chr(96) * 3
page = Path("plugin/skills/scala3/catalog/T34-never-bottom.md")
source = next(s["source"] for s in extract(page.read_text()) if "@main def explicitNullsDemo" in s["source"])
def check(s, tag="scala"):
    row, = verify_all(extract(f"{fence}{tag}\n{s}\n{fence}"))
    result = row["tool_result"]
    return row["status"], result["ran"], [(e["line"], e["rule"]) for e in result["errors"]], result.get("raw_stderr")

print("original", check(source))
mutant = source.replace("val s: String = null ", 'val s: String = "" ').replace("  ()", "  val unrelated = missingName")
print("wrong line and rule", check(mutant))
print("wrong fence code", check('val n: Int = "text"', "scala,compile_fail,E172"))
for stderr in ("dependency resolution failed", ""):
    with patch.object(verify_scala.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "", stderr)):
        print("compiler failure", repr(stderr), check("val valid = 1", "scala,compile_fail"))

directives = '//> using option "-Yexplicit-nulls"\nval bad: String = null'
for source in (directives, directives + "\nprintln(bad)"):
    result = verify_scala.run_scala_cli(source)
    print("explicit nulls", result["ok"], result["wrapped"], result["errors"])

```

</details>

<details>
<summary>Four evaluation counterexamples and the macro caller</summary>

```python
from pathlib import Path
import sys

sys.path.insert(0, "evals/behavioral")
import score

for path in sorted(Path("evals/behavioral/tasks/scala3").glob("*.json")):
    task = score.load_task(path)
    good = score.read_ref(task, "good")
    name = task["id"]
    if name == "safe-index":
        candidate = good.replace("items.lift(index)", "None")
    elif name == "total-safe-div":
        candidate = good.replace("if b == 0 then None else Some(a / b)", "Some(a / b)")
    elif name == "typestate-builder":
        candidate = good.replace("def method(method:", "def ignored(method:").replace(
            'Request(b.urlOpt.getOrElse(""), b.methodOpt)', 'Request("discarded", None)')
    elif name == "conn-protocol":
        candidate = good + "\n  extension (c: Conn[Listening])\n    @scala.annotation.targetName(\"earlySend\") def send(data: String): Conn[Listening] = c\n"
    assert candidate != good
    result = score.score_solution(task, candidate)
    print(name, result["score"], [(p["name"], p["correct"]) for p in result["probes"]], flush=True)
    if name == "conn-protocol":
        print("early send compiles", score.compile_unit_scala(candidate, 'val early = Conn.closed().listen().send("early")')[0])
    if name == "typestate-builder":
        print("optional method compiles", score.compile_unit_scala(candidate, 'val m = RequestBuilder().method("POST")')[0])

# Compare one public macro through the scorer and through a separate caller.
import shlex
import subprocess
import tempfile
import textwrap

macro = "import scala.quoted.*\ninline def fixed: Int = " + chr(36) + "{ impl }\ndef impl(using Quotes): Expr[Int] = Expr(42)"
print("macro in scorer", score.compile_unit_scala(macro, "val n: Int = fixed"))
flags = shlex.split(subprocess.check_output(
    [sys.executable, "plugin/skills/verify-markdown-snippets/scripts/probe_flags.py"], text=True))
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "Sol.scala").write_text("object sol {\n" + textwrap.indent(macro, "  ") + "\n}\n")
    (Path(tmp) / "Caller.scala").write_text("@main def run(): Unit = { import sol.*; println(fixed) }")
    subprocess.run(["scala-cli", "run", "--server=false", *flags, "Sol.scala", "Caller.scala"], cwd=tmp, check=True)

```

</details>

<details>
<summary>Run the published guide examples</summary>

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shlex
import subprocess
import sys
import textwrap

tools = Path("plugin/skills/verify-markdown-snippets/scripts")
sys.path.insert(0, str(tools))
from extract_snippets import extract
from verify_scala import run_scala_cli

def snippet(page, needle):
    path, = Path("plugin/skills/scala3").glob("*/" + page + "-*.md")
    found, = (s["source"] for s in extract(path.read_text()) if needle in s["source"])
    return found

examples = [
    ("Server", "UC09", "class ServerBuilder"), ("People", "UC13", "class PersonBuilder"),
    ("Steps", "UC13", "enum Protocol"), ("Db", "UC13", "final class CanUseDb"),
    ("Vectors", "UC18", "final class Vec"), ("Json", "UC19", "trait Write[A]"),
    ("Events", "UC03", "def handleInput"),
]
program = ""
for name, page, needle in examples:
    program += f"object {name}:\n" + textwrap.indent(snippet(page, needle), "  ") + "\n"
program += r'''
@main def checkGuide(): Unit =
  println(new Server.ServerBuilder[Server.Yes, Server.Yes]().build)
  println(new People.PersonBuilder[People.BuilderState.Complete]().build)
  Steps.run(Steps.Protocol.Query("first operation"))
  val later = Db.withDb("test") { () => Db.DbConnection().query("after close") }
  println(later())
  val storage = Array(2.0)
  val v = new Vectors.Vec[3](storage)
  println((v.length, v.dot(Vectors.v3)))
  storage(0) = 10.0
  println(v.dot(Vectors.v3))
  println("wire=" + Json.Write.derived[Json.Config].write(Json.Config("a\"b", 80)))
  try println(Events.handleInput(Events.Event.Resize(1, 1)))
  catch case _: MatchError => println("Resize raised MatchError")
'''
flags = shlex.split(subprocess.check_output([sys.executable, tools / "probe_flags.py"], text=True))
with TemporaryDirectory() as tmp:
    source = Path(tmp) / "Check.scala"
    source.write_text(program)
    output = subprocess.check_output(
        ["scala-cli", "run", "--server=false", *flags, str(source), "--main-class", "checkGuide"],
        cwd=tmp, text=True,
    )
print(output)
wire = next(line[5:] for line in output.splitlines() if line.startswith("wire="))
try:
    json.loads(wire)
except json.JSONDecodeError as error:
    print(error)

catch_example = snippet("UC08", "class ValidationError")
one_catch = "\n".join(l for l in catch_example.splitlines() if "case e: NetworkError" not in l)
branch = snippet("UC12", "inline val debug").replace("println(msg)", 'println(("text": Int))')
strip = snippet("UC16", "type StripNull[T]") + "\nval proof = summon[StripNull[String | Null] =:= String]"
for name, example in [("missing catch", one_catch), ("inline false branch", branch),
                      ("explicit nulls", '//> using option "-Yexplicit-nulls"\n' + strip)]:
    result = run_scala_cli(example)
    print(name, [(e["line"], e["rule"]) for e in result["errors"]])
```

</details>

<details>
<summary>Count links and reachable pages in the installed skill</summary>

```python
from collections import Counter, defaultdict
from pathlib import Path
from markdown_it import MarkdownIt
import re
import sys

root = Path(sys.argv[1]).resolve()
render = MarkdownIt("commonmark").enable("table")
core = {p.relative_to(root) for p in root.glob("*/*.md") if p.name != "00-overview.md"}
edges = defaultdict(set)
missing, doubled, mislabeled, bad_rows = [], [], [], []
for f in sorted(root.rglob("*.md")):
    body = f.read_text()
    page = f.relative_to(root)
    lines = body.splitlines()
    for token in render.parse(body):
        if token.type != "inline":
            continue
        children = token.children or []
        number = token.map[0] + 1
        for i, child in enumerate(children):
            if child.type == "code_inline" and page == Path("SKILL.md") and re.fullmatch(r"(?:catalog|usecases)/[^\x60]+\.md", child.content):
                if (f.parent/child.content).is_file(): edges[page].add(Path(child.content))
            if child.type != "link_open": continue
            href = child.attrGet("href")
            dest = href.split("#", 1)[0]
            if "://" in dest or not dest.endswith(".md"): continue
            filepath = (f.parent/dest).resolve()
            if not filepath.is_relative_to(root) or not filepath.is_file():
                missing.append((page,number,href))
                continue
            edges[page].add(filepath.relative_to(root))
            end = next(j for j in range(i+1,len(children)) if children[j].type == "link_close")
            label = "".join(j.content for j in children[i+1:end])
            if end+1 < len(children) and children[end+1].content.startswith("("+href+")"):
                doubled.append((page,number,href))
            tag = re.search(r"\b(UC|T)-?(\d+)\b",label)
            actual = re.match(r"(UC|T)(\d+)-",filepath.name)
            if tag and actual and tag.groups() != actual.groups(): mislabeled.append((page,number,label,filepath.name))
            row_id = re.match(r"\|\s*(\d+)\s*\|", lines[number-1])
            if page==Path("README.md") and row_id and actual and int(row_id[1])!=int(actual[2]):
                bad_rows.append((page,number,actual[1]))
def count(paths):
    return [sum(p.parts[0] == k for p in paths & core) for k in ("catalog","usecases")]
for page in map(Path, ["SKILL.md","README.md","catalog/00-overview.md","usecases/00-overview.md"]):
    seen, todo = set(), [page]
    while todo:
        p = todo.pop()
        if p not in seen:
            seen.add(p)
            todo.extend(edges[p])
    print(page,"direct",count(edges[page]),"reachable",count(seen))
    if page.name == "SKILL.md": print("unreachable:",sorted(map(str,core-seen)))
print("broken Markdown links:",missing)
print("repeated destinations:",len(doubled),"pages:",len({p for p,n,h in doubled}),doubled[:2])
print("mismatched labels:",len(mislabeled),"pages:",len({p for p,n,l,h in mislabeled}),mislabeled[:2])
print("mismatched README row numbers:",Counter(k for p,n,k in bad_rows))
```

</details>
