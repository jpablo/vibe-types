"""Execute evaluation probes with bounded resources in a disposable container."""

import json
import os
import shutil
import subprocess
import uuid
from functools import cache


@cache
def container_engine(image: str) -> str:
    preferred = os.environ.get("VT_CONTAINER_ENGINE")
    for engine in ([preferred] if preferred else ["docker", "podman"]):
        if not shutil.which(engine):
            continue
        if subprocess.run([engine, "info"], capture_output=True, timeout=30).returncode:
            continue
        if subprocess.run([engine, "image", "inspect", image], capture_output=True).returncode:
            subprocess.run([engine, "pull", image], check=True, timeout=240)
        return engine
    raise RuntimeError("Value probes need a running Docker or Podman engine.")


def run_container_probe(language: str, image: str, args: list[str], sources: list[str], *,
                        mounts: tuple[str, ...] = ()) -> bool:
    engine = container_engine(image)
    name = f"vibe-{language}-{uuid.uuid4().hex}"
    command = [engine, "run", "--rm", "--name", name, "--pull=never", "--interactive",
               "--network=none", "--read-only", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--user=65534:65534",
               "--memory=128m", "--pids-limit=32", "--ulimit=cpu=4:5",
               "--log-driver=none", *mounts, image, *args]
    try:
        proc = subprocess.run(command, input=json.dumps(sources), text=True,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
    except subprocess.TimeoutExpired:
        subprocess.run([engine, "rm", "--force", name], capture_output=True, timeout=30)
        return False
    if proc.returncode in (125, 126, 127):
        raise RuntimeError(f"{engine} could not run the {language} probe (exit {proc.returncode})")
    return proc.returncode == 42
