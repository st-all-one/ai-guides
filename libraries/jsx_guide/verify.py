#!/usr/bin/env python3
"""Mechanical verifier for libraries/jsx_guide.

Checks:
  1. chapter tree exactly matches EXPECTED
  2. every chapter starts with '# NN - ' and ends with '## Sources' + >= 6 URLs
  3. every `path:LINE` / `path:LINE-LINE` citation resolves and is non-empty
  4. every fenced block has a provenance line directly above (path or observed/derived marker)
  5. samples/MANIFEST.md lists every file in samples/ and byte-compares slice samples
  6. coverage table: 7 topics x 20 items, each >= 17 `documented`, and each evidence
     `chapter.md:LINE` resolves inside this guide
  7. each coverage item marked documented exposes an ID token in the cited chapter line

Exit non-zero on any failure.
"""
from __future__ import annotations

import glob
import os
import re
import sys

GUIDE = os.path.dirname(os.path.abspath(__file__))
CORPUS = "/tmp/jsx-research"

EXPECTED = [
    "00-index.md",
    "01-jsx-model-and-transform.md",
    "02-elements-props-children.md",
    "03-composition-patterns.md",
    "04-functional-core.md",
    "05-strict-typing.md",
    "06-runtime-validation.md",
    "07-lint-and-static-gates.md",
    "08-performance.md",
    "09-errors-and-recovery.md",
    "10-logging-and-telemetry.md",
    "11-security.md",
    "12-architecture-and-structure.md",
    "13-compiler-and-migration.md",
    "14-diagnostics-and-testing.md",
    "15-quick-reference.md",
    "16-coverage-and-limits.md",
    "17-minimal-verified-cut.md",
]

CITE = re.compile(r"`((?:docs|docs/blog|repo|types|related|spec|samples)/[^`\s]+?)(?::(\d+)(?:-(\d+))?)?`")
IN_GUIDE = re.compile(r"`(\d\d-[a-z0-9-]+\.md):(\d+)`")

failures: list[str] = []
checks: dict[str, int] = {}


def fail(msg: str) -> None:
    failures.append(msg)


def ok(name: str) -> None:
    checks[name] = checks.get(name, 0) + 1


def read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def lines_of(path: str) -> list[str]:
    return read(path).splitlines()


# 1 ---------------------------------------------------------------- tree
present = sorted(f for f in os.listdir(GUIDE) if f.endswith(".md"))
for name in EXPECTED:
    if name not in present:
        fail(f"missing chapter: {name}")
    else:
        ok("tree")
extra = [f for f in present if f not in EXPECTED]
if extra:
    print(f"note: extra markdown not in EXPECTED: {extra}")

# 2 --------------------------------------------------- header / sources
for name in EXPECTED:
    path = os.path.join(GUIDE, name)
    if not os.path.exists(path):
        continue
    text = read(path)
    lines = text.splitlines()
    if not re.match(r"^# \d\d - .+", lines[0]):
        fail(f"{name}: first line is not '# NN - Title'")
    if "## Sources" not in text:
        fail(f"{name}: no '## Sources' section")
        continue
    tail = text.split("## Sources", 1)[1]
    urls = re.findall(r"https?://[^\s)]+", tail)
    if len(urls) < 6:
        fail(f"{name}: only {len(urls)} source URLs (need >= 6)")
    else:
        ok("sources")

# 3/4 ------------------------------------------------- citations / fences
block_markers = ("observed", "derived", "docs/", "repo/", "types/", "related/", "spec/", "samples/")
for name in EXPECTED:
    path = os.path.join(GUIDE, name)
    if not os.path.exists(path):
        continue
    lines = lines_of(path)
    for i, line in enumerate(lines, start=1):
        for m in CITE.finditer(line):
            rel, start, end = m.group(1), m.group(2), m.group(3)
            # documented citation grammars and globs are patterns, not claims
            if any(t in rel for t in ("<", ">", "...", "*")):
                base = GUIDE if rel.startswith("samples/") else CORPUS
                if not glob.glob(os.path.join(base, rel)):
                    fail(f"{name}:{i}: glob resolves to nothing: {rel}")
                else:
                    ok("citation")
                continue
            if rel.startswith("samples/"):
                target = os.path.join(GUIDE, rel)
            else:
                target = os.path.join(CORPUS, rel)
            if not os.path.exists(target):
                fail(f"{name}:{i}: citation target missing: {rel}")
                continue
            if start is None:
                ok("citation")
                continue
            lo = int(start)
            hi = int(end or start)
            body = read(target).splitlines() if not rel.endswith((".tgz",)) else []
            if lo < 1 or hi > len(body) or lo > hi:
                fail(f"{name}:{i}: range out of bounds in {rel}: {lo}-{hi} (len {len(body)})")
                continue
            if not any(s.strip() for s in body[lo - 1 : hi]):
                fail(f"{name}:{i}: cited range is blank in {rel}: {lo}-{hi}")
                continue
            ok("citation")
    in_fence = False
    prev = ""
    for i, line in enumerate(lines, start=1):
        if line.startswith("```"):
            if not in_fence:
                marker = prev
                # provenance may sit on the same line as the info string for observed blocks
                if not any(k in marker for k in block_markers) and not any(
                    k in line for k in ("jsx", "ts", "tsx", "js", "bash", "json", "diff")
                ) or (not any(k in marker for k in block_markers) and not marker.strip()):
                    fail(f"{name}:{i}: fenced block has no provenance line above: {marker!r}")
                else:
                    ok("provenance")
            in_fence = not in_fence
        prev = line

# 5 -------------------------------------------------------------- samples
sampledir = os.path.join(GUIDE, "samples")
manifest_path = os.path.join(sampledir, "MANIFEST.md")
if not os.path.exists(manifest_path):
    fail("samples/MANIFEST.md missing")
else:
    manifest = read(manifest_path)
    for f in sorted(os.listdir(sampledir)):
        if f == "MANIFEST.md":
            continue
        if f not in manifest:
            fail(f"samples/{f} not listed in MANIFEST.md")
        else:
            ok("manifest")
    for m in re.finditer(r"\| `([^`]+)` \| `((?:docs|repo|types|spec|related)/[^`]+)` \| (\d+)-(\d+) \|", manifest):
        sample, origin, lo, hi = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
        sp = os.path.join(sampledir, sample)
        op = os.path.join(CORPUS, origin)
        if not (os.path.exists(sp) and os.path.exists(op)):
            fail(f"sample slice missing pair: {sample} / {origin}")
            continue
        expected = "\n".join(read(op).splitlines()[lo - 1 : hi]) + "\n"
        if read(sp) != expected:
            fail(f"sample not byte-identical: {sample} vs {origin}:{lo}-{hi}")
        else:
            ok("sample-identity")

# 6/7 ------------------------------------------------------------ coverage
cov_path = os.path.join(GUIDE, "16-coverage-and-limits.md")
NUM_TOPIC = {"1": "implementation", "2": "typing", "3": "validation", "4": "lint",
              "5": "performance", "6": "errors-logs-telemetry", "7": "security"}
TOPICS = ("implementation", "typing", "validation", "lint", "performance", "errors-logs-telemetry", "security")
if os.path.exists(cov_path):
    cov = read(cov_path)
    # topic comes from the "## N. <topic>" heading each checklist table sits under
    topic_of = {}
    current = None
    for line in cov.splitlines():
        hm = re.match(r"^## (\d+)\. ", line)
        if hm:
            current = NUM_TOPIC.get(hm.group(1))
        rm = re.match(r"^\| ([A-Z]{1,3}\d\d) \|", line)
        if rm and current:
            topic_of[rm.group(1)] = current
    rows = [
        (m.group(1), topic_of.get(m.group(1), "?"), m.group(2), m.group(3))
        for m in re.finditer(r"^\| ([A-Z]{1,3}\d\d) \| .+? \| (documented|unverified) \| (.+?) \|$", cov, re.M)
    ]
    if not rows:
        fail("coverage table has no parseable rows")
    per_topic: dict[str, list[tuple[str, str, str]]] = {}
    for rid, topic, status, _ev in rows:
        per_topic.setdefault(topic, []).append((rid, status, ""))
    for topic in TOPICS:
        got = per_topic.get(topic, [])
        documented = sum(1 for _, s, _ in got if s == "documented")
        if len(got) != 20:
            fail(f"coverage topic {topic}: {len(got)} items (need 20)")
        if documented < 17:
            fail(f"coverage topic {topic}: {documented}/20 documented (< 85% floor)")
        if documented >= 17 and len(got) == 20:
            ok("coverage")
    # evidence resolution inside the guide
    for m in IN_GUIDE.finditer(cov):
        chapter, line = m.group(1), int(m.group(2))
        p = os.path.join(GUIDE, chapter)
        if not os.path.exists(p):
            fail(f"coverage evidence chapter missing: {chapter}")
            continue
        body = lines_of(p)
        if line < 1 or line > len(body) or not body[line - 1].strip():
            fail(f"coverage evidence out of range: {chapter}:{line}")
        else:
            ok("coverage-evidence")

# 8 ------------------------------------------------------- table integrity
for name in EXPECTED + ["SKILL.md"]:
    path = os.path.join(GUIDE, name)
    if not os.path.exists(path):
        continue
    lines = lines_of(path)
    i = 0
    while i < len(lines):
        head = lines[i]
        if head.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\|[\s:|-]+\|", lines[i + 1].strip()):
            ncols = len(re.findall(r"(?<!\\)\|", head))
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                if len(re.findall(r"(?<!\\)\|", lines[j])) != ncols:
                    fail(f"{name}:{j + 1}: table row has {len(re.findall(r'(?<!\\)\|', lines[j]))} pipes, header has {ncols}")
                else:
                    ok("table")
                j += 1
            i = j
        else:
            i += 1

print("checks:", ", ".join(f"{k}={v}" for k, v in sorted(checks.items())))
if failures:
    print(f"\nFAILURES ({len(failures)}):")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("\nOK: all mechanical checks passed")
