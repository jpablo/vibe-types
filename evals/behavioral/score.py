#!/usr/bin/env python3
"""Layer-2 scorer — the compiler-as-oracle reward for a solution in any of the
five skill languages (rust, typescript, python, scala3, lean).

A task fixes a public API (names + signatures) but leaves the *representation*
to the model. We score a candidate solution by compiling it against the task's
probes (reusing the pinned type-checkers from verify-markdown-snippets):

  * positive probes — legitimate use that MUST compile (the design supports real
    work); a solution that fails these is broken, not safe.
  * negative/adversarial probes — illegal use that MUST FAIL to compile if the
    invariant is encoded in the types. The fraction correctly rejected is the
    **invariant-enforcement rate** — the headline L2 metric, and the part the
    compiler judges deterministically (it can't be talked into a wrong answer).

Probe units per language (`task["lang"]`):

  * rust — `mod sol { <solution> } use sol::*; fn main() { <probe> }`; module
    privacy applies, the probe sees only `pub` items.
  * typescript — the solution becomes its own module file and the probe a second
    file starting `import * as sol from "./<solution>"`; the export boundary
    plays the role of `pub`, and probes reference the API as `sol.<name>`.
  * python — a separate consumer imports the solution and Pyright checks both
    modules in basic mode. Negative probes specify the rule at the misuse.
  * scala3 — a separate caller imports sol.*. Negative probes identify the
    diagnostic at the misuse. A disposable JVM executes the value probes.
  * lean — a separate module imports the solution. #guard checks values and
    negative probes identify the diagnostic at the rejected call.

Positive runtime probes check Rust values in WebAssembly and Python and TypeScript
values in disposable containers. An exception, failed assertion, or timeout fails that probe.

Usage:
    python3 score.py tasks/rust/typestate-builder.json --solution sol.rs
    python3 score.py tasks/typescript/typestate-builder.json --validate   # check the
        reference solutions: good must score 1.0 and bad must score 0.0
"""

from __future__ import annotations

import argparse
import json
import re
import tempfile
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "plugin" / "skills" / "verify-markdown-snippets" / "scripts"))
import verify_lean  # noqa: E402  — reuse the lean-project pinned toolchain
from python_runtime import run_python_probe  # noqa: E402
from typescript_runtime import run_node_probe  # noqa: E402
import verify_python  # noqa: E402  — reuse the python-project venv's pyright
import verify_rust  # noqa: E402  — reuse the rust-project type-checker
import scala_runtime  # noqa: E402
import verify_typescript  # noqa: E402  — reuse the typescript-project pinned tsc


def unwrap_module(src: str) -> str:
    """If the whole solution is wrapped in a single outer `mod NAME { ... }`,
    return its inner body. Models sometimes wrap everything in a named module,
    which would hide the public API behind `sol::NAME::*` and break the probes."""
    s = src.strip()
    m = re.match(r"^(?:\s|//[^\n]*\n|/\*.*?\*/)*(?:pub\s+)?mod\s+\w+\s*\{", s, re.S)
    if not m:
        return src
    open_idx = s.index("{", m.end() - 1)
    depth = 0
    for i in range(open_idx, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                return s[open_idx + 1:i] if s[i + 1:].strip() == "" else src
    return src


def compile_unit_rust(solution: str, probe: str) -> tuple[bool, list]:
    """Compile `solution` (as a module) + `probe` (in main). True iff no errors."""
    solution = unwrap_module(solution)
    header = f"#![allow(unused)]\nmod sol {{\n{solution}\n}}\nuse sol::*;\nfn main() {{\n"
    src = header + probe + "\n}\n"
    rustc = verify_rust.verify(src).get("rustc", {})
    if not rustc["ran"]:
        raise RuntimeError(f"Rust verifier failed: {rustc['raw_stderr']}")
    errors = [{**err, "probe_line": err["line"] - header.count("\n")} for err in rustc["errors"]]
    return (bool(rustc.get("ok")) and not errors), errors


def run_rust_probe(solution: str, probe: str) -> tuple[bool, bool | None]:
    """Compile a value check, then run it in WebAssembly with no host imports."""
    source = (
        f"#![allow(unused)]\nmod sol {{\n{unwrap_module(solution)}\n}}\nuse sol::*;\n"
        f"#[allow(unsafe_code)]\n#[unsafe(no_mangle)]\npub extern \"C\" fn run_probe() -> i32 {{\n{probe}\n1\n}}\nfn main() {{}}\n"
    )
    with verify_rust.temporary_bin(source) as path:
        build = subprocess.run(
            ["cargo", "rustc", "--locked", "--quiet", "--message-format=json",
             "--bin", path.stem, "--no-default-features", "--target", "wasm32-unknown-unknown",
             "--", "-C", "strip=debuginfo", "-C", "link-arg=--export=run_probe",
             "-C", "link-arg=--max-memory=67108864"],
            cwd=verify_rust.RUST_PROJECT, capture_output=True, text=True, timeout=180,
        )
        messages = [json.loads(line) for line in build.stdout.splitlines() if line.startswith("{")]
        if build.returncode:
            for record in messages:
                diagnostic = record.get("message", {})
                if diagnostic.get("level") == "error" and verify_rust.snippet_span(diagnostic["spans"], path.name):
                    return False, None
            raise RuntimeError(f"Rust probe build failed: {build.stderr or build.stdout[-2000:]}")
        executable = next(record["executable"] for record in messages
                          if record.get("executable") and record["target"]["name"] == path.stem)
        runner = """
            const bytes = require('node:fs').readFileSync(process.argv[1]);
            const instance = new WebAssembly.Instance(new WebAssembly.Module(bytes), {});
            process.exitCode = instance.exports.run_probe() === 1 ? 0 : 1;
        """
        try:
            completed = subprocess.run(["node", "-e", runner, executable], capture_output=True, timeout=5)
        except subprocess.TimeoutExpired:
            return True, False
        return True, completed.returncode == 0


# Keep vanilla --strict for the L2 comparison so a bare items[index] can
# compile with an unsafe API. Validate good fixtures with the guide flags too.
TS_L2_FLAGS = [f for f in verify_typescript.TSC_FLAGS
               if f not in ("--noUncheckedIndexedAccess", "--exactOptionalPropertyTypes")]


def check_ts_probe(solution: str, probe: str, *, execute: bool = False) -> tuple[bool, list, bool | None]:
    tmp = verify_typescript.TS_PROJECT / "snippet_tmp"
    tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as directory:
        folder = Path(directory)
        module = folder / "solution.ts"
        module.write_text(solution, encoding="utf-8")
        files = [module]
        if probe:
            consumer = folder / "probe.ts"
            consumer.write_text('import * as sol from "./solution.js";\n' + probe, encoding="utf-8")
            files.append(consumer)
        flags = TS_L2_FLAGS
        if execute:
            flags = [f for f in flags if f != "--noEmit"]
            flags += ["--noEmitOnError", "--rootDir", str(folder), "--outDir", str(folder / "dist")]
        result = verify_typescript.check_files(files, flags)
        if not result["ran"]:
            raise RuntimeError(f"TypeScript verifier failed: {result['raw_stderr']}")
        passed = None
        if execute and result["ok"]:
            dist = folder / "dist"
            passed = run_node_probe((dist / "solution.js").read_text(), (dist / "probe.js").read_text(),
                                    verify_typescript.TS_PROJECT / "node_modules")
        return result["ok"], result["errors"], passed


def compile_unit_ts(solution: str, probe: str) -> tuple[bool, list]:
    compiled, errors, _ = check_ts_probe(solution, probe)
    return compiled, errors


def ts_rejects_misuse(probe: dict, errors: list) -> bool:
    line = probe.get("line", len(probe["code"].splitlines())) + 1  # consumer import
    return bool(errors) and all(Path(e["file"]).name == "probe.ts" and e["line"] == line
                                and e["rule"] in probe["rules"] for e in errors)


# L2 pyright config: basic mode, not the doc project's strict-plus-extras.
# Strict fails an unannotated but otherwise valid solution on missing-annotation
# rules (scored "broken"); in basic mode it type-checks with Any everywhere, so
# the negative probes compile and it scores "unenforced" — which is the honest
# reading of untyped code. The rollout model never sees the harness config, so
# vanilla pyright is what it can reasonably assume.
PYRIGHT_L2_CONFIG = json.dumps({"typeCheckingMode": "basic", "pythonVersion": "3.14"})


def python_consumer(probe: str) -> str:
    return f"import solution as sol\n{probe}\n"


def compile_unit_python(solution: str, probe: str) -> tuple[bool, list]:
    """Analyze the implementation and its consumer with the same pinned checker as the guide."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        config = folder / "pyrightconfig.json"
        config.write_text(PYRIGHT_L2_CONFIG, encoding="utf-8")
        module = folder / "solution.py"
        module.write_text(solution, encoding="utf-8")
        files = [module]
        if probe:
            consumer = folder / "probe.py"
            consumer.write_text(python_consumer(probe), encoding="utf-8")
            files.append(consumer)
        result = verify_python.check_files(files, project=config)
    if not result["ran"]:
        raise RuntimeError(f"Python verifier failed: {result['raw_stderr']}")
    return result["ok"], result["errors"]


def python_rejects_misuse(probe: dict, errors: list) -> bool:
    # Probe lines are 1-based and exclude the import added by python_consumer.
    line = probe.get("line", len(probe["code"].splitlines())) + 1
    return any(Path(e["file"]).name == "probe.py" and e["rule"] == probe["rule"]
               and e["line"] <= line <= e["end_line"] for e in errors)


def compile_unit_scala(solution: str, probe: str) -> tuple[bool, list]:
    compiled, errors, _ = scala_runtime.check_scala_probe(solution, probe)
    return compiled, errors


def compile_unit_lean(solution: str, probe: str) -> tuple[bool, list]:
    """Build the solution, then check a separate client with the project's Lean toolchain."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        module = folder / "Solution.lean"
        module.write_text(solution, encoding="utf-8")
        result = verify_lean.check_file(module, build=bool(probe))
        if result["ok"] and probe:
            caller = folder / "Probe.lean"
            caller.write_text("import Solution\n" + probe + "\n", encoding="utf-8")
            result = verify_lean.check_file(caller)
        if not result["ran"]:
            raise RuntimeError(f"Lean verifier failed: {result['raw_stderr']}")
        errors = result["errors"] + [{"check_failure": True, "message": message}
                                     for message in result.get("checks", [])]
        return result["ok"], errors


def lean_rejects_misuse(probe: dict, errors: list) -> bool:
    line = 1 + probe.get("line", len(probe["code"].splitlines()))  # import Solution
    return bool(errors) and all(
        not e.get("check_failure") and Path(e["file"]).name == "Probe.lean" and any(
            verify_lean.diagnostic_matches(e, line, reason.get("rule"), reason.get("message", ""))
            for reason in probe.get("diagnostics", [])
        ) for e in errors
    )


COMPILERS = {
    "rust": compile_unit_rust,
    "typescript": compile_unit_ts,
    "python": compile_unit_python,
    "scala3": compile_unit_scala,
    "lean": compile_unit_lean,
}


def compile_unit(task: dict, solution: str, probe: str) -> tuple[bool, list]:
    lang = task.get("lang", "rust")
    if lang not in COMPILERS:
        raise ValueError(f"unsupported task lang: {lang!r}")
    return COMPILERS[lang](solution, probe)


def score_solution(task: dict, solution: str) -> dict:
    kinds = {p["kind"] for p in task["probes"]}
    if "case" in kinds and (kinds != {"pos", "case"} or
                            any(not p.get("run") for p in task["probes"] if p["kind"] == "case")):
        raise ValueError("Behavior tasks need a positive control and executable cases")
    impl_compiles, impl_errs = compile_unit(task, solution, "")
    probes = []
    for p in task["probes"]:
        result = {"name": p["name"], "kind": p["kind"], "invariant": p.get("invariant", "")}
        if p.get("run"):
            if p["kind"] not in {"pos", "case"}:
                raise ValueError("Expected a positive control or a behavioral case")
            if task["lang"] == "rust":
                compiled, passed = run_rust_probe(solution, p["code"])
            elif task["lang"] == "scala3":
                compiled, _, passed = scala_runtime.check_scala_probe(solution, p["code"], execute=True)
            elif task["lang"] == "typescript":
                compiled, _, passed = check_ts_probe(solution, p["code"], execute=True)
            elif task["lang"] == "python":
                compiled, _ = compile_unit_python(solution, p["code"])
                passed = run_python_probe(solution, python_consumer(p["code"])) if compiled else None
            else:
                raise ValueError(f"Runtime probes are unsupported for {task['lang']}")
            result["runtime_passed"] = passed
            correct = compiled and passed is True
        else:
            compiled, errors = compile_unit(task, solution, p["code"])
            if p["kind"] == "neg" and task["lang"] == "python":
                correct = impl_compiles and python_rejects_misuse(p, errors)
            elif p["kind"] == "neg" and task["lang"] == "rust":
                line = p.get("line", len(p["code"].splitlines()))
                correct = impl_compiles and not compiled and bool(errors) and all(
                    e["probe_line"] == line and e["rule"] in p["rules"] for e in errors
                )
            elif p["kind"] == "neg" and task["lang"] == "lean":
                correct = impl_compiles and not compiled and lean_rejects_misuse(p, errors)
            elif p["kind"] == "neg" and task["lang"] == "scala3":
                correct = impl_compiles and scala_runtime.rejects_misuse(p, errors)
            elif p["kind"] == "neg" and task["lang"] == "typescript":
                correct = impl_compiles and ts_rejects_misuse(p, errors)
            else:
                correct = compiled if p["kind"] == "pos" else not compiled
        probes.append({**result, "compiled": compiled, "correct": correct})
    pos = [r for r in probes if r["kind"] == "pos"]
    scored = [r for r in probes if r["kind"] in {"neg", "case"}]
    pos_rate = sum(r["correct"] for r in pos) / len(pos) if pos else None
    enforcement = sum(r["correct"] for r in scored) / len(scored) if scored else None
    # A solution only "counts" as safe if it compiles and supports legitimate use.
    usable = impl_compiles and (pos_rate == 1.0 if pos else impl_compiles)
    return {
        "impl_compiles": impl_compiles,
        "usable": usable,
        "positive_pass_rate": pos_rate,
        "invariant_enforcement": enforcement,
        "score": (enforcement if usable and enforcement is not None else 0.0),
        "probes": probes,
        "impl_errors": [] if impl_compiles else [e.get("message", str(e)) for e in impl_errs][:3],
    }


def load_task(path: Path) -> dict:
    task = json.loads(path.read_text())
    prelude_file = task.pop("probe_prelude_file", None)
    prelude = (path.parent / prelude_file).read_text().rstrip("\n") + "\n" if prelude_file else ""
    for probe in task["probes"]:
        if "code_file" in probe:
            if "code" in probe:
                raise ValueError(f"Duplicate probe source in {path}: {probe['name']}")
            probe["code"] = (path.parent / probe["code_file"]).read_text()
        if prelude:
            probe["code"] = prelude + probe["code"]
            if "line" in probe:
                probe["line"] += prelude.count("\n")
    task["_dir"] = path.parent
    return task


def read_ref(task: dict, key: str) -> str | None:
    ref = task.get("reference", {}).get(key)
    if not ref:
        return None
    return (task["_dir"] / ref).read_text()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task", help="path to a task JSON")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--solution", help="path to the solution file to score")
    g.add_argument("--validate", action="store_true",
                   help="score the task's reference good/bad solutions and check the gap")
    args = ap.parse_args()

    task = load_task(Path(args.task))

    if args.solution:
        res = score_solution(task, Path(args.solution).read_text())
        print(json.dumps(res, indent=2))
        return 0

    # --validate: the reward must rank good above bad, else the task/probes are weak.
    good = read_ref(task, "good")
    bad = read_ref(task, "bad")
    if good is None or bad is None:
        print(f"task {task['id']}: missing reference good/bad", file=sys.stderr)
        return 2
    gr = score_solution(task, good)
    br = score_solution(task, bad)
    print(f"task: {task['id']}  ({task.get('tenet','')})")
    for label, r in (("GOOD", gr), ("BAD", br)):
        print(f"  {label}: impl_compiles={r['impl_compiles']} pos_pass={r['positive_pass_rate']} "
              f"invariant_enforcement={r['invariant_enforcement']} -> score={r['score']:.2f}")
        for p in r["probes"]:
            mark = "ok " if p["correct"] else "XX "
            runtime = f" runtime_passed={p['runtime_passed']}" if "runtime_passed" in p else ""
            print(f"      {mark}{p['kind']:3} {p['name']:28} compiled={p['compiled']}{runtime} ({p['invariant']})")
    ok = gr["usable"] and gr["score"] == 1.0 and br["score"] == 0.0
    if task.get("skill") == "core-tenets":
        ok = ok and br["usable"]
    if task["lang"] in {"rust", "scala3", "lean"}:
        ok = ok and br["impl_compiles"]
    if task["lang"] == "typescript":
        strict = verify_typescript.run_tsc(good)
        if not strict["ran"]:
            raise RuntimeError(f"TypeScript verifier failed: {strict['raw_stderr']}")
        if not strict["ok"]:
            print("Good fixture fails under the guide flags:", strict["errors"])
            ok = False
    print(f"  => discriminates: {'YES' if ok else 'NO'} "
          f"(good {gr['score']:.2f} vs bad {br['score']:.2f})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
