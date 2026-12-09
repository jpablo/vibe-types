import json
import shutil
import subprocess
import sys

import pytest

import verify_markdown
import verify_rust


@pytest.fixture
def cargo_project(tmp_path, monkeypatch):
    if shutil.which("cargo") is None:
        pytest.skip("Cargo is required for Rust integration tests")
    project = tmp_path / "project"
    project.mkdir()
    (project / "Cargo.toml").write_text('[package]\nname = "fixture"\nversion = "0.1.0"\nedition = "2021"\n')
    (project / "src").mkdir()
    (project / "src/lib.rs").touch()
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=project, check=True)
    monkeypatch.setattr(verify_rust, "RUST_PROJECT", project)
    return project


def test_macro_diagnostic_points_to_snippet(cargo_project):
    result = verify_rust.run_cargo_check("#[derive(PartialEq)] struct Id(u8);\nassert_eq!(Id(1), Id(2));")
    assert result["ran"] and not result["ok"]
    assert result["exit_code"] != 0
    assert any(error["rule"] == "E0277" and error["line"] == 2 for error in result["errors"])


def test_const_error_in_generic_instantiation(cargo_project):
    result = verify_rust.run_cargo_check(
        "fn nonzero<const N: usize>() { const { assert!(N > 0); } }\nnonzero::<0>();"
    )
    assert result["ran"] and not result["ok"]
    assert any(error["rule"] == "E0080" for error in result["errors"])


@pytest.mark.parametrize(("body", "code", "status", "exit_code"), [
    ("fn main() {}", "E0308", "missing_expected_error", 1),
    ('let _: u8 = "wrong";', "E0308", "expected_fail", 0),
    ('let _: u8 = "wrong";', "E0382", "expected_fail_mismatched", 1),
])
def test_compile_fail_exit_status(cargo_project, tmp_path, monkeypatch, body, code, status, exit_code):
    path = tmp_path / "sample.md"
    path.write_text(f"```rust,compile_fail,{code}\n{body}\n```\n")
    monkeypatch.setattr(sys, "argv", ["verify_markdown", str(path), "--out", str(tmp_path), "--match-errors"])
    assert verify_markdown.main() == exit_code
    report = json.loads((tmp_path / "sample.report.json").read_text())
    assert report["snippets"][0]["status"] == status
    markdown = (tmp_path / "sample.report.md").read_text()
    assert ("**Status:** OK" in markdown) == (exit_code == 0)
    if status == "expected_fail_mismatched":
        assert report["snippets"][0]["missing_error_codes"] == [code]


def test_cargo_failure_cannot_satisfy_compile_fail(cargo_project):
    (cargo_project / "Cargo.toml").write_text("[invalid")
    [result] = verify_markdown.verify_all(verify_markdown.extract("```rust,compile_fail\nfn main() {}\n```"))
    assert result["status"] == "tool_error"
    assert result["rustc"]["exit_code"] != 0
    assert result["rustc"]["raw_stderr"]


def test_inline_error_code_is_checked_with_fence_codes(cargo_project):
    source = '```rust,compile_fail,E0308\nlet _: u8 = "wrong"; // error[E0382]: moved value\n```'
    [result] = verify_markdown.verify_all(verify_markdown.extract(source))
    assert result["status"] == "expected_fail_mismatched"
    assert result["missing_error_codes"] == ["E0382"]
