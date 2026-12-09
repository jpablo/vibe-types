"""Run a Python evaluation probe in a disposable CPython container."""

from container_runtime import run_container_probe

IMAGE = "docker.io/library/python:3.14.7-slim@sha256:51dafde81dbdb6ebde285137a295cf18a47ca95234fe388a343719cb97305b3d"

# Register the solution as an importable module, including for dataclasses.
# A normal early exit from the solution must not count as a completed probe.
DRIVER = """
import json, sys, types
source, probe = json.load(sys.stdin)
module = types.ModuleType("solution")
sys.modules["solution"] = module
try:
    exec(compile(source, "solution.py", "exec"), module.__dict__)
    exec(compile(probe, "probe.py", "exec"), {"__name__": "__main__"})
except SystemExit:
    sys.exit(1)
sys.exit(42)
"""


def run_python_probe(solution: str, probe: str) -> bool:
    return run_container_probe("python", IMAGE, ["python", "-IBS", "-c", DRIVER], [solution, probe])
