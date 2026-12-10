#!/usr/bin/env python3
"""Check a Lean source file or Markdown snippet with the project's pinned toolchain."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from extract_snippets import lean_comment_start

LEAN_PROJECT = Path(__file__).resolve().parents[4] / "projects/lean-project"


def _lake_exe() -> str:
    return shutil.which("lake") or str(Path.home() / ".elan/bin/lake")


def _tool_error(message: str, code: int | None = None) -> dict:
    return {"ran": False, "ok": False, "exit_code": code, "raw_stderr": message,
            "errors": [], "warnings": [], "wrapped": False}


_SCALAR = re.compile(r'-?\d+(?:\.\d+)?|true|false|none|"(?:\\.|[^"\\])*"')


def expected_output(source: str) -> str | None:
    if not re.match(r"^\s*#eval\s", source):
        return None
    start = lean_comment_start(source)
    if start is not None:
        comment = source[start + 2:].strip()
        if comment.startswith("=>"):
            return comment[2:].strip()
        if _SCALAR.fullmatch(comment):
            return comment
    return None


def check_file(path: Path, *, build: bool = False) -> dict:
    """Compile one unit. Its directory can contain a previously built client dependency."""
    path = path.resolve()
    cmd = [_lake_exe(), "env", "lean", "--json", "-R", str(path.parent)]
    if build:
        cmd.extend(["-o", str(path.with_suffix(".olean"))])
    search = os.pathsep.join(filter(None, [str(path.parent), os.environ.get("LEAN_PATH")]))
    try:
        proc = subprocess.run([*cmd, str(path)], cwd=LEAN_PROJECT, capture_output=True,
                              text=True, env={**os.environ, "LEAN_PATH": search}, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return _tool_error(str(exc))

    errors, warnings, checks = [], [], []
    output: dict[int, list[str]] = {}
    for raw in (proc.stdout + "\n" + proc.stderr).splitlines():
        try:
            record = json.loads(raw)
        except ValueError:
            continue  # Lake itself may also write progress messages.
        if not isinstance(record, dict) or "fileName" not in record or "pos" not in record:
            continue
        severity = record["severity"]
        origin = (LEAN_PROJECT / record["fileName"]).resolve()
        if origin != path:
            if severity == "error":
                return _tool_error(f"{origin}: {record['data']}", proc.returncode)
            continue

        line = record["pos"]["line"]
        kind = record["kind"].removesuffix("._namedError")
        message = record["data"]
        end = record.get("endPos") or record["pos"]
        # Lean's end position is exclusive. Column zero belongs to the next line.
        end_line = end["line"] - int(end["line"] > line and end["column"] == 0)
        diagnostic = {"file": str(path), "line": line, "col": record["pos"]["column"],
                      "end_line": end_line,
                      "severity": severity, "rule": None if kind == "[anonymous]" else kind,
                      "message": message}
        if severity == "error":
            errors.append(diagnostic)
        elif severity == "warning":
            warnings.append(diagnostic)
            if kind == "hasSorry":
                checks.append(f"line {line}: {message}")
        elif severity == "information":
            output.setdefault(line, []).append(message)
            if re.search(r"^(?:PANIC at |Error: [^\n]*\nbacktrace:)", message, re.M):
                checks.append(f"line {line}: {message.splitlines()[0]}")
            if re.search(r"depends on axioms: \[[^]]*\bsorryAx\b", message):
                checks.append(f"line {line}: {message}")

    if proc.returncode < 0 or (proc.returncode and not errors):
        detail = (proc.stderr or proc.stdout).strip() or f"Lean exited {proc.returncode} without a source diagnostic"
        return _tool_error(detail[:4000], proc.returncode)

    for line, source in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        expected = expected_output(source)
        if expected is not None and output.get(line, []) != [expected]:
            checks.append(f"line {line}: expected {expected!r}, got {output.get(line, [])!r}")

    return {"ran": True, "ok": proc.returncode == 0 and not errors and not checks,
            "exit_code": proc.returncode, "raw_stderr": None, "errors": errors,
            "warnings": warnings, "checks": checks, "wrapped": False}


def diagnostic_matches(error: dict, line: int, rule: str | None, message: str) -> bool:
    return (bool(rule or message.strip()) and error["line"] <= line <= error["end_line"]
            and (rule is None or error["rule"] == rule)
            and " ".join(message.casefold().split()) in " ".join(error["message"].casefold().split()))


def diagnostic_mismatches(source: str, markers: list[dict], errors: list[dict]) -> list[str]:
    lines = source.splitlines()
    problems = [] if markers else ["Mark the rejected line with -- error[rule] or -- error: message"]
    accounted = set()
    for marker in markers:
        line = marker["line"]
        while line <= len(lines) and (not lines[line - 1].strip() or lines[line - 1].lstrip().startswith("--")):
            line += 1
        claim = re.fullmatch(r"(?:\[([^]]+)\]\s*)?(.*)", marker["comment"])
        found = {i for i, e in enumerate(errors) if diagnostic_matches(e, line, claim[1], claim[2])}
        if not found:
            problems.append(f"line {line}: missing {marker['comment']}")
        accounted.update(found)
    for i, e in enumerate(errors):
        if i not in accounted:
            problems.append(f"line {e['line']}: unexpected {e['rule'] or e['message']}")
    return problems


def run_lean(source: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Snippet.lean"
        path.write_text(source, encoding="utf-8")
        return check_file(path)


def verify(source: str) -> dict:
    return {"syntax": {"ok": True, "error": None}, "lean": run_lean(source)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-file", required=True, help="Lean source path, or '-' for stdin.")
    args = parser.parse_args()
    source = sys.stdin.read() if args.source_file == "-" else Path(args.source_file).read_text()
    result = verify(source)
    print(json.dumps(result, indent=2))
    return 0 if result["lean"]["ran"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
