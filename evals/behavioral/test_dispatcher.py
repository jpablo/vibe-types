import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import run_behavioral as runner
import score


TASK = score.load_task(Path(__file__).parent / "tasks/core-tenets/dispatcher.json")


@pytest.mark.parametrize(("case", "old", "new"), [
    ("missing-reply", 'state = "unknown"', 'state = "rejected"'),
    ("missing-reply", "if job_id in states:", 'if states.get(job_id) not in (None, "unknown"):'),
    ("overlapping-delivery", '    states[job_id] = "pending"\n', ""),
    ("shutdown", "        close()", "        pass"),
    ("shutdown", "return list(await asyncio.shield(results))",
                 "return [None for _ in await asyncio.shield(results)]"),
    ("cancel-shutdown", "return list(await asyncio.shield(results))", "return list(await results)"),
    ("display-label", "return label", "return label.strip()"),
])
def test_each_behavior_fails_on_its_own(case, old, new):
    good = score.read_ref(TASK, "good")
    assert good.count(old) == 1
    task = {**TASK, "probes": [p for p in TASK["probes"] if p["kind"] == "pos" or p["name"] == case]}
    result = score.score_solution(task, good.replace(old, new))
    assert result["usable"]
    assert result["invariant_enforcement"] == 0


def test_skill_and_no_skill_conditions_share_the_dispatcher_prompt(monkeypatch):
    installed = []
    def capture(args, *, cwd, env, **kwargs):
        assert args[args.index("--setting-sources") + 1] == "project"
        assert env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] == "1"
        assert TASK["prompt"] in args[2]
        installed.append([entry.read_bytes() for entry in Path(cwd).rglob("SKILL.md")])
        return subprocess.CompletedProcess(args, 0, "```python\npass\n```")

    with patch.object(subprocess, "run", side_effect=capture):
        for condition in (True, False):
            assert runner.rollout_claude(TASK, condition, None, 5).strip() == "pass"
    assert installed == [[(runner.skill_path("core-tenets") / "SKILL.md").read_bytes()], []]

    messages = []
    def completion(**kwargs):
        messages.append(kwargs["messages"])
        message = SimpleNamespace(content="```python\npass\n```")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    for condition in (True, False):
        assert runner.rollout_openai(TASK, condition, "model", None, "", 0, 5).strip() == "pass"
    assert messages[0][1] == messages[1][1]
    assert messages[0][0]["content"] == (messages[1][0]["content"] +
        "\n\nApply the following type-safety guidance:\n\n" + runner.skill_body("core-tenets"))


def test_unusable_baseline_cannot_create_a_performance_gain(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["eval", "--skill", "core-tenets", "--task", "dispatcher", "--runs", "1", "--out", str(tmp_path)])
    monkeypatch.setattr(runner, "rollout", lambda task, with_skill, *args: "valid" if with_skill else "invalid")
    monkeypatch.setattr(score, "score_solution", lambda task, src: {
        "usable": src == "valid", "invariant_enforcement": 1.0 if src == "valid" else 0.0})
    assert runner.main() == 0
    report = json.loads(next(tmp_path.glob("*/report.json")).read_text())
    summary = report["summary"]["core-tenets/dispatcher"]
    assert summary["with"]["enforcement_mean"] == 1.0
    assert summary["without"]["enforcement_mean"] is None and summary["delta"] is None
