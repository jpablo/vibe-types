# Layer 2 — Behavior with and without a skill

The runner gives a model the same task with and without the selected skill. The scorer checks compiler diagnostics and runs behavior probes on each implementation.

## How a task is scored

Each task fixes a small **public API** (type/function names + signatures) but
leaves the *representation* to the model. We then compile the model's solution
against fixed probes (reusing the pinned per-language checkers from
`verify-markdown-snippets`; TypeScript/Python need `make setup` once, Scala
needs `scala-cli` and JDK 21, Lean needs `elan`/`lake`):

- **positive probes** — legitimate use that MUST compile. A solution that fails
  these is broken, not safe.
- **negative / adversarial probes** — illegal use that MUST FAIL to compile *if
  the invariant is encoded in the types*. The fraction correctly rejected is the
  **invariant-enforcement rate** — the headline metric.

All four Rust tasks execute their valid callers on the pinned `wasm32-unknown-unknown` target. Node runs each probe without host imports and with a five-second timeout. The probes check index and division results, both builder fields, and repeated sends. Six invalid calls exercise the connection states. Each invalid caller must produce an allowed compiler diagnostic on the stated line. `make verify-rust-evals` checks the fixtures and regressions.

Python value checks run in a disposable CPython 3.14 container with a read-only
root, process and memory limits, and networking disabled. Start Docker or
Podman before running `make verify-python-evals` or `make release-check`.
The first run pulls the digest-pinned Python image. Set `VT_CONTAINER_ENGINE`
to select a running engine. Installing or using the skills requires no container.

TypeScript uses the pinned compiler to check a separate consumer module. Each negative probe specifies the allowed compiler codes at the invalid call. Node 22 runs the positive probes in a disposable container with the reference dependencies mounted read-only. The first run pulls the pinned Node image. `make verify-typescript-evals` checks all four good fixtures under the guide flags as well as the scoring flags, scores their bad fixtures, and runs the regression tests and executable guide examples. Missing indices and zero divisors use `undefined`. Indices start at zero. Division with any other divisor follows JavaScript number semantics.

The Python tasks exercise true division, list indexing including negative indices,
request fields, connection states, parsing caller-owned input, and async task
cleanup. The index and division value probes use Python’s `None` convention for a missing number. The division contract requires `float | None` for finite quotients, zero divisors, and overflow. Inputs include two large integers whose quotient fits in a float. The async probes check both worker failure and caller cancellation. Each good fixture must score 1.0 and each bad fixture must score 0.0.
A tool failure stops the check. The same make target runs regressions for the
audit counterexamples and executes the published examples marked `python,run`.

The probe unit, per language:

- **rust** — `mod sol { <solution> } use sol::*; fn main() { <probe> }`; module
  privacy applies, the probe sees only `pub` items.
- **typescript** — the solution becomes its own module file and the probe a
  second file starting `import * as sol from "./<solution>"`; the export
  boundary plays the role of `pub`, and probes reference the API as
  `sol.<name>`. Scored under vanilla `--strict`: the doc-checker's
  `--noUncheckedIndexedAccess` / `--exactOptionalPropertyTypes` are dropped
  because they'd do part of the skill's job inside the harness — under them the
  naive `items[index]` solution *fails to compile* (scored "broken") instead of
  compiling unsafely (scored "unenforced"), and compile-but-unsafe vs
  rejects-misuse is exactly the contrast L2 measures.
- **python** — Pyright checks `solution.py` and a separate consumer that imports
  it as `sol`. Basic mode allows unannotated candidates to reach the probes.
  Each negative probe names the Pyright rule and the consumer line that must
  fail. The default is the last line of the probe.
- **scala3** — The implementation lives in `object sol`. A separate Scala source file imports its public API. Each negative probe requires an allowed compiler code on the specified caller line. Positive probes run on a digest-pinned JRE 21 in Docker or Podman with the classpath mounted read-only. A successful value probe must reach the last assertion and return normally.

  The Scala index and division probes check the standard `Option[Int]` interface. Their prompts leave the return type open. Indexing starts at zero, with `None` for missing indices. Division returns `None` for zero and uses JVM `Int` division otherwise, including `Int.MinValue / -1 == Int.MinValue`. The other probes check the built request fields and the allowed connection transitions. Run `make verify-scala-evals` for all four fixture pairs, regression tests, and executable guide examples.
- **lean** — a separate client imports the compiled solution. `#guard` checks exact values during elaboration. Each negative probe requires the expected diagnostic at the rejected client call. Run `make verify-lean-evals` for all four fixture pairs and the executable examples.

`score.py <task> --validate` requires a full pass for the good reference and zero for the bad reference. Both core references must also pass the positive control.

Lean defines integer division by zero as zero. The division task accepts `Option Int` and `Except ε Int` for any error type. The caller checks five signed or zero-numerator quotients and two zero divisors. It reads `some` and `.ok` as success, and `none` and `.error` as failure. A separate caller tries addition on the original result. Only a missing `HAdd` instance at that call counts as a correct rejection.

A task can set `probe_prelude_file` to share caller definitions across its probes. A probe’s `line` counts from the first line of its own code.

## Core tenets dispatcher

The dispatcher tests the standalone skill. Python supplies the executable interface. The skill selection and implementation language are separate task fields. Both conditions receive the same public API and device contract. Only the skill condition receives `core-tenets`. The Claude runner uses a temporary project, enables only project settings, disables the installed plugin, and skips personal memory. The OpenAI-compatible runner adds the selected skill body only to the skill condition.

A positive control checks acceptance and definite refusal. Five executable cases check a lost reply and redelivery after restart, overlapping deliveries, worker cleanup and error collection, cancellation of shutdown, and a display-only label. The fake device counts starts. The close callback observes which workers have finished cleanup. Labels enter and leave as ordinary strings. Each reference solution must pass the control. The good solution must pass all five cases, and the bad solution must fail each one.

`make eval-behavioral SKILL=core-tenets TASK=dispatcher RUNS=3` runs the dispatcher with and without the skill.

## Core tenets wire format

The wire-format task exercises tenet 14. A current reader consumes frozen v1 JSON messages. An independent v1 reader reads current output, including identifiers above the exact integer range of binary64. A v1 relay must preserve unfamiliar kinds and nested fields. The current reader must distinguish an absent priority from an invalid value. The positive control checks an ordinary message before the scorer grades the four compatibility cases.

`make verify-core-evals` checks both core fixture pairs, routing, and regressions. For a model comparison, run `make eval-behavioral SKILL=core-tenets TASK=wire-format RUNS=3`. Omit `TASK` to run both core tasks.

## Two design rules (learned the hard way)

1. **Invariants must live on the public surface**, or probes become
   solution-dependent. Type confusion (newtypes), typestate transitions, and
   totality (does the return type force handling the empty case?) are
   probe-able with solution-agnostic names. "Illegal states unrepresentable"
   (enum vs wide-struct) is *internal* once fields are private — externally
   indistinguishable — so it's a poor L2 probe.
2. **Prompts must be NEUTRAL** — state the domain, never the type-level
   solution. A prescriptive prompt ("make `build()` before `url()` a compile
   error") is aced by baseline Opus and measures nothing; the prompt did the
   skill's job. State only "url is required, method is optional" and let the
   probe detect whether the skill disposed Claude toward typestate.

## The eval (with-skill vs baseline)

`run_behavioral.py` evaluates each task with its selected skill and with a baseline in a separate temporary project. It scores the public behavior of each captured solution and reports the difference where both conditions have usable solutions.

```bash
python3 evals/behavioral/score.py tasks/rust/typestate-builder.json --validate   # no spend
python3 evals/behavioral/score.py tasks/lean/typestate-builder.json --validate
make eval-behavioral RUNS=3                       # all langs (your configured model)
make eval-behavioral SKILL=typescript RUNS=3      # one language skill
make eval-behavioral TASK=typestate-builder SKILL=rust RUNS=1
```

## Backends: Claude agent vs vLLM / any OpenAI-compatible model

L2 is backend-pluggable, so you can measure (and later optimize) skills for **any
model**, including smaller ones served by vLLM:

- **`claude` (default)** — `claude -p` agent. The skill is injected as real files
  under `.claude/skills/`, so the agent reads `SKILL.md` and navigates the
  catalog/usecases on demand (full progressive disclosure).
- **`openai`** — one chat completion against any OpenAI-compatible endpoint (vLLM,
  OpenAI, etc.) via LiteLLM. There's no agentic skill-loading, so the WITH
  condition **inlines the selected skill’s `SKILL.md` body** into the system
  prompt — the closest faithful equivalent (the model can't open the catalog
  files).

```bash
# vLLM (OpenAI-compatible server):
make eval-behavioral BACKEND=openai MODEL=openai/Qwen2.5-Coder-7B-Instruct \
     API_BASE=http://your-vllm-host:8000/v1 RUNS=3
# (vLLM ignores the key; set VT_API_KEY if your gateway needs one.)

# A hosted OpenAI model (api-base defaults to OpenAI; key from .env / $OPENAI_API_KEY):
make eval-behavioral BACKEND=openai MODEL=gpt-4o-mini RUNS=3
```

Set the model with `MODEL=`/`$VT_MODEL`, the endpoint with `API_BASE=`/`$VT_API_BASE`,
and the key with `$VT_API_KEY` (or `$OPENAI_API_KEY`). **L1 triggering is
Claude-only** — autonomous skill-loading is a Claude Code mechanism a raw chat
model has no equivalent for; only L2 is backend-pluggable.

## Honest caveat

Opus 4.8 is a strong baseline — on simple tasks it often writes the type-safe
version unprompted (e.g. it returned `Option` for `safe_div` even under a
prescriptive prompt). So uplift is task-dependent and may be subtle; the value
of these skills is likely consistency and reach on harder/less-obvious problems,
not a dramatic delta on toy tasks. The harness measures whatever the truth is.

Smaller models flip this. gpt-4o-mini (openai backend) wrote a runtime-checked
builder both with and without the skill — 0% → 0% on typestate — so the reward
is **not saturated** for weaker models. That's exactly where optimizing the
skill *body* has a gradient to climb, which is the motivation for running this
against vLLM-served models.

## Where this is going

This is the reward GEPA optimizes next: the same `evaluate → (score, ASI)` shape
as L1, but the ASI is the compiler errors from the adversarial probes + a diff
vs. the reference — a far richer gradient than triggering. GEPA's built-in
`gskill` harness (install skill → run `claude -p task` → check a correctness
harness) is the structural reference; we swap its correctness check for this
compiler-oracle. The candidate to optimize is the skill *body* (tenets, the
relevant `usecases/` / `catalog/` entries), not just the description.

## Layout

```
behavioral/
├── score.py            # compiler-oracle scorer, all five languages (+ --validate self-test)
├── run_behavioral.py   # with-skill vs baseline rollouts
└── tasks/{core-tenets,rust,typescript,python,scala3,lean}/
    ├── <task>.json     # prompt, probes, and reference paths
    ├── probes/         # longer executable probes for tasks that need them
    └── fixtures/       # reference good/bad solutions (docs + scorer self-test)
```
