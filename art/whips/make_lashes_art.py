"""The lashes of our whips (D4), 0.97.0 (user, 2026-12-30: "improve the design for the tar whip and quimera whip tar segment (so everything dont just look like a buch of conected balls)"). Run from the repo root:

    python -P art/whips/make_lashes_art.py [--preview FILE]

A lash is one long strip, hanging from the hand down to the tip, that the game lays along the whip slice by slice (Core/Visuals/LashRibbon): the first BODY rows repeat towards the hand, the OUTER rows after them taper
to the tip. So a whip is a body with weight, and no longer beads on a cord:
    tar      a spine sunk in wet tar, its ribs through it, a bone hook at the end      cactus   a ribbed vine with thorns to both sides
    sting    a scorpion's tail plate over plate                                         rope     a twisted rope with brass collars
    chain    steel links, every fourth of brass                                         jade     blades of jade strung on Jadey's cord
    braid    the Chimera's three cords, and a thinner tar, jade and vine for its tails

Every sheet is laid out alike (art px): strips of 12 x 112 side by side, 1 px apart; then a column 16 wide with the grip (its hand at 8, 6) and the tip (its joint at 8, 2) under it, and the drops of the tar.
Grips and tips are those the whips had (art/whips/previous), but for the tar's hook. The numbers are in Core/Visuals/LashRibbon.cs.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..")
for _p in ("templates", "bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(ART, _p))
from pixkit import export, preview  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
STEEL, GILT, HIDE, RED, IVORY, CACTUS, JADE, PINK, LEATHER = (R[k] for k in ("steel", "gilt", "hide", "crimson", "ivory", "cactus", "ghost", "bloom", "leather"))
TAR = [STEEL[0], LEATHER[0], LEATHER[1], STEEL[3], STEEL[5], STEEL[7], STEEL[8]]                        # wet: its gloss is cold
WIDE, BODY, OUTER, PARTS = 12, 48, 64, 16
HIGH, MID = BODY + OUTER, 5.5


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Strip:
    """A canvas of WIDE x HIGH art px, its middle line at x = 5.5 (between two pixels' centres)."""

    def __init__(self):
        self.px, self.lit = {}, set()

    def put(self, x, y, c, lit=False):
        if 0 <= x < WIDE and 0 <= y < HIGH:
            self.px[(int(x), int(y))] = tuple(c[:3])
            (self.lit.add if lit else self.lit.discard)((int(x), int(y)))

    def image(self, lit=False):
        im = Image.new("RGBA", (WIDE, HIGH))
        for q, c in self.px.items():
            if not lit or q in self.lit:
                im.putpixel(q, c + (255,))
        return im


def out(y):
    """0 along the body, 1 at the tip."""
    return max(0.0, (y - BODY) / (OUTER - 1))


def around(y, period, shift=0):
    """A wave that comes round after BODY rows, so the body repeats without a seam."""
    return math.sin(math.tau * (y + shift) / period)


# ---- the bodies -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def tar(thick=3.4, thin=1.7, ribs=12, sway=0.7):
    s = Strip()
    for y in range(HIGH):
        r = thick + (thin - thick) * ease(out(y)) + 0.42 * around(y, 16) * (1 - 0.6 * out(y)) + 0.25 * around(y, 9.6, 3)
        cx = MID + sway * around(y, 24, 5) * (1 - 0.5 * out(y))
        for x in range(WIDE):
            u = (x - cx) / r
            if abs(u) > 1:
                continue
            edge = abs(u) > 1 - 0.9 / r
            shade = 1 if u < 0.25 + 0.2 * around(y, 12) else 0
            c = TAR[0] if edge and u > 0 else TAR[1] if edge else TAR[2] if shade and -0.55 < u < -0.05 and (y * 7 + x * 3) % 11 > 2 else TAR[1]
            wet = abs(u + 0.42 + 0.12 * around(y, 24)) < 0.55 / r and (y // 3) % 4 != 1                    # its gloss, broken where it runs
            if wet and not edge:
                c = TAR[5] if (y // 3) % 4 == 2 else TAR[4]
            elif not edge and u > 0.3 and (y + 2) % 16 in (0, 1, 2) and abs(u - 0.5) < 0.6 / r:
                c = TAR[3]
            s.put(x, y, c)
    for y in range(4, HIGH - 6, ribs):                                                                   # a rib through the tar, slanting back to the hand
        r = thick + (thin - thick) * ease(out(y))
        cx = MID + sway * around(y, 24, 5) * (1 - 0.5 * out(y))
        left, right = round(cx - r - 0.6), round(cx + r + 0.6)
        for k, x in enumerate(range(left, right + 1)):
            side = abs(x - cx) / (r + 0.6)
            up = y - round(1.6 * side * side)
            if side > 0.45:
                s.put(x, up, IVORY[4] if x < cx else IVORY[2])
                s.put(x, up + 1, IVORY[2] if x < cx else IVORY[1])
        s.put(round(cx), y, IVORY[3])
        s.put(round(cx) - 1, y, IVORY[5])
        s.put(round(cx), y + 1, IVORY[1])
    return s


def vine(thick=2.7, thin=1.5, step=6, flowers=(70, 91)):
    s = Strip()
    for y in range(HIGH):
        r = thick + (thin - thick) * ease(out(y)) + 0.18 * around(y, 12, 2)
        cx = MID + 0.6 * around(y, 48) * (1 - 0.5 * out(y))
        for x in range(WIDE):
            u = (x - cx) / r
            if abs(u) > 1:
                continue
            edge = abs(u) > 1 - 0.8 / r
            rib = math.cos(u * math.pi * 2.0)                                                         # three ribs, lit from the left
            level = 2.1 - 1.1 * u + 0.8 * rib
            c = CACTUS[0] if edge and u > 0 else CACTUS[1] if edge else CACTUS[max(1, min(4, int(round(level))))]
            s.put(x, y, c)
    for k, y in enumerate(range(2, HIGH - 3, step)):                                                    # thorns, left and right in turn, bent towards the tip
        r = thick + (thin - thick) * ease(out(y))
        cx = MID + 0.6 * around(y, 48) * (1 - 0.5 * out(y))
        way = -1 if k % 2 == 0 else 1
        x = round(cx + way * (r + 0.4))
        s.put(x, y, IVORY[3])
        s.put(x + way, y + 1, IVORY[5] if way < 0 else IVORY[4])
        s.put(x + way * 2, y + 1 + (k % 3 == 0), IVORY[4] if way < 0 else IVORY[2])
        s.put(x - way, y, CACTUS[4] if way < 0 else CACTUS[3])
    for y in flowers:
        cx = MID + 0.6 * around(y, 48) * 0.6
        for dx, dy, c in ((0, 0, PINK[5]), (-1, 0, PINK[4]), (1, 0, PINK[3]), (0, -1, PINK[4]), (0, 1, PINK[2]), (-1, -1, PINK[3]), (1, 1, PINK[1])):
            s.put(round(cx) + dx, y + dy, c)
    return s


def sting(thick=3.7, thin=2.0, plate=8):
    s = Strip()
    for y in range(HIGH):
        r = thick + (thin - thick) * ease(out(y))
        for x in range(WIDE):
            v = (y + 3.4 * abs(x - MID) / thick) % plate / plate                                       # plates that widen to a pointed rim, each over the next
            own = r * (0.80 + 0.30 * v)
            u = (x - MID) / own
            if abs(u) > 1:
                continue
            edge = abs(u) > 1 - 0.8 / own
            if v < 0.13:
                c = RED[0] if edge else RED[3] if u < 0 else RED[1]                                      # the flesh under the rim before it
            else:
                level = 3.4 - 2.6 * u + 3.4 * v
                c = GILT[0] if edge and u > 0 or v > 0.90 and u > 0.1 else GILT[1] if edge else GILT[max(1, min(8, int(round(level))))]
                if not edge and abs(u + 0.30) < 0.45 / own and 0.55 < v < 0.88:
                    c = GILT[9]
            s.put(x, y, c)
    return s


def rope(thick=2.7, thin=2.2, turn=6.0, collar=24):
    s = Strip()
    for y in range(HIGH):
        r = thick + (thin - thick) * ease(out(y))
        for x in range(WIDE):
            u = (x - MID) / r
            if abs(u) > 1:
                continue
            edge = abs(u) > 1 - 0.8 / r
            lay = (y + 0.9 * (x - MID)) % turn / turn                                                  # the strands, laid round it
            level = 4.6 - 1.5 * u - 2.8 * abs(lay - 0.42)
            c = HIDE[0] if edge and u > 0 else HIDE[1] if edge or lay > 0.86 else HIDE[max(2, min(6, int(round(level))))]
            s.put(x, y, c)
    for y0 in range(10, HIGH - 8, collar):
        for dy, tone in enumerate((3, 7, 5, 1)):
            r = thick + (thin - thick) * ease(out(y0)) + 0.9
            for x in range(WIDE):
                u = (x - MID) / r
                if abs(u) <= 1:
                    s.put(x, y0 + dy, GILT[0] if abs(u) > 1 - 0.8 / r and (u > 0 or dy == 3) else GILT[max(1, min(9, tone + (1 if u < -0.2 else 0 if u < 0.35 else -2)))])
    return s


def chain(link=8):
    s = Strip()
    face = (".0110.", "013320", "13..21", "14..21", "13..21", "12..20", "012210", ".0110.")
    side = ("..", "10", "31", "41", "31", "21", "10", "..")
    for k, y0 in enumerate(range(0, HIGH, link // 2)):
        ramp = GILT if k // 2 % 4 == 3 else STEEL
        tone = {"0": 0, "1": 1, "2": 3, "3": 5, "4": 7}
        rows, x0 = (face, 3) if k % 2 == 0 else (side, 5)
        if k % 2 == 0:
            for dy, row in enumerate(rows):
                for dx, ch in enumerate(row):
                    if ch != ".":
                        s.put(x0 + dx, y0 + dy, ramp[min(len(ramp) - 1, tone[ch] + (1 if ramp is GILT and tone[ch] else 0))])
    for k, y0 in enumerate(range(4, HIGH, link)):                                                       # the ones edge on lie through them
        ramp = STEEL
        for dy, row in enumerate(side):
            for dx, ch in enumerate(row):
                if ch != ".":
                    s.put(5 + dx, y0 + dy, ramp[{"0": 0, "1": 2, "2": 4, "3": 6, "4": 8}[ch]])
    return s


def blades(wide=3.2, last=2.2, step=12, cord=True):
    """Jade blades on a cord, each pointing on to the next and lying over it: a sword come apart."""
    s = Strip()
    if cord:
        for y in range(HIGH):
            for x, c in ((5, RED[3] if y % 3 else RED[4]), (6, RED[1])):
                s.put(x, y, c)
    for y0 in range(0, HIGH, step):
        w = wide + (last - wide) * ease(out(y0))
        long_ = step - 1
        for dy in range(long_):
            v = dy / (long_ - 1)
            half = w * (0.55 + 0.45 * min(1.0, v / 0.22)) if v < 0.22 else w * (1 - ((v - 0.22) / 0.78) ** 1.5) + 0.35
            for x in range(WIDE):
                d = x - MID
                if abs(d) > half:
                    continue
                edge = abs(d) > half - 0.85
                if dy == 0:
                    c = GILT[7] if d < 0 else GILT[4]
                elif dy == 1:
                    c = GILT[4] if d < 0 else GILT[1]
                elif edge:
                    c = JADE[1] if d < 0 else JADE[0]
                else:
                    c = JADE[4] if d < -0.4 else JADE[2] if d > 0.6 else JADE[5] if v < 0.62 else JADE[3]
                s.put(x, y0 + dy, c, lit=c == JADE[5])
    return s


def braid():
    """The Chimera's three cords, plaited (art/soulweapons/make_chimera_whip_art.py), a turn every eight rows."""
    sys.path.insert(0, os.path.join(ART, "soulweapons"))
    import make_chimera_whip_art as chimera
    s, a = Strip(), chimera.Art(WIDE, HIGH + 16)
    chimera.braid(a, [(6.0, -4.0), (6.0, HIGH + 20.0)], thick=1.6, swing=2.0, period=8.0, start=-4.0)
    for (x, y), (c, _) in a.px.items():
        if 8 <= y < HIGH + 8:
            s.put(x, y - 8, c)
    return s


# ---- grips and tips ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
KEY = {"0": TAR[0], "1": TAR[1], "2": TAR[2], "3": TAR[3], "4": TAR[4], "5": TAR[5], "6": TAR[6], "i": IVORY[1], "I": IVORY[2], "j": IVORY[3], "J": IVORY[4], "K": IVORY[5]}
HOOK = (".....0110.......",                                                                             # the tar runs out over a tyrant's claw
        "....012510......",
        "....0145210.....",
        "...001542100....",
        "...0112421100...",
        "....0Jj1121i....",
        "...iKJjI11ii....",
        "...iKJjIi.0.....",
        "....iKJjIi......",
        "....iKJjjIi.....",
        ".....iKJjIi.....",
        "......iKJjIi....",
        ".......iKJIi....",
        "........iKJi....",
        "........iKJi....",
        ".......iKJi.....",
        ".......iKi......",
        "......iKi.......",
        "......ii........")
DROPS = ((".0.", "010", "141", "020"), (".0.", "010", "010", "141", "121", "020"), (".0.", ".0.", "010", "010", "141", "151", "121", "010"))


def old(name, box, at):
    """A piece of a sheet as it was (its px), laid with its corner at `at` (art px) in a cell of PARTS wide."""
    im = Image.open(os.path.join(HERE, "previous", name + ".png")).convert("RGBA").crop(box)
    im = im.resize((im.width // 2, im.height // 2), Image.NEAREST)
    cell = Image.new("RGBA", (PARTS, 30))
    cell.paste(im, at)
    return cell


def drawn(rows):
    cell = Image.new("RGBA", (PARTS, 30))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in KEY:
                cell.putpixel((x, y), KEY[ch] + (255,))
    return cell


def sheet(strips, grip, tips, drops=False, collar=None):
    """Strips side by side, then the grip, each strip's tip under it, the collar where the Chimera's parts, and the drops."""
    w = (WIDE + 1) * len(strips) + PARTS
    im = Image.new("RGBA", (w, HIGH))
    for k, s in enumerate(strips):
        im.paste(s, ((WIDE + 1) * k, 0))
    x = (WIDE + 1) * len(strips)
    im.paste(grip.crop((0, 0, PARTS, 24)), (x, 0))
    for k, t in enumerate(tips):
        im.paste(t.crop((0, 0, PARTS, 22)), (x, 25 + 23 * k))
    if collar:
        im.paste(collar.crop((0, 0, 10, 7)), (x + 3, 94))
    if drops:
        for k, rows in enumerate(DROPS):
            for y, row in enumerate(rows):
                for dx, ch in enumerate(row):
                    if ch in KEY:
                        im.putpixel((x + 1 + 5 * k + dx, HIGH - 10 + y), KEY[ch] + (255,))
    return im


def crack():
    """The flash where a tip cracks: a star that bursts and goes out, 5 frames of 32, white and greys for the whip's own light to colour."""
    tone = [R["steam"][k] for k in range(4)]
    out_ = []
    for k in range(5):
        im = Image.new("RGBA", (32, 32))
        long_, core, ring = (5, 10, 14, 15, 15)[k], (3.0, 3.4, 2.2, 1.0, 0.0)[k], (0, 0, 8.0, 11.5, 14.0)[k]
        gap = (0, 0, 3, 7, 11)[k]
        for y in range(32):
            for x in range(32):
                dx, dy = x - 15.5, y - 15.5
                d, a = math.hypot(dx, dy), math.atan2(dy, dx)
                c = None
                if d < core:
                    c = tone[3]
                for n in range(8):                                                                       # four long rays and four short ones between them
                    q = n * math.pi / 4 + 0.35
                    along, off = dx * math.cos(q) + dy * math.sin(q), abs(-dx * math.sin(q) + dy * math.cos(q))
                    far = long_ if n % 2 == 0 else long_ * 0.55
                    if gap <= along < far and off < 1.1 * (1 - (along - gap) / max(1, far - gap)) + 0.25:
                        c = tone[3] if along < gap + (far - gap) * 0.45 and k < 3 else tone[2] if k < 3 else tone[1]
                if ring and abs(d - ring) < 0.62 and (a * 5) % math.tau < math.tau * (0.9 - 0.2 * k):
                    c = c or tone[2 if k == 2 else 1 if k == 3 else 0]
                if c:
                    im.putpixel((x, y), c + (255,))
        out_.append(im)
    strip_ = Image.new("RGBA", (32, 33 * 5 - 1))
    for k, im in enumerate(out_):
        strip_.paste(im, (0, 33 * k))
    return strip_


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--preview")
    args = p.parse_args()
    small = {"tar": tar(2.4, 1.5, 12, 0.5), "jade": blades(2.6, 1.9, 10), "vine": vine(2.0, 1.3, 6, (84,))}
    # name: (strips, grip, tips, drops). The old sheets' hand and joints: art px (3.5, 4) of a 7 wide cell; the Cogwhip's (4, 4) of 8; Jadey's (4, 5) and (4, 1.5) of 8; the Chimera's (4.7, 8) and (4.7, 1) of 10
    made = {
        "Content/Junkyard/Weapons/TarWhipProjectile": ([tar()], old("TarWhipProjectile", (0, 0, 14, 24), (5, 2)), [drawn(HOOK)], True),
        "Content/Desert/Weapons/CactiWhipProjectile": ([vine()], old("CactiWhipProjectile", (0, 0, 14, 24), (5, 2)), [old("CactiWhipProjectile", (0, 72, 14, 94), (5, 0))], False),
        "Content/Desert/Weapons/StingwhipProjectile": ([sting()], old("StingwhipProjectile", (0, 0, 14, 24), (5, 2)), [old("StingwhipProjectile", (0, 72, 14, 94), (5, 0))], False),
        "Content/Scrap/Weapons/CogwhipProjectile": ([rope()], old("CogwhipProjectile", (0, 0, 16, 20), (4, 2)), [old("CogwhipProjectile", (0, 40, 16, 60), (4, 0))], False),
        "Content/Scrap/Weapons/CogspringWhipProjectile": ([chain()], old("CogspringWhipProjectile", (0, 0, 16, 20), (4, 2)), [old("CogspringWhipProjectile", (0, 40, 16, 60), (4, 0))], False),
        "Content/Bosses/Jadey/Weapons/JadeShaperWhipProjectile": ([blades()], old("JadeShaperWhipProjectile", (0, 0, 16, 28), (4, 1)), [old("JadeShaperWhipProjectile", (0, 54, 16, 80), (4, 0))], False),
        "Content/SoulWeapons/ChimeraWhipLash": ([braid(), small["tar"], small["jade"], small["vine"]], old("ChimeraWhipLash", (0, 0, 20, 36), (3, 0)),
                                                [old("ChimeraWhipLash", (22 * k, 0, 22 * k + 20, 36), (3, 1)) for k in (6, 8, 10)], True),
    }
    shown = []
    for path, (strips, grip, tips, drops) in made.items():
        im = sheet([s.image() for s in strips], grip, tips, drops, old("ChimeraWhipLash", (88, 0, 108, 14), (0, 0)) if "Chimera" in path else None)
        export(im, path + ".png")
        shown.append(im)
        if any(s.lit for s in strips):
            glow = sheet([s.image(True) for s in strips], Image.new("RGBA", (PARTS, 30)), [Image.new("RGBA", (PARTS, 30)) for _ in tips])
            export(glow, path + "_Glow.png")
    star = crack()
    export(star, "Assets/Effects/LashCrack.png")
    if args.preview:
        preview(shown + [star], args.preview, scale=5)


if __name__ == "__main__":
    main()
