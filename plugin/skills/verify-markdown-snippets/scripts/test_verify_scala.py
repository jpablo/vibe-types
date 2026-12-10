import subprocess

import pytest

from extract_snippets import extract
import verify_scala as scala
from verify_markdown import verify_all


def status(source, tag="scala,compile_fail"):
    marker = chr(96) * 3
    row, = verify_all(extract(f"{marker}{tag}\n{source}\n{marker}"))
    return row["status"]


@pytest.mark.parametrize(("out", "err"), [("", ""), ("invalid flag", ""), ("", "cannot resolve dependency")])
def test_nonzero_without_local_diagnostic(monkeypatch, out, err):
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess([], 1, out, err))
    result = scala.run_scala_cli("val x = 1")
    assert not result["ran"] and result["raw_stderr"]
    assert status("val x = 1") == "tool_error"


def test_error_in_another_source_is_a_tool_failure(tmp_path, monkeypatch):
    p = tmp_path / "Snippet.scala"
    p.write_text("val x = 1")
    output = f"-- [E007] Type Mismatch Error: {p}:1:1\n-- [E006] Not Found Error: /other/Snippet.scala:2:1"
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess([], 1, "", output))
    assert not scala.check_files([p])["ran"]


def test_line_code_message_and_unrelated_errors():
    errors = [dict(line=2, rule="E007", message="Type Mismatch")]
    source = "// error[E007]\nval bad = 0"
    marker = [{"line": 1, "comment": "[E007] reason"}]
    check = scala.diagnostic_mismatches
    assert check(source, marker, {"e007"}, errors) == []
    assert check(source, marker, {"e172"}, errors)
    assert check(source, marker, set(), errors + [dict(line=3, rule="E006", message="missing")])
    assert check(source, marker, set(), errors + errors)
    assert check(source, marker, set(), [dict(errors[0], line=1)])
    assert check(source, [], set(), errors)
    assert check(source, [], {"e007"}, errors)
    uncoded = [dict(errors[0], rule=None, message="Expected positive, got: -1")]
    assert not check(source, [{"line": 2, "comment": "Expected positive"}], set(), uncoded)
    assert check(source, [{"line": 2, "comment": "different message"}], set(), uncoded)


def test_wrapping_preserves_directives_and_original_positions():
    source = '// introductory comment\n//> using option "-Yexplicit-nulls"\n\nval x: String = null'
    for code, wrapped in [(source, False), (source + "\nprintln(x)", True)]:
        result = scala.run_scala_cli(code)
        assert result["ran"] and not result["ok"] and result["wrapped"] == wrapped
        assert [(d["line"], d["col"], d["rule"]) for d in result["errors"]] == [(4, 16, "E007")]


def test_wrapper_keeps_a_multiline_comment_with_its_code_line():
    source = '//> using option "-Yexplicit-nulls"\n/* outer /* inner */\n*/ val x: String = null\nprintln(x)'
    result = scala.run_scala_cli(source)
    assert result["ran"] and result["wrapped"]
    assert [(e["line"], e["rule"]) for e in result["errors"]] == [(3, "E007")]


def test_fatal_warning_is_a_positioned_source_failure():
    source = '//> using option "-Werror"\nenum Color:\n  case Red, Blue\ndef label(c: Color) = c match // error[E029]\n  case Color.Red => "r"'
    assert status(source) == "expected_fail"
