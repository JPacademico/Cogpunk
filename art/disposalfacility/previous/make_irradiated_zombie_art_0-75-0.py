"""Source for the Irradiated Zombie and its head (D4, 0.75.0, user: ""irradiated zombie" a faster zombie that on death summons its flying zombie head that spits
corrosive projectiles"). Run from the repo root:

    python -P art/disposalfacility/make_irradiated_zombie_art.py [--preview FILE]

One of the repository's keepers, still in what is left of a hazard suit, green light in its skull and in the hole in its side; it runs bent forward, arms out. The
heads and the chest are maps typed by hand, the limbs shaped in code (art/templates/partkit.py), facing left, the origin on the ground between the feet; the
head's is its middle.
    IrradiatedZombie.png, _Glow.png       run 8, jump 1, stagger 2 (one column)
    IrradiatedZombieHead.png, _Glow.png   hover 6, spit 4 (one column)
    CorrosiveSpit.png                     3 frames of a glob, 1 px gutter
    Gores/IrradiatedZombie_Gore1-4.png, Gores/IrradiatedZombieHead_Gore1-2.png
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Kit, Cells, bend, check, cropped, export, glow_of, sheet_preview, tidy  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/DisposalFacility/NPCs/"
FROG, BELLY, GILT, STEEL, FELL, IVORY, CRIMSON = (RAMP[k] for k in ("frog", "belly", "gilt", "steel", "fellfire", "ivory", "crimson"))
KEY = {"0": FROG[0], "2": FROG[2], "3": FROG[3], "4": FROG[4], "5": FROG[5], "6": FROG[6], "7": FROG[7], "x": STEEL[0], "k": CRIMSON[1], "K": CRIMSON[2], "t": IVORY[4], "u": IVORY[2],
       "a": GILT[1], "b": GILT[2], "c": GILT[3], "d": GILT[5], "e": GILT[6], "f": GILT[7], "g": GILT[8], "1": STEEL[1], "s": STEEL[3], "S": STEEL[5], "T": STEEL[7],
       "m": FELL[3], "n": FELL[4], "o": FELL[5], "p": FELL[6], "q": FELL[7]}
KIT = Kit(KEY, [FROG, BELLY, GILT, STEEL, FELL, IVORY, CRIMSON], glow="nopq")
RUN = 8

HEAD = check((
    "...0000000..",
    "..056666540.",
    ".056no665430",
    ".0566onn5430",
    "0xx566xxx430",
    "0qx56xxqx430",
    "05x566xxx430",
    ".056x6655430",
    ".0x5xx554300",
    ".0tktkt5430.",
    ".0ktktk4300.",
    "..0000000..."), "head")
OPEN = check((
    "...0000000..",
    "..056666540.",
    ".056no665430",
    ".0566onn5430",
    "0xx566xxx430",
    "0qx56xxqx430",
    "05x566xxx430",
    ".056x6655430",
    ".0x5xx554300",
    ".0tktkt5430.",
    ".0kKKkk0430.",
    "0kKKKk0430..",
    "0tktkt430...",
    ".0000000...."), "open")
SPIT = check((
    "...0000000..",
    "..056666540.",
    ".056no665430",
    ".0566onn5430",
    "0xx566xxx430",
    "0qx56xxqx430",
    "0xx566xxx430",
    ".056x6655430",
    "0t5xx5554300",
    "0ktktkt5430.",
    "0npqonk5430.",
    "npqqpok0430.",
    "0nopnkk430..",
    "0ktktk4300..",
    ".0000000...."), "spit")
CHEST = check((
    "..0000000..",
    ".0fgfffde0.",
    "0fgfffeddb0",
    "0ffxxfxxdb0",
    "0fexxfxxdb0",
    "0ffefxeedb0",
    "0nofxxxddb0",
    "0pq5ffedcb0",
    "0opx5fedcb0",
    ".0n5xeedca0",
    ".0x5fddcba0",
    "..00000000."), "chest")


def limb(cv, a, joint, b, w, cols, line, dark=0):
    cv.dark = dark
    cv.tube([a, joint, b], [w, w, w - 0.6], cols, line)
    cv.dark = 0


SUIT, FLESH, BOOT = (GILT[7], GILT[5], GILT[3]), (FROG[6], FROG[5], FROG[3]), (STEEL[4], STEEL[2], STEEL[1])


def leg(cv, hip, foot, dark):
    knee, foot = bend(hip, (foot[0], foot[1] - 1.8), 5.6, 6.0, 1)
    limb(cv, hip, knee, foot, 4.2, SUIT, GILT[0], dark)
    cv.dark = dark
    x, y = round(foot[0]), round(foot[1])
    cv.rows(x - 4, y - 1, ("..000.", ".0SS0.", "0SSss0", "0ss110", ".0000."), dark=dark)
    cv.dark = 0


def arm(cv, shoulder, hand, dark, claw=0):
    elbow, hand = bend(shoulder, hand, 5.2, 5.4, -1)
    cv.dark = dark
    cv.tube([elbow, hand], [3.0, 2.4], FLESH, FROG[0])
    cv.tube([shoulder, elbow], [4.4, 3.8], SUIT, GILT[0])
    x, y = round(hand[0]), round(hand[1])
    for i, j, ch in ((-1, -1, "6"), (-2, -1, "5"), (-3, -1 - claw, "0"), (-1, 0, "5"), (-2, 0, "5"), (-3, 0, "4"), (-4, 0 + claw, "0"), (-1, 1, "4"), (-2, 1, "3"), (-3, 1 + claw, "0")):
        cv.dot(x + i, y + j, ch)
    cv.dark = 0


def zombie(near, far, bob, lean, reach, head=HEAD, tilt=0):
    """Two feet, how far down the body is, how far forward the chest leans, where the hands are."""
    cv = KIT.canvas()
    hx, hy = 1.0, -12.0 + bob
    arm(cv, (hx - lean - 1, hy - 8), (hx - lean - 10 + reach[1], hy - 8 + reach[2]), 2, 1)
    leg(cv, (hx + 1, hy), far, 2)
    leg(cv, (hx - 1, hy + 0.5), near, 0)
    cv.rows(round(hx - lean * 0.6 - 6), round(hy - 11), CHEST)
    cv.rows(round(hx - lean - 7.5), round(hy - 21 + tilt), head)
    arm(cv, (hx - lean + 1.4, hy - 7), (hx - lean - 8.6 + reach[0], hy - 6 - reach[2]), 0, 1)
    tidy(cv)
    return cv


def run(f):
    t = f / RUN * math.tau
    feet = []
    for phase in (0.0, math.pi):
        a = t + phase
        x, up = 7.0 * math.cos(a), max(0.0, math.sin(a)) * 3.4      # long strides
        feet.append((x - 0.5, -up))
    bob = (1, 1, 0, 0)[f % 4]                                # down as a foot lands, up as they pass; nothing lasts a single frame (D4 rule 17)
    return zombie(feet[0], feet[1], bob, 3.0, (math.sin(t) * 1.6, -math.sin(t) * 1.6, math.sin(t * 2) * 1.2), OPEN if f in (2, 3, 6, 7) else HEAD)


def jump():
    return zombie((-5, -4), (5.5, -1), 0, 3.4, (-0.5, 0.5, -3), OPEN)


def stagger(f):
    return zombie((-3.0, 0), (4.0, 0), 1 + f, -1.0 + f, (1.5, 2.0, 2 + f), HEAD, tilt=f)


SPINE = ("0tu0", ".00.", "0uu0", ".00.", ".0u0", "..0.")


def head(rows, sway, bob, burn):
    """The head alone, its middle at the origin: a stump of spine that swings under it, green fire behind."""
    cv = KIT.canvas()
    for k in range(9):                                       # the fire it flies on, streaming back
        a = k / 8
        x = 5.0 + a * 7 + 1.2 * math.sin(burn * 1.9 + k * 1.3)
        y = -4.5 + a * 9 - 3.0 * a * math.sin(burn * 1.1 + 1) + 1.4 * math.sin(burn * 1.3 + k * 2.1)
        r = 2.6 * (1 - a) + 0.6
        for j in range(math.floor(y - r), math.ceil(y + r) + 1):
            for i in range(math.floor(x - r), math.ceil(x + r) + 1):
                d = math.hypot(i + 0.5 - x, j + 0.5 - y) / r
                if d <= 1:
                    cv.dot(i, j, "p" if d < 0.35 and a < 0.4 else "o" if d < 0.6 else "n" if d < 0.85 else "m")
    for j, row in enumerate(SPINE):
        cv.rows(round(-1 + sway * j / 3), 5 + j + bob, (row,))
    cv.rows(-6, -7 + bob, rows)
    tidy(cv)
    return cv


def hover(f):
    s = math.sin(f / 6 * math.tau)
    return head(OPEN if f in (2, 3) else HEAD, 1.6 * s, (0, 0, 1, 1, 1, 0)[f], f)


def spit(f):
    return head((HEAD, OPEN, SPIT, OPEN)[f], (0, 0.6, 1.8, 1.0)[f], (0, -1, 0, 0)[f], f + 2)


def glob(f):
    cv = KIT.canvas()
    rows = ((".nnn.....", "npqpnm...", "nqqqponm.", "npqponmm.", ".noonm...", "..mm....."),
            ("..nnn....", ".npqpnmm.", "nqqqpoonm", ".noqponm.", "..nonm...", "...m....."),
            (".nnnm....", "noqpnnm..", "npqqpoonm", "nopqonm..", ".nnomm...", "........."))[f]
    cv.rows(0, 0, rows)
    return cv


def gores():
    a, b, c, d = (KIT.canvas() for _ in range(4))
    a.rows(0, 0, CHEST)
    arm(b, (0, 0), (-9, 4), 0, 1)
    leg(c, (0, 0), (-3, 11), 0)
    d.rows(0, 0, ("..00...", ".0uu00.", "0tu0uu0", ".00.0u0", "...0u0.", "..0uu0.", "...00.."))
    return a, b, c, d


def head_gores():
    a, b = KIT.canvas(), KIT.canvas()
    a.rows(0, 0, HEAD[:7])
    b.rows(0, 0, OPEN[8:])
    return a, b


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
    body = [run(f) for f in range(RUN)] + [jump()] + [stagger(f) for f in range(2)]
    heads = [hover(f) for f in range(6)] + [spit(f) for f in range(4)]
    globs = [glob(f) for f in range(3)]
    if a.preview:
        sheet_preview(body + heads + globs[:1], a.preview, scale=5, cols=8)
        sys.exit()
    for name, cvs in (("IrradiatedZombie", body), ("IrradiatedZombieHead", heads), ("CorrosiveSpit", globs)):
        cells = Cells(cvs)
        export(cells.grid(cvs), OUT + name + ".png")
        if name != "CorrosiveSpit":
            export(cells.grid([glow_of([c]) for c in cvs]), OUT + name + "_Glow.png")
        if name == "IrradiatedZombie":
            rig(name, "The Irradiated Zombie's sheet (game px, facing left): equal cells in one column, 2 px under each; the origin is the ground between its feet.", cells, len(cvs),
                (("Run", 0, RUN), ("Jump", RUN, 1), ("Stagger", RUN + 1, 2)))
        elif name == "IrradiatedZombieHead":
            rig(name, "Its head on its own; the origin is the head's middle.", cells, len(cvs), (("Hover", 0, 6), ("Spit", 6, 4)))
    for name, gs in (("IrradiatedZombie", gores()), ("IrradiatedZombieHead", head_gores())):
        for k, g in enumerate(gs):
            export(cropped(g), OUT + "Gores/%s_Gore%d.png" % (name, k + 1))
