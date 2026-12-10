from pathlib import Path
import json
import subprocess
import sys

import pytest
import score

TASKS = Path(__file__).parent / "tasks/lean"


def task(name):
    return score.load_task(TASKS / (name + ".json"))


@pytest.mark.parametrize(("name", "solution"), [
    ("safe-index", "def get (_ : List Int) (_ : Nat) : Option Int := none"),
    ("total-safe-div", "def safeDiv (x y : Int) := some (x / y)"),
    ("total-safe-div", "def safeDiv (x y : Int) := if y == 0 then none else some (x.tdiv y)"),
])
def test_incorrect_values(name, solution):
    assert score.score_solution(task(name), solution)["score"] == 0


@pytest.mark.parametrize("fixture", ["good", "good_except"])
def test_division_accepts_both_result_types(fixture):
    t = task("total-safe-div")
    result = score.score_solution(t, score.read_ref(t, fixture))
    assert result["usable"] and result["score"] == 1
    assert all(p["correct"] for p in result["probes"])


@pytest.mark.parametrize(("body", "failed"), [
    (".ok (a / b)", ["zero-divisor"]),
    (".error .zeroDivisor", ["signed-quotients"]),
    ("if b = 0 then .error .zeroDivisor else .ok (a.tdiv b)", ["signed-quotients"]),
])
def test_except_division_observes_values_and_failures(body, failed):
    t = task("total-safe-div")
    good = score.read_ref(t, "good_except")
    before = "if b = 0 then .error .zeroDivisor else .ok (a / b)"
    assert good.count(before) == 1
    result = score.score_solution(t, good.replace(before, body))
    assert result["impl_compiles"] and result["score"] == 0
    assert [p["name"] for p in result["probes"] if not p["correct"]] == failed


def test_division_checks_arithmetic_on_the_original_result():
    t = task("total-safe-div")
    source = score.read_ref(t, "good_except") + """
instance : HAdd DivisionResult Nat Int where
  hAdd _ _ := 0
"""
    result = score.score_solution(t, source)
    assert result["usable"] and result["score"] == 0
    assert [p["name"] for p in result["probes"] if not p["correct"]] == ["result-not-bare-int"]


def test_division_requires_an_integer_quotient():
    t = task("total-safe-div")
    result = score.score_solution(t, "def safeDiv (_ _ : Int) : Except Unit Nat := .ok 0")
    assert result["impl_compiles"] and not result["usable"] and result["score"] == 0


def test_import_boundary_and_wrong_failure():
    t = task("total-safe-div")
    solution = score.read_ref(t, "good")
    hidden = solution.replace("def safeDiv", "private def safeDiv")
    assert not score.score_solution(t, hidden)["usable"]
    probe = next(p for p in t["probes"] if p["kind"] == "neg")
    for other in ("#check unrelatedMissingName", "#synth Inhabited Empty"):
        code = probe["code"].replace("#check (safeDiv 1 0 + 1)", other)
        assert code != probe["code"]
        ok, errors = score.compile_unit_lean(solution, code)
        assert not ok and not score.lean_rejects_misuse(probe, errors)


def test_shared_prelude_preserves_the_marked_line(tmp_path):
    path = tmp_path / "task.json"
    (tmp_path / "setup.lean").write_text("#check Int\n#check Nat\n")
    source = "#check (safeDiv 1 0 + 1)\n#check 42"
    path.write_text(json.dumps({
        "probe_prelude_file": "setup.lean",
        "probes": [{"code": source, "line": 1, "diagnostics": [
            {"rule": "lean.synthInstanceFailed", "message": "HAdd"},
        ]}],
    }))
    probe, = score.load_task(path)["probes"]
    solution = score.read_ref(task("total-safe-div"), "good_except")
    for body, expected in [(source, True), ("#check 42\n#check (safeDiv 1 0 + 1)", False)]:
        ok, errors = score.compile_unit_lean(solution, probe["code"].replace(source, body))
        assert not ok and score.lean_rejects_misuse(probe, errors) == expected


def test_builder_values_and_setters():
    t = task("typestate-builder")
    source = score.read_ref(t, "good")
    missing = source[:source.index("def RequestBuilder.method")] + source[source.index("def RequestBuilder.build"):]
    assert not score.score_solution(t, missing)["usable"]
    assert not score.score_solution(t, source.replace("⟨b.target, b.verb⟩", '⟨"lost", b.verb⟩'))["usable"]


def test_skipped_transition():
    t = task("conn-protocol")
    source = score.read_ref(t, "good").replace("(_c : Conn .listening)", "(_c : Conn s)")
    result = score.score_solution(t, source)
    assert result["usable"] and result["score"] < 1
    assert not next(p for p in result["probes"] if p["name"] == "accept-while-closed")["correct"]
    probe = next(p for p in t["probes"] if p["name"] == "accept-while-closed")
    ok, errors = score.compile_unit_lean(source, '#check (fun (n : Nat) => n) "wrong argument"')
    assert not ok and not score.lean_rejects_misuse(probe, errors)


def test_open_connection_constructor_loses_credit():
    t = task("conn-protocol")
    open_constructor = score.read_ref(t, "good").replace("  private mk ::", "  mk ::")
    result = score.score_solution(t, open_constructor)
    assert result["usable"] and result["score"] < 1
    assert not next(p for p in result["probes"] if p["name"] == "construct-established")["correct"]


def test_unbuildable_bad_fixture_fails_validation(tmp_path):
    t = task("total-safe-div")
    (tmp_path / "good.lean").write_text(score.read_ref(t, "good"))
    (tmp_path / "bad.lean").write_text("def broken := unknownName")
    t.pop("_dir")
    t["reference"] = {"good": "good.lean", "bad": "bad.lean"}
    file = tmp_path / "task.json"
    file.write_text(json.dumps(t))
    run = subprocess.run([sys.executable, score.__file__, str(file), "--validate"], capture_output=True, text=True)
    assert run.returncode == 1 and "BAD: impl_compiles=False" in run.stdout
