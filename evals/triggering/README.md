# Layer 1 — Triggering eval

The routing evaluation measures which of the six portable skills Claude selects first. The menu contains the five language guides and `core-tenets`. Queries can also expect `none` when the task needs none of these skills.

The report gives the expected and observed labels, the count for each result, and a confusion matrix. Repeated trials show how often the choice varies. The most frequent result is the verdict for each query.

## Running it

From the repo root:

```bash
# Quick smoke (a few queries, 1 run) — sanity check the pipeline:
python3 evals/triggering/run_triggering.py --only rust,none --limit 4 --runs-per-query 1 --verbose

# The first six queries cover four core design cases, a Rust task, and an unrelated request.
python3 evals/triggering/run_triggering.py --mode candidate --isolate --limit 6 --runs-per-query 3

# Full sweep of the installed skills (three runs per query):
make eval-triggering
# or directly, pinning the model to the one you actually run:
python3 evals/triggering/run_triggering.py --runs-per-query 3 --model claude-opus-4-8 --verbose
```

Outputs land in `evals/triggering/reports/<timestamp>/` as `report.md`
(human-readable: headline metrics, confusion matrix, failure list) and
`report.json` (machine-readable, including per-run distributions).

### Useful flags

| flag | purpose |
|---|---|
| `--mode installed` | (default) test the **real** installed `vibe-types:<skill>` skills |
| `--mode candidate` | inject temp skills carrying candidate descriptions (optimizer) |
| `--descriptions f.json` | `{skill: "candidate description"}` to score in candidate mode |
| `--model <id>` | model for `claude -p`; use the one you actually run for fidelity |
| `--runs-per-query N` | runs per query (default 3) — higher N, tighter trigger-rate |
| `--only rust,none` | restrict to certain expected labels |
| `--limit N` | cap query count (smoke tests) |
| `--workers N` | parallel `claude -p` processes (default 8) |

## How it works

Installed mode reads the enabled marketplace plugin path from `claude plugin list --json`. A `Skill` call must use the exact marketplace name. A `Read` must resolve to the installed entry file. An installed plugin that lacks a requested skill produces an error. Use candidate mode to evaluate a newer checkout.

Candidate mode creates uniquely named project skills from the checkout descriptions. With `--isolate`, Claude loads project settings, disables the installed marketplace plugin, and skips personal memory. This leaves the six candidates competing in the same project.

The detector reads the complete tool arguments before matching. It also accepts a successful text-only response as `none`. A process error, timeout, incomplete stream, or empty query selection ends the evaluation with an error. Set `VT_DEBUG_RAW` to an existing directory to save the raw streams.

## Query set

Each entry in `queries.json` has a unique ID, a prompt, and one expected label. A language implementation prompt needs a target-language cue. A design question can apply across languages even when it names the producer and consumer languages. The core cases also include a Rust implementation control and an unrelated editing request. Run `make verify-core-evals` for the detector regression tests and dispatcher fixtures.

## Optimizing a description with GEPA (`optimize.py`)

`optimize.py` drives the **real `gepa` library** (`optimize_anything`) — it does
the reflection, mutation, Pareto search, and held-out selection. We supply only
the one project-specific piece GEPA requires: an `evaluator` that scores a
candidate description by running `claude -p` triggering in `candidate + isolate`
mode and returns `(score, side_info)` (the ASI GEPA reflects on). `dataset` =
train queries, `valset` = held-out queries, so GEPA selects wording that
*generalizes*. (GEPA's built-in `gskill` harness evaluates skills on *task
correctness*, not triggering, so there's nothing to reuse for L1 — but it's the
reference to build on for the Layer-2 behavioral eval.)

**API key — where to put it.** GEPA proposes rewrites with an OpenAI model via
LiteLLM, which reads `OPENAI_API_KEY`. Create `evals/triggering/.env`
(gitignored; `optimize.py` auto-loads it):

```
OPENAI_API_KEY=sk-...
```

Only *reflection* uses OpenAI; the task side (running candidates) stays on your
authenticated `claude -p`.

**Run** (gepa + litellm are pulled ephemerally by uv):

```bash
make optimize SKILL=typescript            # or: BUDGET=80 to widen the search
# equivalently:
uv run --no-project --with gepa --with litellm \
  python evals/triggering/optimize.py --skill typescript \
  --reflection-model openai/gpt-5 --max-metric-calls 60
```

Set `--reflection-model` to a model your key can access. The report shows the
seed vs. best description, GEPA's held-out score, and a `--descriptions` command
to re-verify the winner at `runs=3` before you paste it into `SKILL.md`.

## Caveats

- **Under-triggering is real.** The model only consults a skill for tasks it
  can't trivially handle; clear-but-simple queries may fire nothing even with a
  perfect description. Mitigate with substantive queries and multiple runs;
  interpret rates, not single shots.
- **Other global skills compete.** Under the default config the live menu
  includes all your installed skills, so a query can fire a *non*-vibe skill
  (counted as `none` here). That's realistic, but means a low score can reflect
  competition rather than a bad description.
- **Cost.** Triggering queries are detected early and killed (fast). `none` /
  under-triggering queries run a full turn before we can be sure nothing fired,
  so they dominate runtime and token cost. A full sweep starts one `claude -p` call per query per run.
