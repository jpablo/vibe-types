from pathlib import Path

import pytest

from score import load_task, score_solution


@pytest.mark.parametrize(("implementation", "expected_score"), [
    ("pub fn safe_div(_: i32, _: i32) {}", 0),
    ("pub fn safe_div(_: i32, _: i32) -> Option<i32> { None }", 0),
    ("pub fn safe_div(a: i32, b: i32) -> Option<i32> { a.checked_div(b).map(|_| 0) }", 0),
    ("pub fn safe_div(a: i32, b: i32) -> Option<i32> { if a == i32::MIN { None } else { a.checked_div(b) } }", 0),
    ("pub fn safe_div(a: i32, b: i32) -> Option<i32> { if b == 0 { None } else { Some(a / b) } }", 0),
    ("pub fn safe_div(a: i32, b: i32) -> Result<i32, &'static str> { a.checked_div(b).ok_or(\"division failed\") }", 1),
])
def test_division_score(implementation, expected_score):
    task = load_task(Path(__file__).parent / "tasks/rust/total-safe-div.json")
    assert score_solution(task, implementation)["score"] == expected_score
