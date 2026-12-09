#!/usr/bin/env python3
"""Mechanical verifier for tooling/beszel_guide.

Checks:
  1. chapter tree exactly matches EXPECTED
  2. '# NN - ' first line and '## Sources' with >= 6 URLs per chapter
  3. every docs/...:LINE / repo/...:LINE citation resolves to a non-blank line
  4. every fenced block has provenance on the previous line (path or marker)
  5. samples/MANIFEST.md lists every sample and slices are byte-identical
  6. coverage: 4 topics x 20 items, >= 17 `documented` per topic, evidence resolves

Run from any cwd: python3 /path/to/beszel_guide/verify.py
"""
from __future__ import annotations

import glob
import os
import re
import sys

GUIDE = os.path.dirname(os.path.abspath(__file__))
CORPUS = "/tmp/beszel-research"

EXPECTED = [
    "00-index.md",
    "01-architecture-and-topology.md",
    "02-installation-and-deployment.md",
    "03-configuration-environment.md",
    "04-storage-and-retention.md",
    "05-security-and-authentication.md",
    "06-hardening-and-supply-chain.md",
    "07-performance-and-capacity.md",
    "08-agent-metrics-and-sensors.md",
    "09-logs-errors-and-health.md",
    "10-rest-api.md",
    "11-notifications-and-alerts.md",
    "12-third-party-integrations.md",
    "13-developer-guide-and-internals.md",
    "14-quick-reference.md",
    "15-coverage-and-limits.md",
    "16-minimal-verified-cut.md",
]

CITE = re.compile(r"`((?:docs|repo|samples)/[^`\s]+?)(?::([\d,\-]+))?`")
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
for name in present:
    if name not in EXPECTED:
        print(f"note: extra markdown not in EXPECTED: {name}")

# 2 --------------------------------------------------- header / sources
for name in EXPECTED:
    path = os.path.join(GUIDE, name)
    if not os.path.exists(path):
        continue
    text = read(path)
    lines = text.splitlines()
    if not lines or not re.match(r"^# \d\d - .+", lines[0]):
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
block_markers = ("observed", "derived", "docs/", "repo/", "samples/")
for name in EXPECTED:
    path = os.path.join(GUIDE, name)
    if not os.path.exists(path):
        continue
    lines = lines_of(path)
    for i, line in enumerate(lines, start=1):
        for m in CITE.finditer(line):
            rel, ranges = m.group(1), m.group(2)
            if any(t in rel for t in ("<", ">", "...", "*")):
                base = GUIDE if rel.startswith("samples/") else CORPUS
                if not glob.glob(os.path.join(base, rel)):
                    fail(f"{name}:{i}: glob resolves to nothing: {rel}")
                else:
                    ok("citation")
                continue
            target = os.path.join(GUIDE if rel.startswith("samples/") else CORPUS, rel)
            if not os.path.exists(target):
                fail(f"{name}:{i}: citation target missing: {rel}")
                continue
            if ranges is None:
                ok("citation")
                continue
            body = read(target).splitlines()
            for part in ranges.split(","):
                lo, _, hi = part.partition("-")
                lo_i, hi_i = int(lo), int(hi or lo)
                if lo_i < 1 or hi_i > len(body) or lo_i > hi_i:
                    fail(f"{name}:{i}: range out of bounds in {rel}: {part} (len {len(body)})")
                    continue
                if not any(s.strip() for s in body[lo_i - 1 : hi_i]):
                    fail(f"{name}:{i}: cited range is blank in {rel}: {part}")
                    continue
                ok("citation")
    in_fence = False
    prev = ""
    for i, line in enumerate(lines, start=1):
        if line.startswith("```"):
            if not in_fence:
                marker = prev
                info_ok = any(k in line for k in ("yaml", "toml", "bash", "ts", "json", "diff", "go", "text"))
                if not any(k in marker for k in block_markers) and not (marker.strip() and info_ok):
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
    for m in re.finditer(r"\| `([^`]+)` \| `((?:docs|repo)/[^`]+)` \| (\d+)-(\d+) \|", manifest):
        sample, origin, lo, hi = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
        sp, op = os.path.join(sampledir, sample), os.path.join(CORPUS, origin)
        if not (os.path.exists(sp) and os.path.exists(op)):
            fail(f"sample slice missing pair: {sample} / {origin}")
            continue
        expected = "\n".join(read(op).splitlines()[lo - 1 : hi]) + "\n"
        if read(sp) != expected:
            fail(f"sample not byte-identical: {sample} vs {origin}:{lo}-{hi}")
        else:
            ok("sample-identity")

# 6 ------------------------------------------------------------ coverage
cov_path = os.path.join(GUIDE, "15-coverage-and-limits.md")
NUM_TOPIC = {"1": "configuration", "2": "security", "3": "performance", "4": "integrability"}
TOPICS = ("configuration", "security", "performance", "integrability")
if os.path.exists(cov_path):
    cov = read(cov_path)
    topic_of: dict[str, str] = {}
    current = None
    for line in cov.splitlines():
        hm = re.match(r"^## (\d+)\. ", line)
        if hm:
            current = NUM_TOPIC.get(hm.group(1))
        rm = re.match(r"^\| ([CSPI]\d\d) \|", line)
        if rm and current:
            topic_of[rm.group(1)] = current
    rows = [
        (m.group(1), topic_of.get(m.group(1), "?"), m.group(2))
        for m in re.finditer(r"^\| ([CSPI]\d\d) \| .+? \| (documented|unverified) \| .+? \|$", cov, re.M)
    ]
    if not rows:
        fail("coverage table has no parseable rows")
    per_topic: dict[str, list[tuple[str, str]]] = {}
    for rid, topic, status in rows:
        per_topic.setdefault(topic, []).append((rid, status))
    for topic in TOPICS:
        got = per_topic.get(topic, [])
        documented = sum(1 for _, s in got if s == "documented")
        if len(got) != 20:
            fail(f"coverage topic {topic}: {len(got)} items (need 20)")
        if documented < 17:
            fail(f"coverage topic {topic}: {documented}/20 documented (< 85% floor)")
        if len(got) == 20 and documented >= 17:
            ok("coverage")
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

# 8 --------------------------------------- table integrity (header + rows)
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
                npipes = len(re.findall(r"(?<!\\)\|", lines[j]))
                if npipes != ncols:
                    fail(f"{name}:{j + 1}: table row has {npipes} pipes, header has {ncols}")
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
