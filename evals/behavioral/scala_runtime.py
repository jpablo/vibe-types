"""Compile a public Scala caller separately and run value checks in a disposable JVM."""
from __future__ import annotations

import os
import tempfile
import textwrap
import uuid
from pathlib import Path

from container_runtime import run_container_probe
import verify_scala

IMAGE = "docker.io/library/eclipse-temurin:21-jre@sha256:deee19a121792ea973a52def16ed7c845f981a594df0d6a2720023b0d1ea256b"
CALLER_HEADER = "@main def runProbe(): Unit =\n  import sol.*\n"


def run_jvm(classpath: str, marker: str) -> bool:
    mounts = []
    locations = []
    for i, entry in enumerate(classpath.split(os.pathsep)):
        path = Path(entry).resolve(strict=True)
        location = f"/cp/entry{i}" + (".jar" if path.is_file() else "")
        mounts.extend(["--mount", f"type=bind,src={path},dst={location},readonly"])
        locations.append(location)
    # The JVM must return normally AND reach the last line of the caller.
    run = ('java -Xmx48m -XX:+UseSerialGC -XX:ActiveProcessorCount=1 -XX:-UsePerfData '
           '-cp "$1" runProbe > /tmp/output && grep -Fxq "$2" /tmp/output && exit 42\nexit 1')
    return run_container_probe("scala", IMAGE, ["sh", "-c", run, "probe", ":".join(locations), marker], [],
                               mounts=("--tmpfs", "/tmp:rw,noexec,size=4m,mode=1777", *mounts))


def check_scala_probe(solution: str, probe: str, *, execute: bool = False) -> tuple[bool, list, bool | None]:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        module = folder / "Solution.scala"
        module.write_text("object sol {\n" + textwrap.indent(solution, "  ") + "\n}\n", encoding="utf-8")
        files = [module]
        marker = uuid.uuid4().hex
        if probe:
            caller = folder / "Probe.scala"
            footer = f'  println("{marker}")' if execute else "  ()"
            caller.write_text(CALLER_HEADER + textwrap.indent(probe, "  ") + "\n" + footer + "\n", encoding="utf-8")
            files.append(caller)
        result = verify_scala.check_files(files, classpath=execute)
        if not result["ran"]:
            raise RuntimeError(f"Scala compiler failed: {result['raw_stderr']}")
        passed = run_jvm(result["classpath"], marker) if execute and result["ok"] else None
        return result["ok"], result["errors"], passed


def rejects_misuse(probe: dict, errors: list) -> bool:
    line = probe.get("line", len(probe["code"].splitlines())) + CALLER_HEADER.count("\n")
    return bool(errors) and all(Path(e["file"]).name == "Probe.scala" and e["line"] == line
                                and e["rule"] in probe["rules"] for e in errors)
