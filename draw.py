#!/usr/bin/env python3
"""News-image 20261206 v2 — draw the day's news as one 1024x1024 image.

Fresh build for the make.fun bounty "Sum up 6 December's world news in one
image" (slug news-image-20261206). Python + Pillow, direct pixel drawing.
All headlines and decks are written in this file, in the author's own words,
from RESEARCH-v2.md (40 stories, DATE CHECK 40/40, 6 continents).

Layout (1024x1024, margins 16):
  masthead -> numbers strip -> 3 illustrated leads -> 11 small cards ->
  26 one-liners + world map/pins/legend + one-line summary ->
  NOT-6-DECEMBER strip -> footer with the date-check rule.
No text may overflow its box: block() raises if a block needs more lines
than its slot allows (layout solver), so a bad fit fails loudly here
instead of silently clipping in the image.
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "entry.png"
W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 229)
INK = (26, 26, 26)
NAVY = (31, 58, 95)
NAVY_DK = (20, 38, 64)
RED = (179, 32, 44)
GOLD = (201, 162, 39)
TEAL = (31, 111, 107)
GREY = (90, 90, 88)
CARD_BG = (255, 253, 247)
SEA = (198, 220, 232)
LAND = (222, 208, 172)
LAND_EDGE = (150, 138, 105)

# ---------------------------------------------------------------- fonts
FDIR = "/usr/share/fonts/truetype"
SERIF_B = lambda s: ImageFont.truetype(f"{FDIR}/liberation/LiberationSerif-Bold.ttf", s)
SERIF = lambda s: ImageFont.truetype(f"{FDIR}/liberation/LiberationSerif-Regular.ttf", s)
SANS = lambda s: ImageFont.truetype(f"{FDIR}/liberation/LiberationSans-Regular.ttf", s)
SANS_B = lambda s: ImageFont.truetype(f"{FDIR}/liberation/LiberationSans-Bold.ttf", s)
SANS_I = lambda s: ImageFont.truetype(f"{FDIR}/liberation/LiberationSans-Italic.ttf", s)


def wrap(d, text, font, max_w):
    """Greedy word wrap by pixel width; returns list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if d.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def block(d, x, y, text, font, max_w, max_lines, fill=INK, leading=None):
    """Draw wrapped text; raise if it does not fit (layout solver)."""
    leading = leading or int(font.size * 1.22)
    lines = wrap(d, text, font, max_w)
    if len(lines) > max_lines:
        raise SystemExit(
            f"LAYOUT FAIL: {len(lines)} lines > {max_lines} for {text[:48]!r}")
    for i, ln in enumerate(lines):
        d.text((x, y + i * leading), ln, font=font, fill=fill)
    return y + len(lines) * leading


def rich_item(d, x, y, num, lead, rest, max_w, max_lines=2):
    """One-liner: red number, bold lead-in, regular rest, wrapped together."""
    f_num, f_b, f_r = SANS_B(9.5), SANS_B(9.5), SANS(9.5)
    d.text((x, y), f"{num}.", font=f_num, fill=RED)
    words = [(w, f_b) for w in lead.split()] + [(w, f_r) for w in rest.split()]
    lines, cur, cur_w = [], [], 0
    gutter = 22
    avail = max_w - gutter
    for word, font in words:
        ww = d.textlength(word + " ", font=font)
        if cur_w + ww <= avail or not cur:
            cur.append((word, font))
            cur_w += ww
        else:
            lines.append(cur)
            cur, cur_w = [(word, font)], ww
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        raise SystemExit(f"LAYOUT FAIL: also item {num} needs {len(lines)} lines")
    for i, ln in enumerate(lines):
        cx = x + gutter
        for word, font in ln:
            d.text((cx, y + i * 10), word, font=font,
                   fill=INK if font is f_b else (60, 60, 60))
            cx += d.textlength(word + " ", font=font)


def rule(d, x0, x1, y, fill=INK, width=2):
    d.line([(x0, y), (x1, y)], fill=fill, width=width)


# ---------------------------------------------------------------- data
# Pin lon/lat are nudged a few degrees where pins would otherwise collide;
# the legend names each pin, so positions stay approximate, not exact.
LEADS = [
    dict(num=1, tag="JUSTICE  ·  TEXAS", lon=-102, lat=27,
         head="Firing squad ends 17 years on death row",
         deck=("Nidal Hasan, who killed 13 at Fort Hood in 2009, is executed "
               "by a 14-soldier squad \u2014 the first US military execution "
               "since 1961, and the first by firing squad since WWII."),
         scene="fort_hood"),
    dict(num=2, tag="DISASTER  ·  FUJIAN", lon=117, lat=31,
         head="Tunnel fire traps a bus; 26 die in the smoke",
         deck=("A truck\u2019s tyres catch fire inside the Jikeng Tunnel on "
               "the Shenyang\u2013Haikou Expressway at Fuding. Twenty-two "
               "die at the scene, four more in hospital; ten are hurt."),
         scene="fujian"),
    dict(num=3, tag="CONFLICT  ·  RIYADH", lon=44, lat=30,
         head="Drone hits Riyadh\u2019s Faisaliah Tower",
         deck=("Houthis claim the strike on the 250-metre landmark, a day "
               "after threatening it. Saudi defences down seven drones "
               "since Saturday as the coalition answers with strikes on "
               "Sanaa."),
         scene="gulf"),
]

CARDS = [
    dict(num=4, tag="PAKISTAN", lon=67, lat=36,
         head="Eight hostages die at mine",
         deck="Gunmen hit Barrick\u2019s Reko Diq camp; all seven attackers killed."),
    dict(num=5, tag="GAZA", lon=30, lat=37,
         head="Israel kills Hamas chief",
         deck="Nafiz Sabih dies in a dawn strike; six killed, incl. two children."),
    dict(num=6, tag="NIGERIA", lon=9, lat=10,
         head="Plateau toll climbs to 80",
         deck="Gunmen raid Barkin Ladi villages a third day; 1,000+ homes burned."),
    dict(num=7, tag="GAMBIA", lon=-16.5, lat=13.4,
         head="Barrow wins a third term",
         deck="39.3% to Darboe\u2019s 34.5% as results are read out; turnout 68.8%."),
    dict(num=8, tag="NEW YORK", lon=-70, lat=44,
         head="Schumer: no sixth term",
         deck="The Senate Democratic leader, 76, ends a near-50-year career."),
    dict(num=9, tag="ISRAEL", lon=39, lat=27,
         head="Eisenkot forms a government",
         deck="He tells Herzog he can form a cabinet; a vote could end Netanyahu."),
    dict(num=10, tag="ARKANSAS", lon=-90, lat=39,
         head="EF3 tornado flattens a town",
         deck="Siloam Springs: 36 hurt, 200+ buildings wrecked, none killed."),
    dict(num=11, tag="DOHA", lon=52, lat=19,
         head="MI6: 600,000 Russians killed",
         deck="Chief Metreweli, in Doha, puts Ukraine losses past 600,000 dead."),
    dict(num=12, tag="ABU DHABI", lon=58, lat=26,
         head="Verstappen steals the finale",
         deck="From fourth to first in Abu Dhabi; polesitter Hadjar finishes 8th."),
    dict(num=13, tag="WASHINGTON", lon=-80, lat=36,
         head="Hegseth wants $1.5 trillion",
         deck="The defence secretary presses Congress for a record 2027 budget."),
    dict(num=14, tag="S. CHINA SEA", lon=120, lat=15,
         head="China water-cannon condemned",
         deck="Beijing\u2019s coast guard blasts the Philippine flagship twice at sea."),
]

ALSO = [
    ("MAN UTD 3\u20131 Coventry \u2014", "protest delays kick-off 95 min; Pochettino\u2019s first league win."),
    ("CHELSEA 3\u20130 Liverpool \u2014", "Caicedo heads in; Barcola sees red."),
    ("DERBY 1\u20131 \u2014", "Spurs hold Arsenal in the 200th north London derby."),
    ("MH370 \u2014", "search resumes in the Indian Ocean; $70m if the jet is found."),
    ("META \u2014", "1.5m under-16 accounts cut in Australia\u2019s ban, year one."),
    ("BITCOIN \u2014", "under $41,000, half its value a month ago."),
    ("GAZA \u2014", "rain floods tent camps housing 1.4m displaced people."),
    ("F-16 \u2014", "US inquiry: another US jet likely downed it near Hormuz."),
    ("FRANCE \u2014", "tourist visas for Russians to be halved."),
    ("HEZBOLLAH \u2014", "Qassem opens a political campaign; Beirut protests, day 6."),
    ("MANGIONE \u2014", "lawyers seek 25 years, not life, for the CEO killing."),
    ("GONZALEZ \u2014", "Venezuela\u2019s exiled opposition leader comes home."),
    ("GREECE \u2014", "tax website knocked offline by a cyber-attack."),
    ("CUBA \u2014", "Havana protests a leaflet-dropping plane."),
    ("BANGLADESH \u2014", "4 troops killed, 3 seized in a hill ambush."),
    ("HENNA \u2014", "UNESCO lists henna; India\u2019s heritage tally hits 17."),
    ("INDIA \u2014", "Modi at police chiefs\u2019 meet; Indonesia touts $194bn pipeline."),
    ("CHESS \u2014", "Game 10 drawn; Sindarov leads Gukesh 6\u20134."),
    ("FIBA U15 \u2014", "Australia face New Zealand in the Oceania final."),
    ("HERBERT \u2014", "Chargers QB clears concussion checks; set to face Tampa Bay."),
    ("SHUTDOWN \u2014", "Democrats use the Iran war as leverage in funding talks."),
    ("G20 \u2014", "Trump expects no Putin at the Florida summit."),
    ("ECUADOR \u2014", "El Ni\u00f1o floods kill 1, leave 3 missing on the coast."),
    ("KANIV \u2014", "12 killed across Ukraine; missiles target the Dnipro dam."),
    ("CHANNEL \u2014", "3 die in two days, incl. an 11-year-old girl."),
    ("SHARK \u2014", "great white kills surfer, 22, on the NSW south coast."),
]

NUMBERS = [
    ("26", "dead in the Fujian tunnel fire"),
    ("80", "killed in Nigeria attacks"),
    ("600,000+", "Russian troops killed, MI6 says"),
    ("$1.5tn", "Pentagon budget Hegseth seeks"),
    ("<$41,000", "bitcoin, halved in a month"),
    ("1.5m", "teen accounts Meta removed"),
]

ONE_LINE = ("A firing squad in Texas, a burning tunnel in Fujian and a drone "
            "over Riyadh \u2014 a Sunday of executions, elections and escalation.")

NOT_DEC = ("NOT 6 DECEMBER \u2014 dated to today elsewhere, first reported earlier: "
           "Waltz (4 Dec) \u00b7 Gaia star map (2 Dec) \u00b7 Billie Holiday pardon "
           "(2 Dec) \u00b7 Papua toll (4 Dec) \u00b7 Bolton (4 Dec) \u00b7 US jobs "
           "\u22126,000 (4 Dec) \u00b7 Sarov blast (4 Dec) \u00b7 Tunisia boat (4 Dec) "
           "\u00b7 Spain vote (30 Nov) \u00b7 Kim\u2013Xi (2 Dec) \u00b7 space-weapon test "
           "(1 Dec) \u00b7 Nvidia 10-Q (4 Dec) \u00b7 F-16 crash (4 Dec) \u00b7 Kyiv toll "
           "alone (5 Dec 03:45 UTC) \u00b7 chess Game 8 (3 Dec).")

FOOTER = ("DATE CHECK \u2014 Every story above happened or was first reported on "
          "6 December 2026 in some time zone (on/after 5 Dec 10:00 UTC). "
          "40 stories \u00b7 6 continents. Sources: Reuters, AP, CNN, BBC, AFP. "
          "Entered on make.fun.")

# ---------------------------------------------------------------- scenes
def scene_fort_hood(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(207, 227, 242))
    d.rectangle([x, y + h - 26, x + w, y + h], fill=(94, 104, 92))
    # courthouse block with lit windows
    bx, by, bw, bh = x + 18, y + h - 96, 150, 70
    d.rectangle([bx, by, bx + bw, by + bh], fill=(52, 58, 66))
    d.rectangle([bx, by, bx + bw, by + 8], fill=(38, 42, 48))
    for r in range(3):
        for c in range(6):
            wx = bx + 12 + c * 22
            wy = by + 18 + r * 18
            d.rectangle([wx, wy, wx + 12, wy + 10],
                        fill=(250, 214, 120) if (r + c) % 3 else (120, 130, 140))
    # flagpole, flag at half-mast
    px = x + w - 62
    d.line([(px, y + 14), (px, y + h - 26)], fill=(40, 40, 40), width=3)
    d.ellipse([px - 3, y + 11, px + 3, y + 17], fill=GOLD)
    fx, fy = px + 3, y + 44  # half-mast: mid-pole
    d.rectangle([fx, fy, fx + 52, fy + 26], fill=(178, 34, 52))
    for i in range(4):
        d.rectangle([fx, fy + i * 7, fx + 52, fy + i * 7 + 3], fill=(240, 240, 235))
    d.rectangle([fx, fy, fx + 22, fy + 13], fill=(31, 58, 95))
    # small memorial marker
    d.polygon([(x + 26, y + h - 26), (x + 40, y + h - 52), (x + 54, y + h - 26)],
              fill=(120, 120, 116))


def scene_fujian(d, x, y, w, h):
    # Mountain face with a tunnel bore: a black arch, flames inside it,
    # smoke rising above. The arch (not a triangle) is what reads "tunnel".
    d.rectangle([x, y, x + w, y + h], fill=(188, 196, 205))
    d.polygon([(x, y + h), (x + 30, y + 22), (x + 110, y + 6),
               (x + 210, y + 14), (x + w, y + 34), (x + w, y + h)],
              fill=(122, 110, 96))
    d.polygon([(x, y + 60), (x + 60, y + 30), (x + 150, y + 26),
               (x + w, y + 58), (x + w, y + h), (x, y + h)],
              fill=(146, 134, 118))
    # tunnel mouth: rounded arch
    cx, base = x + w // 2, y + h - 30
    aw, ah = 92, 74
    d.rectangle([cx - aw // 2, base - ah + aw // 2, cx + aw // 2, base],
                fill=(12, 12, 14))
    d.pieslice([cx - aw // 2, base - ah, cx + aw // 2, base - ah + aw],
               180, 360, fill=(12, 12, 14))
    d.arc([cx - aw // 2 - 4, base - ah - 4, cx + aw // 2 + 4, base - ah + aw + 4],
          180, 360, fill=(70, 66, 60), width=4)
    # flames licking out of the bore
    for fx, fh, col in [(cx - 30, 46, (255, 122, 26)), (cx - 8, 62, (255, 176, 32)),
                        (cx + 16, 50, (255, 122, 26)), (cx + 34, 34, (255, 196, 60))]:
        d.polygon([(fx - 9, base), (fx, base - fh), (fx + 9, base)], fill=col)
    d.ellipse([cx - 16, base - 14, cx + 16, base], fill=(255, 226, 120))
    # smoke plume
    for sx, sy, sr in [(cx - 26, y + 26, 12), (cx - 6, y + 14, 15),
                       (cx + 18, y + 26, 11), (cx + 2, y + 34, 13)]:
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(120, 120, 122))
    # road + bus silhouette at the mouth
    d.rectangle([x, y + h - 30, x + w, y + h - 18], fill=(60, 60, 62))
    d.rectangle([x + 14, y + h - 46, x + 62, y + h - 30], fill=(30, 60, 90))
    for i in range(3):
        d.rectangle([x + 20 + i * 14, y + h - 42, x + 30 + i * 14, y + h - 34],
                    fill=(250, 214, 120))


def scene_gulf(d, x, y, w, h):
    # Night sky over Riyadh; Faisaliah Tower = tall shaft + globe on top.
    d.rectangle([x, y, x + w, y + h], fill=(16, 28, 52))
    for sx, sy in [(x + 24, y + 18), (x + 70, y + 34), (x + 130, y + 14),
                   (x + 190, y + 30), (x + 250, y + 16), (x + 300, y + 40),
                   (x + 160, y + 44), (x + 40, y + 52)]:
        d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(240, 240, 220))
    d.ellipse([x + w - 52, y + 12, x + w - 20, y + 44], fill=(232, 226, 200))
    # skyline
    base = y + h - 22
    for bx, bw, bh in [(x + 8, 34, 46), (x + 48, 26, 62), (x + 80, 40, 38),
                       (x + 210, 30, 54), (x + 246, 36, 40), (x + 288, 26, 66)]:
        d.rectangle([bx, base - bh, bx + bw, base], fill=(8, 14, 28))
        for wy in range(base - bh + 8, base - 6, 12):
            d.rectangle([bx + 6, wy, bx + 10, wy + 5], fill=(250, 214, 120))
    # Faisaliah Tower: tapering shaft with a globe near the top
    tx = x + 150
    d.polygon([(tx - 16, base), (tx - 7, y + 26), (tx + 7, y + 26),
               (tx + 16, base)], fill=(24, 40, 66))
    d.ellipse([tx - 15, y + 30, tx + 15, y + 60], fill=(232, 226, 200))
    d.ellipse([tx - 15, y + 30, tx + 15, y + 60], outline=(150, 150, 140), width=2)
    d.line([(tx, y + 18), (tx, y + 26)], fill=(232, 226, 200), width=2)
    for wy in range(y + 66, base - 6, 14):
        d.rectangle([tx - 4, wy, tx + 4, wy + 6], fill=(250, 214, 120))
    # drone + interception burst
    dx, dy = x + 252, y + 34
    d.ellipse([dx - 7, dy - 3, dx + 7, dy + 3], fill=(200, 200, 195))
    d.line([(dx - 12, dy - 6), (dx + 12, dy + 6)], fill=(200, 200, 195), width=2)
    d.line([(dx - 12, dy + 6), (dx + 12, dy - 6)], fill=(200, 200, 195), width=2)
    bx2, by2 = x + 210, y + 62
    for ang in range(0, 360, 45):
        r = 16
        ex = bx2 + r * math.cos(math.radians(ang))
        ey = by2 + r * math.sin(math.radians(ang))
        d.line([(bx2, by2), (ex, ey)], fill=(255, 176, 32), width=3)
    d.ellipse([bx2 - 6, by2 - 6, bx2 + 6, by2 + 6], fill=(255, 122, 26))
    # sea strip at the bottom
    d.rectangle([x, base, x + w, y + h], fill=(28, 64, 92))
    d.line([(x, base + 8), (x + w, base + 8)], fill=(120, 170, 200), width=2)


SCENES = {"fort_hood": scene_fort_hood, "fujian": scene_fujian, "gulf": scene_gulf}

# ---------------------------------------------------------------- map
# Rough equirectangular continent outlines (lon, lat). Crude but recognisable.
CONTINENTS = [
    [(-168, 66), (-158, 58), (-140, 60), (-130, 55), (-125, 49), (-124, 42),
     (-120, 34), (-114, 29), (-108, 25), (-97, 26), (-92, 15), (-86, 12),
     (-80, 8), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-73, -37), (-73, -44), (-70, -50), (-68, -55),
     (-65, -55), (-68, -50), (-62, -41), (-57, -38), (-48, -28), (-41, -23),
     (-35, -9), (-35, -6), (-40, -3), (-44, -2), (-50, 0), (-53, 4),
     (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-77, 8), (-80, 9),
     (-83, 9), (-86, 15), (-90, 21), (-83, 25), (-80, 32), (-76, 35),
     (-74, 40), (-70, 42), (-68, 45), (-60, 47), (-55, 52), (-65, 58),
     (-70, 62), (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68),
     (-125, 70), (-140, 70), (-155, 71), (-165, 68)],
    [(-17, 15), (-17, 21), (-15, 27), (-10, 31), (-5, 35), (0, 36),
     (10, 37), (11, 34), (20, 32), (30, 31), (32, 31), (35, 28), (38, 22),
     (40, 18), (43, 12), (48, 11), (51, 12), (48, 5), (44, 0), (40, -5),
     (40, -10), (36, -18), (33, -26), (28, -33), (20, -35), (17, -32),
     (15, -27), (12, -18), (13, -12), (12, -6), (9, 0), (9, 4), (4, 6),
     (-8, 5), (-13, 8), (-17, 12)],
    [(-10, 36), (-9, 43), (-2, 48), (-5, 50), (0, 51), (3, 53), (8, 57),
     (8, 55), (10, 59), (5, 60), (5, 62), (12, 65), (18, 69), (25, 71),
     (30, 70), (25, 66), (21, 64), (18, 60), (21, 57), (24, 58), (28, 60),
     (30, 62), (32, 68), (40, 68), (44, 68), (50, 69), (55, 68), (60, 69),
     (68, 73), (75, 73), (80, 73), (90, 75), (100, 77), (110, 76),
     (120, 73), (130, 72), (140, 72), (150, 70), (158, 69), (162, 65),
     (158, 60), (162, 56), (158, 52), (150, 59), (142, 55), (142, 50),
     (140, 45), (135, 43), (130, 42), (127, 40), (126, 38), (122, 38),
     (120, 35), (122, 31), (120, 28), (118, 25), (110, 21), (108, 18),
     (105, 10), (103, 8), (100, 8), (98, 12), (95, 15), (92, 21), (90, 22),
     (86, 20), (82, 17), (80, 15), (77, 8), (80, 10), (77, 12), (75, 16),
     (72, 20), (68, 22), (65, 25), (61, 25), (58, 26), (55, 27), (52, 28),
     (50, 29), (48, 30), (48, 25), (52, 24), (55, 22), (58, 20), (59, 22),
     (57, 25), (55, 26), (52, 26), (50, 26), (48, 24), (48, 20), (44, 17),
     (43, 12), (40, 15), (38, 20), (35, 28), (34, 31), (33, 36), (30, 36),
     (27, 37), (26, 38), (23, 36), (23, 40), (20, 40), (16, 38), (18, 40),
     (15, 44), (12, 45), (8, 44), (3, 43), (0, 40), (-2, 37), (-6, 36),
     (-9, 37)],
    [(113, -22), (114, -30), (115, -35), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (138, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -23), (146, -19), (142, -15), (142, -11),
     (137, -12), (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20)],
    [(167, -45), (174, -41), (178, -38), (174, -35), (172, -41)],
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
     (-3, 50)],
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 38), (141, 41),
     (143, 43), (145, 44), (142, 42), (140, 39), (138, 36), (135, 34)],
    [(95, 5), (98, 3), (100, 0), (103, -2), (105, -5), (110, -7),
     (114, -8), (119, -9), (122, -11), (126, -9), (130, -3), (135, -2),
     (138, -8), (141, -8), (141, -3), (138, -1), (135, -1), (131, -1),
     (128, 0), (124, 1), (120, 1), (117, 3), (113, 4), (108, 3),
     (104, 2), (100, 5), (97, 6)],
]


def draw_map(d, x, y, w, h, pins):
    d.rectangle([x, y, x + w, y + h], fill=SEA)
    lon0, lon1, lat0, lat1 = -170, 190, 75, -55

    def px(lon, lat):
        return (x + (lon - lon0) / (lon1 - lon0) * w,
                y + (lat0 - lat) / (lat0 - lat1) * h)

    for poly in CONTINENTS:
        pts = [px(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=LAND_EDGE)
    for lon in range(-150, 181, 30):
        gx, _ = px(lon, 0)
        d.line([(gx, y), (gx, y + h)], fill=(210, 228, 236), width=1)
    for label, lon, lat in [("PACIFIC", -145, -8), ("ATLANTIC", -30, 8),
                            ("INDIAN OCEAN", 85, -28),
                            ("SOUTH CHINA SEA", 112, 8)]:
        lx, ly = px(lon, lat)
        d.text((lx, ly), label, font=SANS_I(10), fill=(90, 130, 150))
    for p in pins:
        cx, cy = px(p["lon"], p["lat"])
        r = 7
        col = RED if p["num"] <= 3 else NAVY
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col,
                  outline=(255, 255, 255), width=2)
        f = SANS_B(8)
        tw = d.textlength(str(p["num"]), font=f)
        d.text((cx - tw / 2, cy - 4), str(p["num"]), font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- build
def main():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    mx, rx = 16, 1008  # margins

    # ---- masthead
    d.rectangle([0, 0, W, 86], fill=NAVY_DK)
    d.text((W // 2, 8), "THE SUNDAY GLOBE", font=SERIF_B(44),
           fill=(246, 241, 229), anchor="ma")
    d.text((W // 2, 58), "SUNDAY  6  DECEMBER  2026   \u00b7   40 STORIES  \u00b7  6 CONTINENTS",
           font=SANS_B(15), fill=GOLD, anchor="ma")
    rule(d, 0, W, 86, fill=RED, width=4)

    # ---- numbers strip
    y = 96
    cell_w = (rx - mx) / 6
    for i, (num, label) in enumerate(NUMBERS):
        cx = mx + i * cell_w
        d.text((cx + cell_w / 2, y), num, font=SERIF_B(24), fill=RED, anchor="ma")
        block(d, cx + 4, y + 28, label, SANS(9), cell_w - 8, 1, fill=GREY)
        if i:
            d.line([(cx, y + 2), (cx, y + 38)], fill=(200, 192, 170), width=1)
    rule(d, mx, rx, 136, fill=INK, width=1)

    # ---- three illustrated leads
    ly, lw, lh = 146, 325, 254
    scene_h = 122
    for i, lead in enumerate(LEADS):
        x = mx + i * (lw + 8)
        d.rectangle([x, ly, x + lw, ly + lh], fill=CARD_BG, outline=(200, 192, 170))
        d.rectangle([x, ly, x + lw, ly + 20], fill=RED if i == 0 else NAVY)
        d.text((x + 8, ly + 3), f"{lead['num']}  \u00b7  {lead['tag']}",
               font=SANS_B(11), fill=(255, 255, 255))
        SCENES[lead["scene"]](d, x + 1, ly + 21, lw - 2, scene_h)
        ty = ly + 21 + scene_h + 6
        block(d, x + 8, ty, lead["head"], SERIF_B(20), lw - 16, 2, leading=23)
        block(d, x + 8, ty + 46, lead["deck"], SANS(11.5), lw - 16, 4,
              leading=13.5, fill=(40, 40, 40))
    rule(d, mx, rx, 408, fill=INK, width=2)
    d.text((mx, 414), "THE REST OF THE DAY \u2014 11 MORE STORIES",
           font=SANS_B(12), fill=NAVY)

    # ---- 11 small cards: 4 cols x 3 rows
    cw, ch, gap = 242, 62, 8
    cy0 = 436
    for i, c in enumerate(CARDS):
        r, col = divmod(i, 4)
        x = mx + col * (cw + gap)
        y = cy0 + r * (ch + 6)
        d.rectangle([x, y, x + cw, y + ch], fill=CARD_BG, outline=(200, 192, 170))
        d.rectangle([x, y, x + 4, y + ch], fill=TEAL)
        d.ellipse([x + 10, y + 7, x + 26, y + 23], fill=NAVY)
        f = SANS_B(10)
        tw = d.textlength(str(c["num"]), font=f)
        d.text((x + 18 - tw / 2, y + 9), str(c["num"]), font=f, fill=(255, 255, 255))
        d.text((x + 32, y + 6), c["tag"], font=SANS_B(8), fill=GREY)
        block(d, x + 32, y + 17, c["head"], SANS_B(12), cw - 40, 1)
        block(d, x + 10, y + 33, c["deck"], SANS(9.5), cw - 20, 2, leading=11)
    rule(d, mx, rx, 642, fill=INK, width=2)
    d.text((mx, 648), "ALSO \u2014 26 MORE, IN BRIEF",
           font=SANS_B(12), fill=NAVY)

    # ---- also one-liners (left) + map (right)
    ay = 668
    col_w = 284
    for side in range(2):
        x = mx + side * (col_w + 16)
        for j in range(13):
            idx = side * 13 + j
            lead_b, rest = ALSO[idx]
            rich_item(d, x, ay + j * 20, 15 + idx, lead_b, rest, col_w)
    map_x, map_y, map_w, map_h = 612, 668, 396, 148
    draw_map(d, map_x, map_y, map_w, map_h, LEADS + CARDS)
    d.rectangle([map_x, map_y, map_x + map_w, map_y + map_h],
                outline=INK, width=1)
    block(d, map_x, map_y + map_h + 6,
          ("1 Fort Hood \u00b7 2 Fujian \u00b7 3 Riyadh \u00b7 4 Reko Diq \u00b7 5 Gaza "
           "\u00b7 6 Plateau \u00b7 7 Gambia \u00b7 8 New York \u00b7 9 Jerusalem \u00b7 "
           "10 Arkansas \u00b7 11 Doha \u00b7 12 Abu Dhabi \u00b7 13 Washington \u00b7 "
           "14 S. China Sea"),
          SANS(9), map_w, 3, leading=11, fill=GREY)
    # one-line summary box under the map zone, right column
    oy = 862
    d.rectangle([map_x, oy, map_x + map_w, oy + 66], fill=NAVY)
    block(d, map_x + 10, oy + 8, ONE_LINE, SERIF(13), map_w - 20, 3,
          leading=16, fill=(246, 241, 229))

    # ---- NOT-6-DECEMBER strip
    ny = 936
    d.rectangle([mx, ny, rx, ny + 34], fill=(250, 238, 232), outline=RED)
    block(d, mx + 8, ny + 4, NOT_DEC, SANS(8.5), rx - mx - 16, 2, leading=11,
          fill=(120, 30, 30))

    # ---- footer
    d.text((W // 2, 978), FOOTER, font=SANS(8.5), fill=GREY, anchor="ma")

    img.save(OUT, optimize=True)
    size = OUT.stat().st_size
    n = 3 + len(CARDS) + len(ALSO)
    print(f"stories={n} size={size} bytes {OUT}")
    assert n == 40, "story count must be 40"
    if size > 1024 * 1024:
        raise SystemExit(f"entry.png too big: {size} bytes")


if __name__ == "__main__":
    main()
