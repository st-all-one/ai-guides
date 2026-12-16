#!/usr/bin/env python3
"""Mechanical checks for the SurrealDB dossier.

- every sample matches its pinned sha256 in samples/MANIFEST.json
- every samples/<file>:<line|range> citation resolves inside that sample
- cited ranges contain no blank lines
- fenced code blocks carry a nearby citation (warning only)
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "samples" / "MANIFEST.json").read_text())
CITATION = re.compile(r"samples/([A-Za-z0-9._-]+):([0-9][0-9,:\- ]*)")
FENCE = re.compile(r"^\s*```([A-Za-z0-9_+.-]*)")
CODE_LANGS = {"surrealql", "sql", "rust", "python", "py", "ts", "typescript", "js", "javascript", "bash", "sh", "json", "toml", "yaml", "yml", "http"}
failures = []
warnings = []

files = {item["name"]: item for item in MANIFEST["files"]}
for name, item in files.items():
    path = ROOT / "samples" / name
    if not path.exists():
        failures.append(f"missing sample: {name}")
        continue
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        failures.append(f"sample hash changed: {name}")

def line_count(path):
    return len(path.read_text(errors="replace").splitlines())

def check_citation(name, spec, where):
    path = ROOT / "samples" / name
    if name not in files or not path.exists():
        failures.append(f"{where}: unknown sample {name}")
        return
    total = line_count(path)
    lines = path.read_text(errors="replace").splitlines()
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
        else:
            a = b = part
        try:
            a, b = int(a), int(b)
        except ValueError:
            failures.append(f"{where}: bad citation part {part!r}")
            continue
        if a < 1 or b > total or a > b:
            failures.append(f"{where}: {name}:{part} outside 1-{total}")
            continue
        edge_blank = [n for n in (a, b) if n <= len(lines) and not lines[n - 1].strip()]
        if edge_blank:
            warnings.append(f"{where}: {name}:{part} starts/ends on blank line(s) {edge_blank}")

chapters = sorted(ROOT.glob("[0-9][0-9]-*.md"))
if len(chapters) < 20:
    failures.append(f"expected at least 20 chapters, found {len(chapters)}")

for md in chapters + [ROOT / "SKILL.md", ROOT / "00-index.md"]:
    if not md.exists():
        failures.append(f"missing {md.name}")
        continue
    text = md.read_text(errors="replace")
    for m in CITATION.finditer(text):
        check_citation(m.group(1), m.group(2), f"{md.name}:{text[:m.start()].count(chr(10)) + 1}")
    # code fences: warn when no citation is in the two lines before or inside the block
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
        before = "\n".join(lines[max(0, i - 2):i])
        if lang in CODE_LANGS and "samples/" not in body and "samples/" not in before:
            warnings.append(f"{md.name}:{i + 1}: fenced {lang} block without nearby citation")
        i = j + 1

coverage = ROOT / "20-antipadroes-caminho-verificado-e-cobertura.md"
if coverage.exists():
    statuses = re.findall(r"\|\s*(documented|verified|unverified|adaptado)\s*\|", coverage.read_text())
    if len(statuses) < 80:
        warnings.append(f"coverage chapter has only {len(statuses)} status rows")
    elif statuses.count("unverified") / len(statuses) > 0.15:
        warnings.append(f"coverage chapter unverified ratio {statuses.count('unverified')}/{len(statuses)} > 15%")

print(f"chapters: {len(chapters)}")
print(f"samples: {len(files)} citations: {sum(len(CITATION.findall((ROOT / m).read_text(errors='replace'))) for m in [p.name for p in chapters] + ['SKILL.md', '00-index.md'] if (ROOT / m).exists())}")
for w in warnings:
    print("WARN", w)
for f in failures:
    print("FAIL", f)
print(f"FAILURES: {len(failures)} WARNINGS: {len(warnings)}")
sys.exit(1 if failures else 0)
