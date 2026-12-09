"""Run emitted ES modules in Node using the same limits as the Python probes."""

from pathlib import Path

from container_runtime import run_container_probe

IMAGE = "docker.io/library/node:22.22.3-alpine@sha256:e58326d0d441090181ac150dc2078d3e2cf6a0d42e809aebba3ef5880935ffdd"

DRIVER = """
import { readFileSync, writeFileSync } from "node:fs";
const [solution, probe] = JSON.parse(readFileSync(0, "utf8"));
writeFileSync("/work/package.json", '{"type":"module"}');
writeFileSync("/work/solution.js", solution);
writeFileSync("/work/probe.js", probe);
let completed = false;
process.on("exit", () => { if (!completed) process.exitCode = 1; });
await import("file:///work/probe.js");
completed = true;
process.exitCode = 42;
"""


def run_node_probe(solution: str, probe: str, dependencies: Path) -> bool:
    mounts = ("--tmpfs", "/work:rw,noexec,size=4m,mode=1777",
              "--mount", f"type=bind,src={dependencies},dst=/node_modules,readonly")
    return run_container_probe("typescript", IMAGE, ["node", "--unhandled-rejections=strict", "--input-type=module", "-e", DRIVER],
                               [solution, probe], mounts=mounts)
