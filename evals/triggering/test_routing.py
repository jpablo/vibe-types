import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

import run_triggering as routing


def replay(project, patterns, events, status=0):
    stream = "\n".join(map(json.dumps, events))
    command = [sys.executable, "-c", "import sys; print(sys.argv[1]); sys.exit(int(sys.argv[2]))",
               stream, str(status)]
    popen = subprocess.Popen
    with patch.object(routing.subprocess, "Popen", side_effect=lambda args, **kw: popen(command, **kw)):
        return routing.detect_fired("routing test", patterns, project, 5, None)


def block(kind, **fields):
    return {"type": "stream_event", "event": {"type": kind, **fields}}


def test_exact_skill_and_candidate_file_after_streaming(tmp_path):
    patterns = routing.install_menu(tmp_path, {"core-tenets": "Shared design rules."})
    name = next(key for key in patterns if not Path(key).is_absolute())
    entry = tmp_path / ".claude/skills" / name / "SKILL.md"
    for tool, fields, expected in [
        ("Skill", {"skill": name}, "core-tenets"),
        ("Read", {"file_path": str(entry.relative_to(tmp_path))}, "core-tenets"),
        ("Skill", {"skill": name + "-other", "args": name}, "none"),
        ("Read", {"file_path": str(tmp_path / "personal/skills/core-tenets/SKILL.md")}, "none"),
    ]:
        arguments = json.dumps(fields)
        events = [block("content_block_start", content_block={"type": "tool_use", "name": tool, "input": {}})]
        events += [block("content_block_delta", delta={"type": "input_json_delta", "partial_json": piece})
                   for piece in (arguments[:-3], arguments[-3:])]
        events.append(block("content_block_stop"))
        assert replay(tmp_path, patterns, events) == expected


def test_installed_names_and_paths_belong_to_the_selected_plugin(tmp_path):
    entry = tmp_path / "cache/skills/core-tenets/SKILL.md"
    entry.parent.mkdir(parents=True)
    entry.touch()
    listing = [{"id": routing.ISOLATE_PLUGIN_ID, "installPath": str(tmp_path / "cache"), "enabled": True}]
    with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, json.dumps(listing))):
        patterns = routing.installed_patterns(["core-tenets"], tmp_path)
        with pytest.raises(ValueError, match="lacks"):
            routing.installed_patterns(["python"], tmp_path)
    for tool, fields in [("Skill", {"skill": "vibe-types:core-tenets"}), ("Read", {"file_path": str(entry)})]:
        call = {"type": "tool_use", "name": tool, "input": fields}
        assert replay(tmp_path, patterns, [{"type": "assistant", "message": {"content": [call]}}]) == "core-tenets"
    assert routing.selected("Skill", {"skill": "core-tenets"}, patterns, tmp_path) == "none"


def test_successful_text_is_none_but_errors_have_no_score(tmp_path):
    assert replay(tmp_path, {}, [{"type": "result", "subtype": "success"}]) == "none"
    for events, code in [([], 1), ([block("message_stop")], 0),
                         ([{"type": "result", "subtype": "error", "is_error": True}], 1),
                         ([{"type": "result", "subtype": "success"}], 1)]:
        with pytest.raises(RuntimeError):
            replay(tmp_path, {}, events, code)
    start = block("content_block_start", content_block={"type": "tool_use", "name": "Skill", "input": {}})
    with pytest.raises(ValueError, match="Missing complete Skill"):
        replay(tmp_path, {}, [start, {"type": "result", "subtype": "success"}])
    with patch.object(routing, "detect_fired", side_effect=TimeoutError("clock")):
        with pytest.raises(RuntimeError, match="failed"):
            routing.run_eval([{"id": "q", "query": "unrelated", "expected": "none"}],
                             ["core-tenets"], "candidate", {"core-tenets": "Review designs."},
                             1, 1, 1, None, False)


def test_empty_selection_is_a_cli_error(tmp_path, monkeypatch):
    path = tmp_path / "queries.json"
    path.write_text(json.dumps({"skills": ["core-tenets"], "queries": [
        {"id": "q", "query": "Schedule a meeting", "expected": "none"}]}))
    monkeypatch.setattr(sys, "argv", ["routing", "--queries", str(path), "--only", "core-tenets"])
    with pytest.raises(SystemExit) as error:
        routing.main()
    assert error.value.code == 2


def test_core_design_and_implementation_controls_are_in_the_live_query_set():
    spec = json.loads(Path(routing.__file__).with_name("queries.json").read_text())
    assert set(spec["skills"]) == set(routing.DEFAULT_SKILLS)
    cases = {q["id"]: q["expected"] for q in spec["queries"] if q["id"].startswith("core-")}
    assert cases == {"core-design": "core-tenets", "core-wire": "core-tenets",
                     "core-unsupported": "core-tenets", "core-explicit": "core-tenets",
                     "core-target-rust": "rust", "core-unrelated": "none"}
