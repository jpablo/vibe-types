import json
import re
import shutil
from pathlib import Path

import pytest

import sync_tenets as tenets
from check_release import check_navigation


@pytest.fixture
def project(tmp_path):
    source = tenets.ROOT
    links = json.loads((source / "docs/tenet-links.json").read_text())
    paths = [Path("README.md"), Path("docs/core-tenets.md"), Path("docs/tenet-links.json"),
             Path("plugin/skills/core-tenets/SKILL.md")]
    for lang, rules in links.items():
        base = Path("plugin/skills") / lang
        paths.append(base / "SKILL.md")
        paths.extend(base / name for group in rules.values() for name in group)
    for path in paths:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / path, tmp_path / path)
    return tmp_path


@pytest.mark.parametrize("change", ["missing", "duplicate", "out-of-order", "duplicate title",
                                    "empty summary", "no cost", "two costs", "empty extra cost", "tool"])
def test_invalid_source_cannot_update_copies(project, change):
    path = project / "docs/core-tenets.md"
    body = path.read_text()
    rule = re.search(r"^12\. .+$", body, re.M)[0]
    next_title = re.search(r"^13\. \*\*(.+?)\*\*", body, re.M)[1]
    replacements = {
        "missing": (rule, ""), "duplicate": (rule, rule + "\n" + rule),
        "out-of-order": (rule, rule.replace("12.", "13.", 1)),
        "duplicate title": (rule, re.sub(r"\*\*.+?\*\*", f"**{next_title}**", rule, count=1)),
        "empty summary": (rule, rule.split("** ")[0] + "**  "),
        "empty extra cost": ("**Cost rule.**", "**Cost rule.**\n**Cost rule.**"),
        "no cost": ("**Cost rule.**", "**Advice.**"),
        "two costs": ("**Cost rule.**", "**Cost rule.** First.\n**Cost rule.**"),
        "tool": (rule, rule + " Use Rust."),
    }
    before, after = replacements[change]
    path.write_text(body.replace(before, after))
    core = project / "plugin/skills/core-tenets/SKILL.md"
    initial = core.read_bytes()
    with pytest.raises(ValueError):
        tenets.sync(project, write=True)
    assert core.read_bytes() == initial


def test_paired_drift_and_preamble_are_detected_and_repaired(project):
    core = Path("plugin/skills/core-tenets/SKILL.md")
    readme = Path("README.md")
    for path in (core, readme):
        file = project / path
        file.write_text(file.read_text().replace("Record a write as unknown if its reply is lost.",
                                                 "A lost reply proves failure."))
    assert set(tenets.sync(project)) == {core, readme}
    path = project / core
    path.write_text(path.read_text().replace("\n**Cost rule.", "\nUse Rust and [notes](missing.md).\n\n**Cost rule."))
    tenets.sync(project, write=True)
    assert tenets.sync(project) == []
    assert path.read_bytes() == (tenets.ROOT / core).read_bytes()


@pytest.mark.parametrize("damage", ["guide prose", "lost link", "renamed cost"])
def test_repair_preserves_language_material(project, damage):
    lang = Path("plugin/skills/python/SKILL.md")
    target = project / (Path("README.md") if damage == "renamed cost" else lang)
    old, new = {
        "guide prose": ("Record a write as unknown if its reply is lost.", "Drop timeouts."),
        "lost link": (" → [UC21](usecases/UC21-concurrency.md)", ""),
        "renamed cost": ("**Cost rule.**", "**Advice.**"),
    }[damage]
    target.write_text(target.read_text().replace(old, new, 1))
    assert tenets.sync(project, write=True) == [target.relative_to(project)]
    assert target.read_bytes() == (tenets.ROOT / target.relative_to(project)).read_bytes()


def test_invalid_source_pointer_and_duplicate_section_fail(project):
    links = project / "docs/tenet-links.json"
    original = links.read_text()
    links.write_text(original.replace("usecases/UC21-concurrency.md", "../outside.md"))
    with pytest.raises(ValueError, match="link"):
        tenets.sync(project)
    links.write_text(original)
    path = project / "plugin/skills/lean/SKILL.md"
    path.write_text(path.read_text() + "\n## Core tenets\n")
    with pytest.raises(ValueError, match="section"):
        tenets.sync(project)


def test_core_only_install_resolves_links_inside_its_own_copy(tmp_path):
    source = tmp_path / "source/core-tenets"
    installed = tmp_path / "project/.agents/skills/core-tenets"
    source.mkdir(parents=True)
    installed.mkdir(parents=True)
    (source / "notes.md").write_text("# Notes\n")
    for target, error in [("notes.md", "missing local resource"), ("#wrong", "missing heading"),
                          ("../python/SKILL.md", "missing local resource"), ("#core-tenets", None)]:
        for folder in (source, installed):
            (folder / "SKILL.md").write_text(f"# Core tenets\n\n[Read more]({target})\n")
        if error:
            with pytest.raises(ValueError, match=error):
                check_navigation(installed, source)
        else:
            check_navigation(installed, source)


def test_cleanup_rule_keeps_its_python_and_typescript_worked_examples(project):
    guides = tenets.rendered(project)
    for name in ("python", "typescript"):
        body = guides[project / "plugin/skills" / name / "SKILL.md"]
        rule = next(line for line in body.splitlines() if line.startswith("12. **"))
        assert "[UC21](usecases/UC21-concurrency.md)" in rule


def test_standalone_skill_has_every_line_of_the_full_tenets(project):
    core = project / "plugin/skills/core-tenets/SKILL.md"
    body = tenets.rendered(project)[core]
    source = (project / "docs/core-tenets.md").read_text().split("\n---\n", 1)[1]
    assert "**Terms**" in body
    assert [line for line in source.splitlines() if line.strip() and line not in body.splitlines()] == []
    assert " → " not in body
