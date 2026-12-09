# TypeScript skill audit

Audited on December 9, 2026, at release 1.6.0, commit `af5ebfb`. The TypeScript skill is version 0.2.1. This review covers the installed skill, both indexes, 35 catalog pages, 17 use-case pages, the snippet verifier, and all four behavioral evaluations. The earlier catalog review records the fixes made in July. [Audited revision](https://github.com/jpablo/vibe-types/commit/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c) · [July catalog review](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/typescript-catalog-review.md)

**Fix the verifier and all four evaluations first.** Each evaluation awarded full credit to a module that broke its public contract. The verifier also accepted a real guide example after I removed the error it was meant to demonstrate.

## Checks run

| Check | Observed result |
|---|---|
| Guide compiler | `make verify-typescript` passed all 54 files, including the two overview pages. Of 1,272 TypeScript blocks, 1,179 compiled, 76 produced an expected failure, and 17 were marked `ignore`. The reference project uses TypeScript 5.7.2 with `--strict`, `--noUncheckedIndexedAccess`, and `--exactOptionalPropertyTypes`. |
| Shared checks | `make check` passed the tenet checks and all 71 verifier and extractor tests. |
| Behavioral fixtures | All four supplied good fixtures scored 1.0 and all four supplied bad fixtures scored 0.0. The additional modules below also scored 1.0. |
| Portable install | The pinned `skills@1.10.1` CLI installed `typescript` from this checkout into a clean project for Codex and OpenCode. All 58 files in the installed skill matched the source byte for byte. |
| Independent skill trial | An agent used the skill to parse and format queued and completed jobs from `unknown`. Seven invalid uses produced compiler errors. All eight Node tests passed, including 400 generated step lists and a check that changing the caller’s array leaves the parsed job intact. Adding a third variant made the formatter fail at its `never` check with TS2322. |

The behavioral results come from the repository’s deterministic scorer. The independent trial covers one task. I inspected the eight TypeScript-positive triggering prompts. They include a Zod type-derivation request. Add a pair that tests the skill description’s boundary. One prompt should ask how to type the result of parsing unknown JSON. The other should ask why a particular string fails a runtime validation rule. Measuring selection frequency requires a model run. [Triggering cases](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/evals/triggering/queries.json#L42) · [Skill description](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/SKILL.md#L3)

## Snippet verifier

1. **A diagnostic anywhere in a negative block satisfies the default check.** In T07, remove `debug: true` from the `satisfies Config` object. The intended excess-property error TS2353 disappears. The block still passes because the two `const config` declarations produce TS2451. T49 also puts two `retry` implementations in one block. In the 76 expected-failure blocks, 13 of 102 marked lines had no diagnostic on that exact line. Some are explanatory comments beside the correct statement. Define a marker convention for those comments, check the diagnosed expression and code, and flag unexpected diagnostics. [TypeScript verifier branch](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L230) · [T07 example](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T07-structural-typing.md#L620) · [T49 example](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T49-associated-types.md#L449)
2. **A stale suppression can count as the expected error.** A `ts,compile_fail` block containing only an unused `@ts-expect-error` and a valid assignment passes on TS2578. The same block without `compile_fail` correctly fails. A fence asking for TS2345 passes on TS2322, and the extractor drops an inline `// error[TS2322]` marker. Recognize `TS` codes and reject unused suppressions in negative examples. For code-specific suppression tests, recheck the relevant statement with the directive removed. The optional `MATCH=1` path uses a model to compare comments with errors. [Marker parser](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/verify-markdown-snippets/scripts/extract_snippets.py#L61) · [Default classification](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/verify-markdown-snippets/scripts/verify_markdown.py#L230)
3. **A failed compiler can count as a successful run.** An injected `tsc` exit code of 2 with empty output produced `ok=True, ran=True` for an invalid assignment. The real compiler rejected that assignment with TS2322. Treat every nonzero exit without a parsed snippet error as a tool failure. Test both empty output and failures with diagnostic text. [Compiler exit handling](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/verify-markdown-snippets/scripts/verify_typescript.py#L142)

## Behavioral evaluations

Each current task has one positive compile probe and one negative compile probe. The scorer correctly compiles a separate caller against the exported module. For TypeScript, it accepts any diagnostic on the negative probe and does not execute the positive probe. [Compiler settings and separate caller](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/evals/behavioral/score.py#L129) · [Scoring](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/evals/behavioral/score.py#L260)

| Task | Broken module that earned 1.0 | Regression check to add |
|---|---|---|
| `safe-index` | `get` always returns `undefined`. A second module declaring `get(...): void` also earns 1.0. Arithmetic on `void` gives TS2365. | Read a known element, narrow the result, and use its numeric value. Check an empty array and an index equal to its length. Specify negative indices since the fixture rejects them and the suggested `.at(-1)` reads the last element. |
| `total-safe-div` | `safeDiv` always returns `undefined` even for `10 / 2`. A `void` implementation also earns 1.0 on TS2365. | Execute nonzero divisions, including a fraction, and check the zero-divisor outcome. Define the accepted error representation and the policy for nonfinite inputs before adding those cases. |
| `typestate-builder` | The builder discards both inputs and always returns `{ url: "discarded" }`. | Build two distinct URLs. Check the result with a method set and with the method omitted. Keep the compile failure for `build()` before `url()`. |
| `conn-protocol` | A listening connection exposes `send()`. The illegal call `closedConn().listen().send("early")` compiles. | Test forbidden operations in each state, including `accept` while closed and `send` while listening. Test the valid path and repeated sends on the established connection. |

**The builder’s good fixture fails the guide compiler.** It always includes a `method` property of type `string | undefined`, despite declaring `method?: string`. The guide reports TS2375 at line 21. Omit the property when no method was set. Keep the deliberate vanilla `--strict` comparison for unsafe indexing, and check that every good fixture also works with the documented flags. Require good = 1.0 and bad = 0.0 in fixture validation. The TypeScript validator currently requires only a positive score gap and a usable good fixture. [Builder fixture](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/evals/behavioral/tasks/typescript/fixtures/typestate-builder.good.ts#L18) · [Fixture validation](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/evals/behavioral/score.py#L346) · [Optional property semantics](https://www.typescriptlang.org/tsconfig/exactOptionalPropertyTypes.html)

## Guide corrections

| Priority and topic | Reproduced behavior | Correction |
|---|---|---|
| High · Non-empty arrays and readonly views | UC01 returns its input as `[T, ...T[]]`. Emptying the original array makes `first` return `undefined` from a value typed as `number`. Passing `new Array<number>(1)` has the same result without any mutation. In UC06, a function taking a mutable object also changed a nested number through a `DeepReadonly` view. | Check for a present first element. Return an owned readonly tuple when the guarantee must survive mutation. Show the difference between a readonly view and a snapshot. [UC01](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC01-invalid-states.md#L196) · [UC06](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC06-immutability.md#L164) · [TypeScript readonly properties](https://www.typescriptlang.org/docs/handbook/2/objects.html#readonly-properties) |
| High · External input and JSON | UC19 accepts a structurally valid `User` containing an invalid email and UUID at compile time. The schema rejects it. Its “string on the wire” date also accepts `null` as the Unix epoch. UC21 declares a JSON date to be `Date`. A local response containing an ISO string makes `joinedAt.getTime()` compile and then throw `TypeError`. The generic `fetchWithTimeout<T>` likewise trusts JSON for any caller-selected `T`. | Read external data as `unknown`. Validate wire types, convert dates, and use a parsed brand when the API requires proof of validation. UC19 already has a branded example that can be linked from the first pattern. Pass a decoder into the generic fetch helper. [UC19 schema](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC19-serialization.md#L27) · [Parsed brand](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC19-serialization.md#L360) · [UC21 profile](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC21-concurrency.md#L69) · [Generic fetch](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC21-concurrency.md#L210) |
| High · Errors and exhaustiveness | Strict `tsc` accepts a discarded `Promise`, an async function assigned to `() => void`, and a discarded error `Result`. Removing `case "deleted"` from UC19’s switch also compiles. In UC21, rejecting the stub fetch with `TypeError("offline")` produces a `TaskEither` error whose `tag` is `undefined`. The code casts the caught value to its declared error union. | Scope the guarantee to code that inspects the result. Use an explicit `never` check for a closed union. Show typed linting for floating promises and convert caught `unknown` into actual tagged errors. [UC08](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC08-error-handling.md#L5) · [UC19 switch](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC19-serialization.md#L519) · [UC21 error mapper](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC21-concurrency.md#L130) · [Exhaustiveness pattern](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC03-exhaustiveness.md#L19) · [Floating-promise rule](https://typescript-eslint.io/rules/no-floating-promises/) |
| High · Resource lifetime | UC13 lets `query(oldHandle, ...)` compile and run after `close(oldHandle)`. Returning a `using` session from its block also compiles. Its next query throws “Session already closed.” Following the advice to hide `[Symbol.dispose]` from the factory return type makes `using` fail with TS2850. | Explain which operations the current handle exposes and when cleanup occurs. Put the disposable in the owner’s scope. Guard an escaped handle at runtime when use after close matters. The catalog already shows the stale-reference case. [UC13 transitions](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC13-state-machines.md#L51) · [UC13 teardown advice](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC13-state-machines.md#L373) · [T57 stale handles](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T57-typestate.md#L273) · [TypeScript resource management](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-2.html) |
| Medium · Wire type derivation | UC19’s `Serialized<T>` rejects the wire string for an optional `Date`, a `Date \| null` field, and an element of `Date[]`. All three give TS2322. `T[K] extends Date` does not distribute over the union, and the array branch recurses on `Date` as an object. | Put the conditional on a bare type parameter. Handle supported scalars before arrays and objects. Test optional fields, nullable fields and arrays against the actual encoder and decoder. [Published mapping](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC19-serialization.md#L125) · [Distributive conditional types](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html#distributive-conditional-types) |
| Medium · Equality and narrowing | UC15’s own `userId === orderId` gives TS2367 after removing the example’s double assertion. Its `deepEq({x: undefined}, {y: undefined})` returns `true`. In T14, a value with `bark() {}` and `meow: 0` satisfies `Dog`, passes `"meow" in animal`, and throws when `speak` calls `meow()`. | Show direct branded comparison. For plain records, check that the second object owns each key before comparing values. For the guard, test a callable member or use a validated discriminant. [UC15 comparison](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC15-equality.md#L51) · [UC15 equality helper](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC15-equality.md#L209) · [T14 guard](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T14-type-narrowing.md#L63) |
| Medium · Literal inference and generics | T32 says `Object.freeze` needs `as const` for literal precision. In 5.7.2, `Object.freeze({status: "queued"}).status` already satisfies `"queued"`. The T59 summary shows `<T>() => T` for an existential. A function returning a fixed string cannot implement that signature because the caller chooses `T`. | Show inference for both a fresh literal and an already-widened variable. For T59, use the working `withMeasurable` signature from the same page. Its callback is generic in the hidden type. [T32](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T32-immutability-markers.md#L84) · [T59 implementation](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T59-existential-types.md#L28) · [Skill index](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/SKILL.md#L120) |

## Missing examples and release checks

1. **Add one complete boundary example.** Start with `unknown` job data, return field-specific errors, and store an owned non-empty list for the queued state. Test a caller mutation and a missing ID. Add a new variant and show that the actual formatter fails at the `never` check. The independent trial showed that these requirements work together with the pinned compiler.
2. **Add a failure and cleanup example with two tasks.** Use a controllable promise to make one task fail while its sibling is still running. In the local test, `Promise.all` rejected before the sibling finished. Demonstrate how the owner signals cancellation and waits for both tasks to settle, including a sibling that is slow to stop. [Concurrency guide](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/usecases/UC21-concurrency.md#L318)
3. **Make installed navigation testable.** The entry file and README each point directly to 34 of 35 catalog pages and all 17 use cases. T05 is a shipped explanation of an unsupported feature and is reachable indirectly from the README. Link it with that label. The catalog overview has no working local page links. The README’s number column differs from the stable file ID on 27 catalog rows and seven use-case rows. For example, use-case row 11 points to UC13. Index by stable ID and add local links from the overview. [T05 scope](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/T05-type-classes.md) · [README index](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/README.md#L39) · [Catalog overview](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/plugin/skills/typescript/catalog/00-overview.md#L21)
4. **Add TypeScript to the release gate.** The current release target verifies the Python and Rust guides and their evals. Portable installation checks run for TypeScript, but the full navigation check runs only for Python and Rust. Add the TypeScript verifier, fixture and counterexample checks, and installed navigation. Run selected executable examples with Node. A compile-only pass cannot detect a wrong quotient, an invalid date, or a stale handle. [Release target](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/Makefile#L108) · [Installed navigation check](https://github.com/jpablo/vibe-types/blob/af5ebfb03b3ef2d7bca3198c6b12a0e3a5f3639c/scripts/check_release.py#L83)

## Reproduce the checks

Run these commands from the repository root at the audited revision with the reference project dependencies installed.

```sh
make check
make verify-typescript
for task in evals/behavioral/tasks/typescript/*.json; do
  python3 evals/behavioral/score.py "$task" --validate || exit 1
done
```

### Verifier failure cases

This uses the same extractor and classification function as the Markdown CLI. It prints the expected markers, the final status, and the actual diagnostic line and code.

```sh
PYTHONPATH=plugin/skills/verify-markdown-snippets/scripts python3 - <<'PY'
import subprocess
from unittest.mock import patch
from extract_snippets import extract
from verify_markdown import verify_all
import verify_typescript as ts

cases = [
    ("ts,compile_fail", "const x: number = 1; // error: reject this line\nconst y: string = 42;"),
    ("ts,compile_fail", "// @ts-expect-error\nconst x: number = 1;"),
    ("ts", "const x: number = 1; // error[TS2322]: reject"),
    ("ts,compile_fail,TS2345", "const x: string = 42;"),
]
for info, code in cases:
    fence = "```"
    snippet, = extract(f"{fence}{info}\n{code}\n{fence}")
    result, = verify_all([snippet])
    print(snippet["expected_errors"], result["status"],
          [(e["line"], e["rule"]) for e in result["tsc"]["errors"]])

with patch.object(ts.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, "", "")):
    result = ts.run_tsc("const x: number = 'wrong';")
    print(result["exit_code"], result["ran"], result["ok"])  # 2 True True
PY
```

### Four full-credit counterexamples

```sh
PYTHONPATH=evals/behavioral python3 - <<'PY'
from pathlib import Path
import score
from verify_typescript import run_tsc

tasks = Path("evals/behavioral/tasks/typescript")
for path in sorted(tasks.glob("*.json")):
    task = score.load_task(path)
    good = score.read_ref(task, "good")
    if path.stem in ("safe-index", "total-safe-div"):
        signature = good.split("export function ")[1].split(": number | undefined {")[0]
        variants = [f"export function {signature}: number | undefined {{ return undefined; }}",
                    f"export function {signature}: void {{}}"]
    elif path.stem == "typestate-builder":
        print("documented builder flags", [e["rule"] for e in run_tsc(good)["errors"]])
        variants = [good.replace("build: () => ({ url, method })",
                                 'build: () => ({ url: "discarded" })')]
    else:
        early = good.replace("export interface ListeningConn {",
                             "export interface ListeningConn {\n  send(data: string): EstablishedConn;")
        early = early.replace("({ accept: () => established() })",
                              "({ accept: () => established(), send: (_data: string) => established() })")
        print("early send compiles", score.compile_unit_ts(early, 'sol.closedConn().listen().send("x");')[0])
        variants = [early]
    for source in variants:
        assert source != good
        negative = next(p for p in task["probes"] if p["kind"] == "neg")
        _, errors = score.compile_unit_ts(source, negative["code"])
        print(path.stem, score.score_solution(task, source)["score"], [e["rule"] for e in errors])
PY
```

### Compile and execute guide examples

The following script extracts the published definitions and uses the reference compiler flags. The runtime examples use local inputs and a stub for the network response.

```sh
PYTHONPATH=plugin/skills/verify-markdown-snippets/scripts python3 - <<'PY'
from pathlib import Path
import subprocess
from extract_snippets import extract
from verify_typescript import TS_PROJECT, run_tsc

def block(page, text):
    path, = Path("plugin/skills/typescript").glob(f"*/{page}-*.md")
    return next(s["source"] for s in extract(path.read_text()) if text in s["source"])

def check(label, source, run=False):
    result = run_tsc(source)
    assert result["ran"], result
    print(label, [e["rule"] for e in result["errors"]], flush=True)
    if run and result["ok"]:
        node = """
          const ts = require("typescript");
          const source = require("node:fs").readFileSync(0, "utf8");
          const options = { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS };
          const js = ts.transpileModule(source, { compilerOptions: options }).outputText;
          new Function("require", "exports", js)(require, {});
        """
        subprocess.run(["node", "-e", node], cwd=TS_PROJECT, input=source, text=True, check=True)

arrays = block("UC01", "function parseNonEmpty<T>").split("const items =")[0]
check("non-empty", arrays + """
const a = [42]; const saved = parseNonEmpty(a);
if (saved) { a.pop(); const n: number = first(saved); console.log(n); }
const holes = parseNonEmpty(new Array<number>(1));
if (holes) { const n: number = first(holes); console.log(n); }
""", run=True)  # undefined twice

equality = block("UC15", "function deepEq(").split("deepEq({")[0]
check("record keys", equality + "console.log(deepEq({x: undefined}, {y: undefined}));", run=True)
brands = block("UC15", "function toOrderId").split("// Function that expects")[0]
check("brand comparison", brands + "userId === orderId;")  # TS2367

shape = block("UC19", "const UserSchema = z.object({").split("const raw: unknown =")[0]
check("schema", shape + """
const u: User = {id:"bad", email:"bad", role:"admin", createdAt:new Date(0), profile:{displayName:""}};
console.log(UserSchema.safeParse(u).success, UserSchema.shape.createdAt.parse(null).toISOString());
""", run=True)  # false, then the Unix epoch

mapping = block("UC19", "type Serialized<T> =").split("type DomainEvent =")[0]
check("wire dates", mapping + """
const a: Serialized<{d?: Date}> = {d: "2024-01-01"};
const b: Serialized<{ds: Date[]}> = {ds: ["2024-01-01"]};
const c: Serialized<{d: Date | null}> = {d: "2024-01-01"};
""")  # three TS2322 errors

switch = block("UC19", "// Switch is exhaustive")
check("missing case", "\n".join(line for line in switch.splitlines() if 'case "deleted"' not in line))
session = block("UC13", "class DbSession implements Disposable").split("// The session is automatically")[0]
check("hidden dispose", session + 'declare function openView(): Pick<DbSession, "query">; { using s = openView(); }')
check("escaped session", session + '''
function leak() { using s = openSession("local"); return s; }
try { leak().query("after release"); } catch (e) { console.log(e instanceof Error && e.message); }
''', run=True)  # Session already closed

profile = block("UC21", "async function fetchUserProfile").split("// Derive the resolved type")[0]
profile = profile[profile.index("async function fetchUserProfile"):]
stub = '''const fetch = async (_url: string) => ({
  json: async () => JSON.parse('{"id":"42","joinedAt":"2024-01-01T00:00:00Z"}')
});'''
check("JSON date", stub + profile + '''
fetchUserProfile("42").then(p => p.joinedAt.getTime()).catch(e => console.log(e instanceof TypeError));
''', run=True)  # true

guard = block("T14", "function isCat(animal").split("// User-defined type guard")[1].split("// Assertion function")[0]
check("open object shape", guard + '''
const dog = { bark() {}, meow: 0 };
try { speak(dog); } catch (e) { console.log(e instanceof TypeError); }
''', run=True)  # true
check("literal inference", 'const fresh = Object.freeze({status:"queued"}); const tag: "queued" = fresh.status;')
PY
```
