"""Lean diagnostic handling, without a toolchain dependency in make check."""
import json
import subprocess
from pathlib import Path

import pytest

import verify_lean
from extract_snippets import extract
from verify_markdown import verify_all


def check(monkeypatch, source, messages=(), code=0, stderr="", attrs="", end_column=2):
    def compile_unit(args, **kwargs):
        target = Path(args[-1])
        records = []
        for file, line, end, severity, rule, message in messages:
            records.append(json.dumps(dict(fileName=str(target if file is None else file),
                                           pos=dict(line=line, column=1), endPos=dict(line=end, column=end_column),
                                           severity=severity, kind=rule, data=message)))
        return subprocess.CompletedProcess(args, code, "\n".join(records), stderr)
    monkeypatch.setattr(verify_lean.subprocess, "run", compile_unit)
    fence = chr(96) * 3
    return verify_all(extract(f"{fence}lean{attrs}\n{source}\n{fence}\n"))[0]


@pytest.mark.parametrize("stderr", ["", "toolchain unavailable"])
def test_compiler_exit_is_not_source_rejection(monkeypatch, stderr):
    r = check(monkeypatch, "def n := 1", code=1, stderr=stderr, attrs=",compile_fail")
    assert r["status"] == "tool_error" and r["lean"]["raw_stderr"]


@pytest.mark.parametrize("other", ["/other/Snippet.lean", "/other/NotSnippet.lean"])
def test_foreign_error_is_a_tool_error(monkeypatch, other):
    r = check(monkeypatch, "#check n -- error: wrong", [(other, 1, 1, "error", "[anonymous]", "wrong")], 1)
    assert r["status"] == "tool_error"


def test_marker_requires_location_rule_and_message(monkeypatch):
    src = "-- error[lean.unknownIdentifier]: unknown identifier `lost`\n#check lost"
    error = (None, 2, 2, "error", "lean.unknownIdentifier._namedError", "Unknown identifier `lost`")
    assert check(monkeypatch, src, [error], 1)["status"] == "expected_fail"
    for others in ([(*error[:1], 3, 3, *error[3:])], [(*error[:4], "other", error[5])],
                   [(*error[:5], "Unknown identifier `other`")], [error, (*error[:5], "unrelated")]):
        assert check(monkeypatch, src, others, 1)["status"] == "expected_fail_mismatched"
    assert check(monkeypatch, "#check lost", [error], 1, attrs=",compile_fail")["status"] == "expected_fail_mismatched"


def test_marker_can_point_inside_diagnostic_span(monkeypatch):
    src = "def value :=\n  f 0 -- error: type mismatch"
    assert check(monkeypatch, src, [(None, 1, 2, "error", "[anonymous]", "Type mismatch")], 1)["status"] == "expected_fail"
    assert check(monkeypatch, src, [(None, 1, 2, "error", "[anonymous]", "Type mismatch")], 1, end_column=0)["status"] == "expected_fail_mismatched"


@pytest.mark.parametrize(("source", "kind", "severity", "message"), [
    ("theorem bad : False := by sorry", "hasSorry", "warning", "declaration uses `sorry`"),
    ("#print axioms bad", "[anonymous]", "information", "'bad' depends on axioms: [sorryAx]"),
    ("#eval 1 + 1 -- 99", "[anonymous]", "information", "2"),
    ('#eval "actual" -- => "expected"', "[anonymous]", "information", '"actual"'),
    ("#eval (#[] : Array Nat)[0]!", "[anonymous]", "information", "Error: index out of bounds\nbacktrace:\n..."),
])
def test_proof_and_execution_failures(monkeypatch, source, kind, severity, message):
    assert check(monkeypatch, source, [(None, 1, 1, severity, kind, message)])["status"] == "fail"


def test_literals_and_teaching_comments_are_not_markers():
    fence = chr(96) * 3
    for line in ['#eval "text -- => wrong"', '#eval r#"text -- => wrong"#',
                 '#eval "text -- error: missing"', '-- #check x -- error: unknown']:
        snippet, = extract(f"{fence}lean\n{line}\n{fence}")
        assert not snippet["expected_errors"] and verify_lean.expected_output(line) is None
    assert verify_lean.expected_output('#eval "a -- b" -- => "a -- b"') == '"a -- b"'


def test_signalled_compiler_is_a_tool_error(monkeypatch):
    result = check(monkeypatch, "#check x -- error: unknown",
                   [(None, 1, 1, "error", "[anonymous]", "unknown")], -9)
    assert result["status"] == "tool_error"
