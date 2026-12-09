from pathlib import Path
import subprocess

import pytest

from extract_snippets import extract
from verify_markdown import failure_count, build_summary, verify_all
import verify_typescript as ts


@pytest.mark.parametrize("stderr", ["", "tsc failed to start"])
def test_compiler_failure_is_a_tool_error(tmp_path, monkeypatch, stderr):
    monkeypatch.setattr(ts, "TS_PROJECT", tmp_path)
    monkeypatch.setattr(ts, "_tsc_bin", lambda: Path(__file__))
    monkeypatch.setattr(ts.subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess([], 2, "", stderr))
    result, = verify_all(extract("```ts\nconst n: number = 1;\n```"))
    assert result["status"] == "tool_error"
    assert result["tsc"]["exit_code"] == 2 and result["tsc"]["raw_stderr"]
    assert not list((tmp_path / "snippet_tmp").iterdir())


def test_external_diagnostic_fails_even_with_an_expected_snippet_error(tmp_path, monkeypatch):
    module = tmp_path / "example.ts"
    monkeypatch.setattr(ts, "TS_PROJECT", tmp_path)
    monkeypatch.setattr(ts, "_tsc_bin", lambda: Path(__file__))
    output = "example.ts(1,5): error TS2322: intended\ndep.ts(2,1): error TS2307: missing dependency"
    monkeypatch.setattr(ts.subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess([], 2, output, ""))
    result = ts.check_files([module])
    assert not result["ran"] and "dep.ts" in result["raw_stderr"]


@pytest.mark.skipif(not ts._tsc_bin().exists(), reason="requires make setup")
@pytest.mark.parametrize(("fence", "source", "status"), [
    ("ts", 'const n: number = "a"; // error[TS2322]', "expected_fail"),
    ("ts", '// error[TS2322]: wrong type\nconst n: number = "a";', "expected_fail"),
    ("ts", 'const n = 1; // error[TS2322]\nconst s: string = 1;', "expected_fail_mismatched"),
    ("ts", 'const n: number = "a"; // error[TS2345]', "expected_fail_mismatched"),
    ("ts", 'const n: number = "a"; // error[TS2322]\nmissing();', "expected_fail_mismatched"),
    ("ts,compile_fail,TS2345", 'const n: number = "a";', "expected_fail_mismatched"),
    ("ts,compile_fail,TS2322", 'const n: number = "a";', "expected_fail"),
    ("ts,compile_fail,TS2322", 'const n: number = "a";\nmissing();', "expected_fail_mismatched"),
    ("ts,compile_fail", "// @ts-expect-error\nconst n = 1;", "expected_fail_mismatched"),
    ("ts", "// @ts-expect-error\nconst n = 1;", "fail"),
    ("ts", '// @ts-expect-error TS2322\n// explanation\nconst n: number = "a";', "ok"),
    ("ts", '// @ts-expect-error TS2345\nconst n: number = "a";', "expected_fail_mismatched"),
    ("ts", '/* @ts-expect-error TS2345 */\nconst n: number = "a";', "expected_fail_mismatched"),
    ("ts", '/// @ts-expect-error TS2322\nconst n: number = "a", other = missing;', "expected_fail_mismatched"),
    ("ts", '// @ts-expect-error\n// explanation\nconst n: number = "a"; // error[TS2322]', "ok"),
    ("ts", '// @ts-expect-error\nconst n: number = "a"; // error[TS2345]', "expected_fail_mismatched"),
])
def test_typescript_markers(fence, source, status):
    result, = verify_all(extract(f"```{fence}\n{source}\n```"))
    assert result["status"] == status, result
    assert bool(failure_count(build_summary([result]))) == (status not in ("expected_fail", "ok"))
