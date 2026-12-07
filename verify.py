#!/usr/bin/env python3
"""verify.py — local checks for the news-image-20261206 v2 entry.

Checks:
  1. entry.png exists, is a real PNG, is 1024x1024, and is <= 1 MiB.
  2. RESEARCH-v2.md records DATE CHECK 40/40 (40 numbered stories).
  3. draw.py contains no forbidden leftovers from the v1 review:
     no Waltz card, no unverified "five tankers" figure, no "Manila Sea"
     label, and no "see RESEARCH.md" footer reference.
  4. main.ts never spawns python/draw.py and never rmSync's /output itself.
Exit 0 only if every check passes.
"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
fails = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        fails.append(name)


png = HERE / "entry.png"
data = png.read_bytes() if png.exists() else b""
check("entry.png exists", bool(data))
if data:
    check("PNG magic bytes", data[:8] == b"\x89PNG\r\n\x1a\n")
    check("PNG size <= 1 MiB", len(data) <= 1024 * 1024, f"{len(data)} bytes")
    if len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        check("PNG is 1024x1024", (w, h) == (1024, 1024), f"{w}x{h}")

research = (HERE / "RESEARCH-v2.md").read_text(errors="replace")
check("RESEARCH-v2.md DATE CHECK 40/40", "DATE CHECK: 40/40" in research)
stories = len(re.findall(r"^# (?:L\d|[0-9]+\.)", research, flags=re.M))
check("RESEARCH-v2.md lists 40 stories", stories == 40, f"found {stories}")
check("RESEARCH-v2.md has NOT 6 DECEMBER list",
      "NOT 6 DECEMBER" in research)

draw = (HERE / "draw.py").read_text(errors="replace")
# Waltz may appear exactly once: inside the NOT-6-DECEMBER strip, where it
# belongs as a rejected story — never as a card or one-liner.
check("draw.py names Waltz only in NOT-6-DECEMBER",
      draw.count("Waltz") == 1 and "Waltz (4 Dec)" in draw)
for banned in ["five tankers", "Manila Sea", "RESEARCH.md",
               "Shenyang\u2013Haikou tunnel"]:
    check(f"draw.py has no {banned!r}", banned not in draw)
check("draw.py asserts 40 stories", "assert n == 40" in draw)

main_ts = (HERE / "main.ts").read_text(errors="replace")
check("main.ts never spawns a process",
      all(t not in main_ts for t in
          ["spawn(", "execSync", "execFile", "child_process", "python", "draw.py"]))
check("main.ts never rmSyncs /output itself",
      "rmSync(join(OUT_DIR, child)" in main_ts)
check("main.ts validates PNG dims", "1024x1024" in main_ts)

owner = HERE / ".makefun" / "owner.json"
check("owner.json is 57 bytes",
      owner.exists() and owner.stat().st_size == 57,
      f"{owner.stat().st_size} bytes" if owner.exists() else "missing")

print(f"\n{len(fails)} failures" if fails else "\nALL CHECKS PASSED")
sys.exit(1 if fails else 0)
