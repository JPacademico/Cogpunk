"""Source for the Cog-Hog, the Cog Cult's mechanical boar of the Hallow (D4). Run from the repo root:

    python -P art/cogcultists/make_cog_hog_art.py [--preview FILE] [--only Idle0,Ram2] [--scale 8] [--no-export]

0.72.0 (user: "add a new enemy to the hallow biome called "Cog-Hog" a player sized mechanical hog that rams at the player. as it is a
creation of the cog cult it should drop 1-2 enchanted cogs"). As tall as a player, facing left (D4 rule 8), in the cult's own colours:
plates of indigo lacquer in gilt bands with their cog on the flank, a gilt mask, ember eyes, a steel frame. A boar's shape: high
shoulders, a back that falls to the rump, a long low wedge of a head with a copper snout and tusks. Its razorback is what it drops: a great
Enchanted Cog standing half out of its shoulders, a rune burning on each quarter of the rim. It ticks as the hog walks and spins up before
a ram.

Hand-placed maps on shaped parts (art/templates/partkit.py). Three planes (DepthLayers.DrawWalker grid sheets): far (far legs, a step
darker), middle (gear, tail, body, head), near (near legs and the shoulder's plate); the glow sheet holds the eyes and the furnace. Poses move whole maps by
whole pixels; the head turns about its neck (D4 rule 17).

    Idle 4   it breathes, the gear ticks            Ram 6    a gallop, head down, tusks levelled, the gear spinning
    Trot 8   short quick steps                      Skid 2   legs braced against the ground
    Paw 6    head down, a hoof scraping             Dazed 4  after a wall: the head hangs and sways
    Air 1    off the ground

Outputs: Content/CogCultists/NPCs/CogHog.png, _Far, _Near, _Glow, CogHogRigData.cs; Content/CogCultists/Gores/CogHog_Gore*.png.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Canvas, Cells, Kit, bend, check, cropped, export, flat, glow_of, image, point, sheet_preview, smooth, tidy  # noqa: E402,F401
from rig import RAMP  # noqa: E402

OUT = "Content/CogCultists/"
ST, GI, DE, CO, IV, EM, CR = (RAMP[k] for k in ("steel", "gilt", "denim", "copper", "ivory", "ember", "crimson"))
# letters: steel 0-8; gilt A-J; indigo g-l; copper M-P; ivory s-v; ember e f h (glow); crimson x y
KEY = {str(i): ST[i] for i in range(9)}
KEY.update(zip("ABCDEFGHIJ", GI))
KEY.update(zip("gwijkl", DE))
KEY.update(zip("MNOPQ", CO))
KEY.update(zip("stuv", (IV[1], IV[3], IV[4], IV[5])))
KEY.update(zip("efh", EM[1:]))
KEY.update(zip("xy", (CR[2], CR[4])))
KIT = Kit(KEY, [ST, GI, DE, CO, IV, EM, CR], glow="efh")

HEAD = check((                                                 # facing left; the neck at its right side
    ".........A.A...",
    "........AIAHA..",
    "...AAAA.AGAFA..",
    "..AIJIHAAFAEA..",
    ".AHIJHHHAAADCA.",
    ".AGHA0AHHGAACA.",
    "MMMA0fhh0GFEDCA",
    "P0PNA000HGFEDCA",
    "P0PNGGHGAAAEDBA",
    "OPPNFGGAHFADCBA",
    "MNM0AAAAAAADBA.",
    "...0432210ABA..",
    "....000000.A...",
))
NECK = (12, 7)                                                 # column, row: what the head turns about
TUSK = check((                                                 # over the jaw, its point up
    ".00..",
    "0v0..",
    "0vu0.",
    ".0ut0",
    "..HG0",
    "...0.",
))
TUSK_AT = (3, 6)                                               # column, row of the head its corner lies on
LOW = check((                                                  # the head down to ram, drawn and not turned
    "...........A.A..",
    "..........AIAHA.",
    "......AAA.AGAFA.",
    "....AAIJHAAFAEA.",
    "...AIJIHHGAAADCA",
    "..AHIJHHA0GAADCA",
    "..AHIHA0AGHGEDCA",
    ".AGHA0fhh0GFEDCA",
    ".MMMGA000HGFEDBA",
    "MPQPNFGGGAAAEDBA",
    "P0P0NFGGAHFADBA.",
    "P0P0NAFFAAADCBA.",
    "OPPPN0AAAACBBA..",
    ".MNM.0432210A...",
    "......00000.....",
))
LOW_NECK = (13, 6)
LANCE = check((                                                # the tusk levelled at you
    ".000....",
    "0vvv00..",
    ".000vv0.",
    "...0uutH",
    "....00HG",
    "......0.",
))
LANCE_AT = (-1, 8)
HOOF = check((
    ".2331.",
    "145320",
    "000000",
))
TAIL = (check(("..OO.", ".O..P", "..OP.", "OOP..", "P....")), check((".OO..", "O..P.", ".OP..", ".OOP.", "P....")))


def cog(cv, cx, cy, spin, radius=9.3, root=6.6, teeth=8, wide=1.7, hot=False):
    """The Enchanted Cog on its back, face on: a brass rim with square teeth, an ember rune on each quarter of it, a steel hub."""
    cells = {}
    n = 4
    for y in range(int(cy - radius) - 2, int(cy + radius) + 3):
        for x in range(int(cx - radius) - 2, int(cx + radius) + 3):
            hit = 0
            for j in range(n):
                for i in range(n):
                    dx, dy = x + (i + 0.5) / n - cx, y + (j + 0.5) / n - cy
                    if math.hypot(dx, dy) <= root:
                        hit += 1
                        continue
                    a = math.degrees(math.atan2(dy, dx)) - spin
                    k = math.radians((round(a / (360.0 / teeth)) * (360.0 / teeth) + spin))      # the nearest tooth's own direction
                    along, across = dx * math.cos(k) + dy * math.sin(k), abs(dy * math.cos(k) - dx * math.sin(k))
                    hit += along <= radius and across <= wide - 0.10 * max(0.0, along - root)
            if hit * 2 >= n * n:
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                r, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360
                lit = -(dx * 0.62 + dy * 0.78) / max(1.0, r)     # 1 towards the light
                rune = abs(((a - spin + 45 + 22.5) % 90) / 90 - 0.5) < 0.09
                if r > root - 0.4:
                    c = "I" if lit > 0.45 else "H" if lit > 0.0 else "F" if lit > -0.5 else "D"
                elif r > root - 1.5:
                    c = "H" if lit > 0.45 else "G" if lit > -0.2 else "D"
                elif r > root - 3.2:
                    c = ("h" if hot else "f") if rune else "F" if lit > 0.35 else "E" if lit > -0.4 else "C"
                elif r > root - 4.1:
                    c = "B"
                elif r < 2.4:
                    c = "7" if lit > 0.4 and r > 1 else "4" if r > 1 else "1"
                else:
                    c = "D" if abs(((a - spin) % 90) / 90 - 0.5) < 0.2 else "A"
                cells[(x, y)] = c
    for (x, y) in list(cells):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            cells.setdefault((x + dx, y + dy), "A")
    for (x, y), c in cells.items():
        cv.dot(x, y, c)


class Pose:
    def __init__(self, feet, body=(0, 0), pitch=0.0, head=(0, 0), nod=0.0, spin=0.0, tail=0, hot=False, low=False):
        self.feet = feet                                       # near front, near hind, far front, far hind: (x, y), y 0 on the ground
        self.body, self.pitch = body, pitch                    # whole px; degrees, nose down positive (the hips and the shoulders move)
        self.head, self.nod, self.low = head, nod, low         # whole px; degrees, nose down positive; the head down to ram (LOW)
        self.spin, self.tail, self.hot = spin, tail, hot         # the gear's turn; the runes and the furnace white-hot


FRONT, HIND = (-5.6, -9.2), (7.6, -8.6)                      # the near shoulder and hip, before the body moves
FAR = (2.4, -0.3)                                              # the far pair stand this much back
THIGH, SHIN = 4.0, 4.4


def tilt(p, pose):
    """A point of the body after its pitch and its move."""
    a = math.radians(-pose.pitch)
    x, y = p[0], p[1] + 10.0
    return x * math.cos(a) - y * math.sin(a) + pose.body[0], x * math.sin(a) + y * math.cos(a) - 10.0 + pose.body[1]


def leg(cv, hip, foot, front, near):
    """A short stout leg: a steel thigh, a gilt knee, a piston, a split hoof."""
    knee, end = bend(hip, (foot[0], foot[1] - 2.4), THIGH, SHIN, -1 if front else 1)
    cv.limb(hip, knee, 4.2 if near else 3.6, [KEY[c] for c in "7542"], KEY["0"])
    cv.limb(knee, end, 2.6, [KEY[c] for c in "753"], KEY["0"])
    kx, ky = int(round(knee[0])), int(round(knee[1]))
    for dx, dy, c in ((-1, -1, "I"), (0, -1, "G"), (1, -1, "D"), (-1, 0, "H"), (0, 0, "F"), (1, 0, "C"), (0, 1, "D")):      # the knee's cap
        cv.dot(kx + dx, ky + dy, c)
    cv.rows(foot[0] - 3, foot[1] - 3, HOOF)


def disc(cv, sx, sy, radius):
    """The plate over a leg's root: gilt, domed, a bolt in its middle."""
    for y in range(-7, 7):
        for x in range(-7, 7):
            r = math.hypot(x + 0.5, y + 0.5)
            if r > radius:
                continue
            lit = -(x * 0.62 + y * 0.78) / radius
            c = "A" if r > radius - 0.95 else "J" if lit > 0.60 else "I" if lit > 0.28 else "G" if lit > -0.08 else "E" if lit > -0.45 else "C"
            cv.dot(sx + x, sy + y, c)
    for dx, dy, c in ((-1, -1, "A"), (0, -1, "B"), (-1, 0, "B"), (0, 0, "I")):
        cv.dot(sx + dx, sy + dy, c)


def body(cv, pose):
    def at(x, y):
        return tilt((x, y), pose)

    def dot(x, y, c, over=None):
        px, py = at(x, y)
        q = (int(round(px)), int(round(py)))
        if over is None or cv.px.get(q) in over:
            cv.dot(q[0], q[1], c)
    tx, ty = at(11.4, -13.2)
    cv.rows(tx, ty - 3, TAIL[pose.tail])
    gx, gy = at(-2.4, -15.2)
    cog(cv, round(gx), round(gy), pose.spin, hot=pose.hot)
    # the neck: steel bellows
    cv.tube([at(-12, -11.4), at(-6, -11.4)], [6.0, 7.0], [KEY[c] for c in "54321"], KEY["0"], rings=(2, 2))
    # the frame under the plates, its furnace burning through three slits
    cv.tube([at(-5, -7.8), at(8, -7.8)], [5.4, 4.8], [KEY[c] for c in "43210"], KEY["0"])
    # two plates of indigo lacquer: the high shoulders, the rump
    lacquer = [KEY[c] for c in "lkjjiwg"]
    cv.tube([at(5.0, -11.0), at(8.2, -10.4)], [8.6, 7.0], lacquer, KEY["g"])
    cv.tube([at(-5.4, -11.8), at(0.6, -11.6)], [10.2, 9.8], lacquer, KEY["g"])
    plates = {KEY[c] for c in "lkjiwg"}
    for y in range(-17, -5):                                   # the gilt band between them
        t = (y + 17) / 12.0
        dot(1.6, y, "I" if t < 0.3 else "G" if t < 0.65 else "E", plates)
        dot(2.6, y, "H" if t < 0.3 else "F" if t < 0.65 else "D", plates)
        dot(3.6, y, "B", plates)
    for x, y in ((-6.0, -15.4), (-2.0, -15.6)):                # rivets along the back
        dot(x, y, "H")
        dot(x + 1, y + 1, "g")
    for x in range(5, 12):                                     # the rump plate's gilt edge, over the leg
        dot(x, -7.6 + (x > 9), "F" if x < 8 else "D", plates)
    dot(6.0, -13.6, "H")
    dot(7.0, -12.6, "g")
    for y, c in ((-10.0, "h" if pose.hot else "f"), (-8.0, "h" if pose.hot else "e")):      # the furnace, through two slits in the flank
        for x in (-0.6, 0.4):
            dot(x, y, c)
        dot(-1.6, y, "0")
        dot(-0.6, y + 1, "0")
        dot(0.4, y + 1, "0")


def head(cv, pose):
    nx, ny = tilt((-10.2, -11.4), pose)
    nx, ny = round(nx) + pose.head[0], round(ny) + pose.head[1]
    if pose.low:
        x0, y0 = nx - LOW_NECK[0], ny - LOW_NECK[1]
        cv.rows(x0, y0, LOW)
        cv.rows(x0 + LANCE_AT[0], y0 + LANCE_AT[1], LANCE)
        return
    if abs(pose.nod) < 1:
        x0, y0 = nx - NECK[0], ny - NECK[1]
        cv.rows(x0, y0, HEAD)
        cv.rows(x0 + TUSK_AT[0], y0 + TUSK_AT[1], TUSK)
        return
    cv.turned(HEAD, NECK, pose.nod, (nx, ny), "A")
    cv.turned(TUSK, (2.5, 4.0), pose.nod, point((nx, ny), NECK, pose.nod, TUSK_AT[0] + 2.5, TUSK_AT[1] + 4.0), "0")


def frame(p):
    far, mid, near = Canvas(KIT, 1), Canvas(KIT), Canvas(KIT)
    nf, nh, ff, fh = p.feet
    f, h = tilt(FRONT, p), tilt(HIND, p)
    leg(far, (f[0] + FAR[0], f[1] + FAR[1]), ff, True, False)
    leg(far, (h[0] + FAR[0], h[1] + FAR[1]), fh, False, False)
    body(mid, p)
    head(mid, p)
    leg(near, h, nh, False, True)
    leg(near, f, nf, True, True)
    sx, sy = tilt((-5.0, -10.0), p)
    disc(near, round(sx), round(sy), 4.4)
    for cv in (far, mid, near):
        tidy(cv)
    return far, mid, near


STAND = ((-7, 0), (8, 0), (-3, 0), (11, 0))
STEP = 4.5                                                     # half a trot's stride, art px


def step(phase, x0, reach=STEP, lift=2.4, stance=0.5):
    """A hoof's place at `phase` of a stride: back along the ground while it stands, forward through the air after."""
    phase %= 1.0
    if phase < stance:
        return x0 - reach + 2 * reach * phase / stance, 0
    t = (phase - stance) / (1 - stance)
    return x0 + reach - 2 * reach * smooth(t), -lift * math.sin(math.pi * t)


def whole(feet):
    return tuple((round(x), round(y)) for x, y in feet)


def frames():
    out = []
    for k in range(4):
        out.append(("Idle", Pose(STAND, body=(0, (0, 0, 1, 1)[k]), head=(0, (0, 0, 0, 1)[k]), spin=3 * k, tail=k // 2)))
    for k in range(8):
        t = k / 8.0
        feet = whole((step(t, -7), step(t + 0.5, 8), step(t + 0.5, -3), step(t, 11)))
        bob = (0, 1, 0, 0)[k % 4]
        out.append(("Trot", Pose(feet, body=(0, bob), head=(0, (0, 0, 1, 0)[k % 4]), nod=0, spin=4.5 * k, tail=k // 2 % 2)))
    for k in range(6):
        scrape = (0, 2, 4, 6, 3, 0)[k]
        lift = (0, 0, 0, -1, -3, -2)[k]
        feet = ((-9 + scrape, lift), (9, 0), (-5, 0), (12, 0))
        out.append(("Paw", Pose(feet, body=(1, 1), pitch=5, head=(0, (0, 1, 1, 0, 0, 0)[k]), low=True, spin=7.5 * k, tail=k % 2, hot=True)))
    ram = (                                                    # a gallop: gathered, off the hind legs, stretched, onto the fore legs, over them, gathering
        (((-4, 0), (3, 0), (-1, -1), (6, 0)), (0, 0), 0),
        (((-8, -3), (6, 0), (-6, -4), (9, 0)), (0, -1), -3),
        (((-12, -3), (11, -1), (-9, -4), (14, -2)), (0, -2), 0),
        (((-12, 0), (12, -3), (-9, -1), (14, -4)), (0, -1), 4),
        (((-8, 0), (9, -4), (-5, 0), (11, -4)), (0, 0), 5),
        (((-3, 0), (4, -2), (0, 0), (7, -3)), (0, 0), 3),
    )
    for k, (feet, move, pitch) in enumerate(ram):
        out.append(("Ram", Pose(feet, body=move, pitch=4 + pitch, head=(0, (1, 1, 1, 0, 0, 1)[k]), low=True, spin=15 * k, tail=k % 2, hot=True)))
    for k in range(2):
        out.append(("Skid", Pose(((-12, 0), (4, 0), (-9, 0), (7, 0)), body=(2, 1), pitch=-6, head=(1, -1), nod=-8 + 4 * k, spin=6 * k, tail=k)))
    for k in range(4):
        out.append(("Dazed", Pose(((-8, 0), (9, 0), (-4, 0), (12, 0)), body=(0, 1), pitch=3, head=((0, 1, 0, -1)[k], 1), nod=24, spin=0, tail=0)))
    out.append(("Air", Pose(((-11, -5), (11, -2), (-8, -5), (13, -3)), body=(0, -2), pitch=-4, head=(0, 0), nod=6, spin=9, tail=1)))
    return out


RAM_CYCLE = 104                                                # game px it covers in one turn of the gallop


def gores(planes):
    """What is left of it: the mask, the gear, a leg."""
    hd = Canvas(KIT)
    hd.rows(0, 0, HEAD)
    hd.rows(TUSK_AT[0], TUSK_AT[1], TUSK)
    gear = Canvas(KIT)
    cog(gear, 0, 0, 10)
    foot = Canvas(KIT)
    leg(foot, (0, -9), (-1, 0), True, True)
    return {"Head": cropped(hd), "Gear": cropped(gear), "Leg": cropped(foot)}


def write_rig(path, cells, fr):
    seq, at = [], 0
    for name in dict.fromkeys(n for n, _ in fr):
        n = sum(1 for m, _ in fr if m == name)
        seq.append("%s = %d, %sFrames = %d" % (name, at, name, n))
        at += n
    text = """// <auto-generated> by art/cogcultists/make_cog_hog_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>The Cog-Hog's grid sheets (game px, facing left): far, middle, near and glow, equal cells with 2 px beside and under each;
	/// the origin is the ground point between its feet. TrotCycle, RamCycle: px covered in one turn of each (its planted feet don't
	/// slide). Snout: where its steam comes out, head down. Gear: the middle of the cog on its back.</summary>
	public static class CogHogRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;
		public const int %s;
		public const int TrotCycle = %d, RamCycle = %d;
		public const int SnoutX = %d, SnoutY = %d, GearX = %d, GearY = %d;
	}
}
""" % (cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, COLUMNS, len(fr), ", ".join(seq), round(STEP * 4) * 2, RAM_CYCLE, -48, -10, -4, -30)
    with open(os.path.join(os.getcwd(), path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


COLUMNS = 4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only")
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    planes = [frame(p) for _, p in fr]
    if a.preview:
        pick = list(range(len(fr)))
        if a.only:
            count, names = {}, []
            for n, _ in fr:
                names.append("%s%d" % (n, count.setdefault(n, 0)))
                count[n] += 1
            pick = [names.index(n) for n in a.only.split(",")]
        sheet_preview([flat(planes[i]) for i in pick], a.preview, a.scale, a.cols)
    if a.no_export:
        return
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), OUT + "NPCs/CogHog%s.png" % suffix)
    export(cells.grid([glow_of(pl) for pl in planes], True), OUT + "NPCs/CogHog_Glow.png")
    write_rig(OUT + "NPCs/CogHogRigData.cs", cells, fr)
    for name, im in gores(planes).items():
        export(im, OUT + "Gores/CogHog_Gore%s.png" % name)


if __name__ == "__main__":
    main()
