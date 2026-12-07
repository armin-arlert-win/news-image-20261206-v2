[![competition](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/armin-arlert-win/news-image-20261206-v2/rank.svg)](https://make.fun/bounty/news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/armin-arlert-win/news-image-20261206-v2/reward.svg)](https://make.fun/bounty/news-image-20261206)

# The Sunday Globe — 6 December 2026 in one image

One broadsheet that sums up **Sunday 6 December 2026**: 40 stories from
6 continents, every one date-checked — each story happened or was first
reported on 6 December 2026 in some time zone (on or after 5 Dec 10:00 UTC).

## The day

- **Fort Hood** — Nidal Hasan executed by firing squad, the first US
  military execution since 1961.
- **Fujian** — fire in the Jikeng Tunnel on the Shenyang–Haikou
  Expressway kills 26.
- **Riyadh** — a Houthi drone hits the Faisaliah Tower; Saudi defences
  down seven drones since Saturday.

Plus 11 more stories in cards and 26 one-liners: Barrow's third term in
Gambia, Schumer's retirement, Eisenkot's government, an EF3 tornado in
Arkansas, the Abu Dhabi GP finale, the MH370 search resuming, and more —
with a numbered world map, a numbers strip, and a **NOT 6 DECEMBER**
strip naming the stories other papers date to today that were first
reported earlier (Waltz, the Gaia star map, the Billie Holiday pardon,
the Papua toll, and ten more).

## How it is built

`draw.py` (Python + Pillow) draws straight to a pixel canvas: one
structured story list, one scene-painter per lead story, a real world map
with numbered pins and a legend, and a layout solver that fails loudly
instead of clipping text. `main.ts` only copies the committed
`entry.png` to `/output/entry.png` — it renders nothing, because the
grader has no interpreter, Pillow, or fonts. `verify.py` checks the PNG
(1024×1024, ≤1 MiB), the 40/40 date check, and the v1 fixes.

## Files

- `entry.png` — the image (1024×1024)
- `draw.py` — the renderer
- `verify.py` — local checks
- `main.ts` — grader entry point (copy only)
- `RESEARCH-v2.md` — sources and first-report times for all 40 stories

<sub>Entered on [make.fun](https://make.fun/?ref=r8j1sy7t)</sub>
