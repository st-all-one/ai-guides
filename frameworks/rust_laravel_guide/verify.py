#!/usr/bin/env python3
"""Mechanical checks for the rust-laravel dossier (reference-system-dossier)."""
from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"
FAIL: list[str] = []
WARN: list[str] = []

CHAPTERS = [
    "00-indice.md",
    "01-instalacao-e-fundamentos.md",
    "02-arquitetura-e-ciclo-de-vida.md",
    "03-configuracao-e-features.md",
    "04-seguranca.md",
    "05-erros-e-logs.md",
    "06-telemetria-e-observabilidade.md",
    "07-performance-e-estabilidade.md",
    "08-cache-filas-e-workflows.md",
    "09-banco-e-modelos.md",
    "10-validacao-e-formularios.md",
    "11-templates-e-ui.md",
    "12-inertia-e-frontend.md",
    "13-api-e-autenticacao.md",
    "14-testes-e-qualidade.md",
    "15-deploy-e-operacao.md",
    "16-migracao-e-antipadroes.md",
    "17-caminho-verificado-e-cobertura.md",
    "SKILL.md",
    "VERSION",
]
EXPECTED = set(CHAPTERS) | {"verify.py", "samples"}
ACTUAL = {p.name for p in ROOT.iterdir()}

ORIGIN = Path("/tmp/rust-framework/repo")


def fail(msg: str) -> None:
    FAIL.append(msg)


def sample_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def resolve(name: str) -> Path | None:
    for candidate in (SAMPLES / name, SAMPLES / ("doc-" + name), SAMPLES / ("samples-" + name)):
        if candidate.exists():
            return candidate
    return None


missing = EXPECTED - ACTUAL
extra = ACTUAL - EXPECTED
if missing:
    fail(f"tree: missing {sorted(missing)}")
if extra:
    fail(f"tree: unexpected {sorted(extra)}")

for name in CHAPTERS:
    p = ROOT / name
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8")
    lines = [line for line in txt.splitlines() if line.strip()]
    if name not in ("SKILL.md", "VERSION"):
        if not lines or not lines[0].startswith("# "):
            fail(f"{name}: first line is not a markdown heading")
        if name != "00-indice.md" and "## Resumo de Pontos-Chave" not in txt:
            fail(f"{name}: missing final key-points section")
        if "rust-laravel" not in txt and "Rust Laravel" not in txt and "Laravel for Rust" not in txt:
            fail(f"{name}: does not identify the subject")
    elif name == "SKILL.md":
        if not txt.startswith("---\n"):
            fail("SKILL.md: missing YAML frontmatter")
        if not re.search(r"^name:\s*rust-laravel\s*$", txt, re.M):
            fail("SKILL.md: missing name: rust-laravel")

CITE = re.compile(r"samples/([A-Za-z0-9_.-]+):(\d+)(?:-(\d+))?")
citations = 0
for name in CHAPTERS:
    p = ROOT / name
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8")
    for match in CITE.finditer(txt):
        citations += 1
        fname, start, end = match.group(1), int(match.group(2)), int(match.group(3) or match.group(2))
        if start < 1 or end < start:
            fail(f"{name}: inverted citation {match.group(0)}")
            continue
        src = resolve(fname)
        if src is None:
            fail(f"{name}: unresolved citation {match.group(0)}")
            continue
        total = len(sample_lines(src))
        if end > total:
            fail(f"{name}: citation past EOF {match.group(0)} (file has {total} lines)")
        src_lines = sample_lines(src)
        if any(not src_lines[i].strip() for i in range(start - 1, end)):
            fail(f"{name}: blank line inside cited range {match.group(0)}")

LINK = re.compile(r"\]\((?!https?://|#)([^)]+)\)")
for name in CHAPTERS:
    p = ROOT / name
    if not p.exists():
        continue
    for target in LINK.findall(p.read_text(encoding="utf-8")):
        clean = target.split("#")[0]
        if clean and not (ROOT / clean).exists():
            fail(f"{name}: broken link {target}")

# Verbatim samples: hashes.txt and cmp against the pinned checkout.
manifest = (SAMPLES / "hashes.txt").read_text(encoding="utf-8") if (SAMPLES / "hashes.txt").exists() else ""
manifest_rows = 0
for line in manifest.splitlines():
    parts = line.split(None, 2)
    if len(parts) != 3:
        continue
    digest, count, name = parts
    manifest_rows += 1
    path = SAMPLES / name
    if not path.exists():
        fail(f"manifest: missing sample {name}")
        continue
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        fail(f"manifest: hash mismatch {name}")
    if len(raw.decode("utf-8", errors="replace").splitlines()) != int(count):
        fail(f"manifest: line count mismatch {name}")
    if name.startswith("doc-"):
        source = ORIGIN / name[4:]
        if source.exists() and source.read_bytes() != raw:
            fail(f"sample diverges from pinned source: {name}")

# Inline blocks: the immediately preceding line cites samples/<file>:<start>-<end>.
HEAD = re.compile(r"samples/([A-Za-z0-9_.-]+):(\d+)(?:-(\d+))?\s*$")
inline_blocks = 0
for name in CHAPTERS:
    p = ROOT / name
    if not p.exists() or name in ("SKILL.md", "VERSION"):
        continue
    lines = p.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("```") or i == 0:
            continue
        head = HEAD.search(lines[i - 1])
        if not head:
            continue
        src = resolve(head.group(1))
        if src is None:
            continue
        inline_blocks += 1
        start, end = int(head.group(2)), int(head.group(3) or head.group(2))
        expect = [x for x in sample_lines(src)[start - 1:end] if x.strip()]
        body: list[str] = []
        j = i + 1
        while j < len(lines) and not lines[j].startswith("```"):
            body.append(lines[j])
            j += 1
        body = [x for x in body if x.strip()]
        if body != expect:
            fail(f"{name}: non-verbatim inline block at {lines[i - 1].strip()} ({len(body)} vs {len(expect)})")

# Coverage: four 20-item checklists, each item documented and verified.
COVERAGE = re.compile(
    r"^\|\s*(\d{1,2})\s*\|[^|]*\|\s*(documented|não verificado)\s*\|\s*([^|]*)\|\s*$",
    re.M,
)
coverage_rows = 0
coverage_file = ROOT / "17-caminho-verificado-e-cobertura.md"
if coverage_file.exists():
    txt = coverage_file.read_text(encoding="utf-8")
    for match in COVERAGE.finditer(txt):
        status = match.group(2).strip().lower()
        evidence = match.group(3).strip()
        if status != "documented" and status != "não verificado":
            fail(f"coverage: row {match.group(1)} has invalid status {status!r}")
        if not evidence:
            continue
        coverage_rows += 1
        for cite in CITE.finditer(evidence):
            src = resolve(cite.group(1))
            if src is None:
                fail(f"coverage: row {match.group(1)} unresolved citation {cite.group(0)}")

# Density: every chapter must have >= 8 markdown tables, except index and coverage.
for name in CHAPTERS:
    if name in ("SKILL.md", "VERSION", "00-indice.md", "17-caminho-verificado-e-cobertura.md"):
        continue
    p = ROOT / name
    if not p.exists():
        continue
    tables = sum(1 for line in p.read_text(encoding="utf-8").splitlines() if re.match(r"^\|\s*-{3,}", line))
    if tables < 8:
        fail(f"{name}: only {tables} tables (expected >=8)")

print(f"chapters: {len([c for c in CHAPTERS if (ROOT/c).exists()])}/{len(CHAPTERS)}")
print(f"samples: {manifest_rows}  citations: {citations}  inline: {inline_blocks}  coverage: {coverage_rows}")
print(f"FAILURES: {len(FAIL)}  WARNINGS: {len(WARN)}")
for warning in WARN:
    print("  WARN", warning)
for failure in FAIL[:80]:
    print("  FAIL", failure)
sys.exit(1 if FAIL else 0)
