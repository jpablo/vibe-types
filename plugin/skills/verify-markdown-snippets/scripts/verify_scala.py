#!/usr/bin/env python3
"""Verify a single Scala snippet with `scala-cli compile`.

Reads snippet source from --source-file, or stdin if --source-file is '-'.
Writes the snippet into a temporary directory and compiles it
with scala-cli, pinned to the Scala version and library dependencies declared
in `projects/scala-project/build.sbt` (parsed here, so build.sbt stays the
single source of truth).

Why scala-cli and not sbt: sbt pays 10-20s of full build-tool startup per
invocation and recompiles the whole project, which is prohibitive when a
catalog file has ten snippets. scala-cli compiles a single isolated file —
while still using the exact compiler version and dependency set of the
reference sbt project. (We run it with --server=false; see the comment at the
call site.)

Snippets are compiled as regular `.scala` compilation units (top-level defs,
enums, givens are fine). REPL-style snippets with bare top-level *statements*
(`a == b  // error: ...` demos) initially fail with "Illegal start of toplevel
definition" (E103); when that happens the snippet is retried wrapped in an
`@main def` stub — Scala allows local classes, givens, and imports inside a
method body — and diagnostic positions are mapped back to the original source.

Emits a JSON object on stdout:

    {
        "syntax": {"ok": bool, "error": null},     # always ok — scalac handles syntax
        "scalac": {
            "ok": bool,
            "ran": bool,
            "errors":   [{"line": int, "col": int, "severity": str, "message": str, "rule": str | null}],
            "warnings": [ ... ],
            "raw_stderr": str | null,
            "exit_code": int | null,
            "wrapped":   bool                       # true if the snippet was wrapped in an @main stub
        }
    }

Exit codes:
    0 — verification ran cleanly (snippet may still have errors, see JSON)
    2 — scala-cli is not available; verification could not run
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
SCALA_PROJECT = REPO_ROOT / "projects" / "scala-project"
BUILD_SBT = SCALA_PROJECT / "build.sbt"

# Flags the snippets are compiled with. Deliberately a *relaxed subset* of the
# reference build's scalacOptions (see build.sbt): documentation snippets
# legitimately contain unused names and may show either syntax, so -Werror,
# -Wunused:all and -new-syntax are omitted. -Wvalue-discard etc. still run but
# only produce warnings here (no -Werror), which the report lists without
# failing the snippet.
SNIPPET_SCALAC_OPTIONS = [
    "-deprecation",
    "-feature",
    "-unchecked",
    "-Wvalue-discard",
    "-Wnonunit-statement",
    # Catalog entries demonstrate experimental features (capture checking,
    # safer exceptions, erased definitions). On a stable Scala release those
    # imports are rejected unless the compiler runs in experimental mode.
    "-experimental",
    # Keep diagnostics machine-parseable.
    "-color:never",
]

_SCALA_VERSION = re.compile(r'val\s+scala3Version\s*=\s*"([^"]+)"|scalaVersion\s*:=\s*"([^"]+)"')
# Matches `"org" %% "name" % "version"` (optionally followed by `% Test` etc.).
_DEPENDENCY = re.compile(r'"([\w.\-]+)"\s*%%\s*"([\w.\-]+)"\s*%\s*"([\w.\-+]+)"')

# Scala 3 diagnostic header, e.g.:
#   -- [E007] Type Mismatch Error: /path/_snippet_ab.scala:3:15 ------------
#   -- Error: /path/_snippet_ab.scala:5:0 ----------------------------------
_DIAG_HEADER = re.compile(
    r"^--\s*(?:\[(?P<code>\w+)\]\s*)?(?P<kind>[^:]*?)\s*(?P<sev>Error|Warning):\s*"
    r"(?P<path>.+?):(?P<line>\d+):(?P<col>\d+)"
)
# Detail lines inside a diagnostic block: `  |             Required: Int`
_DIAG_DETAIL = re.compile(r"^\s*\|(?P<text>.*)$")
_CARETS_ONLY = re.compile(r"^\^+$")


def parse_build_sbt() -> dict:
    """Read the pinned Scala version, library coordinates and compiler options."""
    text = BUILD_SBT.read_text(encoding="utf-8")
    version = None
    m = _SCALA_VERSION.search(text)
    if m:
        version = m.group(1) or m.group(2)
    deps = [f"{org}::{name}:{ver}" for org, name, ver in _DEPENDENCY.findall(text)]
    options_block = re.search(r"scalacOptions\s*\+\+=\s*Seq\((.*?)^\s*\),", text, re.M | re.S)
    options = re.findall(r'^\s*"(-[^"]+)"', options_block[1], re.M) if options_block else []
    return {"scala_version": version, "dependencies": deps, "options": options}


def parse_diagnostics(output: str) -> tuple[list[dict], list[dict]]:
    """Parse positioned diagnostics. The caller checks which input file owns each one."""
    errors: list[dict] = []
    warnings: list[dict] = []
    current: dict | None = None
    details: list[str] = []

    def flush() -> None:
        nonlocal current, details
        if current is None:
            return
        message = current.pop("_kind", "")
        body = " ".join(d for d in details if d)
        if body:
            message = f"{message}: {body}" if message else body
        current["message"] = message or "(no message)"
        (errors if current["severity"] == "error" else warnings).append(current)
        current, details = None, []

    for raw_line in output.splitlines():
        m = _DIAG_HEADER.match(raw_line)
        if m:
            flush()
            current = {
                "file": str((SCALA_PROJECT / m.group("path")).resolve()),
                "line": int(m.group("line")),
                "col": int(m.group("col")),
                "severity": m.group("sev").lower(),
                "rule": m.group("code"),
                "_kind": m.group("kind").strip(),
            }
            continue
        if current is None:
            continue
        d = _DIAG_DETAIL.match(raw_line)
        if d:
            text = d.group("text").strip()
            if (
                text
                and not _CARETS_ONLY.match(text)
                and "longer explanation available" not in text
            ):
                details.append(text)
        elif raw_line.strip() and not raw_line.lstrip()[0].isdigit():
            # Neither a `|` detail line nor a numbered source-echo line:
            # the diagnostic block has ended.
            flush()
    flush()
    return errors, warnings


# Scala 3's parser error for a bare statement at the top level of a .scala
# file. Seeing it triggers the wrap-and-retry path below.
_TOPLEVEL_STATEMENT_RULE = "E103"


def scala_flags(*, reference_options: bool = False) -> list[str]:
    config = parse_build_sbt()
    if not config["scala_version"]:
        raise ValueError(f"could not parse scalaVersion from {BUILD_SBT}")
    flags = ["--scala", config["scala_version"]]
    for dep in config["dependencies"]:
        flags.extend(["--dep", dep])
    options = SNIPPET_SCALAC_OPTIONS
    if reference_options:
        if not config["options"]:
            raise ValueError(f"could not parse scalacOptions from {BUILD_SBT}")
        options = dict.fromkeys([*config["options"], *options])
    for opt in options:
        flags.extend(["-O", opt])
    return flags


def tool_error(message: str, exit_code: int | None = None) -> dict:
    return {"ok": False, "ran": False, "errors": [], "warnings": [],
            "raw_stderr": message, "exit_code": exit_code, "wrapped": False}


def check_files(files: list[Path], *, classpath: bool = False, options: tuple[str, ...] = ()) -> dict:
    inputs = {p.resolve() for p in files}
    try:
        cmd = ["scala-cli", "compile", "--server=false", *scala_flags(), *options]
        if classpath:
            cmd.append("--print-class-path")
        proc = subprocess.run([*cmd, *(str(p.resolve()) for p in files)], cwd=SCALA_PROJECT,
                              capture_output=True, text=True, timeout=600)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        return tool_error(str(exc))

    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    errors, warnings = parse_diagnostics(output)
    if proc.returncode and re.search(r"(?m)^No warnings can be incurred under -Werror\s*$", output):
        errors.extend({**w, "severity": "error"} for w in warnings)
        warnings = []
    if (proc.returncode < 0 or (proc.returncode and not errors)
            or any(Path(e["file"]) not in inputs for e in errors)):
        return tool_error(output.strip()[:4000] or f"scala-cli exited with code {proc.returncode} without a diagnostic",
                          proc.returncode)
    result = {"ok": proc.returncode == 0 and not errors, "ran": True, "errors": errors,
              "warnings": warnings, "raw_stderr": None, "exit_code": proc.returncode, "wrapped": False}
    if classpath and result["ok"]:
        result["classpath"] = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
        if not result["classpath"]:
            return tool_error("scala-cli produced no runtime classpath", proc.returncode)
    return result


def run_scala_cli(source: str) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "Snippet.scala"
        path.write_text(source, encoding="utf-8")
        original = check_files([path])
        if not any(e["rule"] == _TOPLEVEL_STATEMENT_RULE for e in original["errors"]):
            return original

        # Keep complete leading comment lines outside the wrapper. A block
        # comment ending on a code line belongs inside it, starting at its opener.
        header = 0
        depth = 0
        lines = source.splitlines()
        for i, line in enumerate(lines):
            has_code = False
            for token in re.finditer(r"/\*|\*/|//|\S", line):
                if depth == 0 and token[0] == "//":
                    break
                if token[0] == "/*":
                    depth += 1
                elif depth and token[0] == "*/":
                    depth -= 1
                elif depth == 0:
                    has_code = True
                    break
            if has_code:
                break
            if depth == 0:
                header = i + 1
        wrapped = [*lines[:header], "@main def _snippetMain(): Unit =",
                   *("  " + line if line.strip() else line for line in lines[header:])]
        path.write_text("\n".join(wrapped) + "\n", encoding="utf-8")
        retry = check_files([path])
        if not retry["ran"]:
            return retry
        if any(e["rule"] == _TOPLEVEL_STATEMENT_RULE for e in retry["errors"]):
            return original
        for diagnostic in (*retry["errors"], *retry["warnings"]):
            if diagnostic["line"] > header + 1:
                diagnostic["line"] -= 1
                diagnostic["col"] = max(0, diagnostic["col"] - 2)
        retry["wrapped"] = True
        return retry


def diagnostic_mismatches(source: str, markers: list[dict], attributes: set[str], errors: list[dict]) -> list[str]:
    lines = source.splitlines()
    codes = {a.upper() for a in attributes if re.fullmatch(r"E\d{3}", a, re.I)}
    problems = [f"missing {code}" for code in sorted(codes - {e["rule"] for e in errors})]
    matched = set()
    for marker in markers:
        line = marker["line"]
        while line <= len(lines) and (not lines[line - 1].strip() or lines[line - 1].lstrip().startswith("//")):
            line += 1
        description = marker["comment"]
        code = re.match(r"\[(E\d{3})\]", description, re.I)
        for i, error in enumerate(errors):
            if i in matched or error["line"] != line:
                continue
            if code:
                applies = error["rule"] == code[1].upper()
            else:
                message = " ".join(error["message"].casefold().split())
                applies = " ".join(description.casefold().split()) in message
            if applies:
                matched.add(i)
                break
        else:
            problems.append(f"missing {code[1] if code else description} on line {line}")
    if not markers:
        problems.append("mark the rejected line with // error[E007] or // error: message")
    for i, error in enumerate(errors):
        if i not in matched:
            problems.append(f"unexpected {error['rule'] or error['message']} on line {error['line']}")
    return problems


def verify(source: str) -> dict:
    return {
        "syntax": {"ok": True, "error": None},
        "scalac": run_scala_cli(source),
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

    if not result["scalac"]["ran"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
