#!/usr/bin/env python3
"""Mechanical checks for the Cargo dossier.

- every sample matches its pinned sha256 in samples/MANIFEST.json
- every samples/<path>:<line|range> citation resolves inside that sample
- cited range edges are not blank lines (warning only)
- fenced code blocks carry a nearby citation (warning only)
"""
import hashlib
import json
import re
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "samples" / "MANIFEST.json").read_text())
CITATION = re.compile(r"samples/([A-Za-z0-9._/-]+):([0-9][0-9,:\- ]*)")
FENCE = re.compile(r"^\s*```([A-Za-z0-9_+.-]*)")
CODE_LANGS = {"toml", "rust", "json", "yaml"}
failures = []
warnings = []

files = {}
for item in MANIFEST["files"]:
    name = item["path"][len("samples/"):] if item["path"].startswith("samples/") else item["path"]
    files[name] = item

for name, item in files.items():
    path = ROOT / "samples" / name
    if not path.exists():
        failures.append(f"missing sample: {name}")
        continue
    if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
        failures.append(f"sample hash changed: {name}")


def check_citation(name, spec, where):
    path = ROOT / "samples" / name
    if name not in files or not path.exists():
        failures.append(f"{where}: unknown sample {name}")
        return
    lines = path.read_text(errors="replace").splitlines()
    total = len(lines)
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        a, _, b = part.partition("-")
        b = b or a
        try:
            a, b = int(a), int(b)
        except ValueError:
            failures.append(f"{where}: bad citation part {part!r}")
            continue
        if a < 1 or b > total or a > b:
            failures.append(f"{where}: {name}:{part} outside 1-{total}")
            continue
        if not lines[a - 1].strip():
            warnings.append(f"{where}: {name}:{part} starts on a blank line")
        elif a != b and not any(line.strip() for line in lines[a - 1:b]):
            warnings.append(f"{where}: {name}:{part} is entirely blank")


chapters = sorted(ROOT.glob("[0-9][0-9]-*.md"))
if len(chapters) < 20:
    failures.append(f"expected at least 20 chapters, found {len(chapters)}")

scanned = chapters + [ROOT / "SKILL.md", ROOT / "00-index.md"]
citation_count = 0
for md in scanned:
    if not md.exists():
        failures.append(f"missing {md.name}")
        continue
    text = md.read_text(errors="replace")
    matches = list(CITATION.finditer(text))
    citation_count += len(matches)
    for m in matches:
        check_citation(m.group(1), m.group(2), f"{md.name}:{text[:m.start()].count(chr(10)) + 1}")
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            i += 1
            continue
        lang = m.group(1).lower()
        j = i + 1
        while j < len(lines) and not lines[j].strip().startswith("```"):
            j += 1
        body = "\n".join(lines[i:j + 1])
        before = "\n".join(lines[max(0, i - 3):i])
        after_lines = []
        for line in lines[j + 1:j + 41]:
            if line.strip().startswith("#"):
                break
            after_lines.append(line)
        after = "\n".join(after_lines)
        if lang in CODE_LANGS and "samples/" not in body + before + after:
            warnings.append(f"{md.name}:{i + 1}: fenced {lang} block without nearby citation")
        i = j + 1

coverage = ROOT / "00-index.md"
if coverage.exists():
    statuses = re.findall(r"\|\s*(documented|verified|unverified|adaptado)\s*\|", coverage.read_text())
    if len(statuses) >= 40 and statuses.count("unverified") / len(statuses) > 0.2:
        warnings.append(f"coverage table unverified ratio {statuses.count('unverified')}/{len(statuses)} > 20%")
skill = ROOT / "SKILL.md"
if not skill.exists():
    failures.append("missing SKILL.md")
else:
    skill_text = skill.read_text()
    if not skill_text.startswith("---\n"):
        failures.append("SKILL.md: frontmatter must start at line 1")
    else:
        end = skill_text.find("\n---\n", 4)
        if end < 0:
            failures.append("SKILL.md: unterminated frontmatter")
        else:
            meta = yaml.safe_load(skill_text[4:end]) or {}
            required = {"name", "description", "category", "version", "tags"}
            missing = sorted(required - set(meta))
            if missing:
                failures.append(f"SKILL.md: missing frontmatter keys {missing}")
            if meta.get("name") != "cargo":
                failures.append(f"SKILL.md: name is {meta.get('name')!r}, expected 'cargo'")
            if meta.get("category") != ROOT.parent.name:
                failures.append(f"SKILL.md: category is {meta.get('category')!r}, expected {ROOT.parent.name!r}")
            if not isinstance(meta.get("tags"), list) or not meta["tags"]:
                failures.append("SKILL.md: tags must be a non-empty list")
            if len(str(meta.get("description", ""))) < 100:
                warnings.append("SKILL.md: description is shorter than 100 characters")
            body = skill_text[end + 5:]
            if "samples/" not in body:
                warnings.append("SKILL.md: no samples/ citation")
            for chapter in chapters:
                if chapter.name not in body:
                    failures.append(f"SKILL.md: file map missing {chapter.name}")
            portuguese = re.findall(r"\b(não|índice|segurança|configuração|dependência|publicação|capítulo|guia)\b", body, re.I)
            if portuguese:
                failures.append(f"SKILL.md: Portuguese tokens {sorted(set(portuguese))}")
            if len(skill_text.splitlines()) > 260:
                warnings.append(f"SKILL.md: {len(skill_text.splitlines())} lines exceeds the 260-line token budget")

print(f"chapters: {len(chapters)}")
print(f"samples: {len(files)} citations: {citation_count}")
for w in warnings:
    print("WARN", w)
for f in failures:
    print("FAIL", f)
print(f"FAILURES: {len(failures)} WARNINGS: {len(warnings)}")
sys.exit(1 if failures else 0)
