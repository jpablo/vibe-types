from pathlib import Path

import pytest

import score

TASK = score.load_task(Path(__file__).parent / "tasks/core-tenets/wire-format.json")


@pytest.mark.parametrize(("case", "old", "new"), [
    ("v1-writer-v2-reader", 'event.get("priority", 5)', 'event.get("priority", 0)'),
    ("v2-writer-v1-reader", "str(job_id)", "str(int(float(job_id)))"),
    ("new-writer-old-relay", "    return payload",
     '    return json.dumps({k: v for k, v in json.loads(payload).items() if k in ("id", "kind", "priority")})'),
    ("invalid-wire-values", "type(priority) is not int", "not isinstance(priority, int)"),
    ("invalid-wire-values", "job_id >= 2**64 or ", ""),
])
def test_wire_compatibility_faults(case, old, new):
    good = score.read_ref(TASK, "good")
    assert good.count(old) == 1
    selected = [p for p in TASK["probes"] if p["kind"] == "pos" or p["name"] == case]
    result = score.score_solution({**TASK, "probes": selected}, good.replace(old, new))
    assert result["usable"] and result["score"] == 0
    assert [p["name"] for p in result["probes"] if not p["correct"]] == [case]
