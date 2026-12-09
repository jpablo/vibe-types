import json
import subprocess
import sys

import pytest

import verify_markdown
import verify_python


def report(files=1, count=0):
    return json.dumps({"generalDiagnostics": [], "summary": {"filesAnalyzed": files, "errorCount": count}})


@pytest.mark.parametrize(("status", "output"), [
    (2, ""), (2, report()), (0, ""), (0, "{"), (0, "{}"), (0, "[]"),
    (0, report(files=0)), (0, report(files=True)), (1, report()), (0, report(count=1)),
])
def test_failed_or_inconsistent_checker(monkeypatch, status, output):
    proc = subprocess.CompletedProcess([], status, stdout=output, stderr="test")
    monkeypatch.setattr(verify_python.subprocess, "run", lambda *a, **kw: proc)
    result = verify_python.run_pyright('n: int = "wrong"')
    assert not result["ran"] and not result["ok"] and result["raw_stderr"]


def test_missing_tool_cannot_pass_negative(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    source = tmp_path / "example.md"
    source.write_text("```python,compile_fail\nx = 1\n```")
    monkeypatch.setattr(sys, "argv", ["verify_markdown", str(source), "--out", str(tmp_path)])
    assert verify_markdown.main() == 2
    entry, = json.loads((tmp_path / "example.report.json").read_text())["snippets"]
    assert entry["status"] == "tool_error" and not entry["syntax"]["ran"]
    monkeypatch.setattr(sys, "argv", ["verify_python", "--source-file", str(source)])
    assert verify_python.main() == 2


@pytest.mark.parametrize(("body", "expected"), [
    ("return 2", "expected_fail"),  # parses into an AST but is invalid at module scope
    ('n: int = "x"  # error[reportAssignmentType]', "expected_fail"),
    ('n: int = "x"  # error[reportArgumentType]', "expected_fail_mismatched"),
    ('n: int = "x"\ny = 1  # error[reportAssignmentType]', "expected_fail_mismatched"),
    ('n: int = 2  # error[reportAssignmentType]', "missing_expected_error"),
    ('n: int = "x"\ny = 1  # error: unrelated operation', "expected_fail_mismatched"),
    ('n: int = "x"  # error: incompatible value', "expected_fail"),
    ('x =  # error: invalid syntax', "expected_fail"),
    ("import vibe_missing_dependency", "expected_fail_mismatched"),
])
def test_negative_diagnostic(body, expected):
    entry, = verify_markdown.verify_all(verify_markdown.extract(f"```python,compile_fail\n{body}\n```"))
    assert entry["status"] == expected


def test_tool_timeout_is_not_a_diagnostic(monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("fixture", 1)

    monkeypatch.setattr(verify_python.subprocess, "run", timeout)
    assert not verify_python.check_syntax("pass")["ran"]
    assert not verify_python.run_pyright("pass")["ran"]


def test_single_file_cli_reports_checker_failure(tmp_path, monkeypatch):
    source = tmp_path / "sample.py"
    source.write_text("n: int = 1")
    monkeypatch.setattr(sys, "argv", ["verify_python", "--source-file", str(source)])
    monkeypatch.setattr(verify_python, "run_pyright", lambda _: verify_python.tool_failure("test", 2))
    assert verify_python.main() == 2


def test_external_diagnostic_is_a_tool_failure(tmp_path, monkeypatch):
    point = {"line": 0, "character": 0}
    diagnostic = {"file": str(tmp_path / "other.py"), "message": "unrelated error",
                  "severity": "error", "rule": "reportArgumentType", "range": {"start": point, "end": point}}
    payload = {"summary": {"filesAnalyzed": 1, "errorCount": 1}, "generalDiagnostics": [diagnostic]}
    proc = subprocess.CompletedProcess([], 1, stdout=json.dumps(payload), stderr="")
    monkeypatch.setattr(verify_python.subprocess, "run", lambda *a, **kw: proc)
    result = verify_python.check_files([tmp_path / "example.py"])
    assert not result["ran"] and "outside" in result["raw_stderr"]
