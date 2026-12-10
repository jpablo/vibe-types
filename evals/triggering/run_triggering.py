#!/usr/bin/env python3
"""Measure which of the six vibe-types skills Claude selects first.

Installed mode measures the enabled marketplace plugin. Candidate mode presents
the checkout descriptions in a temporary project. Use --isolate for a menu
without personal skills. Each trial observes the first tool selection or a
successful text-only answer. An incomplete or failed run is an evaluation error.
"""

from __future__ import annotations

import argparse
import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SKILLS = ["core-tenets", "rust", "python", "scala3", "lean", "typescript"]
NONE = "none"
CMD_PREFIX = "vt-trig"  # filesystem-safe injected-skill name prefix

# Candidate isolation loads only project settings and explicitly disables this plugin.
ISOLATE_PLUGIN_ID = "vibe-types@vibe-types-marketplace"
ISOLATE_SETTINGS = json.dumps({"enabledPlugins": {ISOLATE_PLUGIN_ID: False}})


# --------------------------------------------------------------------------- #
# Skill discovery
# --------------------------------------------------------------------------- #
def parse_skill_description(skill_md: Path) -> str:
    """Return the `description:` value from a SKILL.md frontmatter block.

    Handles both a single-line scalar and YAML block scalars (>, |, >-, |-).
    """
    lines = skill_md.read_text().split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{skill_md}: missing opening frontmatter '---'")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise ValueError(f"{skill_md}: missing closing frontmatter '---'")

    fm = lines[1:end]
    i = 0
    while i < len(fm):
        line = fm[i]
        if line.startswith("description:"):
            value = line[len("description:"):].strip()
            if value in (">", "|", ">-", "|-"):
                cont = []
                i += 1
                while i < len(fm) and (fm[i].startswith("  ") or fm[i].startswith("\t")):
                    cont.append(fm[i].strip())
                    i += 1
                return " ".join(cont)
            return value.strip('"').strip("'")
        i += 1
    raise ValueError(f"{skill_md}: no description field")


def discover_descriptions(skills: list[str], overrides: dict[str, str]) -> dict[str, str]:
    """Map each skill -> description, letting `overrides` replace any of them.

    Overrides exist so the optimization loop (GEPA / run_loop) can test a
    *candidate* description without touching the installed skill.
    """
    out: dict[str, str] = {}
    for skill in skills:
        if skill in overrides:
            out[skill] = overrides[skill]
            continue
        skill_md = REPO_ROOT / "plugin" / "skills" / skill / "SKILL.md"
        if not skill_md.exists():
            raise FileNotFoundError(f"no SKILL.md for skill '{skill}' at {skill_md}")
        out[skill] = parse_skill_description(skill_md)
    return out


# --------------------------------------------------------------------------- #
# Menu installation (isolated temp cwd)
# --------------------------------------------------------------------------- #
def install_menu(workdir: Path, descriptions: dict[str, str]) -> dict[str, str]:
    """Install each candidate as a real skill under `workdir/.claude/skills/`.

    `claude -p` discovers project-level skills here and invokes the relevant one
    via the `Skill` tool — which is what we detect. The injected name embeds a
    per-run batch id so it can't collide with anything else in the menu.

    Returns a map of injected skill-name -> language skill, for attribution.
    """
    skills_dir = workdir / ".claude" / "skills"
    batch = uuid.uuid4().hex[:8]
    name_to_skill: dict[str, str] = {}
    for skill, desc in descriptions.items():
        clean = f"{CMD_PREFIX}-{skill}-{batch}"
        sk = skills_dir / clean
        sk.mkdir(parents=True, exist_ok=True)
        indented = "\n  ".join(desc.split("\n"))
        (sk / "SKILL.md").write_text(
            f"---\nname: {clean}\ndescription: |\n  {indented}\n---\n\n"
            f"# {skill}\n\nGuidance for {skill} type-safety tasks.\n"
        )
        name_to_skill[clean] = skill
        name_to_skill[str((sk / 'SKILL.md').resolve())] = skill
    return name_to_skill


# --------------------------------------------------------------------------- #
# Single-query trigger detection
# --------------------------------------------------------------------------- #
def installed_patterns(skills, project):
    listing = subprocess.run(
        ["claude", "plugin", "list", "--json"], cwd=project, capture_output=True,
        text=True, check=True, timeout=30,
    )
    plugins = [p for p in json.loads(listing.stdout)
               if p["id"] == ISOLATE_PLUGIN_ID and p.get("enabled")]
    if not plugins:
        raise ValueError("Enable the vibe-types marketplace plugin or use --mode candidate")
    patterns = {}
    for skill in skills:
        name = f"vibe-types:{skill}"
        for plugin in plugins:
            entry = Path(plugin["installPath"]) / "skills" / skill / "SKILL.md"
            if entry.is_file():
                patterns[name] = skill
                patterns[str(entry.resolve())] = skill
        if name not in patterns:
            raise ValueError(f"The installed plugin lacks {skill}. Update it or use --mode candidate")
    return patterns


def selected(tool, fields, patterns, workdir):
    if tool not in {"Skill", "Read"}:
        return NONE
    key = "skill" if tool == "Skill" else "file_path"
    value = fields.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Missing {tool} argument {key}")
    if tool == "Read":
        return patterns.get(str((workdir / value).resolve()), NONE)
    return patterns.get(value, NONE) if "/" not in value else NONE


def detect_fired(query, patterns, workdir, timeout, model, isolate=False):
    """Read complete tool arguments. A failed process or stream is never a negative example."""
    cmd = ["claude", "-p", query, "--output-format", "stream-json", "--verbose",
           "--include-partial-messages", "--no-session-persistence"]
    if model:
        cmd += ["--model", model]
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    if isolate:
        cmd += ["--setting-sources", "project", "--settings", ISOLATE_SETTINGS, "--strict-mcp-config"]
        env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"

    proc = subprocess.Popen(cmd, cwd=workdir, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    debug = os.environ.get("VT_DEBUG_RAW")
    trace = open(Path(debug) / f"raw-{proc.pid}.jsonl", "wb") if debug else None
    deadline = time.monotonic() + timeout
    buffer = b""
    pending = None
    partial = ""
    try:
        while (remaining := deadline - time.monotonic()) > 0:
            if not select.select([proc.stdout], [], [], remaining)[0]:
                break
            chunk = os.read(proc.stdout.fileno(), 8192)
            if trace:
                trace.write(chunk)
            buffer += chunk
            lines = buffer.split(b"\n")
            buffer = lines.pop() if chunk else b""
            for line in lines:
                if not line.strip():
                    continue
                event = json.loads(line)
                kind = event.get("type")
                if kind == "result":
                    if event.get("is_error") or event.get("subtype", "success") != "success":
                        raise RuntimeError(f"Claude reported {event.get('subtype')}: {event.get('result', '')}")
                    if pending:
                        raise ValueError(f"Missing complete {pending} tool arguments")
                    if proc.wait(timeout=max(0.1, deadline - time.monotonic())):
                        raise RuntimeError(f"Claude exited with status {proc.returncode}")
                    return NONE
                if kind == "assistant":
                    if event.get("error"):
                        raise RuntimeError(f"Claude reported {event['error']}")
                    for item in event.get("message", {}).get("content", []):
                        if item.get("type") == "tool_use":
                            return selected(item["name"], item.get("input", {}), patterns, workdir)
                if kind != "stream_event":
                    continue
                block = event["event"]
                if block["type"] == "content_block_start":
                    item = block.get("content_block", {})
                    if item.get("type") == "tool_use":
                        pending = item["name"]
                        if pending not in ("Skill", "Read") or item.get("input"):
                            return selected(pending, item.get("input", {}), patterns, workdir)
                        partial = ""
                elif pending and block["type"] == "content_block_delta":
                    partial += block.get("delta", {}).get("partial_json", "")
                elif pending and block["type"] == "content_block_stop":
                    if not partial:
                        raise ValueError(f"Missing {pending} tool arguments")
                    return selected(pending, json.loads(partial), patterns, workdir)
            if not chunk:
                raise RuntimeError(f"Claude closed the stream without a verdict (exit {proc.wait(timeout=2)})")
        raise TimeoutError(f"Claude did not return a routing verdict within {timeout}s")
    finally:
        if trace:
            trace.close()
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        proc.stdout.close()


# --------------------------------------------------------------------------- #
# Eval driver
# --------------------------------------------------------------------------- #
def run_eval(
    queries: list[dict],
    skills: list[str],
    mode: str,
    descriptions: dict[str, str],
    runs_per_query: int,
    workers: int,
    timeout: int,
    model: str | None,
    verbose: bool,
    isolate: bool = False,
) -> list[dict]:
    """Run every (query, run) and return per-query records with modal verdict."""
    workdir = Path(tempfile.mkdtemp(prefix="vt-trig-work-"))
    try:
        if mode == "candidate":
            patterns = install_menu(workdir, descriptions)        # injected name -> lang
        else:  # "installed": detect the real plugin skills in the live menu
            patterns = installed_patterns(skills, workdir)

        jobs = [(q, r) for q in queries for r in range(runs_per_query)]
        outcomes: dict[str, list[str]] = {q["id"]: [] for q in queries}

        def task(q: dict) -> tuple[str, str]:
            return q["id"], detect_fired(q["query"], patterns, workdir, timeout, model, isolate)

        done = 0
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(task, q): (q, r) for q, r in jobs}
            for fut in as_completed(futs):
                q, _ = futs[fut]
                try:
                    qid, fired = fut.result()
                except Exception as error:
                    for pending_job in futs:
                        pending_job.cancel()
                    raise RuntimeError(f"Routing trial {q['id']} failed: {error}") from error
                outcomes[qid].append(fired)
                done += 1
                if verbose:
                    print(f"  [{done}/{len(jobs)}] {qid} -> {fired}", file=sys.stderr)

        by_id = {q["id"]: q for q in queries}
        records = []
        for qid, fired_list in outcomes.items():
            q = by_id[qid]
            tally = Counter(fired_list)
            modal = tally.most_common(1)[0][0]
            records.append({
                "id": qid,
                "query": q["query"],
                "expected": q["expected"],
                "note": q.get("note", ""),
                "fired": modal,
                "correct": modal == q["expected"],
                "runs": len(fired_list),
                "distribution": dict(tally),
            })
        return records
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #
def score(records: list[dict], skills: list[str]) -> dict:
    labels = skills + [NONE]
    matrix = {exp: {fired: 0 for fired in labels} for exp in labels}
    for r in records:
        matrix[r["expected"]][r["fired"]] += 1

    per_skill = {}
    for s in skills:
        tp = matrix[s][s]
        fn = sum(matrix[s][f] for f in labels if f != s)         # expected s, fired other
        fp = sum(matrix[e][s] for e in labels if e != s)         # expected other, fired s
        per_skill[s] = {
            "recall": tp / (tp + fn) if (tp + fn) else None,     # of true-s queries, fired s
            "precision": tp / (tp + fp) if (tp + fp) else None,  # of fired-s, were true s
            "support": tp + fn,
        }
        p, rc = per_skill[s]["precision"], per_skill[s]["recall"]
        per_skill[s]["f1"] = (2 * p * rc / (p + rc)) if (p and rc) else 0.0

    lang_records = [r for r in records if r["expected"] != NONE]
    none_records = [r for r in records if r["expected"] == NONE]
    cross = sum(1 for r in lang_records if r["fired"] != r["expected"] and r["fired"] != NONE)
    miss = sum(1 for r in lang_records if r["fired"] == NONE)
    over = sum(1 for r in none_records if r["fired"] != NONE)

    total = len(records)
    correct = sum(1 for r in records if r["correct"])
    return {
        "overall_accuracy": correct / total if total else None,
        "correct": correct,
        "total": total,
        "language_accuracy": (
            sum(1 for r in lang_records if r["correct"]) / len(lang_records)
            if lang_records else None
        ),
        "cross_language_confusion_rate": cross / len(lang_records) if lang_records else None,
        "under_trigger_rate": miss / len(lang_records) if lang_records else None,
        "over_trigger_rate": over / len(none_records) if none_records else None,
        "per_skill": per_skill,
        "confusion_matrix": matrix,
        "labels": labels,
    }


def render_markdown(meta: dict, scored: dict, records: list[dict]) -> str:
    labels = scored["labels"]
    L = [f"# Triggering eval — {meta['timestamp']}", ""]
    L.append(f"- mode: **{meta.get('mode', 'installed')}**  ·  model: `{meta['model']}`  ·  "
             f"runs/query: {meta['runs_per_query']}  ·  queries: {scored['total']}")
    L.append("")
    L.append("## Headline metrics")
    L.append("")
    def pct(x): return "—" if x is None else f"{x*100:.0f}%"
    L.append(f"- **Overall accuracy** (fired == expected): **{pct(scored['overall_accuracy'])}** ({scored['correct']}/{scored['total']})")
    L.append(f"- Skill accuracy (right skill wins): {pct(scored['language_accuracy'])}")
    L.append(f"- Cross-skill confusion (wrong skill fires): {pct(scored['cross_language_confusion_rate'])}")
    L.append(f"- Under-trigger (skill query → nothing fires): {pct(scored['under_trigger_rate'])}")
    L.append(f"- Over-trigger (none-query → something fires): {pct(scored['over_trigger_rate'])}")
    L.append("")
    L.append("## Per-skill precision / recall / F1")
    L.append("")
    L.append("| skill | recall | precision | F1 | support |")
    L.append("|---|---|---|---|---|")
    for s, m in scored["per_skill"].items():
        L.append(f"| {s} | {pct(m['recall'])} | {pct(m['precision'])} | {m['f1']:.2f} | {m['support']} |")
    L.append("")
    L.append("## Confusion matrix (rows = expected, cols = fired)")
    L.append("")
    L.append("| expected ↓ / fired → | " + " | ".join(labels) + " |")
    L.append("|" + "---|" * (len(labels) + 1))
    for exp in labels:
        row = [f"**{exp}**"] + [str(scored["confusion_matrix"][exp][f]) for f in labels]
        L.append("| " + " | ".join(row) + " |")
    L.append("")
    L.append("## Failures (modal verdict ≠ expected)")
    L.append("")
    fails = [r for r in records if not r["correct"]]
    if not fails:
        L.append("None — every query produced its expected verdict. 🎉")
    for r in fails:
        L.append(f"- `{r['id']}` expected **{r['expected']}**, fired **{r['fired']}** "
                 f"`{r['distribution']}`{(' — ' + r['note']) if r['note'] else ''}")
        L.append(f"  > {r['query']}")
    L.append("")
    return "\n".join(L)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--queries", default=str(Path(__file__).parent / "queries.json"))
    ap.add_argument("--out", default=str(Path(__file__).parent / "reports"))
    ap.add_argument("--model", default=os.environ.get("VT_MODEL"),
                    help="model for `claude -p` (default: $VT_MODEL, else your configured model)")
    ap.add_argument("--runs-per-query", type=int, default=3)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=60, help="seconds per query")
    ap.add_argument("--only", default=None, help="comma-separated expected labels to keep (e.g. rust,none)")
    ap.add_argument("--limit", type=int, default=None, help="cap number of queries (smoke test)")
    ap.add_argument("--mode", choices=["installed", "candidate"], default="installed",
                    help="installed: test the real plugin skills (default). "
                         "candidate: inject temp skills carrying candidate descriptions.")
    ap.add_argument("--isolate", action="store_true",
                    help="disable the installed vibe-types plugin (via --settings) so only "
                         "injected candidates compete — clean room for candidate mode")
    ap.add_argument("--descriptions", default=None,
                    help="JSON file mapping skill -> candidate description "
                         "(candidate mode; overrides the installed SKILL.md text)")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    spec = json.loads(Path(args.queries).read_text())
    skills = spec.get("skills", DEFAULT_SKILLS)
    if len(set(skills)) != len(skills) or not skills or set(skills) - set(DEFAULT_SKILLS):
        ap.error("The query set must name distinct supported skills")
    queries = spec["queries"]
    ids = [q["id"] for q in queries]
    if len(set(ids)) != len(ids) or any(q["expected"] not in [*skills, NONE] or not q["query"].strip() for q in queries):
        ap.error("Expected distinct query IDs, known labels, and nonempty prompts")
    if min(args.runs_per_query, args.workers, args.timeout) < 1:
        ap.error("Runs, workers, and timeout must be positive")
    if args.only:
        keep = set(args.only.split(","))
        if keep - {*skills, NONE}:
            ap.error(f"Unknown routing labels: {sorted(keep - {*skills, NONE})}")
        queries = [q for q in queries if q["expected"] in keep]
    if args.limit is not None:
        if args.limit < 1:
            ap.error("--limit must be positive")
        queries = queries[:args.limit]
    if not queries:
        ap.error("No matching routing queries")

    overrides = json.loads(Path(args.descriptions).read_text()) if args.descriptions else {}
    descriptions = discover_descriptions(skills, overrides)

    ts = time.strftime("%Y-%m-%d_%H%M%S")
    if args.verbose:
        print(f"[{args.mode}] {len(queries)} queries x {args.runs_per_query} runs "
              f"({args.model or 'default model'})...", file=sys.stderr)

    if args.isolate and args.mode == "installed":
        ap.error("--isolate requires --mode candidate")
    try:
        records = run_eval(queries, skills, args.mode, descriptions, args.runs_per_query,
                           args.workers, args.timeout, args.model, args.verbose, args.isolate)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        ap.exit(2, f"Routing evaluation failed: {error}\n")
    scored = score(records, skills)
    meta = {"timestamp": ts, "mode": args.mode, "model": args.model or "default",
            "runs_per_query": args.runs_per_query, "skills": skills,
            "isolate": args.isolate, "overrides": sorted(overrides.keys())}

    out_dir = Path(args.out) / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(
        {"meta": meta, "score": scored, "records": records}, indent=2))
    md = render_markdown(meta, scored, records)
    (out_dir / "report.md").write_text(md)

    print(md)
    print(f"\n[written] {out_dir}/report.json  and  report.md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
