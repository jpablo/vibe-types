"""Execute the guide's marked examples with the same interpreter as the static checks."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugin/skills/verify-markdown-snippets/scripts"))
from extract_snippets import extract
from verify_python import run_pyright

GUIDE = ROOT / "plugin/skills/python"
EXAMPLES = [
    pytest.param(s["source"], id=f"{p.stem}-L{s['line']}")
    for section in ("catalog", "usecases")
    for p in sorted((GUIDE / section).glob("*.md"))
    for s in extract(p.read_text())
    if s["language"] == "python" and "run" in s["attributes"]
]


@pytest.mark.parametrize("source", EXAMPLES)
def test_published_example(source, tmp_path):
    subprocess.run([sys.executable, "-I", "-c", source], cwd=tmp_path, check=True, timeout=8)


def test_new_message_variant_requires_a_handler():
    path = GUIDE / "usecases/UC01-invalid-states.md"
    source, = (s["source"] for s in extract(path.read_text()) if "def parse_message(" in s["source"])
    extended = source.replace("type Message = Queued | Done | Invalid",
                              "class Cancelled: pass\ntype Message = Queued | Done | Invalid | Cancelled")
    line = extended.splitlines().index("    match message:") + 1
    report = run_pyright(extended)
    assert report["ran"]
    assert any(e["rule"] == "reportMatchNotExhaustive" and e["line"] == line
               and "Cancelled" in e["message"] for e in report["errors"])


def test_geometry_module_visibility(tmp_path):
    page = GUIDE / "catalog/T21-encapsulation.md"
    source, = (s["source"] for s in extract(page.read_text()) if s["source"].startswith("# geometry.py"))
    (tmp_path / "geometry.py").write_text(source)
    consumer = """import sys
sys.path.insert(0, ".")
from geometry import *
assert set(globals()) >= {"Circle", "area"} and "_area_impl" not in globals()
from geometry import _area_impl
circle = Circle(2.0)
assert area(circle) == _area_impl(2.0)
try:
    circle.radius = 5.0
except AttributeError:
    pass
else:
    raise AssertionError("Assigned to a getter-only property")
"""
    subprocess.run([sys.executable, "-I", "-c", consumer], cwd=tmp_path, check=True, timeout=8)
