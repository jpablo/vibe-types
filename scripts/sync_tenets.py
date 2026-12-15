"""Render or check the published tenets from the shared guide and its language links."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("scala3", "rust", "python", "lean", "typescript")
RULE = re.compile(r"^([1-9]\d*)\. \*\*(.+?)\*\* (.+)$")
COST = "**Cost rule.**"
README_LINKS = "[Standalone skill](plugin/skills/core-tenets/SKILL.md) · [Full tenets](docs/core-tenets.md)"


def canonical(source):
    parts = re.split(r"^---$", source, flags=re.M)
    if len(parts) != 2:
        raise ValueError("docs/core-tenets.md needs one divider before the full text")
    full = parts[1].strip()
    intro, terms, body = full.partition("\n\n**Terms**\n")
    if not terms or not intro or "\n" in intro:
        raise ValueError("Expected one introductory paragraph before the glossary")
    lines = body.splitlines()
    costs = [i for i, line in enumerate(lines) if line.startswith(COST)]
    if len(costs) != 1 or not lines[costs[0]].removeprefix(COST).strip():
        raise ValueError("Expected one nonempty cost rule")
    if any(re.match(r"^\d+[.)]", line) for line in lines[:costs[0]]):
        raise ValueError("Numbered rule before the cost rule")
    rules = {}
    titles = set()
    for line in lines[costs[0] + 1:]:
        if not line or line.startswith("    - ") or (not rules and line.startswith("- ")):
            continue
        rule = RULE.fullmatch(line)
        if not rule or int(rule[1]) != len(rules) + 1:
            raise ValueError(f"Invalid or out-of-order tenet: {line}")
        title = rule[2].strip().casefold()
        if not title or title in titles or not rule[3].strip():
            raise ValueError(f"Expected a unique title and a nonempty summary: {line}")
        titles.add(title)
        rules[int(rule[1])] = line
    if len(rules) != 14:
        raise ValueError(f"Expected tenets 1 through 14, found {len(rules)}")
    short = "\n\n".join((intro, lines[costs[0]], "\n".join(rules.values())))
    if re.search(r"\b(?:Python|TypeScript|Rust|Scala|Lean|pyright|tsc|Quint)\b", full, re.I):
        raise ValueError("Keep language and tool names out of the shared tenets; put them in the language guides")
    return full, short, rules


def section(text, start, end, replacement):
    begins = list(re.finditer(start, text, re.M))
    ends = list(re.finditer(end, text, re.M))
    if len(begins) != 1 or len(ends) != 1 or begins[0].end() >= ends[0].start():
        raise ValueError(f"Expected one section between {start} and {end}")
    return text[:begins[0].end()] + "\n\n" + replacement + "\n\n" + text[ends[0].start():]


def rendered(root):
    full, short, rules = canonical((root / "docs/core-tenets.md").read_text())
    skills = root / "plugin/skills"
    core = skills / "core-tenets/SKILL.md"
    header = re.match(r"\A---\n.+?\n---\n", core.read_text(), re.S)
    if not header:
        raise ValueError("Missing core-tenets frontmatter")
    outputs = {core: header[0] + "\n# Core tenets\n\n" + full + "\n"}
    readme = root / "README.md"
    outputs[readme] = section(readme.read_text(), "^## Core tenets$", "^## Languages$",
                              short + "\n\n" + README_LINKS + "\n\n---")

    references = json.loads((root / "docs/tenet-links.json").read_text())
    if not isinstance(references, dict) or set(references) != set(LANGUAGES):
        raise ValueError("The tenet links must list all five language guides")
    valid_numbers = {str(n) for n in rules}
    for name in LANGUAGES:
        folder = skills / name
        annotated = full.splitlines()
        by_rule = {line: i for i, line in enumerate(annotated)}
        if not isinstance(references[name], dict):
            raise ValueError(f"Expected a mapping of tenet numbers to links for {name}")
        for number, paths in references[name].items():
            if number not in valid_numbers or not isinstance(paths, list) or not paths:
                raise ValueError(f"Invalid link list for {name} tenet {number}")
            links = []
            for path in paths:
                if not isinstance(path, str):
                    raise ValueError(f"Invalid {name} tenet {number} link: {path}")
                match = re.fullmatch(r"(?:catalog|usecases)/((?:T|UC)\d+)-[\w-]+\.md", path)
                if not match or not (folder / path).is_file() or paths.count(path) != 1:
                    raise ValueError(f"Invalid {name} tenet {number} link: {path}")
                links.append(f"[{match[1]}]({path})")
            annotated[by_rule[rules[int(number)]]] += " → " + ", ".join(links)
        entry = folder / "SKILL.md"
        outputs[entry] = section(entry.read_text(), "^## Core tenets$", r"^## Full catalog\b.*$",
                                 "\n".join(annotated))
    return outputs


def sync(root, write=False):
    changes = []
    for path, contents in rendered(root).items():
        if path.read_text() != contents:
            changes.append(path.relative_to(root))
            if write:
                path.write_text(contents)
    return changes


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true", help="update generated copies")
    args = cli.parse_args()
    try:
        changed = sync(ROOT, args.write)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    if changed and not args.write:
        sys.exit("Run make sync-tenets to update: " + ", ".join(map(str, changed)))
    print("Verified the 14 tenets, README summary, standalone skill, and five language guides."
          if not args.write else f"Updated {len(changed)} tenet copies.")
