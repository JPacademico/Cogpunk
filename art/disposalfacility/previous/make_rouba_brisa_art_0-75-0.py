"""Source for the Rouba-brisa (D4, 0.75.0, user: ""rouba-brisa" a face hugger like small creature that try to jump at the player and controlls the player
for 8 seconds if it gets in contact (sticks on the player face)"). Run from the repo root:

    python -P art/disposalfacility/make_rouba_brisa_art.py [--preview FILE]

A drowned thing of the sludge: a flat, eyeless salamander larva on six long jointed fingers that end in glowing suckers, pink gills like an axolotl's, a
sac of light on its back, a whip of a tail. Shaped in code (art/templates/partkit.py), facing left, the origin on the ground under its middle; the face
poses have theirs in the middle of the face they sit on.
    RoubaBrisa.png, _Glow.png          SHEET: idle 4, crawl 6, wind-up 4, leap 3 (cells of one size, one column)
    RoubaBrisa_Face.png, _Glow.png     8 frames on somebody's face, seen from the side, its tail round their neck
    Gores/RoubaBrisa_Gore1-3.png
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Kit, Cells, bend, cropped, export, glow_of, sheet_preview, tidy  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/DisposalFacility/NPCs/"
FROG, BELLY, BLOOM, FELL = RAMP["frog"], RAMP["belly"], RAMP["bloom"], RAMP["fellfire"]
KEY = {"0": FROG[0], "1": FROG[2], "2": FROG[3], "3": FROG[4], "4": FROG[5], "5": FROG[6], "b": BELLY[1], "c": BELLY[2], "d": BELLY[3], "e": BELLY[4],
       "g": BLOOM[2], "h": BLOOM[3], "i": BLOOM[4], "j": BLOOM[5], "l": FELL[2], "m": FELL[3], "n": FELL[4], "o": FELL[5], "p": FELL[6], "q": FELL[7], "k": BLOOM[1]}
KIT = Kit(KEY, [FROG, BELLY, BLOOM, FELL], glow="nopq")

IDLE, CRAWL, WIND, LEAP = 4, 6, 4, 3


def leg(cv, hip, foot, lift, side, dark=0):
    """A finger: up from the body to a high joint, down to its sucker."""
    knee, foot = bend(hip, foot, 8.2, 13.0, side)
    finger(cv, (hip, knee, foot), dark)
    return knee


def finger(cv, pts, dark=0):
    hip, knee, foot = pts
    cols = (FROG[5], FROG[4], FROG[3])
    cv.dark = dark
    cv.tube([hip, knee], [2.6, 2.2], cols, FROG[0])
    cv.tube([knee, foot], [2.2, 1.3], cols, FROG[0])
    cv.dark = 0
    x, y = round(foot[0]), round(foot[1])
    for dx, ch in ((-1, "n"), (0, "o"), (1, "n")):
        if not dark or dx == 0:
            cv.dot(x + dx, y - 1, ch if not dark else "m")


def tail(cv, pts, dark=0):
    cv.dark = dark
    n = len(pts)
    cv.tube(pts, [4.2 - 3.0 * i / (n - 1) for i in range(n)], (FROG[5], FROG[4], FROG[3]), FROG[0], rings=(3, 1))
    cv.dark = 0
    x, y = pts[-1]
    cv.dot(round(x), round(y), "q")
    cv.dot(round(x) + 1, round(y), "o")


def curve(a, b, c, d, n=9):
    out = []
    for i in range(n):
        t = i / (n - 1)
        u = 1 - t
        out.append(tuple(u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t * t * t * d[k] for k in (0, 1)))
    return out


def ellipse(cv, cx, cy, rx, ry, tilt, fn):
    ca, sa = math.cos(tilt), math.sin(tilt)
    body = {}
    r = max(rx, ry) + 1
    for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            u, v = (dx * ca + dy * sa) / rx, (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1:
                ch = fn(u, v, dx, dy)
                if ch:
                    body[(x, y)] = ch
    for (x, y), ch in body.items():
        cv.dot(x, y, ch)
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in body:
                cv.dot(x + dx, y + dy, "0")
    return body


def torso(cv, x, y, tilt, light, mouth=0, mir=1):
    """The body, its middle at (x, y), its head to the left: skin above, pale below, the sac on its back; `mouth` 0-1: the maw under its head opens;
    `mir` -1: its back on the other side."""
    def skin(u, v, dx, dy):
        v *= mir
        k = -0.35 * u - 0.95 * v
        if v > 0.42:
            return "d" if u < -0.1 else "c" if u < 0.6 else "b"
        spot = (round(u * 5.2), round(v * 3.4)) in ((-3, -1), (0, 0), (3, 0), (-1, 1), (4, -1))
        t = 4 if k > 0.75 else 3 if k > 0.25 else 2 if k > -0.35 else 1
        return str(max(1, t - (1 if spot else 0)))

    ellipse(cv, x, y, 7.6, 3.9, tilt, skin)
    ca, sa = math.cos(tilt), math.sin(tilt)

    def at(a, b):
        b *= mir
        return x + a * ca - b * sa, y + a * sa + b * ca

    sx, sy = at(1.6, -3.1)                                   # the sac

    def sac(u, v, dx, dy):
        d = math.hypot(u + 0.3, v + 0.35)
        if light > 1:
            return "q" if d < 0.45 else "p" if d < 0.85 else "o" if d < 1.15 else "n"
        return ("p" if light else "o") if d < 0.42 else "o" if d < 0.75 else "n" if d < 1.1 else "m"

    ellipse(cv, sx, sy, 4.0, 3.0, tilt, sac)
    for a in (-1.6, 1.2):                                    # two ribs over it
        rx, ry = at(1.6 + a, -4.6)
        cv.dot(round(rx), round(ry), "2")
        cv.dot(round(rx), round(ry) + 1, "l")
    hx, hy = at(-7.4, 0.3)                                    # the head: blunt, no eyes, a pale lip

    def head(u, v, dx, dy):
        v *= mir
        k = -0.5 * u - 0.9 * v
        return "e" if v > 0.62 and u < 0.2 else "d" if v > 0.35 else "5" if k > 0.85 else "4" if k > 0.35 else "3" if k > -0.2 else "2"

    ellipse(cv, hx, hy, 3.7, 3.0, tilt, head)
    if mouth:                                               # a round maw with a ring of teeth
        def maw(u, v, dx, dy):
            d = math.hypot(u, v)
            return "k" if d < 0.52 else ("e" if (math.degrees(math.atan2(v, u)) // 45) % 2 else "g") if d < 0.85 else "d"
        mx, my = at(-9.2, 1.9)
        ellipse(cv, mx, my, 1.6 + 1.6 * mouth, 2.0 + 1.5 * mouth, tilt, maw)
    return at


def gills(cv, x, y, sway, near=True):
    for k, (dx, dy) in enumerate(((0.6, -5.0), (3.0, -5.2), (4.8, -3.8))):
        tip = (x + dx + sway * (0.5 + 0.3 * k), y + dy)
        cv.tube([(x + k * 0.9, y), tip], [1.6, 0.8], (BLOOM[4], BLOOM[3]) if near else (BLOOM[2], BLOOM[1]), BLOOM[1] if near else BLOOM[0])
        cv.dot(round(tip[0] - 0.5), round(tip[1]), "j" if near else "h")
        if near:
            cv.dot(round(tip[0] - 1.5), round(tip[1]) + 1, "i")


def standing(feet, bob, tilt=0.0, light=0, tail_pts=None, sway=0.0, mouth=0, squat=0):
    """Six feet (x, lift) from the front, near ones first in each pair: (near, far) x 3."""
    cv = KIT.canvas()
    x, y = 0.0, -9.0 + bob + squat
    hips = (-2.2, 1.0, 4.2)
    for k in range(3):
        fx, fl = feet[k][1]
        leg(cv, (hips[k] + 1.0 + x, y - 0.5), (fx, -fl), 0, -1 if fx > hips[k] else 1, dark=2)
    gills(cv, x - 4.8, y - 1.6, sway * 0.6 + 0.8, near=False)
    tail(cv, tail_pts)
    torso(cv, x, y, tilt, light, mouth)
    gills(cv, x - 5.6, y - 0.9, sway)
    for k in range(3):
        fx, fl = feet[k][0]
        leg(cv, (hips[k] + x, y + 0.6), (fx, -fl), 0, -1 if fx > hips[k] else 1)
    tidy(cv)
    return cv


HOME = ((-14.0, -10.5), (-5.0, 4.0), (12.5, 10.0))


def idle(f):
    b = (0, 0, 1, 1)[f]
    s = (0, 1, 1, 0)[f]
    return standing([((n, 0), (r, 0)) for n, r in HOME], b, light=1 if f in (1, 2) else 0, sway=s * 0.8,
                    tail_pts=curve((6.5, -8 + b), (13, -9 + b), (17, -15 + s), (12, -19 - s)))


def crawl(f):
    t = f / CRAWL
    feet = []
    for k, (n, r) in enumerate(HOME):
        pair = []
        for side, x in enumerate((n, r)):
            u = (t + (0.5 if (k + side) % 2 else 0.0)) % 1.0           # two tripods in turn
            if u < 0.5:
                pair.append((x - 3.2 + 6.4 * u * 2, 0))                 # planted, sliding back under it
            else:
                v = (u - 0.5) * 2
                pair.append((x + 3.2 - 6.4 * v, 3.6 * math.sin(math.pi * v)))
        feet.append(pair)
    b = (0, 0, 0, 1, 1, 1)[f]                                # nothing lasts a single frame (D4 rule 17)
    return standing(feet, b, light=0, sway=1.6, tail_pts=curve((6.5, -8 + b), (13, -9), (16, -13 + 1.5 * math.sin(t * math.tau)), (19, -16 + 2 * math.sin(t * math.tau + 1))))


def wind(f):
    """Down on its fingers, its tail drawn in, its light coming up."""
    d = (1, 3, 4, 4)[f]
    feet = [((n * (1.0 + 0.05 * f), 0), (r * (1.0 + 0.05 * f), 0)) for n, r in HOME]
    return standing(feet, 0, tilt=(0.05, 0.14, 0.20, 0.17)[f], light=(0, 1, 2, 2)[f], squat=d, sway=-1.0, mouth=(0, 0.2, 0.5, 0.7)[f],
                    tail_pts=curve((6.5, -7 + d), (13, -10 + d), (13, -19 + f), (5 - f, -18 + (1 if f == 3 else 0))))


def leap(f):
    """In the air at somebody, its maw and all its fingers first. The origin is under its middle, as standing."""
    cv = KIT.canvas()
    y, tilt = -10.0, (-0.32, -0.24, -0.16)[f]
    k = (0.62, 1.0, 1.06)[f]                                 # its hand opens
    tail(cv, curve((6, y + 2), (12, y + 5), (17, y + 4 + f), (22, y + 7 - 3 * f)))
    for hip, knee, tip in (((0, -1), (-4, -11), (-12, -15)), ((4, 1), (8, 10), (2, 16)), ((3, -1), (9, -10), (4, -16))):
        finger(cv, [(hip[0], y + hip[1])] + [(q[0] * k, y + q[1] * k) for q in (knee, tip)], dark=2)
    gills(cv, -4.0, y - 0.6, 4.0, near=False)
    torso(cv, 0, y, tilt, 2, mouth=1)
    gills(cv, -4.8, y + 0.2, 3.8)
    for hip, knee, tip in (((-2, 0), (-9, -8), (-18, -7)), ((-1, 2), (-8, 9), (-17, 9)), ((3, 2), (1, 11), (-7, 16))):
        finger(cv, [(hip[0], y + hip[1])] + [(q[0] * k, y + q[1] * k) for q in (knee, tip)])
    tidy(cv)
    return cv


def face(f):
    """On a face that looks left, the face's middle at the origin (a head is about 10 x 11 art px): the body lies over it from brow to chin, the fingers
    hold the skull, the tail goes round the neck and over the shoulder."""
    cv = KIT.canvas()
    beat = (0, 0, 1, 1, 2, 2, 1, 1)[f]                       # it breathes for two; every state lasts two frames
    grip = f // 2
    tail(cv, curve((-3.5, 5.5), (3, 9.5), (8, 7.5), (9.5, 11 + grip % 2), 8))
    for k, (hy, ex, ey) in enumerate(((-4.0, 6.5, -6.5), (-1.0, 7.8, -1.5), (2.0, 6.6, 3.6))):      # fingers round the skull
        mid = ((-3 + ex) / 2, (hy + ey) / 2 - 2.6 + k * 0.6)
        cv.tube([(-3, hy), mid, (ex + (0.5 if grip == k else 0), ey)], [2.4, 2.0, 1.2], (FROG[5], FROG[4], FROG[3]), FROG[0])
        cv.dot(round(ex + (0.5 if grip == k else 0)), round(ey), "o")
    gills(cv, -5.0, -5.4, 0.6 + beat * 0.4)
    torso(cv, -4.8, 0.6, math.pi / 2 - 0.08, 1 if beat < 2 else 2, mir=-1)
    tidy(cv)
    return cv


def gores():
    a = KIT.canvas()
    torso(a, 0, 0, 0.2, 0)
    b = KIT.canvas()
    leg(b, (0, 0), (9, 7), 0, 1)
    c = KIT.canvas()
    tail(c, curve((0, 0), (5, -2), (9, 3), (14, 0)))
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
    body = [idle(f) for f in range(IDLE)] + [crawl(f) for f in range(CRAWL)] + [wind(f) for f in range(WIND)] + [leap(f) for f in range(LEAP)]
    on = [face(f) for f in range(8)]
    if a.preview:
        sheet_preview([body[k] for k in (0, 2, 4, 5, 6, 7, 10, 12, 13, 14, 15, 16)] + on, a.preview, scale=6, cols=6)
        sys.exit()
    for name, cvs in (("RoubaBrisa", body), ("RoubaBrisa_Face", on)):
        cells = Cells(cvs)
        export(cells.grid(cvs), OUT + name + ".png")
        export(cells.grid([glow_of([c]) for c in cvs]), OUT + name + "_Glow.png")
        if name == "RoubaBrisa":
            rig(name, "The Rouba-brisa's sheet (game px, facing left): equal cells in one column, 2 px under each; the origin is the ground under its middle.", cells, len(cvs),
                (("Idle", 0, IDLE), ("Crawl", IDLE, CRAWL), ("Wind", IDLE + CRAWL, WIND), ("Leap", IDLE + CRAWL + WIND, LEAP)), "")
        else:
            rig(name.replace("_", ""), "On a face: the origin is the middle of the face it holds.", cells, len(cvs), (("Hold", 0, len(cvs)),))
    for k, g in enumerate(gores()):
        export(cropped(g), OUT + "Gores/RoubaBrisa_Gore%d.png" % (k + 1))
