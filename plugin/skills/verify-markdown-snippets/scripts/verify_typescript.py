#!/usr/bin/env python3
"""Verify a single TypeScript snippet with the TypeScript compiler (tsc).

Reads snippet source from --source-file, or stdin if --source-file is '-'.
Writes the snippet to a temp `.ts` file inside `projects/typescript-project/`
and runs that project's pinned `tsc --noEmit --strict ...` so the TypeScript
version and strictness are stable across runs. Each snippet is checked on its
own (one file per tsc invocation), so a name used but not defined in the
snippet is a real "not copy-pasteable" finding, the same isolation policy the
other verifiers use.

Emits a JSON object on stdout:

    {
        "syntax": {"ok": true, "error": null},     # always ok — tsc handles syntax as diagnostics
        "tsc": {
            "ok": bool,
            "ran": bool,
            "errors":   [{"line": int, "col": int, "severity": str, "message": str, "rule": str | null}],
            "warnings": [ ... ],
            "raw_stderr": str | null,
            "exit_code": int | null
        }
    }

Exit codes:
    0 — verification ran cleanly (snippet may still have errors, see JSON)
    2 — tsc/node is not available; verification could not run
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

from extract_snippets import TS_DIRECTIVE

REPO_ROOT = Path(__file__).resolve().parents[4]
TS_PROJECT = REPO_ROOT / "projects" / "typescript-project"
# Tiny ambient `console` declaration compiled alongside each snippet. See the
# `--lib ES2022` (no DOM) note below.
GLOBALS_DTS = TS_PROJECT / "globals.d.ts"

# Strictness for snippet checking. Kept in sync with
# projects/typescript-project/tsconfig.json (tsc ignores tsconfig.json when a
# file is passed explicitly on the command line, so the flags live here too).
# `--lib ES2022` deliberately omits DOM: these are type-system docs, and the
# DOM lib's globals (Event, Comment, Selection, Permissions, ...) would collide
# with domain types the docs define. globals.d.ts supplies `console`.
TSC_FLAGS = [
    "--noEmit",
    "--strict",
    "--pretty", "false",
    "--target", "ES2022",
    "--module", "ESNext",
    "--moduleResolution", "bundler",
    "--lib", "ES2022",
    "--skipLibCheck",
    "--exactOptionalPropertyTypes",
    "--noUncheckedIndexedAccess",
    "--forceConsistentCasingInFileNames",
]

# tsc text diagnostic (`--pretty false`):  path/file.ts(LINE,COL): error TS1234: message
_DIAG = re.compile(
    r"^(?P<file>.+?)\((?P<line>\d+),(?P<col>\d+)\):\s+"
    r"(?P<sev>error|warning)\s+(?P<code>TS\d+):\s+(?P<msg>.*)$"
)


def _tsc_bin() -> Path:
    return TS_PROJECT / "node_modules" / ".bin" / "tsc"


def _not_ran(why: str) -> dict:
    return {
        "ok": False, "ran": False, "errors": [], "warnings": [],
        "raw_stderr": why, "exit_code": None,
    }


def check_files(files: list[Path], flags: list[str] = TSC_FLAGS) -> dict:
    if not TS_PROJECT.exists():
        return _not_ran(f"typescript-project not found at {TS_PROJECT}")
    tsc = _tsc_bin()
    if not tsc.exists():
        return _not_ran(
            f"tsc not installed at {tsc}; run `npm install` in "
            f"{TS_PROJECT} (or `make setup`)"
        )

    cmd = [str(tsc), *flags]
    if GLOBALS_DTS.exists():
        cmd.append(str(GLOBALS_DTS))
    cmd.extend(str(path) for path in files)

    try:
        proc = subprocess.run(
            cmd,
            cwd=TS_PROJECT,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError:
        return _not_ran("`node`/`tsc` is not installed or not on PATH")
    except subprocess.TimeoutExpired:
        return _not_ran("tsc timed out after 120s")

    errors: list[dict] = []
    warnings: list[dict] = []
    outside_errors: list[str] = []
    inputs = {path.resolve() for path in files}
    # tsc prints diagnostics to stdout; node/loader failures go to stderr.
    for raw in (proc.stdout or "").splitlines():
        m = _DIAG.match(raw.strip())
        if not m:
            if re.match(r"^error TS\d+:", raw):
                outside_errors.append(raw)
            continue
        path = (TS_PROJECT / m.group("file")).resolve()
        if path not in inputs:
            if m.group("sev") == "error":
                outside_errors.append(raw)
            continue
        entry = {
            "file": str(path),
            "line": int(m.group("line")),
            "col": int(m.group("col")),
            "severity": m.group("sev"),
            "message": m.group("msg"),
            "rule": m.group("code"),
        }
        (errors if m.group("sev") == "error" else warnings).append(entry)

    # tsc exited non-zero but we parsed no error for our file — that means tsc
    # itself failed (bad flag, node error, missing lib) rather than the snippet
    # being wrong. Surface stderr/stdout and mark the run as not-ran so the
    # orchestrator reports a tool_error instead of a spurious snippet failure.
    if outside_errors or (proc.returncode != 0 and not errors):
        raw = ((proc.stderr or "") + (proc.stdout or "")).strip()[:4000]
        return {
            "ok": False, "ran": False, "errors": [], "warnings": warnings,
            "raw_stderr": "\n".join(outside_errors)[:4000] or raw
                          or f"tsc exited with code {proc.returncode} without a diagnostic",
            "exit_code": proc.returncode,
        }

    return {
        "ok": len(errors) == 0,
        "ran": True,
        "errors": errors,
        "warnings": warnings,
        "raw_stderr": None,
        "exit_code": proc.returncode,
    }


def run_tsc(source: str) -> dict:
    if not TS_PROJECT.is_dir():
        return _not_ran(f"typescript-project not found at {TS_PROJECT}")
    tmp_dir = TS_PROJECT / "snippet_tmp"
    tmp_dir.mkdir(exist_ok=True)
    path = tmp_dir / f"_snippet_{uuid.uuid4().hex[:12]}.ts"
    try:
        path.write_text(source, encoding="utf-8")
        return check_files([path])
    finally:
        path.unlink(missing_ok=True)


def statement_line(lines: list[str], index: int) -> int:
    """1-based location. A standalone marker describes the next statement."""
    while index < len(lines) and (not lines[index].strip() or lines[index].lstrip().startswith("//")):
        index += 1
    return index + 1


def diagnostic_mismatches(source: str, markers: list[dict], attributes: set[str], errors: list[dict]) -> list[str]:
    lines = source.splitlines()
    expected = set()
    for item in markers:
        line = statement_line(lines, item["line"] - 1)
        code = re.match(r"\[(TS\d+)\]", item["comment"], re.IGNORECASE)
        expected.add((line, code[1].upper() if code else None))
    actual = {(e["line"], e["rule"]) for e in errors}
    fence_codes = {s.upper() for s in attributes if re.fullmatch(r"ts\d+", s, re.IGNORECASE)}
    missing = [f"missing {code or 'diagnostic'} on line {line}" for line, code in expected
               if not any(n == line and (code is None or rule == code) for n, rule in actual)]
    missing += [f"missing {code}" for code in fence_codes - {rule for _, rule in actual}]
    if not expected and not fence_codes:
        missing.append("mark the intended error with // error: or a TS code on the fence")
    for line, code in actual:
        if (code == "TS2578" or (expected and (line, code) not in expected and (line, None) not in expected)
                or (not expected and fence_codes and code not in fence_codes)):
            missing.append(f"unexpected {code} on line {line}")
    return sorted(missing)


def check_suppressions(source: str, result: dict) -> list[str]:
    """tsc checks whether a directive was used. Recheck any specific TS codes it names."""
    lines = source.splitlines()
    expected = set()
    for i, line in enumerate(lines):
        directive = TS_DIRECTIVE.match(line)
        if not directive:
            continue
        target = statement_line(lines, i + 1)
        codes = re.findall(r"\bTS\d+\b", line, re.IGNORECASE)
        if target <= len(lines):
            inline = re.search(r"//\s*(?:type\s+)?error\[(TS\d+)\]", lines[target - 1], re.IGNORECASE)
            if inline:
                codes.append(inline[1])
        if codes:
            expected.update((target, code.upper()) for code in codes)
            lines[i] = line.replace("@ts-", "@checked-", 1)
    if not expected:
        return []
    checked = run_tsc("\n".join(lines))
    if not checked["ran"]:
        result.update(checked)
        return []
    actual = {(e["line"], e["rule"]) for e in checked["errors"]}
    targets = {line for line, _ in expected}
    extra = {(line, code) for line, code in actual - expected if line in targets}
    return ([f"suppressed {code} missing on line {line}" for line, code in sorted(expected - actual)]
            + [f"unexpected suppressed {code} on line {line}" for line, code in sorted(extra)])


def verify(source: str) -> dict:
    result = run_tsc(source)
    mismatches = check_suppressions(source, result) if result["ran"] else []
    return {
        "syntax": {"ok": True, "error": None},
        "tsc": result,
        "suppression_mismatches": mismatches,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-file",
        required=True,
        help="Path to a file containing the snippet source, or '-' for stdin.",
    )
    args = parser.parse_args()
    if args.source_file == "-":
        source = sys.stdin.read()
    else:
        source = Path(args.source_file).read_text(encoding="utf-8")

    result = verify(source)
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")

    return 0 if result["tsc"]["ran"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
