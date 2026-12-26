"""Source for the Rouba-brisa (D4; 0.75.0; redrawn in 0.76.0, user: "the face hugger alien should be smaller so it propperly fits in player face and look
more like a head crafb from half life 2"). Run from the repo root:

    python -P art/disposalfacility/make_rouba_brisa_art.py [--preview FILE]

A parasite no bigger than the head it wants: a plump, eyeless loaf of a body, pale and creased, a slit of a maw under its front edge, two long claws that
it walks on and strikes with, two short ones behind; the sludge has raised glowing blisters on its back. (0.75.0's was a six-fingered larva twice this
size: previous/make_rouba_brisa_art_0-75-0.py.) The body is a map typed by hand, the legs are shaped in code (art/templates/partkit.py); facing left, the
origin on the ground under its middle; the face poses have theirs in the middle of the head they sit on (a player's is 9 x 9 art px).
    RoubaBrisa.png, _Glow.png          SHEET: idle 4, crawl 8, wind-up 4, leap 3 (cells of one size, one column)
    RoubaBrisa_Hang.png, _Glow.png     the first sixteen of them under a ceiling (0.77.0, user: "Make so the rouba-brisa can walk on the ceiling and background
                                       walls"): the same stance the other way up, its back in the shade; the origin on the ceiling over its middle
    RoubaBrisa_Top.png, _Glow.png      on a background wall, seen from its back, looking 16 ways (columns, 0 right, clockwise): crawl 6, wind-up 3 (rows);
                                       every way drawn for itself, so the light stays where it is; the origin is its middle
    RoubaBrisa_Face.png, _Glow.png     8 frames on somebody's head, seen from the side: its body a cap down to their eyes, its claws round jaw and nape
    Gores/RoubaBrisa_Gore1-3.png
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Kit, Cells, bend, check, cropped, export, glow_of, sheet_preview  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/DisposalFacility/NPCs/"
SKIN, IVORY, CRIMSON, FELL = RAMP["hide"], RAMP["ivory"], RAMP["crimson"], RAMP["fellfire"]
KEY = {"0": SKIN[0], "1": SKIN[1], "2": SKIN[2], "3": SKIN[3], "4": SKIN[4], "5": SKIN[5], "6": SKIN[6], "7": IVORY[4], "u": IVORY[2], "v": IVORY[3], "w": IVORY[5],
       "a": CRIMSON[0], "b": CRIMSON[1], "c": CRIMSON[2], "d": CRIMSON[3], "e": CRIMSON[4], "m": FELL[3], "n": FELL[4], "o": FELL[5], "p": FELL[6], "q": FELL[7]}
KIT = Kit(KEY, [SKIN, IVORY, CRIMSON, FELL], glow="nopq")
IDLE, CRAWL, WIND, LEAP = 4, 8, 4, 3

# its body from the side: the hump of its back, a crease behind, the lip over its maw; blisters by hand (dark, then alight as it winds up)
BODY = check((
    "....00000....",
    "..006666500..",
    ".06776m65540.",
    "0677mn6554430",
    "06665n55m4430",
    "05565554n4320",
    "0c55544433210",
    ".0ccc3332200.",
    "...0000000..."), "body")
LIT = check((
    "....00000....",
    "..006666500..",
    ".06776o65540.",
    "0677op6554430",
    "06665o55o4430",
    "05565554p4320",
    "0d55544433210",
    ".0edd3332200.",
    "...0000000..."), "lit")
AGAPE = check((                                               # rearing: the maw under its lip, a beak, wet
    "....00000....",
    "..006666500..",
    ".06776o65540.",
    "0677op6554430",
    "06665o55o4430",
    "07555554p4320",
    "0we4w44433210",
    ".0ddeed32200.",
    "..00000000..."), "agape")
UNDER = check((                                               # in the air: its underside comes first
    "...0000000...",
    ".00666665500.",
    "06766o6554430",
    "0776p65o44430",
    "06www5554p320",
    "0weeew5443210",
    "0wdadw443210.",
    ".0wew333200..",
    "..00000000..."), "under")
# on a head: seen from the side, pulled down over the brow; the crease of its back upright
CAP = check((
    "....000000...",
    "..0066666500.",
    ".067766m65540",
    "06776mn655430",
    "0676on5554430",
    "0665n55m44320",
    "0565555n43320",
    "0c5554443320.",
    ".0cc333320...",
    "..00000000..."), "cap")
CAP_LIT = check(tuple(r.replace("p", "q").replace("o", "p").replace("n", "o").replace("m", "n") for r in CAP), "cap lit")


def leg(cv, hip, foot, upper, lower, side, dark=0, thick=2.6, on=None):
    """Up from the body to a high joint, down to a hooked claw; `on`: the body's pixels, on which it has no outline: it grows out of it."""
    knee, foot = bend(hip, foot, upper, lower, side)
    limb(cv, hip, knee, foot, dark, thick, on)


def limb(cv, hip, knee, foot, dark=0, thick=2.6, on=None):
    cols, line = (SKIN[6], SKIN[5], SKIN[3]), SKIN[0]
    before = dict(cv.px)
    cv.dark = dark
    cv.tube([hip, knee], [thick, thick * 0.86], cols, line)
    mid = (knee[0] + (foot[0] - knee[0]) * 0.46, knee[1] + (foot[1] - knee[1]) * 0.46)
    cv.tube([knee, mid], [thick * 0.86, thick * 0.66], cols, line)
    cv.dark = 0
    for q in on or ():
        if cv.px.get(q) == tuple(SKIN[0]) and before.get(q) not in (None, tuple(SKIN[0])):
            cv.put(q[0], q[1], before[q])
    n = max(1, int(math.hypot(foot[0] - mid[0], foot[1] - mid[1]) * 2))
    spots = []
    for k in range(n + 1):                                    # the claw: horn, dark where it leaves the skin
        t = k / n
        spots.append((math.floor(mid[0] + (foot[0] - mid[0]) * t), math.floor(mid[1] + (foot[1] - mid[1]) * t), t))
    for x, y, t in spots:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + i, y + j) not in cv.px:
                cv.put(x + i, y + j, SKIN[0])
    for x, y, t in spots:
        cv.put(x, y, IVORY[max(0, (2 if t < 0.25 else 3 if t < 0.55 else 4) - dark)])


def body(cv, rows, x, y, tilt=0.0):
    """The body with its middle at (x, y), its front up by `tilt` degrees."""
    if abs(tilt) < 4:
        cv.rows(x - 6, y - 4, rows)
    else:
        cv.turned(rows, (6.5, 4.5), -tilt, (x + 0.5, y + 0.5), "0")


# under a ceiling: the same body the other way up, its belly in the light and its back in the shade
HANG = check((
    "...0000000...",
    ".0ccc5544300.",
    "0c77665544430",
    "0676655554430",
    "0665n55m44320",
    "0555mn5443320",
    ".05544m43320.",
    "..003333200..",
    "....00000...."), "hang")
HANG_LIT = check((
    "...0000000...",
    ".0edd5544300.",
    "0d77665544430",
    "0676655554430",
    "0665o55o44320",
    "0555op5443320",
    ".05544p43320.",
    "..003333200..",
    "....00000...."), "hang lit")
HANG_AGAPE = check((
    "..00000000...",
    ".0ddeed54300.",
    "0we4w65544430",
    "0776655554430",
    "0665o55o44320",
    "0555op5443320",
    ".05544p43320.",
    "..003333200..",
    "....00000...."), "hang agape")

FEET = ((-10.0, 9.8), (-8.0, 8.4))                             # where its claws stand (front, back): the near pair, the far one


def standing(rows, dy=0, tilt=0.0, feet=None, dx=0):
    """`feet`: ((front x, lift), (back x, lift)) of the near side, then of the far one."""
    cv = KIT.canvas()
    near, far = feet or tuple(((a, 0.0), (b, 0.0)) for a, b in FEET)
    x, y = dx, -5 + dy
    leg(cv, (x - 3.6, y + 0.5), (far[0][0], -0.6 - far[0][1]), 5.0, 6.8, 1, dark=2, thick=2.0)
    leg(cv, (x + 4.4, y + 0.5), (far[1][0], -0.6 - far[1][1]), 3.8, 5.6, -1, dark=2, thick=2.0)
    under = set(cv.px)
    body(cv, rows, x, y, tilt)
    on = set(cv.px) - under | {q for q in under if cv.px[q] in {tuple(c) for c in SKIN[2:]}}
    leg(cv, (x + 4.6, y + 1.8), (near[1][0], -0.6 - near[1][1]), 3.8, 5.6, -1, thick=2.3, on=on)
    leg(cv, (x - 4.2, y + 2.0), (near[0][0], -0.6 - near[0][1]), 5.0, 7.0, 1, thick=2.4, on=on)
    return cv


def hanging(rows, dy=0, tilt=0.0, feet=None, dx=0):
    """`standing` under a ceiling (its line is y = 0): the same stance the other way up."""
    cv = KIT.canvas()
    near, far = feet or tuple(((a, 0.0), (b, 0.0)) for a, b in FEET)
    x, y = dx, 4 - dy
    leg(cv, (x - 3.6, y + 0.4), (far[0][0], 0.6 + far[0][1]), 5.0, 6.8, -1, dark=2, thick=2.0)
    leg(cv, (x + 4.4, y + 0.4), (far[1][0], 0.6 + far[1][1]), 3.8, 5.6, 1, dark=2, thick=2.0)
    under = set(cv.px)
    body(cv, rows, x, y, -tilt)
    on = set(cv.px) - under | {q for q in under if cv.px[q] in {tuple(c) for c in SKIN[2:]}}
    leg(cv, (x + 4.6, y - 0.9), (near[1][0], 0.6 + near[1][1]), 3.8, 5.6, 1, thick=2.3, on=on)
    leg(cv, (x - 4.2, y - 1.1), (near[0][0], 0.6 + near[0][1]), 5.0, 7.0, -1, thick=2.4, on=on)
    return cv


# ---- on a wall, seen from its back -------------------------------------------------------------------------------------------------------------------

WAYS, TOP_CRAWL, TOP_WIND = 16, 6, 3
HUMP, LIP = (-1.5, 0.0, 5.6, 5.0, 4.6), (3.2, 0.0, 4.0, 4.3, 3.3)       # its two lobes: middle ahead and to its right, half length, half width, height
BLISTERS = ((-3.2, 0.5, 2.15), (0.6, -1.7, 1.45), (3.5, 0.9, 1.0))          # a row down its back, the biggest behind: three alike would be a face
LAMP = (-0.52, -0.66, 0.54)


def back(way, stance, lit=0, squeeze=0.0):
    """Looking `way` sixteenths of a turn from the right, clockwise. `stance`: knee and foot of each leg (front right, front left, back right, back left),
    ahead and to its right; `lit` 0-2: its blisters."""
    a = way / WAYS * math.tau
    ca, sa = math.cos(a), math.sin(a)

    def at(u, v):
        return u * ca - v * sa, u * sa + v * ca
    cv = KIT.canvas()
    hips = ((3.4, 3.0), (3.4, -3.0), (-3.2, 3.2), (-3.2, -3.2))
    for (hu, hv), (knee, foot) in sorted(zip(hips, stance), key=lambda q: at(*q[0])[1]):
        shade = 1 if at(0, hv)[0] + at(0, hv)[1] > 1.0 else 0             # the side of it that is turned from the lamp
        limb(cv, at(hu - squeeze, hv), at(*knee), at(*foot), dark=shade, thick=3.2)
    skin = {}
    for y in range(-9, 10):
        for x in range(-9, 10):
            u, v = (x + 0.5) * ca + (y + 0.5) * sa + squeeze, -(x + 0.5) * sa + (y + 0.5) * ca
            best = None
            for k, (bu, bv, ru, rv, high) in enumerate((HUMP, LIP)):
                du, dv = (u - bu) / ru, (v - bv) / rv
                d = du * du + dv * dv
                if d < 1.0:
                    h = high * math.sqrt(1.0 - d)
                    if best is None or h > best[0]:
                        best = (h, du, dv, math.sqrt(1.0 - d), k)
            if best:
                skin[(x, y)] = (u, v) + best
    for (x, y), (u, v, h, du, dv, nz, lobe) in skin.items():
        nx, ny = du * ca - dv * sa, du * sa + dv * ca
        t = max(0.0, nx * LAMP[0] + ny * LAMP[1] + nz * LAMP[2])
        k = 1.6 + 5.3 * t
        if abs(u - 1.5 - 0.07 * v * v) < 0.62 and abs(v) < 3.9:       # the crease between its lobes
            k -= 2.2
        elif abs(v + 0.25 * math.sin(u)) < 0.55 and -6.0 < u < -2.2:     # and the fold down its back
            k -= 1.3
        col = IVORY[4] if k > 6.55 else SKIN[max(1, min(6, int(k)))]
        lamp = False
        if u > 5.9 and abs(v) < 2.4:                              # the wet edge of its maw, before it
            col = CRIMSON[2 if lit < 2 else 3]
        for bu, bv, r in BLISTERS:
            d = math.hypot(u - bu, v - bv)
            if d < r:
                step = (6 if d < r * 0.45 else 4) + lit
                col, lamp = FELL[min(7, step)], step >= 5
            elif d < r + 0.75:                                   # the skin is stretched dark round it
                col, lamp = SKIN[max(1, min(6, int(k) - 2))], False
        cv.put(x, y, col, lamp)
    for (x, y) in skin:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + i, y + j) not in skin:
                cv.put(x + i, y + j, SKIN[0])
    return cv


def top_crawl(f, way):
    s = 2.3 * math.sin(f / TOP_CRAWL * math.tau)
    legs = []
    for k, (knee, foot) in enumerate((((6.2, 6.8), (11.6, 4.4)), ((6.2, -6.8), (11.6, -4.4)), ((-4.8, 6.8), (-9.8, 6.0)), ((-4.8, -6.8), (-9.8, -6.0)))):
        d = s if k in (0, 3) else -s                             # across from each other in turn
        legs.append(((knee[0] + d * 0.5, knee[1]), (foot[0] + d, foot[1])))
    return back(way, legs)


def top_wind(f, way):
    """It draws back on its hind claws, the front ones spread off the wall, its blisters alight."""
    k = (0.45, 0.9, 1.0)[f]
    legs = [((6.2 - 2.4 * k, side * (6.8 + 1.4 * k)), (11.6 - 2.8 * k, side * (4.4 + 6.2 * k))) for side in (1, -1)] + [((-4.8 - 0.8 * k, side * 6.8), (-9.8 + 0.4 * k, side * 6.0)) for side in (1, -1)]
    return back(way, legs, lit=1 + f // 2, squeeze=1.6 * k)


def idle(f, stand=standing, skin=BODY):
    """It breathes; its front claws tap."""
    b = (0, 0, 1, 1)[f]
    near, far = (((a, 0.0), (b2, 0.0)) for a, b2 in FEET)
    if f in (2, 3):
        near = ((near[0][0] + 0.5, 1.0), near[1])
    return stand(skin, b, feet=(near, far))


def crawl(f, stand=standing, skin=BODY):
    t = f / CRAWL
    pairs = []
    for side, (a, b) in enumerate(FEET):
        pair = []
        for end, x in enumerate((a, b)):
            u = (t + (0.5 if (side + end) % 2 else 0.0)) % 1.0       # across from each other in turn
            if u < 0.5:
                pair.append((x - 2.2 + 4.4 * u * 2, 0.0))
            else:
                v = (u - 0.5) * 2
                pair.append((x + 2.2 - 4.4 * v, 3.0 * math.sin(math.pi * v)))
        pairs.append(tuple(pair))
    return stand(skin, (0, 0, 1, 1, 0, 0, 1, 1)[f], feet=tuple(pairs))


def wind(f, stand=standing, skins=(BODY, LIT, AGAPE, AGAPE)):
    """Down on its hind legs, its front claws off the ground, its maw showing, its blisters alight; it trembles there."""
    tilt, drop = (8.0, 18.0, 26.0, 26.0)[f], (1, 2, 1, 1)[f]
    up = (0.0, 2.0, 5.0, 5.6)[f]
    return stand(skins[f], drop - 1, tilt, (((-10.0 + 0.4 * f, up), (9.0, 0.0)), ((-8.4 + 0.4 * f, up + 1.0), (7.6, 0.0))), dx=(1, 1, 2, 2)[f])


def leap(f):
    """In the air at somebody, underside and claws first. The origin is under its middle, as standing."""
    cv = KIT.canvas()
    y, k = -7.0, (0.70, 1.0, 1.08)[f]
    limb(cv, (-2.5, y - 1.5), (-7.0 * k, y - 6.0 * k), (-12.0 * k, y - 4.0 * k), dark=2, thick=2.2)
    limb(cv, (4.0, y + 0.5), (8.0 * k, y + 2.6 * k), (12.0 * k, y + 1.5 * k + f), dark=2, thick=2.2)
    body(cv, UNDER, 0, y, (30.0, 22.0, 16.0)[f])
    limb(cv, (3.0, y + 2.4), (7.0 * k, y + 5.0 * k), (11.5 * k, y + 5.6 * k + f), thick=2.6)
    limb(cv, (-3.0, y + 2.2), (-7.4 * k, y + 3.4 * k), (-12.6 * k, y + 0.6 * k), thick=2.6)
    return cv


def face(f):
    """On a head that looks left, its middle at the origin (9 x 9 art px): a cap down over the eyes, its claws hooked under the jaw and round the nape. Every
    state lasts two frames (D4 rule 17): it swells, its blisters brighten, one claw after another takes a better grip."""
    cv = KIT.canvas()
    k = f // 2
    limb(cv, (3.0, -0.4), (6.4, 0.8), (4.8, 6.0), dark=1, thick=2.2)                         # behind the nape
    cv.rows(-7, -7 - (1 if k == 1 else 0), CAP_LIT if k in (1, 2) else CAP)
    limb(cv, (1.8, 0.2), (3.6, 2.6 + (0.6 if k == 3 else 0)), (0.4, 6.8 + (0.4 if k == 3 else 0)), thick=2.4)        # across the cheek, under the jaw
    limb(cv, (-4.6, 0.0), (-6.4, 2.4), (-4.0 - (0.4 if k == 2 else 0), 6.8 + (0.4 if k == 2 else 0)), thick=2.6)       # down before the face
    return cv


def gores():
    a, b, c = (KIT.canvas() for _ in range(3))
    a.rows(0, 0, BODY)
    limb(b, (0, 0), (-4, -3), (-7, 4), thick=2.6)
    limb(c, (0, 0), (3, -2), (5, 4), thick=2.4)
    return a, b, c


def rig(name, what, cells, count, seqs, extra=""):
    """The numbers the code reads: its cells and where each sequence starts (game px)."""
    text = "\n".join("\t\tpublic const int %s = %d, %sFrames = %d;" % (n, at, n, k) for n, at, k in seqs)
    with open(OUT + name + "RigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/disposalfacility/%s - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>%s</summary>
	public static class %sRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;
%s
%s	}
}
""" % (os.path.basename(__file__), what, name, cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, count, text, extra))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    crab = [idle(f) for f in range(IDLE)] + [crawl(f) for f in range(CRAWL)] + [wind(f) for f in range(WIND)] + [leap(f) for f in range(LEAP)]
    worn = [face(f) for f in range(8)]
    under = [idle(f, hanging, HANG) for f in range(IDLE)] + [crawl(f, hanging, HANG) for f in range(CRAWL)] + [wind(f, hanging, (HANG, HANG_LIT, HANG_AGAPE, HANG_AGAPE)) for f in range(WIND)]
    top = [top_crawl(f, w) for f in range(TOP_CRAWL) for w in range(WAYS)] + [top_wind(f, w) for f in range(TOP_WIND) for w in range(WAYS)]
    if a.preview:
        sheet_preview(crab + worn[::2], a.preview, scale=8, cols=8)
        sheet_preview(under + [idle(0)], a.preview.replace(".png", "_hang.png"), scale=8, cols=8)
        sheet_preview(top[:WAYS] + top[7 * WAYS:8 * WAYS] + [top[f * WAYS + 14] for f in range(9)], a.preview.replace(".png", "_top.png"), scale=6, cols=8)
        sys.exit()
    for name, cvs, what, seqs in (("RoubaBrisa_Hang", under, "Under a ceiling: the same frames as the sheet's first sixteen; the origin is the ceiling over its middle.", (("Idle", 0, IDLE), ("Crawl", IDLE, CRAWL), ("Wind", IDLE + CRAWL, WIND))),
                                  ("RoubaBrisa_Top", top, "On a background wall, from its back: a column for each way it looks (16, 0 right, clockwise), a row a frame; the origin is its middle.",
                                   (("Crawl", 0, TOP_CRAWL), ("Wind", TOP_CRAWL, TOP_WIND))),
                                  ("RoubaBrisa", crab, "The Rouba-brisa's sheet (game px, facing left): equal cells in one column, 2 px under each; the origin is the ground under its middle.",
                                   (("Idle", 0, IDLE), ("Crawl", IDLE, CRAWL), ("Wind", IDLE + CRAWL, WIND), ("Leap", IDLE + CRAWL + WIND, LEAP))),
                                  ("RoubaBrisa_Face", worn, "On a head: the origin is the middle of the head it holds.", (("Hold", 0, 8),))):
        cells = Cells(cvs, WAYS if name.endswith("Top") else 1)
        export(cells.grid(cvs), OUT + name + ".png")
        export(cells.grid([glow_of([c]) for c in cvs]), OUT + name + "_Glow.png")
        rig(name.replace("_", ""), what, cells, len(cvs), seqs)
    for k, g in enumerate(gores()):
        export(cropped(g), OUT + "Gores/RoubaBrisa_Gore%d.png" % (k + 1))
