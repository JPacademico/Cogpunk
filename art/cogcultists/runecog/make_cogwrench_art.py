"""The Cogwrench (D4), 0.85.0 (user: "instead of rune wrench it should be Cogwrench ... Also rework the design tso it is less silly and more cooler (like prompt image)").
Run from the repo root:

    python -P art/cogcultists/runecog/make_cogwrench_art.py [--preview FILE]

The user's picture gave the pose, the proportions and the colours, nothing was traced: a long two-handed haft of old bone, braided like a root, that ends in a carved knot over the hub of a
great saw wheel of dark bronze. Ours is a cog of the Cog Cult: hooked claws for teeth, bent spokes, and ember runes cut into its ring. The one before is in previous/.

The wheel is a picture of its own (STEPS pictures from one spoke to the next): it spins on the haft and rolls away when it is let go, never turned in the game (gear2d's rule: what is where
turns with it, how light it is doesn't). Its steel is Horacio's.

Outputs, Content/CogCultists/Weapons/:
    Cogwrench.png, _Glow           the whole weapon (the inventory's, and the smear's)
    Cogwrench_Haft.png, _Glow      the haft alone, as it is held: the wheel is drawn under its knot
    CogwrenchWheel.png, _Glow      the wheel's pictures
    CogwrenchData.cs               where everything is on them, for the swing, the hits and the drawing
"""
import argparse
import math
import os
import sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ("templates", "bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, "..", "..", _p))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
OUT = "Content/CogCultists/Weapons/"
SUB = 6
LIGHT = (-0.62, -0.78)
K = math.sqrt(0.5)

BONE = R["ivory"]                                                               # old bone
BRONZE = [tuple(int(c[k:k + 2], 16) for k in (0, 2, 4)) for c in "20141c 302026 402d32 523c40 654d4f 7a6060 927673 ac928b".split()]      # the steel of Horacio's own plate (the palette's HoracioSteel), its darker steps
EDGE = R["steel"]                                                               # the claws' ground edges
E = R["ember"]
G = R["gilt"]

# ---- the wheel, art px -------------------------------------------------------------------------------------------------------------------------------------------------
CLAWS, SPOKES, STEPS = 10, 5, 12
TIP, ROOT, INNER, HUB = 16.0, 11.5, 7.9, 2.6
WHEEL = 35                                                                      # its cell


def curve(points):
    """A line of points with its thickness at each: [(x, y, half)] in, a function out: (which side, how far along, how near its middle) of a place on it, or None."""
    legs = [(points[k], points[k + 1]) for k in range(len(points) - 1)]
    box = (min(p[0] - p[2] for p in points), max(p[0] + p[2] for p in points), min(p[1] - p[2] for p in points), max(p[1] + p[2] for p in points))

    def on(x, y):
        if not (box[0] <= x <= box[1] and box[2] <= y <= box[3]):
            return None
        best = None
        for n, ((ax, ay, ah), (bx, by, bh)) in enumerate(legs):
            dx, dy = bx - ax, by - ay
            q = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            px, py = x - ax - dx * q, y - ay - dy * q
            d, h = math.hypot(px, py), ah + (bh - ah) * q
            if d < h and (best is None or d / h < best[0]):
                best = (d / h, 1 if dx * py - dy * px > 0 else -1, (n + q) / len(legs))
        return best and (best[1] * best[0], best[2])
    return on


def polar(r, a):
    return r * math.cos(a), r * math.sin(a)


def hook(k):
    """A claw: broad on the ring, bent over forwards (the way the wheel turns, clockwise on the picture), sharp. Every other one is smaller."""
    size, at, out = (1.0 if k % 2 == 0 else 0.76), math.tau / CLAWS * k, []
    for n in range(8):
        s = n / 7
        r = ROOT - 0.9 + (TIP - ROOT + 0.9) * size * math.sin(s * math.pi * 0.46) / math.sin(math.pi * 0.46)
        out.append(polar(r, at + (0.05 + 0.40 * s ** 2.1) * size) + ((1.90 * (1 - s) ** 0.75 + 0.42) * (0.55 + 0.45 * size),))
    return curve(out)


def bent(k):
    """A spoke: a blade in a long S from the hub out to the ring."""
    at, out = math.tau / SPOKES * k, []
    for n in range(9):
        s = n / 8
        out.append(polar(HUB - 0.4 + (INNER - HUB + 0.8) * s, at + 1.02 * s - 0.20 * math.sin(s * math.tau)) + (1.02 + 0.42 * math.sin(s * math.pi),))
    return curve(out)


HOOKS, BENT = [hook(k) for k in range(CLAWS)], [bent(k) for k in range(SPOKES)]


def wheel_at(x, y):
    """What is at a point of the wheel's own space: (part, how light it is there of itself), or None."""
    r = math.hypot(x, y)
    a = math.atan2(y, x) % math.tau
    if INNER <= r <= ROOT:                                                         # the ring: a lip, a groove with the runes in it, a broad lip
        v, k = r - INNER, ((a / math.tau * CLAWS) % 1.0 - 0.5) * math.tau / CLAWS * r
        if 1.20 < v < 2.30:
            return ("rune", 0.0) if abs(k) < (1.3 if int(a / math.tau * CLAWS) % 2 else 0.6) else ("groove", -0.16)
        return "ring", 0.12 if v >= 2.30 else 0.04
    if r > ROOT:
        for on in HOOKS:
            got = on(x, y)
            if got:
                side, s = got
                return ("edge", 0.0) if side < -0.10 and s > 0.30 else ("claw", 0.06 if side < 0 else -0.12)
        return None
    if r < HUB:
        return ("eye", 0.0) if r < 1.0 else ("hub", 0.12)
    for on in BENT:
        got = on(x, y)
        if got:
            return "spoke", 0.28 if got[0] < 0.05 else -0.12                       # one face of the blade up to the light, the other away
    return None


def common(votes, floor=0.5):
    total = sum(votes.values())
    parts = Counter()
    for (part, tone), n in votes.items():
        if part:
            parts[part] += n
    if sum(parts.values()) < total * floor:
        return None
    part = parts.most_common(1)[0][0]
    tones = sorted(t for (p, t), n in votes.items() for _ in range(n) if p == part)
    return part, tones[len(tones) // 2]


def shade(ramp, level):
    return ramp[max(0, min(len(ramp) - 1, int(round(level * (len(ramp) - 1)))))]


def wheel(angle, size=WHEEL, centre=None):
    """{(x, y): (colour, glows)} at an angle (clockwise)."""
    cx, cy = centre or (size / 2, size / 2)
    ca, sa = math.cos(-angle), math.sin(-angle)
    what = {}
    for y in range(size):
        for x in range(size):
            if math.hypot(x + 0.5 - cx, y + 0.5 - cy) > TIP + 1.2:
                continue
            votes = Counter()
            for j in range(SUB):
                for i in range(SUB):
                    px, py = x + (i + 0.5) / SUB - cx, y + (j + 0.5) / SUB - cy
                    votes[wheel_at(px * ca - py * sa, px * sa + py * ca) or (None, 0)] += 1
            got = common(votes, 0.46)
            if got:
                what[(x, y)] = got
    out = {}
    for (x, y), (part, tone) in what.items():
        dx, dy = x + 0.5 - cx, y + 0.5 - cy
        r = math.hypot(dx, dy) or 0.01
        lit = (dx * LIGHT[0] + dy * LIGHT[1]) / r
        if part == "eye":
            out[(x, y)] = (E[3] if r < 0.8 else E[2], True)
            continue
        if part == "rune":
            out[(x, y)] = (E[2], True)
            continue
        open_ = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in what]
        away = sum(i * LIGHT[0] + j * LIGHT[1] for i, j in open_) / len(open_) if open_ else 0.0
        if part == "edge":
            out[(x, y)] = (shade(EDGE, 0.66 + 0.22 * lit), False)
            continue
        level = 0.47 + 0.19 * lit + tone
        if part == "ring":
            level += 0.16 * lit * (1 if r > (INNER + ROOT) / 2 else -1)
        elif part == "hub":
            level = 0.55 + 0.32 * lit
        if open_:
            level = max(level, 0.80 if part in ("ring", "claw") else 0.70) if away > 0.3 else level - 0.10 if away > -0.3 else 0.0 if len(open_) < 3 else 0.2
        out[(x, y)] = (shade(G if part == "hub" else BRONZE, level), False)
    return out


# ---- the haft ----------------------------------------------------------------------------------------------------------------------------------------------------------
CANVAS, FOOT, HUB_U = 46, 3.2, 35.6                                              # the canvas; the foot's place on it from the corner; the hub's from the foot, along the diagonal
OX, OY = FOOT, CANVAS - FOOT
CX, CY = OX + K * HUB_U, OY - K * HUB_U
NUT, JAW, GAPE = 2.30, 4.9, 2.30                                                # the hub's nut; the jaws round it, and how far round they go either way (radians)


def haft_at(x, y):
    """Its own space: u from the foot up to the right, v across (> 0: down and right, the shaded side). (part, level) or None."""
    u, v = K * (x - OX) - K * (y - OY), K * (x - OX) + K * (y - OY)
    r = math.hypot(x - CX, y - CY)
    a = math.atan2(y - CY, x - CX)
    lit = ((x - CX) * LIGHT[0] + (y - CY) * LIGHT[1]) / max(0.01, r)
    if r < 1.15:
        return "eye", 0.0
    if r < NUT:                                                                    # the nut the wheel turns on, gold in the shade of the jaws
        return "gold", 0.40 + 0.34 * lit
    back = abs((a - (math.pi - math.pi / 4) + math.pi) % math.tau - math.pi)       # from the side the haft comes in by
    if back < GAPE and r < JAW + 0.6:                                              # the root's two last branches round it: a wrench's jaws, thick where they part, sharp where they end
        s = back / GAPE
        far = JAW + 0.35 - 1.05 * s ** 2.2
        near = NUT + 0.55 + 0.55 * s ** 2.0
        if near < r < far:
            return "bone", 0.66 + 0.26 * lit - (0.26 if r < near + 0.70 else 0.0) + (0.10 if back < 0.5 else 0.0)
        if r <= near:
            return "dark", 0.0
    if u < -1.2 or u > HUB_U - 3.6:
        return None
    if u < 1.6:                                                                    # the foot, a thin claw
        return ("bone", 0.70 - v * 0.25) if abs(v) < 0.75 + (u + 1.2) * 0.25 else None
    if 1.6 <= u < 3.2 or 12.0 <= u < 13.4:                                          # old gold rings: what holds the braid together
        w = 1.70 + 0.020 * u
        return ("gold", 0.66 - v * 0.20) if abs(v) < w else None
    w = 1.20 + 0.018 * u + 0.55 * max(0.0, (u - 23.0) / 9.0)                        # slender
    w += 1.25 * math.exp(-((u - 20.6) / 2.6) ** 2)                                   # with a knuckle halfway up, where a branch was
    w += 0.26 * math.sin(u * math.tau / 5.4 + 0.6)                                  # the strands stand out of it
    if abs(v) >= w:
        return None
    if math.hypot(u - 20.6, v + 0.3) < 2.35:                                         # the branch's end, grown over: a coil
        c = (math.atan2(v + 0.3, u - 20.6) / math.tau - math.hypot(u - 20.6, v + 0.3) * 0.30) % 1.0
        return "bone", 0.18 if c < 0.26 else 0.86 - 0.12 * v
    s = (u / 5.4 + v * 0.24) % 1.0                                                 # strands wound round each other
    if s < 0.25:
        return "bone", 0.16
    return "bone", 0.84 - 0.62 * abs(s - 0.52) - 0.16 * v / w


def haft():
    got = {}
    for y in range(CANVAS):
        for x in range(CANVAS):
            votes = Counter()
            for j in range(SUB):
                for i in range(SUB):
                    votes[haft_at(x + (i + 0.5) / SUB, y + (j + 0.5) / SUB) or (None, 0)] += 1
            q = common(votes, 0.5)
            if q:
                got[(x, y)] = q
    out = {}
    for (x, y), (part, level) in got.items():
        if part == "eye":
            out[(x, y)] = (E[3] if math.hypot(x + 0.5 - CX, y + 0.5 - CY) < 0.62 else E[2], True)
            continue
        if part == "dark":
            out[(x, y)] = (BRONZE[0], False)
            continue
        ramp = G if part == "gold" else BONE
        open_ = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in got]
        if open_:
            away = sum(i * LIGHT[0] + j * LIGHT[1] for i, j in open_) / len(open_)
            level = level - 0.02 if away > 0.3 else level - 0.22 if away > -0.3 else 0.0
        out[(x, y)] = (shade(ramp, max(0.0, level)), False)
    return out


def whole(angle=0.10):
    cells = {q: c for q, c in wheel(angle, CANVAS, (CX, CY)).items()}
    over = haft()
    for (x, y) in list(cells):                                                     # the knot's shadow on the wheel under it
        if (x, y) not in over and ((x - 1, y - 1) in over or (x, y - 1) in over) and not cells[(x, y)][1]:
            ramp = next((r for r in (BRONZE, EDGE, G) if cells[(x, y)][0] in r), BRONZE)
            cells[(x, y)] = (ramp[max(0, ramp.index(cells[(x, y)][0]) - 1)], False)
    cells.update(over)
    return cells


def picture(cells, w, h, only_glow=False):
    im = Image.new("RGBA", (w, h))
    for (x, y), (c, glows) in cells.items():
        if (glows or not only_glow) and 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c[:3]) + (255,))
    return im


def strip(only_glow=False):
    im = Image.new("RGBA", (WHEEL, STEPS * (WHEEL + 1) - 1))
    for k in range(STEPS):
        im.paste(picture(wheel(math.tau / SPOKES * k / STEPS), WHEEL, WHEEL, only_glow), (0, k * (WHEEL + 1)))
    return im


DATA = """// Generated by art/cogcultists/runecog/make_cogwrench_art.py: don't edit by hand.
namespace Cogpunk.Content.CogCultists.Weapons
{{
	/// <summary>Where the Cogwrench's parts are on its pictures (game px): lengths along the sprite's diagonal from the corner a swing is drawn from.</summary>
	internal static class CogwrenchData
	{{
		public const int Size = {size}, WheelCell = {cell}, WheelPictures = {steps};
		/// <summary>The wheel's middle, the tips of its claws, the ring they stand on.</summary>
		public const float Hub = {hub}f, Tip = {tip}f, Ring = {ring}f;
		/// <summary>The wheel's middle on the sprite.</summary>
		public const float HubX = {hx}f, HubY = {hy}f;
		/// <summary>After how much of a turn its pictures begin again.</summary>
		public const float WheelTurn = {turn}f;
	}}
}}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    all_, only = whole(), haft()
    if a.preview:
        cells = [picture(all_, CANVAS, CANVAS), picture(only, CANVAS, CANVAS)] + [picture(wheel(math.tau / SPOKES * k / STEPS), WHEEL, WHEEL) for k in (0, 3, 6)]
        w = sum(i.width + 3 for i in cells) + 3
        page = Image.new("RGB", (w, (CANVAS + 4) * 2))
        for row, bg in enumerate(((30, 28, 40), (150, 178, 205))):
            page.paste(bg, (0, row * (CANVAS + 4), w, (row + 1) * (CANVAS + 4)))
            x = 2
            for i in cells:
                page.paste(i, (x, row * (CANVAS + 4) + 2), i)
                x += i.width + 3
        page.resize((page.width * 6, page.height * 6), Image.NEAREST).save(a.preview)
        return
    for name, cells in (("Cogwrench", all_), ("Cogwrench_Haft", only)):
        export(picture(cells, CANVAS, CANVAS), OUT + name + ".png")
        export(picture(cells, CANVAS, CANVAS, True), OUT + name + "_Glow.png")
    export(strip(), OUT + "CogwrenchWheel.png")
    export(strip(True), OUT + "CogwrenchWheel_Glow.png")
    hub = (HUB_U + FOOT * math.sqrt(2)) * 2                                         # the corner is FOOT px to the left of the foot and FOOT px under it
    with open(OUT + "CogwrenchData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(DATA.format(size=CANVAS * 2, cell=WHEEL * 2, steps=STEPS, hub=round(hub, 1), hx=round(CX * 2, 1), hy=round(CY * 2, 1), tip=round(TIP * 2, 1), ring=round(ROOT * 2, 1), turn=round(math.tau / SPOKES, 6)))


if __name__ == "__main__":
    main()
