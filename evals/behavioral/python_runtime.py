"""Run a Python evaluation probe in a disposable CPython container."""

import json
import os
import shutil
import subprocess
import uuid
from functools import cache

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


@cache
def container_engine() -> str:
    preferred = os.environ.get("VT_CONTAINER_ENGINE")
    for engine in ([preferred] if preferred else ["docker", "podman"]):
        if not shutil.which(engine):
            continue
        if subprocess.run([engine, "info"], capture_output=True, timeout=30).returncode:
            continue
        if subprocess.run([engine, "image", "inspect", IMAGE], capture_output=True).returncode:
            subprocess.run([engine, "pull", IMAGE], check=True, timeout=240)
        return engine
    raise RuntimeError("Python value probes need a running Docker or Podman engine.")


def run_python_probe(solution: str, probe: str) -> bool:
    engine = container_engine()
    name = f"vibe-python-{uuid.uuid4().hex}"
    command = [engine, "run", "--rm", "--name", name, "--pull=never", "--interactive",
               "--network=none", "--read-only", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--user=65534:65534",
               "--memory=128m", "--pids-limit=32", "--ulimit=cpu=4:5",
               "--log-driver=none", IMAGE, "python", "-IBS", "-c", DRIVER]
    try:
        proc = subprocess.run(command, input=json.dumps([solution, probe]), text=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    except subprocess.TimeoutExpired:
        subprocess.run([engine, "rm", "--force", name], capture_output=True, timeout=30)
        return False
    if proc.returncode in (125, 126, 127):
        raise RuntimeError(f"{engine} could not run the Python probe (exit {proc.returncode})")
    return proc.returncode == 42
