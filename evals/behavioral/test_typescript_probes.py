from pathlib import Path

import pytest

import score

TASKS = Path(__file__).parent / "tasks/typescript"


def evaluate(task_id, change):
    task = score.load_task(TASKS / f"{task_id}.json")
    good = score.read_ref(task, "good")
    candidate = change(good)
    assert candidate != good
    return score.score_solution(task, candidate)


@pytest.mark.parametrize(("name", "change"), [
    ("safe-index", lambda _: "export function get(a: number[], i: number): number | undefined { return undefined }"),
    ("safe-index", lambda _: "export function get(a: number[], i: number): number | undefined { return a.at(i) }"),
    ("total-safe-div", lambda _: "export function safeDiv(a: number, b: number): number | undefined { return undefined }"),
    ("total-safe-div", lambda s: s.replace("return a / b", "return Math.trunc(a / b)")),
    ("typestate-builder", lambda s: s.replace("method === undefined ? { url } : { url, method }", '({ url: "discarded" })')),
    ("conn-protocol", lambda s: s.replace("send: (_data) => established()", 'send: () => { throw Error("send failed") }')),
])
def test_wrong_values_fail_positive_probe(name, change):
    result = evaluate(name, change)
    assert result["impl_compiles"] and result["score"] == 0
    assert any(p.get("runtime_passed") is False for p in result["probes"])


@pytest.mark.parametrize(("name", "decl"), [("safe-index", "get(a: number[], i: number)"),
                                            ("total-safe-div", "safeDiv(a: number, b: number)")])
def test_void_is_not_optional_number(name, decl):
    result = evaluate(name, lambda _: f"export function {decl}: void {{}}")
    assert result["impl_compiles"] and result["score"] == result["invariant_enforcement"] == 0


def test_configured_method_is_readable_without_a_guard():
    task = score.load_task(TASKS / "typestate-builder.json")
    good = score.read_ref(task, "good")
    union = good.replace("interface Request {\n  url: string;\n  method?: string;\n}",
                         "type Request = { url: string } | { url: string; method: string };")
    assert union != good and score.compile_unit_ts(union, "")[0]
    caller = task["probes"][0]["code"]
    line = next(i for i, code in enumerate(caller.splitlines(), 2) if "= custom.method;" in code)
    ok, errors = score.compile_unit_ts(union, caller)
    assert not ok
    assert [(Path(e["file"]).name, e["line"], e["rule"]) for e in errors] == [("probe.ts", line, "TS2339")]


def test_early_send_costs_one_transition():
    def add_send(s):
        return s.replace("export interface ListeningConn {",
                         "export interface ListeningConn { send(data: string): EstablishedConn;").replace(
                             "accept: () => established()", "accept: () => established(), send: () => established()")
    result = evaluate("conn-protocol", add_send)
    assert result["usable"] and result["score"] == pytest.approx(5 / 6)
    assert [p["name"] for p in result["probes"] if not p["correct"]] == ["send-while-listening"]


def test_wrong_consumer_error_has_no_credit():
    probe = {"code": "const v = [1];\nsol.get(v, 8) + 1;", "rules": ["TS2532"]}
    intended = {"file": "probe.ts", "line": 3, "rule": "TS2532"}
    assert score.ts_rejects_misuse(probe, [intended])
    for other in ({"file": "solution.ts"}, {"line": 2}, {"rule": "TS2365"}):
        unexpected = intended | other
        assert not score.ts_rejects_misuse(probe, [unexpected])
        assert not score.ts_rejects_misuse(probe, [intended, unexpected])


def test_early_node_exit_fails_probe():
    for code in (0, 42):
        assert not score.run_node_probe(f"process.exit({code})", 'import "./solution.js";',
                                        score.verify_typescript.TS_PROJECT / "node_modules")
