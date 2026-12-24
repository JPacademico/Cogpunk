"""The Shitgun, its shots and the Rat Fever's own icons (D4), 0.67.0 (the plague's since 0.69.0). Run from the repo root:

    python -P art/secrets/ratfever/make_shitgun_art.py [--preview FILE]

The gun's maps are in shitgun.py (shared with the Rat King, who carries it). Outputs, Content/Secrets/RatFever/Weapons/:
    TheShitgun.png          31 x 16 art px: the item, pointing right (D4 rule 8)
    TheShitgun_Held.png     the gun in the hand, pointing right, one cell a step of the reload: 0 shut, 1 the barrels dropping, 2 open, the
                            spent shells out, 3 open with two new ones in, 4 coming shut; the fist's place in the cell is printed and
                            kept in TheShitgunRigData.cs
    RatDropping.png         a dropping at 16 headings (Core/Visuals/HeadingSprite: row 0 to the right, then clockwise)
    DroppingSplat.png       what it leaves on a wall or an enemy: 5 frames
    ShitgunFlash.png        a blast at the muzzles: fire, then brown smoke with a green reek in it: 6 frames
and Content/Secrets/RatFever/: RatFeverIcon.png (the event's progress bar), Buffs/RatFeverBuff.png, Buffs/BubonicPlague.png,
Gores/Shitgun_GoreShell.png.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
import shitgun  # noqa: E402
from make_rats_art import noise  # noqa: E402
from partkit import Cells, Kit, check, export, image, sheet_preview  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/RatFever/"
HI, OK, FR, FE, AM, IV, CR, GI, BL, ST, SM, IR, RO = (RAMP[k] for k in ("hide", "oak", "frog", "fel", "amber", "ivory", "crimson", "gilt", "bloom", "steel", "steam", "iron", "rogue"))
# the 0.67.0 Fever Rat's ashen coat, which the event's icons keep (the rat itself is Rabies Ronnie now)
ASH = [IV[0], IV[1], HI[3], IV[2], IV[3], IV[4]]
FEVER = Kit(dict([(str(i), ASH[i]) for i in range(6)] + list(zip("ABCDEFG", BL)) + list(zip("nrs", (FE[4], FE[6], FE[7])))
                 + [("w", IV[5]), ("W", IV[4]), ("N", CR[1]), ("P", CR[2]), ("M", SM[3]), ("L", SM[2]), ("k", IR[0])]),
            [ASH, BL, FE, CR, SM], "rs")
OPEN = 36.0


def item():
    cv = shitgun.KIT.canvas()
    shitgun.parts(cv)
    return image(cv, shitgun.W, shitgun.H, 0, 0)


HELD = ((0.0, False), (OPEN * 0.5, False), (OPEN, False), (OPEN, True), (OPEN * 0.45, True))


def held(open_, shells):
    """The gun pointing right, its fist at (0, 0): drawn pointing left from the mirrored maps, then mirrored back, so its light is right."""
    cv = shitgun.KIT.canvas()
    shitgun.draw(cv, (0.0, 0.0), 0.0, open_, shells=shells)
    out = shitgun.KIT.canvas()
    for (x, y), c in cv.px.items():
        out.put(-1 - x, y, c)
    return out


def dropping(k):
    """A pellet of the rat's own make at heading k (of 16): a fat grain, darker behind, a wet glint on top; its light stays put."""
    im = Image.new("RGBA", (9, 9), (0, 0, 0, 0))
    a = 2 * math.pi * k / 16
    ca, sa = math.cos(a), math.sin(a)
    cells = {}
    for y in range(9):
        for x in range(9):
            n = 0
            for j in range(4):
                for i in range(4):
                    wx, wy = x + (i + 0.5) / 4 - 4.5, y + (j + 0.5) / 4 - 4.5
                    lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca
                    n += (lx / 3.5) ** 2 + (ly / (2.25 if lx < 0.8 else 2.0)) ** 2 <= 1.0
            if n >= 8:
                cells[(x, y)] = -((x - 4) * 0.62 + (y - 4) * 0.78)
    for (x, y), v in cells.items():
        rim = [d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + d[0], y + d[1]) not in cells]
        c = HI[1] if rim and all(d in ((-1, 0), (0, -1)) for d in rim) else HI[0] if rim else OK[3] if v > 1.0 else HI[2] if v > -0.6 else HI[1]
        im.putpixel((x, y), tuple(c) + (255,))
    best = max((v, q) for q, v in cells.items() if all((q[0] + dx, q[1] + dy) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
    im.putpixel(best[1], tuple(OK[5]) + (255,))
    return im


SPLAT, SPLAT_FRAMES = 18, 5
SPATTER = [(math.cos(a) * r, math.sin(a) * r, s) for a, r, s in ((0.3, 1.0, 2.0), (1.2, 0.8, 1.6), (2.2, 1.05, 1.8), (3.3, 0.9, 2.1), (4.1, 1.1, 1.5), (5.2, 0.85, 1.9))]


def splat(k):
    """It bursts into blobs that fly out and shrink, a green reek curling off."""
    im = Image.new("RGBA", (SPLAT, SPLAT), (0, 0, 0, 0))
    c = SPLAT / 2.0
    reach, size = ((1.0, 1.35), (3.2, 1.15), (5.0, 0.85), (6.2, 0.55), (6.8, 0.3))[k]
    val = set()
    for y in range(SPLAT):
        for x in range(SPLAT):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            hit = k < 2 and math.hypot(dx, dy) < (3.2, 2.4)[k]
            for sx, sy, s in SPATTER:
                hit = hit or math.hypot(dx - sx * reach, dy - sy * reach - k * k * 0.12) < s * size
            if hit:
                val.add((x, y))
    for (x, y) in val:
        rim = [d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + d[0], y + d[1]) not in val]
        col = HI[1] if rim and all(d in ((-1, 0), (0, -1)) for d in rim) else HI[0] if rim else OK[3] if (x + y) % 5 == 0 else HI[2]
        im.putpixel((x, y), tuple(col) + (255,))
    for i, (gx, gy) in enumerate(((-3, -4), (4, -5), (0, -6))):                # the reek
        if k >= 1 + i % 2:
            x, y = int(c + gx + (k % 2)), int(c + gy - k)
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                if 0 <= x + dx < SPLAT and 0 <= y + dy < SPLAT and (x + dx, y + dy) not in val:
                    im.putpixel((x + dx, y + dy), tuple(FR[6 if dx + dy == 0 else 5]) + (255,))
    return im


FLASH, FLASH_FRAMES = 30, 6
FIRE = [(255, 250, 222), AM[5], AM[4], AM[2], AM[1], AM[0]]
SMOKE = [HI[0], HI[1], HI[2], HI[3], IV[2]]


def flash(k):
    """A blast seen from anywhere (the game never turns it): a star of fire, then a brown puff that swells, greens at its edge and tears."""
    im = Image.new("RGBA", (FLASH, FLASH), (0, 0, 0, 0))
    c = FLASH / 2.0
    r = (6.0, 9.5, 11.0, 12.0, 12.5, 12.8)[k]
    val = {}
    for y in range(FLASH):
        for x in range(FLASH):
            dx, dy = x + 0.5 - c, y + 0.5 - c + k * 0.4
            d, a = math.hypot(dx, dy), math.atan2(dy, dx)
            wob = noise(dx * 0.24 + 20, dy * 0.24 + 20 + k * 0.5, 5) - 0.5
            star = 0.72 + 0.28 * abs(math.cos(a * 4)) if k < 2 else 1.0
            q = 1.0 - d / (r * star) + (0.30 if k < 2 else 0.62) * wob
            if q > 0.02 + max(0.0, k - 2) * 0.17:
                val[(x, y)] = (q, dx, dy, wob)
    for (x, y), (q, dx, dy, wob) in val.items():
        rim = any((x + a, y + b) not in val for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        heat = q + (0.42, 0.10, -0.42, -1.0, -2.0, -2.0)[k]
        if heat > 0.0:
            col = FIRE[max(0, min(5, 5 - int(heat * 6.5)))]
        else:
            lit = -(dx * 0.6 + dy * 0.8) / r + wob
            col = SMOKE[max(1, min(4, 2 + (lit > 0.10) + (lit > 0.52) - (lit < -0.35)))]
            if rim:
                col = SMOKE[0] if lit < 0.2 else SMOKE[1]
            elif k >= 2 and wob > 0.17:
                col = FR[5] if lit < 0.2 else FR[6]                          # the reek in it
        im.putpixel((x, y), tuple(col) + (255,))
    return im


SHELL_KEY = {"a": CR[0], "b": CR[2], "c": CR[3], "d": CR[4], "U": GI[0], "X": GI[5], "Y": GI[7], "Z": GI[8]}
SHELL = check((
    "aaaaaUU.",
    "addccXZU",
    "acbbbWXU".replace("W", "X"),
    "aaaaaUU.",
), "SHELL")

# a fever rat's head sweating over a thermometer: the event's icon
EVENT = check((
    "................",
    "..........00....",
    ".........0EF0...",
    "......000EFF0...",
    "...000554EED0.v.",
    "..05543343D20vPv",
    ".055443330320vPv",
    "BB54rs3333210vPv",
    "CB44srk333210vPv",
    ".0444333322110Pv",
    "..0PPPPN322110Pv",
    "..0wPPPN22110vQv",
    "...0wNN02110vQYQ",
    "....000 0000vQQQ".replace(" ", "0"),
    ".............vvv",
    "................",
), "EVENT")
# the debuff: the same rat's eye under a heavy lid, sweat drops round a bitten paw print
BUFF = check((
    "............00..",
    "...t.......0EF0.",
    "..tT....000EFF0.",
    "..T..000554EED0.",
    "....05543343D20.",
    "...05544333032 0".replace(" ", "0"),
    "..BB54rs33332100",
    "..CB44srk3332100",
    "...0444333322110",
    "....0PPPPN322110",
    "....0wPPPN221100",
    ".....0wNN021100.",
    "..t...000 0000..".replace(" ", "0"),
    ".tT.......t.....",
    ".T.......tT.....",
    ".........T......",
), "BUFF")


# the plague: a heart gone black, boils coming up on it
PLAGUE = check((
    "................",
    "..aaaa....aaaa..",
    ".aeedca..acccba.",
    "aeedddcaacdcccba",
    "aedzgdccccccccba",
    "acdgGdcccdddccba",
    "abcddcccdzgdcbba",
    "abcccccddgGdcbba",
    ".abccccccddcbba.",
    ".abccdddccccbba.",
    "..abdzgdccbbba..",
    "...abgGdccbba...",
    "....abddcbba....",
    ".....abcbba.....",
    "......abba......",
    ".......aa.......",
), "PLAGUE")


def pic(rows, extra):
    key = dict(FEVER.key)
    key.update(extra)
    kit = Kit(key, FEVER.ramps, "")
    cv = kit.canvas()
    cv.rows(0, 0, rows)
    return image(cv, len(rows[0]), len(rows), 0, 0)


def column(images, gap=1):
    w, h = images[0].size
    out = Image.new("RGBA", (w, (h + gap) * len(images)), (0, 0, 0, 0))
    for k, im in enumerate(images):
        out.paste(im, (0, k * (h + gap)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    guns = [held(*h) for h in HELD]
    if a.preview:
        sheet_preview(guns, a.preview, 8, 3)
    w = OUT + "Weapons/"
    export(item(), w + "TheShitgun.png")
    cells = Cells(guns, 1)
    export(cells.grid(guns), w + "TheShitgun_Held.png")
    muzzle = shitgun.MUZZLE[0] - shitgun.GRIP[0], shitgun.MUZZLE[1] - shitgun.GRIP[1]
    text = """// <auto-generated> by art/secrets/ratfever/make_shitgun_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.RatFever.Weapons
{
	/// <summary>The Shitgun in the hand (game px, pointing right): one column of cells, 2 px between them; the fist on the stock's wrist at
	/// (GripX, GripY) of a cell, the muzzles and the breech from the fist.</summary>
	public static class TheShitgunRigData
	{
		public const int CellWidth = %d, CellHeight = %d, Frames = %d, GripX = %d, GripY = %d;
		public const int Shut = 0, Dropping = 1, Open = 2, Loaded = 3, Closing = 4;
		public const int MuzzleX = %d, MuzzleY = %d, BreechX = %d, BreechY = %d;
		public const int DroppingCell = 18, DroppingHeadings = 16, SplatCell = %d, SplatFrames = %d, FlashCell = %d, FlashFrames = %d;
	}
}
""" % (cells.w * 2, cells.h * 2, len(HELD), cells.ox * 2, cells.oy * 2, round(muzzle[0] * 2), round(muzzle[1] * 2),
       round((shitgun.HINGE[0] - shitgun.GRIP[0]) * 2), round((shitgun.HINGE[1] - shitgun.GRIP[1] - 4) * 2), SPLAT * 2, SPLAT_FRAMES, FLASH * 2, FLASH_FRAMES)
    with open(os.path.join(os.getcwd(), w + "TheShitgunRigData.cs"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    export(column([dropping(k) for k in range(16)]), w + "RatDropping.png")
    export(column([splat(k) for k in range(SPLAT_FRAMES)]), w + "DroppingSplat.png")
    export(column([flash(k) for k in range(FLASH_FRAMES)]), w + "ShitgunFlash.png")
    shell = Image.new("RGBA", (8, 4), (0, 0, 0, 0))
    for y, row in enumerate(SHELL):
        for x, ch in enumerate(row):
            if ch in SHELL_KEY:
                shell.putpixel((x, y), tuple(SHELL_KEY[ch]) + (255,))
    export(shell, OUT + "Gores/Shitgun_GoreShell.png")
    export(pic(EVENT, {"v": ST[7], "P": CR[2], "Q": CR[3], "Y": CR[5]}), OUT + "RatFeverIcon.png")
    export(pic(BUFF, {"t": RAMP["denim"][4], "T": RAMP["denim"][5], "Q": CR[4]}), OUT + "Buffs/RatFeverBuff.png")
    export(pic(PLAGUE, {"a": RO[0], "b": RO[1], "c": RO[2], "d": RO[3], "e": RO[4], "z": FE[8] if len(FE) > 8 else FE[-1], "g": FE[-2], "G": FE[-3]}), OUT + "Buffs/BubonicPlague.png")


if __name__ == "__main__":
    main()
