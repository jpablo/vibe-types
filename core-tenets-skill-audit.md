# Core tenets skill audit

December 9, 2026. This audit covers the portable `core-tenets` skill in vibe-types 1.9.0, the README summary, the full tenets in all five language skills, and the release and evaluation tools. The standalone skill fits in one file. All 14 numbered titles agree, and its body names no programming language. **Keep it short. Correct the advice about retries, cancellation, and what a type can guarantee at runtime.** [Audited commit](https://github.com/jpablo/vibe-types/commit/8abd075b072bc25970e451d6c6d58fcd3b5b857a) · [Installed skill source](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L1-L25)

## Findings that change a design

1. **A request ID alone cannot make a retry safe.** Tenet 11 in the short skill correctly keeps the outcome of a write unknown after a lost reply. The full version in all five guides then says that giving a request an identity prevents a second effect and that a retry resolves the unknown outcome. A receiver can ignore the ID. Even a receiver that processes it only once can lose the second reply. In the test below, two requests with the same ID caused two writes without duplicate detection and one write with it. Both clients still saw two timeouts. Keep the unknown outcome. Permit a retry when the receiver guarantees that a repeat is safe or the caller can establish that the first write did not take effect. State how the caller can check the outcome when the service supports it. [Short rule 11](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L22) · [Full rule 11](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L66-L71) · [HTTP retry semantics](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)
2. **Cancellation can return before the task finishes.** Both versions of tenet 12 allow the owner to wait *or* cancel. Taken literally, an owner can request cancellation and close a resource while its child still needs it for cleanup. A local task probe recorded `close, cleanup` in that order. Waiting after cancellation changed the order to `cleanup, close`. Say to request cancellation when needed, wait for completion and cleanup, collect the result or error, then release the shared resource. The full version already allows a longer-lived task to transfer to another owner. The Python, Scala, and TypeScript examples show the required ordering. [Short rule 12](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L23) · [Full rule 12](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L72-L76) · [Python task group](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/python/usecases/UC21-concurrency.md#L100-L104) · [Scala resource scope](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/scala3/usecases/UC21-concurrency.md#L47-L51) · [TypeScript timeout](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/typescript/usecases/UC21-concurrency.md#L539-L543) · [Task cancellation](https://docs.python.org/3/library/asyncio-task.html#asyncio.Task.cancel)
3. **A checked value, a read-only view, and a live resource have different guarantees.** Short rules 2, 3, 7, 8, and 9 assume a checker, a controlled constructor, or exclusive access. Another reference can modify a collection after validation. A strictly checked, nonempty tuple lost its first item through an alias. The checker still gave that item type `string`. In a second probe an old handle kept its “open” type after another handle closed the connection. An immutable credential can also expire while its bytes stay the same. Use a checked constructor and retain a snapshot when later writes could invalidate the fact. Name the owner that controls a live resource. Check its current state at use time when callers can retain stale handles. A language without static checking can enforce the same rules at creation and use. [Short rules 2–9](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L13-L20) · [Full constructor rule](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L44-L47) · [Python copies checked fields](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/python/usecases/UC01-invalid-states.md#L180-L182) · [Rust consumes the handle](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/rust/usecases/UC13-state-machines.md#L94-L108) · [TypeScript stale handles](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/typescript/usecases/UC13-state-machines.md#L3-L5) · [Scala aliases](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/scala3/usecases/UC13-state-machines.md#L79-L81) · [Lean permits reuse](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/lean/usecases/UC13-state-machines.md#L35-L37) · [TypeScript read-only properties](https://www.typescriptlang.org/docs/handbook/2/objects.html#readonly-properties)
4. **The short rule for shared formats drops two important conditions.** Tenet 14 says to generate every copy of a type. The full rule scopes this advice to systems where the team controls both sides and supplies a compatibility test when generation is unavailable. Keep those two conditions in the short rule. One wire contract can map to different domain types. Check actual messages across the supported producer and consumer versions. For example, a Python producer sent JSON ID `9007199254740993`. A JavaScript consumer read `9007199254740992`. A shared field named `id` with a numeric type would miss this change in value. [Short rule 14](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L25) · [Full rule 14](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L82-L86) · [JSON integer interoperability](https://www.rfc-editor.org/rfc/rfc8259.html#section-6)

## Other wording to tighten

| Rule | What an agent needs to decide |
| --- | --- |
| Cost | The short rule highlights new code and harm. The full rule also names trust boundaries, stored data, and facts used far from the original check. Being new lowers the cost of introducing a type. Apply the same decision to all code by naming the failure the type prevents and its cost. A one-use display label can stay plain. The same string used to select a job needs a separate decision. [Short cost rule](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L10) · [Full cost rule](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L25-L32) |
| 1 and 5, assumptions and tests | Separate a fact that code enforces from an assumption about another system. Record the assumption and the evidence for it. A test establishes behavior for its cases. For a costly type error, make one valid call compile and require the invalid call to fail for the intended reason. The TypeScript probe below accepts a raw ID while its negative test passes because the *other* argument is wrong. [Short rules](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L12-L16) · [Assumptions](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L34-L39) · [Compile-fail tests](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L49-L50) |
| 2, precision | The full rule proposes counting the inhabitants of a type. The even natural numbers form a proper subset of the natural numbers, yet the two sets have the same cardinality. Prefer a type that admits all required values and excludes a specific illegal case. Preserve distinct meanings for IDs with the same representation. The short version can express this in one sentence. [Precision and newtypes](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L40-L43) |
| 4 and 10, effects and authority | “Authority” has a definition in the full guide. A reader of the short skill can read it as a type annotation alone. Say which operations the caller grants. For example, a report generator can receive a read operation, or just the records it needs. A parameter makes a dependency visible. The implementation can still use ambient access unless its environment prevents that. [Short rule 10](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L21) · [Full rule 10](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L61-L65) |
| 6, total functions | Handling every variant establishes case coverage. A covered branch can still throw or loop forever. Add a few words about returning a meaningful outcome for each admitted input and terminating. Qualify what the local checker can prove. [Short rule 6](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L17) · [Full rule 6](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L51-L56) · [Lean checks coverage and termination separately](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/lean/catalog/T51-totality.md#L13-L19) |
| 8, ownership | The full rule cites Rust’s `&mut` as an example of only the owner writing. A borrower can write through `&mut` while the original owner retains ownership. Identify who controls changes and when that component can grant exclusive write access. The Rust guide already explains this distinction. [Full rule 8](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L57-L59) · [Rust borrowing guide](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/rust/catalog/T11-borrowing-mutability.md#L3-L7) · [Rust references and borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html) |
| 13, repairs and defaults | The short rule tells the reader to reject bad input and record repairs, without saying when a repair is allowed. Distinguish an absent optional field with a documented default from a present malformed field. Return a clear error for malformed input unless the contract permits a repair. Report the repair or default through the result when the caller needs it. The full rule already permits a result as the record. [Short rule 13](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L24) · [Full rule 13](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L78-L81) |

## Consistency across the five language skills

The five embedded sections match the full source once their trailing resource pointers are removed. The README matches the short body from the cost rule onward. The standalone file has 25 lines and no links or external file dependencies. The repeated phrase “compile error” is the main portability issue. A type checker can be optional, or the program can have no static checker. A short instruction to state *where the rule is enforced* would also clarify rules 3, 7, and 9. [Standalone file](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L1-L25) · [Full introduction and terms](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L3-L23) · [Sync check](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/Makefile#L70-L91)

The full source explicitly allows named examples. It names pyright, Quint, Rust borrowing, and Python and Rust task and resource APIs. These examples also appear in the Lean and Scala skills. Keep named examples in the language material where they explain a real mechanism. Use terms such as “checker”, “constructor”, “owner”, and “compatibility test” in the shared rule. The standalone frontmatter also omits the optional version that all five language skills now publish. A version would help identify which short wording an installed copy contains. [Named model checker](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L34-L39) · [Ownership example](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L57-L59) · [Resource examples](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L72-L75) · [Example skill version](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/lean/SKILL.md#L1-L6) · [Agent Skills frontmatter](https://agentskills.io/specification#frontmatter)

The full source says each guide adds a link to each tenet. Counting numbered rules with a trailing `→` resource pointer gives Rust **11/14**, Python **8/14**, TypeScript **0/14**, Scala 3 **10/14**, and Lean **11/14**. TypeScript still has a guide index and worked examples. Its cancellation example and Python’s task-group example are good destinations for rule 12. Describe links as optional where a guide has no relevant example. Check important links beside the rule when a worked example exists. [Source description](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/docs/core-tenets.md#L5-L9) · [TypeScript entry](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/typescript/SKILL.md#L8-L19) · [Python rule 12](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/python/SKILL.md#L75-L79)

## Release checks

On the audited revision, `make check` passed the tenet comparisons and 111 shared tests. `uv run --script scripts/check_release.py` passed the install, discovery, and Claude command checks. A separate core-only install copied one file byte for byte. Both Codex and OpenCode selected that project file. The full release check had passed on this revision at publication. This audit repeated the targets that read the standalone skill. [Release dependencies](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/Makefile#L115-L121) · [Installed source comparison](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/scripts/check_release.py#L65-L84)

The following tests ran in a disposable checkout of the audited commit. Each row started with the original files.

| Change | Observed result |
| --- | --- |
| Reverse the sentence about a lost reply in the short skill alone | `make tenets-check` failed. |
| Change one sentence in the Rust copy alone | `make tenets-check` failed. |
| Reverse the lost-reply sentence in both the short skill and the README | Both the sync check and the full install-and-discovery script passed. The full source still said the outcome was unknown. |
| Put a Rust-only requirement and a broken Markdown link before the short cost rule | Both checks passed. |
| Remove rule 12 and its full notes from all eight copies | The sync check passed with 13 numbered rules. |
| Rename the cost heading in both short copies, then reverse the lost-reply sentence in only one | The sync check passed. Its text extractor returned an empty section on both sides. |

**What to change.** Check that each section exists once and has content. Check stable rule IDs 1 through 14, their order, and each title. Give the short text one authoritative home and derive the README summary from it. Validate any local links in the standalone skill against a core-only install. Use behavior tests for meaning. Text equality can preserve an incorrect instruction in every copy. [Section and title extractors](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/Makefile#L70-L90) · [Resource checks apply to language guides](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/scripts/check_release.py#L69-L84)

## Evaluation coverage

- **Skill selection.** The 57 trigger queries have 42 language positives and 15 `none` labels. None expects `core-tenets`. In a replay of the actual detector, a `Skill` event for `vibe-types:core-tenets` produced `none`. An unrelated-query test could therefore earn credit when this skill fires. The Rust control produced `rust`. Adding the core label recognized the namespaced call, but a `Read` of the installed-style file path still produced `none`. Asking the CLI to run only `core-tenets` returned success with **0/0** queries. Failed CLI runs can also be counted as `none`. Give each of those results a distinct meaning. [Query inventory](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/triggering/queries.json#L1-L15) · [Matcher](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/triggering/run_triggering.py#L232-L255) · [Error handling](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/triggering/run_triggering.py#L298-L321) · [Query filter](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/triggering/run_triggering.py#L462-L473)
- **Overlapping descriptions and labels.** The core description covers designs before language choice, cross-language work, unsupported languages, and explicit requests for tenets. The Rust description mentions ownership without requiring a Rust context. The Scala description mentions type safety. The generic parser question `rs-08` is labeled Rust, and `ts-09` asks for a checked parser with little target-language context. Clarify whether a prompt requests a shared rule or an implementation in one language. Give a prompt a language cue when only that language is a valid answer. [Core description](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/core-tenets/SKILL.md#L2-L3) · [Rust description](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/rust/SKILL.md#L2-L3) · [Scala description](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/plugin/skills/scala3/SKILL.md#L2-L3) · [Parser queries](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/triggering/queries.json#L50-L54)
- **Behavior after loading.** The behavioral suite has 22 tasks across the five language skills. `--lang core-tenets` exits 2. The language tasks can test a similar property, such as cleanup in Python, but they inject the language skill. No condition measures the standalone skill against a baseline. The Claude runner disables the marketplace plugin while retaining personal skills. In an empty project on this machine, an initialization request with that setting listed an unqualified `core-tenets` command and omitted `vibe-types:core-tenets`. This establishes that a personal skill was available to the baseline. Actual use would require a tool trace. [Language selection](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/behavioral/run_behavioral.py#L216-L247) · [Claude skill injection and settings](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/behavioral/run_behavioral.py#L152-L173) · [Python cleanup task](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/evals/behavioral/tasks/python/async-ownership.json#L1-L12)
- **One independent review.** A reviewer received only the installed short skill and a design for a job dispatcher. The vendor could lose a start reply, two workers shared a connection, and an export only printed a label. The reviewer kept an unknown start on hold, required both workers to finish before close, and kept the display label plain. This single trial had an explicit skill instruction and no baseline. It demonstrates a successful use of the wording. It supplies no automatic-selection rate or measure of improvement.

**First evaluation cases.** Add routing cases for a design before language choice, a two-language wire contract, an unsupported language, and an explicit tenets-only request that names a supported language. Pair these with a language-specific implementation task and an unrelated near miss. Score the selected skill and file path, and mark empty input or tool failure as an evaluation error. For behavior, compare the installed short skill with a clean no-skill baseline on the same input. Use observable outcomes from the dispatcher, stale-handle, and wire-format probes below. Include a harmless display-only value to catch unnecessary wrappers. These cases can live in the evaluations and keep the installed skill short.

## Reproduce the audit

Run the commands from the repository root. The release script requires the clients listed in the repository README. The tests that change skill text create their own temporary clone. [Release prerequisites](https://github.com/jpablo/vibe-types/blob/8abd075b072bc25970e451d6c6d58fcd3b5b857a/README.md#L116-L128)

```sh
make check
uv run --script scripts/check_release.py
```

<details>
<summary>Compare the copies, count the evaluations, and install the standalone skill</summary>

```sh
python3 - <<'PY'
import json
import re
from collections import Counter
from pathlib import Path
full = Path("docs/core-tenets.md").read_text().split("\n---\n", 1)[1].strip()
for lang in ("rust", "python", "typescript", "scala3", "lean"):
    entry = Path(f"plugin/skills/{lang}/SKILL.md").read_text()
    section = entry.split("## Core tenets\n", 1)[1].split("## Full catalog", 1)[0].strip()
    rules = re.findall(r"^\d+\. \*\*.*$", section, re.M)
    print(lang, len(rules), sum(" → " in rule for rule in rules), re.sub(r" → .*", "", section) == full)
queries = json.loads(Path("evals/triggering/queries.json").read_text())["queries"]
print(Counter(q["expected"] for q in queries))
print(Counter(p.parent.name for p in Path("evals/behavioral/tasks").glob("*/*.json")))
PY
```

```sh
(
  set -eu
  repo=$(pwd)
  project=$(mktemp -d)
  trap 'rm -rf -- "$project"' EXIT
  git -C "$project" init -q
  cd "$project"
  DISABLE_TELEMETRY=1 npx --yes skills@1.10.1 add "$repo" \
    --agent codex opencode --skill core-tenets --copy -y
  cmp .agents/skills/core-tenets/SKILL.md "$repo/plugin/skills/core-tenets/SKILL.md"
)
```

</details>

<details>
<summary>Repeat the release checks with incorrect content</summary>

```sh
python3 - <<'PY'
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

revision = "8abd075b072bc25970e451d6c6d58fcd3b5b857a"
with TemporaryDirectory() as tmp:
    repo = Path(tmp) / "repo"
    subprocess.run(["git", "clone", "-q", "--no-checkout", ".", str(repo)], check=True)
    subprocess.run(["git", "checkout", "-q", "--detach", revision], cwd=repo, check=True)
    core = repo / "plugin/skills/core-tenets/SKILL.md"
    short = [core, repo / "README.md"]
    guides = [repo / f"plugin/skills/{g}/SKILL.md" for g in ("rust", "python", "typescript", "scala3", "lean")]
    all_sources = short + guides + [repo / "docs/core-tenets.md"]
    originals = {p: p.read_text() for p in all_sources}
    lost = "A lost reply can leave the result of a write unknown."
    wrong = "A lost reply proves the write failed."
    intro = "Use these tenets as defaults."

    def edit(files, old, new):
        for path in files:
            body = path.read_text()
            assert body.count(old) == 1, path
            path.write_text(body.replace(old, new))

    def check(label, expected, package=False):
        run = subprocess.run(["make", "tenets-check"], cwd=repo, capture_output=True)
        print(f"{label}: sync exit {run.returncode}", flush=True)
        assert (run.returncode == 0) == expected
        if package:
            run = subprocess.run(["uv", "run", "--script", "scripts/check_release.py"], cwd=repo, capture_output=True)
            print(f"{label}: install and discovery exit {run.returncode}", flush=True)
            if run.returncode:
                sys.exit(run.stderr.decode())
        for path, body in originals.items():
            path.write_text(body)

    edit([core], lost, wrong)
    check("Short skill alone changes", False)
    edit([guides[0]], "A task with no owner", "A task with two owners")
    check("One language copy changes", False)
    edit(short, lost, wrong)
    check("Both short copies reverse the outcome", True, package=True)
    edit([core], intro, "Use Rust's checker for every review. Read [limits](missing.md).")
    check("Language requirement and missing link in the introduction", True, package=True)
    for path in all_sources:
        body, count = re.subn(r"^12\. \*\*.*?(?=^13\. \*\*)", "", path.read_text(), flags=re.M | re.S)
        assert count == 1
        path.write_text(body)
    check("All copies omit rule 12", True)
    edit(short, "**The cost rule", "**Cost rule")
    edit([core], lost, wrong)
    check("Renamed cost headings hide one-sided drift", True)
PY
```

</details>

<details>
<summary>Check the retry, shutdown, wire format, and type examples</summary>

```sh
python3 - <<'PY'
import asyncio
import json
import subprocess
from contextlib import suppress

def attempts(deduplicate):
    applied = []
    def start(key):
        if not deduplicate or key not in applied:
            applied.append(key)
        raise TimeoutError("reply lost after the receiver handled the start")

    outcomes = []
    for _ in range(2):
        try:
            start("job-7")
        except TimeoutError:
            outcomes.append("unknown")
        else:
            outcomes.append("acknowledged")
    return len(applied), outcomes

assert attempts(False) == (2, ["unknown", "unknown"])
assert attempts(True) == (1, ["unknown", "unknown"])
print("Two attempts with the same ID:", attempts(False), attempts(True))

async def shutdown(join_first):
    started = asyncio.Event()
    events = []

    async def worker():
        try:
            started.set()
            await asyncio.Event().wait()
        finally:
            events.append("cleanup")

    task = asyncio.create_task(worker())
    await started.wait()
    task.cancel()
    assert not task.done()
    if not join_first:
        events.append("close")
    with suppress(asyncio.CancelledError):
        await task
    if join_first:
        events.append("close")
    return events

for joined, expected in [(False, ["close", "cleanup"]), (True, ["cleanup", "close"])]:
    actual = asyncio.run(shutdown(joined))
    assert actual == expected
    print("Wait before closing:", joined, actual)

wire = json.dumps({"id": 2**53 + 1})
child = subprocess.run(["node", "-e", "console.log(JSON.parse(process.argv[1]).id)", wire],
                       capture_output=True, text=True, check=True)
print("ID sent and received:", json.loads(wire)["id"], child.stdout.strip())
assert int(child.stdout) == 2**53
PY
```

The TypeScript example uses the compiler installed by `make setup`. It prints `stale handle` and `checked first item undefined`. The type checker accepts `firstItem` as a `string`. The negative test passes because the sequence argument has the wrong type.

```sh
(
  set -eu
  compiler="$(pwd)/projects/typescript-project/node_modules/.bin/tsc"
  probe_dir=$(mktemp -d)
  trap 'rm -rf -- "$probe_dir"' EXIT
  cd "$probe_dir"
  cat > limits.ts <<'TS'
type Open = { state: "open"; wire: { closed: boolean } };
type Closed = { state: "closed"; wire: { closed: boolean } };
function closeHandle(c: Open): Closed {
  c.wire.closed = true;
  return { state: "closed", wire: c.wire };
}
function send(c: Open): string {
  return c.wire.closed ? "stale handle" : "sent";
}
const first: Open = { state: "open", wire: { closed: false } };
const second = first;
closeHandle(first);
console.log(send(second));

type NonEmpty = readonly [string, ...string[]];
function hasFirst(items: string[]): items is [string, ...string[]] {
  return items.length > 0;
}
function checked(items: string[]): NonEmpty {
  if (!hasFirst(items)) throw Error("missing items");
  return items;
}
const raw = ["one"];
const view = checked(raw);
raw.pop();
const firstItem: string = view[0];
console.log("checked first item", typeof firstItem);

function takeId(id: string, sequence: number) {}
// @ts-expect-error A raw string ID must be rejected.
takeId("raw", "wrong sequence type");
takeId("raw", 1);
TS
  "$compiler" --strict --noUncheckedIndexedAccess --target ES2022 --outDir out limits.ts
  node out/limits.js
)
```

</details>

<details>
<summary>Reproduce the evaluation results without a model call</summary>

The first filter completes with zero queries. The behavioral CLI rejects its filter with exit 2.

```sh
(
  out=$(mktemp -d)
  trap 'rm -rf -- "$out"' EXIT
  python3 evals/triggering/run_triggering.py --only core-tenets --runs-per-query 1 --out "$out"
)
python3 evals/behavioral/run_behavioral.py --lang core-tenets --runs 1
```

Replay one tool event at a time through the repository detector.

```sh
python3 - <<'PY'
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, "evals/triggering")
import run_triggering as routing

spec = json.loads(Path("evals/triggering/queries.json").read_text())
patterns = {f"vibe-types:{s}": s for s in spec["skills"]}
popen = subprocess.Popen

def replay(name, arguments, tracked, cwd):
    event = {"type": "stream_event", "event": {"type": "content_block_start",
             "content_block": {"type": "tool_use", "name": name, "input": arguments}}}
    stop = {"type": "stream_event", "event": {"type": "content_block_stop"}}
    stream = "\n".join(map(json.dumps, (event, stop)))
    def fake_cli(command, **kwargs):
        return popen([sys.executable, "-c", "import sys; print(sys.argv[1])", stream], **kwargs)
    with patch.object(routing.subprocess, "Popen", side_effect=fake_cli):
        return routing.detect_fired("fixture", tracked, cwd, 5, None)

with TemporaryDirectory() as tmp:
    cwd = Path(tmp)
    core = {"skill": "vibe-types:core-tenets"}
    control = {"skill": "vibe-types:rust"}
    path = {"file_path": "/tmp/cache/vibe-types/1.9.0/skills/core-tenets/SKILL.md"}
    extended = {**patterns, core["skill"]: "core-tenets"}
    for name, args, tracked, expected in [
        ("Skill", control, patterns, "rust"),
        ("Skill", core, patterns, "none"),
        ("Skill", core, extended, "core-tenets"),
        ("Read", path, extended, "none"),
    ]:
        actual = replay(name, args, tracked, cwd)
        print(name, next(iter(args.values())), "=>", actual)
        assert actual == expected
PY
```

Inspect the Claude baseline menu on a machine with a personal skill of the same name. This initialization request lists commands without sending a user prompt.

```sh
python3 - <<'PY'
import json
import subprocess
from tempfile import TemporaryDirectory
settings = json.dumps({"enabledPlugins": {"vibe-types@vibe-types-marketplace": False}})
initialize = {"type": "control_request", "request_id": "menu", "request": {"subtype": "initialize"}}
with TemporaryDirectory() as project:
    args = ["claude", "-p", "--no-session-persistence", "--settings", settings,
            "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
    proc = subprocess.run(args, cwd=project, input=json.dumps(initialize) + "\n",
                          text=True, capture_output=True, timeout=30, check=True)
    for line in proc.stdout.splitlines():
        event = json.loads(line)
        if event.get("type") == "control_response":
            commands = {c["name"] for c in event["response"]["response"]["commands"]}
            print("Personal name:", "core-tenets" in commands)
            print("Marketplace name:", "vibe-types:core-tenets" in commands)
PY
```

</details>
