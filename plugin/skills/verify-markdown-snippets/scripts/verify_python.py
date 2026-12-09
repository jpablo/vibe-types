#!/usr/bin/env python3
"""Check Python source with the project interpreter and Pyright.

Read --source-file or stdin (-) and print the syntax and Pyright results as JSON.
Exit 0 for a completed check, including source errors. Exit 2 for tool failure.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
PYTHON_PROJECT = REPO_ROOT / "projects" / "python-project"

_SYNTAX_CHECK_SCRIPT = """
import json, sys
try:
    compile(sys.stdin.read(), "<snippet>", "exec")
except SyntaxError as e:
    print(json.dumps({"line": e.lineno, "col": e.offset, "message": e.msg,
                      "text": (e.text or "").rstrip()}))
else:
    print("null")
"""


def check_syntax(source: str) -> dict:
    try:
        proc = subprocess.run(
            ["uv", "run", "--locked", "python", "-c", _SYNTAX_CHECK_SCRIPT],
            cwd=PYTHON_PROJECT, input=source, capture_output=True, text=True, timeout=30,
            check=True,
        )
        error = json.loads(proc.stdout)
        if error is not None:
            if not isinstance(error, dict) or not isinstance(error.get("message"), str):
                raise ValueError("unexpected syntax-check output")
            if not {"line", "col", "text"} <= error.keys():
                raise ValueError("incomplete syntax diagnostic")
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        message = getattr(exc, "stderr", None) or str(exc)
        return {"ran": False, "ok": False,
                "error": {"line": None, "col": None, "message": message, "text": ""}}
    return {"ran": True, "ok": error is None, "error": error}


def tool_failure(reason: str, exit_code: int | None = None) -> dict:
    return {"ran": False, "ok": False, "errors": [], "warnings": [],
            "raw_stderr": reason, "exit_code": exit_code}


def check_files(files: list[Path], *, project: Path | None = None) -> dict:
    """Check explicit files. An incomplete or inconsistent report is a tool failure."""
    args = ["uv", "run", "--locked", "pyright", "--outputjson"]
    if project:
        args.extend(["--project", str(project)])
    try:
        proc = subprocess.run([*args, *map(str, files)], cwd=PYTHON_PROJECT,
                              capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return tool_failure(str(exc))
    if proc.returncode not in (0, 1):
        return tool_failure(proc.stderr.strip() or f"Pyright exited {proc.returncode}", proc.returncode)

    try:
        payload = json.loads(proc.stdout)
        diagnostics = payload["generalDiagnostics"]
        summary = payload["summary"]
        if not isinstance(diagnostics, list) or type(summary["filesAnalyzed"]) is not int:
            raise ValueError("missing diagnostic list or file count")
        if not files or summary["filesAnalyzed"] != len(files):
            raise ValueError(f"expected Pyright to analyze {len(files)} file(s)")
        checked = {p.resolve() for p in files}
        errors, warnings = [], []
        for diagnostic in diagnostics:
            if diagnostic["severity"] not in ("error", "warning", "information"):
                raise ValueError(f"unknown diagnostic severity {diagnostic['severity']!r}")
            if diagnostic["severity"] == "error" and Path(diagnostic["file"]).resolve() not in checked:
                raise ValueError(f"error outside the requested files: {diagnostic['file']}")
            span = diagnostic["range"]
            entry = {"file": diagnostic["file"], "line": span["start"]["line"] + 1,
                     "end_line": span["end"]["line"] + 1, "col": span["start"]["character"] + 1,
                     "severity": diagnostic["severity"], "message": diagnostic["message"],
                     "rule": diagnostic.get("rule")}
            (errors if entry["severity"] == "error" else warnings).append(entry)
        if type(summary["errorCount"]) is not int or summary["errorCount"] != len(errors):
            raise ValueError("Pyright summary and diagnostics disagree")
        if bool(errors) != bool(proc.returncode):
            raise ValueError("Pyright exit status and error counts disagree")
    except (ValueError, TypeError, KeyError) as exc:
        return tool_failure(f"Invalid Pyright report: {exc}. {proc.stderr[:400]}", proc.returncode)
    return {"ran": True, "ok": not errors, "errors": errors, "warnings": warnings,
            "raw_stderr": None, "exit_code": proc.returncode}


def run_pyright(source: str) -> dict:
    # Pyright skips hidden directories. Put snippets under the checked project.
    folder = PYTHON_PROJECT / "snippet_tmp"
    try:
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            path = Path(tmp) / "snippet.py"
            path.write_text(source, encoding="utf-8")
            return check_files([path])
    except OSError as exc:
        return tool_failure(str(exc))


def verify(source: str) -> dict:
    syntax = check_syntax(source)
    pyright = run_pyright(source) if syntax["ok"] else tool_failure(syntax["error"]["message"])
    return {"syntax": syntax, "pyright": pyright}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-file", required=True)
    path = parser.parse_args().source_file
    source = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    result = verify(source)
    print(json.dumps(result, indent=2))
    syntax = result["syntax"]
    return 2 if not syntax["ran"] or (syntax["ok"] and not result["pyright"]["ran"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
