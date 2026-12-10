from pathlib import Path

import pytest

import score

TASKS = Path(__file__).parent / "tasks/scala3"


def grade(name, change):
    task = score.load_task(TASKS / f"{name}.json")
    source = score.read_ref(task, "good")
    candidate = change(source)
    assert candidate != source
    return score.score_solution(task, candidate)


@pytest.mark.parametrize(("name", "change"), [
    ("safe-index", lambda s: s.replace("items.lift(index)", "None")),
    ("total-safe-div", lambda s: s.replace("if b == 0 then None else Some(a / b)", "Some(a / b)")),
    ("typestate-builder", lambda s: s.replace("Request(b.state.value, b.methodOpt)", 'Request("discarded", None)')),
    ("typestate-builder", lambda s: s.replace("def method(method:", "def ignored(method:")),
    ("conn-protocol", lambda s: s.replace("Conn[Established] = c", 'Conn[Established] = throw Exception("send")')),
])
def test_wrong_public_behavior(name, change):
    r = grade(name, change)
    assert r["impl_compiles"] and not r["usable"] and r["score"] == 0


@pytest.mark.parametrize(("task_id", "method", "call"), [
    ("typestate-builder", "build", 'RequestBuilder().url("/jobs").build()'),
    ("conn-protocol", "listen", "Conn.closed().listen()"),
    ("conn-protocol", "accept", "Conn.closed().listen().accept()"),
])
def test_required_empty_argument_list(task_id, method, call):
    task = score.load_task(TASKS / f"{task_id}.json")
    good = score.read_ref(task, "good")
    declaration = f"def {method}()"
    assert good.count(declaration) == 1
    candidate = good.replace(declaration, f"def {method}")
    compiled, errors = score.compile_unit_scala(candidate, f"val value = {call}")
    assert not compiled
    assert [(Path(e["file"]).name, e["line"], e["rule"]) for e in errors] == [("Probe.scala", 3, "E050")]
    assert method in errors[0]["message"]


def test_early_send_loses_one_transition():
    extra = '\n  extension (c: Conn[Listening])\n    @scala.annotation.targetName("earlySend") def send(data: String): Conn[Listening] = c\n'
    r = grade("conn-protocol", lambda s: s + extra)
    assert r["usable"] and r["score"] == pytest.approx(5 / 6)
    assert [p["name"] for p in r["probes"] if not p["correct"]] == ["send-while-listening"]


def test_caller_macro_compiles_and_runs():
    macro = "import scala.quoted.*\ninline def fixed: Int = " + chr(36) + "{ impl }\ndef impl(using Quotes): Expr[Int] = Expr(42)"
    assert score.scala_runtime.check_scala_probe(macro, "assert(fixed == 42)", execute=True) == (True, [], True)


@pytest.mark.parametrize("code", [0, 42])
def test_early_jvm_exit_fails(code):
    compiled, _, passed = score.scala_runtime.check_scala_probe(f"def stop(): Unit = sys.exit({code})", "stop()", execute=True)
    assert compiled and not passed


def test_rejection_requires_the_declared_error_in_the_external_caller():
    probe = {"code": "val c = Conn.closed()\nc.send(\"early\")", "rules": ["E008", "E172"]}
    intended = {"file": "Probe.scala", "line": 4, "rule": "E008"}
    assert score.scala_runtime.rejects_misuse(probe, [intended])
    for other in ({"file": "Solution.scala"}, {"line": 3}, {"rule": "E006"}):
        bad = intended | other
        assert not score.scala_runtime.rejects_misuse(probe, [bad])
        assert not score.scala_runtime.rejects_misuse(probe, [intended, bad])
