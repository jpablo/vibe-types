from pathlib import Path

import pytest

from score import load_task, read_ref, score_solution


TASKS = Path(__file__).parent / "tasks/rust"


def test_indexer_checks_values_and_absence():
    task = load_task(TASKS / "safe-index.json")
    stub = "pub fn get(_: &[i32], _: usize) -> Option<i32> { None }"
    assert not score_solution(task, stub)["usable"]
    borrowed = "pub fn get(xs: &[i32], i: usize) -> Result<&i32, ()> { xs.get(i).ok_or(()) }"
    assert score_solution(task, borrowed)["score"] == 1


def test_builder_accepting_convertible_strings_can_serve_a_string_caller():
    task = load_task(TASKS / "typestate-builder.json")
    good = read_ref(task, "good")
    generic = good.replace("self, url: String", "self, url: impl Into<String>").replace("Some(url)", "Some(url.into())")
    assert score_solution(task, generic)["score"] == 1


def test_builder_must_retain_both_fields():
    task = load_task(TASKS / "typestate-builder.json")
    good = read_ref(task, "good")
    original = "Request { url: self.url.unwrap(), method: self.method }"
    assert good.count(original) == 1
    for fields in ('url: String::new(), method: self.method', 'url: self.url.unwrap(), method: None'):
        result = score_solution(task, good.replace(original, "Request { " + fields + " }"))
        assert not result["usable"]


@pytest.mark.parametrize(("state", "method"), [
    ("Closed", "accept"), ("Closed", "send"), ("Listening", "listen"),
    ("Listening", "send"), ("Established", "listen"), ("Established", "accept"),
])
def test_each_wrong_state_is_scored(state, method):
    task = load_task(TASKS / "conn-protocol.json")
    bad_probe = next(p for p in task["probes"] if p["name"] == f"{method}-while-{state.lower()}")
    task["probes"] = [task["probes"][0], bad_probe]
    extra_arg = ", _: &str" if method == "send" else ""
    source = read_ref(task, "good") + f"\nimpl Conn<{state}> {{ pub fn {method}(self{extra_arg}) {{}} }}"
    result = score_solution(task, source)
    assert result["usable"] and result["score"] == 0


@pytest.mark.parametrize("code", [
    "let _ = get(&[1], 7) + 1;\nlet _ = 0;",  # expected error code on the wrong line
    "let n: u8 = false;",  # wrong diagnostic on the designated line
])
def test_unrelated_rust_errors_do_not_prove_the_invariant(code):
    task = load_task(TASKS / "safe-index.json")
    task["probes"][-1]["code"] = code
    result = score_solution(task, read_ref(task, "good"))
    assert result["usable"] and result["score"] == 0
