from pathlib import Path
from unittest.mock import patch

import pytest

import score

TASKS = Path(__file__).parent / "tasks/python"


def evaluate(name, change):
    task = score.load_task(TASKS / f"{name}.json")
    good = score.read_ref(task, "good")
    candidate = change(good)
    assert candidate != good
    return score.score_solution(task, candidate)


@pytest.mark.parametrize(("task", "change"), [
    ("safe-index", lambda _: "def get(items: list[int], index: int) -> int | None: return None"),
    ("safe-index", lambda s: s.replace("return items[index]", "return items[index] if index >= 0 else None")),
    ("total-safe-div", lambda _: "def safe_div(a: int, b: int) -> float | None: return None"),
    ("total-safe-div", lambda s: s.replace("a / b", "a // b")),
    ("total-safe-div", lambda s: s.replace("(ZeroDivisionError, OverflowError)", "ZeroDivisionError")),
    ("total-safe-div", lambda s: s.replace("a / b", "float(a) / float(b)")),
    ("typestate-builder", lambda s: s.replace("Request(self._url, self._method)", 'Request("", None)')),
    ("parse-batch", lambda s: s.replace("isinstance(job, str) or not job",
                                        "isinstance(job, str)")),
    ("async-ownership", lambda s: s[:s.index("    async with asyncio.TaskGroup")] +
                        "    a, b = await asyncio.gather(run(first), run(second))\n    return a, b\n"),
])
def test_values_gate_score(task, change):
    result = evaluate(task, change)
    assert result["impl_compiles"] and result["score"] == 0
    assert any(p.get("runtime_passed") is False for p in result["probes"])


def test_caller_cannot_leave_a_shielded_pair_running():
    def detach(source):
        return source.replace("def run_pair(", "def owned_pair(") + (
            "\nasync def run_pair(first: Worker, second: Worker) -> tuple[int, int]:\n"
            "    return await asyncio.shield(owned_pair(first, second))\n"
        )

    result = evaluate("async-ownership", detach)
    assert result["impl_compiles"]
    assert [p["name"] for p in result["probes"] if not p["correct"]] == ["caller-cancellation"]


def test_taskgroup_rejects_general_awaitable():
    result = evaluate("async-ownership", lambda s: s.replace("create_task(run(first))", "create_task(first())"))
    assert not result["impl_compiles"] and result["score"] == 0


def test_reject_each_illegal_state_operation():
    result = evaluate("conn-protocol", lambda s: s.replace("class ListeningConn:",
                      "class ListeningConn:\n    def send(self, data: str) -> None: pass"))
    assert result["usable"] and result["score"] == pytest.approx(5 / 6)
    assert [p["name"] for p in result["probes"] if not p["correct"]] == ["send-while-listening"]


def test_consumer_does_not_share_solution_globals():
    result = evaluate("total-safe-div", lambda _: 'from typing import Final\n_y: Final = "local"\n'
                      'def safe_div(a: int, b: int) -> int: return a // b')
    assert result["impl_compiles"] and result["invariant_enforcement"] == 0


def test_unrelated_diagnostic_cannot_satisfy_negative():
    probe = {"code": 'x: int = "other error"\nsol.get([1], 8) + 1', "rule": "reportOptionalOperand"}
    for file, line, rule in [("solution.py", 3, probe["rule"]), ("probe.py", 2, probe["rule"]),
                             ("probe.py", 3, "reportAssignmentType")]:
        assert not score.python_rejects_misuse(probe, [{"file": file, "line": line, "end_line": line, "rule": rule}])


def test_checker_fault_has_no_score():
    with patch.object(score.verify_python, "check_files", return_value={"ran": False, "raw_stderr": "no files"}):
        with pytest.raises(RuntimeError, match="no files"):
            score.compile_unit_python("x = 1", "sol.x")


def test_exiting_before_assertions_cannot_pass():
    assert not score.run_python_probe("raise SystemExit(0)", "raise AssertionError")
