# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "skills-ref @ git+https://github.com/agentskills/agentskills.git@83021e2be457a9b6679148719c1f6074f0ad975e#subdirectory=skills-ref",
# ]
# ///
"""Check the skills that a user receives from each install method."""

import asyncio
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile

from sync_tenets import rendered

REPO = Path(__file__).resolve().parents[1]
LANGUAGES = ("scala3", "rust", "lean", "typescript", "python")
SKILLS = ("core-tenets", *LANGUAGES)


def run(args: list[str], cwd: Path, env: dict[str, str], *, input_text: str = "") -> str:
    # A regular file also captures large skill lists from CLIs that truncate piped output.
    with TemporaryFile(mode="w+", encoding="utf-8") as out:
        result = subprocess.run(
            args,
            cwd=cwd,
            env=env,
            check=False,
            input=input_text,
            text=True,
            stdout=out,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        out.seek(0)
        output = out.read()
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited with {result.returncode}\n{result.stderr or output}")
    return output


def check_install(project: Path, env: dict[str, str], names=SKILLS) -> Path:
    from skills_ref import validate

    run(["git", "init", "--quiet"], project, env)
    run(
        [
            "npx",
            "--yes",
            "skills@1.10.1",
            "add",
            str(REPO),
            "--agent",
            "codex",
            "opencode",
            "--skill",
            *names,
            "--copy",
            "-y",
        ],
        project,
        env,
    )
    installed = project / ".agents/skills"
    if {p.name for p in installed.iterdir()} != set(names):
        raise ValueError(f"Unexpected selection in {installed}")

    for name in names:
        folder = installed / name
        source = REPO / "plugin/skills" / name
        errors = validate(folder)
        if errors:
            raise ValueError(f"{name}: {'; '.join(errors)}")
        entry = folder / "SKILL.md"
        if entry.read_bytes() != (source / "SKILL.md").read_bytes():
            raise ValueError(f"{name}: the installed entry differs from the source")
        body = entry.read_text(encoding="utf-8")
        if "CLAUDE_PLUGIN_ROOT" in body:
            raise ValueError(f"{name}: the portable entry depends on a Claude plugin path")
        if name in LANGUAGES:
            check_guide_resources(folder, source, body)
        elif body != rendered(REPO)[source / "SKILL.md"]:
            raise ValueError("The installed core-tenets skill differs from the canonical tenets")
        check_navigation(folder, source)
        print(f"  ok    {name}")
    return installed


def check_navigation(folder: Path, source: Path) -> None:
    """Check the links and displayed IDs in the installed guide."""
    standalone = folder.name == "core-tenets"
    pages = [Path("SKILL.md")] if standalone else [Path("SKILL.md"), Path("README.md")]
    for section in ("catalog", "usecases"):
        pages.extend(path.relative_to(source) for path in (source / section).glob("*.md"))
    links: dict[Path, set[Path]] = {}
    local_suffixes = (".md", ".lean") if folder.name == "lean" else (".md",)
    for page in pages:
        links[page] = set()
        installed = (folder / page).read_bytes()
        if installed != (source / page).read_bytes():
            raise ValueError(f"{folder.name}: installed page differs from source: {page}")
        contents = installed.decode("utf-8")
        for match in re.finditer(r"(`?)\[([^\]\n]+)\]\(([^)\s]+)\)(`?)", contents):
            quoted, label, target, end_quote = match.groups()
            path, _, anchor = target.partition("#")
            if "://" in path or (not standalone and path and not path.endswith(local_suffixes)):
                continue
            dest = (folder / page.parent / path if path else folder / page).resolve()
            if not dest.is_relative_to(folder) or not dest.is_file():
                raise ValueError(f"{page}: missing local resource {target}")
            if (standalone or folder.name in {"scala3", "lean"}) and anchor:
                headings = re.findall(r"^#{1,6} (.+)$", dest.read_text(), re.M)
                ids = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
                if anchor not in ids:
                    raise ValueError(f"{page}: missing heading in {target}")
            if not path:
                continue
            links[page].add(dest.relative_to(folder))
            if folder.name in {"scala3", "lean"} and contents.startswith(f"({target})", match.end()):
                raise ValueError(f"{page}: repeated link destination: {target}")
            if (folder.name in {"scala3", "lean"} or page.name.startswith("UC")) and quoted and end_quote:
                raise ValueError(f"{page}: link inside a code span: {target}")
            if folder.name == "python" and re.search(r"(catalog|usecases)/\d+", label):
                raise ValueError(f"{page}: obsolete page number in {label!r}")
            label_id = re.search(r"\b(UC|T)-?(\d+)\b", label)
            file_id = re.match(r"(UC|T)(\d+)-", dest.name)
            if folder.name in {"python", "typescript", "scala3", "lean"} and page == Path("README.md") and file_id:
                start = contents.rfind("\n", 0, match.start()) + 1
                row_id = re.match(r"\| (UC|T)(\d+) \| ", contents[start:match.start()])
                if row_id is None or row_id.groups() != file_id.groups():
                    raise ValueError(f"{page}: table ID disagrees with {target}")
            if label_id and file_id and label_id.groups() != file_id.groups():
                raise ValueError(f"{page}: label {label!r} points to {target}")

    if standalone:
        return
    techniques = {p for p in pages if re.match(r"T\d+-", p.name)}
    cases = {p for p in pages if re.match(r"UC\d+-", p.name)}
    if folder.name in {"python", "typescript", "scala3", "lean"}:
        if missing := (techniques | cases) - links[Path("README.md")]:
            raise ValueError(f"{folder.name} index omits {sorted(missing)}")
    roots = {Path("SKILL.md"): cases, Path("usecases/00-overview.md"): cases}
    if folder.name in {"python", "typescript", "scala3", "lean"}:
        roots[Path("SKILL.md")] = cases | techniques
        roots[Path("catalog/00-overview.md")] = techniques
    if folder.name == "lean":
        if missing := (techniques | cases) - links[Path("SKILL.md")]:
            raise ValueError(f"Lean skill index omits {sorted(missing)}")
        for example in (source / "examples").glob("*.lean"):
            path = example.relative_to(source)
            if (folder / path).read_bytes() != example.read_bytes():
                raise ValueError(f"Installed Lean example differs from source: {path}")
            roots[Path("SKILL.md")].add(path)
    for start, required in roots.items():
        seen = set()
        pending = [start]
        while pending:
            page = pending.pop()
            if page not in seen:
                seen.add(page)
                pending.extend(links.get(page, set()) - seen)
        if missing := required - seen:
            raise ValueError(f"{start}: unreachable {folder.name} pages: {sorted(missing)}")


def check_guide_resources(folder: Path, source: Path, body: str) -> None:
    # Older index entries use code spans. Newer entries link directly to the resource.
    refs = {Path(ref) for ref in re.findall(r"`([^`\n]+\.md)`", body)}
    refs.update(Path(path) for path in re.findall(r"\]\(((?:catalog|usecases)/[^)#\s]+\.md)(?:#[^)]*)?\)", body))
    sections = set()
    for ref in sorted(refs):
        document = (folder / ref).resolve()
        if ref.is_absolute() or not document.is_relative_to(folder):
            raise ValueError(f"{folder.name}: resource is outside the installed skill: {ref}")
        contents = document.read_bytes()
        if not contents.strip() or contents != (source / ref).read_bytes():
            raise ValueError(f"{folder.name}: invalid installed resource {ref}")
        sections.add(document.relative_to(folder).parts[0])
    if missing := {"catalog", "usecases"} - sections:
        raise ValueError(f"{folder.name}: missing resource references for {sorted(missing)}")


async def codex_paths(project: Path) -> set[tuple[str, Path]]:
    trust = f'projects.{json.dumps(str(project))}.trust_level="trusted"'
    proc = await asyncio.create_subprocess_exec(
        "codex",
        "app-server",
        "--listen",
        "stdio://",
        "-c",
        trust,
        cwd=project,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        limit=8 * 1024 * 1024,
    )

    async def request(request_id: int, method: str, params: dict) -> dict:
        packet = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        proc.stdin.write((json.dumps(packet) + "\n").encode())
        await proc.stdin.drain()
        while line := await proc.stdout.readline():
            reply = json.loads(line)
            if reply.get("id") == request_id:
                if "error" in reply:
                    raise RuntimeError(f"Codex {method}: {reply['error']}")
                return reply["result"]
        raise RuntimeError(f"Codex exited before it answered {method}")

    try:
        async with asyncio.timeout(45):
            await request(
                1, "initialize", {"clientInfo": {"name": "release-check", "version": "1"}}
            )
            proc.stdin.write(b'{"jsonrpc":"2.0","method":"initialized","params":{}}\n')
            listing = await request(2, "skills/list", {"cwds": [str(project)], "forceReload": True})
            return {
                (s["name"], Path(s["path"]).resolve())
                for entry in listing["data"]
                for s in entry["skills"]
                if s["enabled"] and s["scope"] == "repo"
            }
    finally:
        proc.stdin.close()
        try:
            await asyncio.wait_for(proc.wait(), timeout=5)
        except TimeoutError:
            proc.kill()
            await proc.wait()


def check_discovery(client: str, paths: set[tuple[str, Path]], installed: Path, names=SKILLS) -> None:
    for name in names:
        expected = installed / name / "SKILL.md"
        if (name, expected) not in paths:
            found = sorted(str(path) for label, path in paths if label == name)
            raise ValueError(f"{client}: expected {expected}, found {found}")
    print(f"  ok    {client} lists the requested project skills at their installed paths ({len(names)} checked)")


def check_claude(project: Path, env: dict[str, str]) -> None:
    catalog = json.loads((REPO / ".claude-plugin/marketplace.json").read_text())
    entry = next(p for p in catalog["plugins"] if p["name"] == "vibe-types")
    plugin_id = f"{entry['name']}@{catalog['name']}"
    run(
        ["claude", "plugin", "install", entry["name"], "--marketplace", str(REPO), "--json"],
        project,
        env,
    )
    plugins = json.loads(run(["claude", "plugin", "list", "--json"], project, env))
    installed = next(p for p in plugins if p["id"] == plugin_id)
    folder = Path(installed["installPath"])
    manifest = json.loads((folder / ".claude-plugin/plugin.json").read_text())
    if installed["version"] != entry["version"] or manifest["version"] != entry["version"]:
        raise ValueError(f"The marketplace and installed plugin versions differ for {plugin_id}")

    # The legacy command must direct Claude to the same installed guide as /vibe-types:scala3.
    alias = (folder / "commands/scala.md").read_text(encoding="utf-8")
    guides = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+/SKILL\.md)", alias)
    if guides != ["skills/scala3/SKILL.md"] or not (folder / guides[0]).is_file():
        raise ValueError(
            "The installed /vibe-types:scala command does not point to the Scala 3 guide"
        )

    # Claude's initialization reply lists the callable commands, including aliases.
    init = {"type": "control_request", "request_id": "menu", "request": {"subtype": "initialize"}}
    output = run(
        [
            "claude",
            "--bare",
            "-p",
            "--no-session-persistence",
            "--setting-sources",
            "",
            "--plugin-dir",
            str(folder),
            "--input-format",
            "stream-json",
            "--output-format",
            "stream-json",
            "--verbose",
        ],
        project,
        env,
        input_text=json.dumps(init) + "\n",
    )
    events = map(json.loads, output.splitlines())
    reply = next(
        e["response"]
        for e in events
        if e["type"] == "control_response" and e["response"]["request_id"] == "menu"
    )
    commands = {c["name"] for c in reply["response"]["commands"]}
    expected = {
        f"vibe-types:{name}" for name in (*SKILLS, "scala", "clean", "verify-markdown-snippets")
    }
    if missing := expected - commands:
        raise ValueError(f"Missing Claude commands: {sorted(missing)}")
    print(f"  ok    {plugin_id} {installed['version']} registers all expected Claude commands")


def main() -> None:
    with TemporaryDirectory(prefix="vibe-types-release-") as tmp:
        work = Path(tmp).resolve()
        project = work / "project"
        project.mkdir()
        env = {
            **os.environ,
            "DISABLE_TELEMETRY": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "CLAUDE_CONFIG_DIR": str(work / "claude"),
            "OPENCODE_TEST_HOME": str(work / "opencode"),
        }
        for kind in ("config", "cache", "data", "state"):
            env[f"XDG_{kind.upper()}_HOME"] = str(work / kind)
        core_project = work / "core-only"
        core_project.mkdir()
        for target, names in ((project, SKILLS), (core_project, ("core-tenets",))):
            installed = check_install(target, env, names)
            check_discovery("Codex", asyncio.run(codex_paths(target)), installed, names)
            listing = json.loads(run(["opencode", "--pure", "debug", "skill"], target, env))
            paths = {(s["name"], Path(s["location"]).resolve()) for s in listing}
            check_discovery("OpenCode", paths, installed, names)
        check_claude(project, env)


if __name__ == "__main__":
    main()
