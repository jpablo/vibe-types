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


def test_import_boundary_and_wrong_failure():
    t = task("total-safe-div")
    solution = score.read_ref(t, "good")
    hidden = solution.replace("def safeDiv", "private def safeDiv")
    assert not score.score_solution(t, hidden)["usable"]
    probe = next(p for p in t["probes"] if p["kind"] == "neg")
    ok, errors = score.compile_unit_lean(solution, "#check unrelatedMissingName")
    assert not ok and not score.lean_rejects_misuse(probe, errors)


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
