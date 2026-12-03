"""Source for the Boombat (D4), 2026-12-03. Run from the repo root:

    python -P art/underground/make_boombat_art.py [--preview FILE]

User, 2026-12-03: "add a new enemy that spaws on the underground and on the mech army invasion. It should be a new bat type
called "cogbat" (analyze base terraria bats for reference on design), a rusted colored bat that explodes in contact with the
player (dont break blocks)."

Vanilla's bats, studied from their sheets and code (Cave, Jungle, Giant and Ice Bat; decompiled 1.4.4 NPC.cs): a round body a
third of the sprite's width with two big eyes and two pointed ears, turned a little towards the viewer (the wing on the
right is the near one: bigger, and it folds over the body on the downstroke; the far wing is smaller), wings of membrane
between finger bones with a scalloped trailing edge, and a 4-frame beat at 6 ticks a frame: up in a V, edge-on (a thin
line) on the way down, down and wrapped, edge-on again. No feet, no tail.

The Boombat keeps that read and makes it a machine of the Mech Army: a riveted sphere of rusted iron (the copper ramp: rust)
with a dark iron face plate, two ember lenses for eyes, a grille mouth with steel fangs, sheet-metal ears; on its belly a
brass cog whose hub glows, the charge it carries (the glow sheet: it flashes as it closes in). Its wings are rust-dark
riveted sheet on iron finger rods, a brass cog at each wrist. Six frames at 4 ticks (vanilla's 24-tick beat, more
in-betweens): up, half down, edge-on, down, wrapped, rising edge-on; the body rides a pixel up on the downstroke.

Outputs:
    Content/Underground/NPCs/Boombat.png, Boombat_Glow.png   CELL_W x CELL_H cells (2x), FRAMES of them, 2 px under each
    Content/Underground/NPCs/BoombatRigData.cs              cell, origin (the cell's bottom centre), BelowCenter
    Content/Underground/Projectiles/BoombatBlast.png        the detonation: BLAST_FRAMES of BLAST x BLAST (2x)
    Content/Underground/Gores/Boombat_GoreWing.png, Boombat_GoreHead.png, Boombat_GoreCog.png
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from sculpt import Ell, Tube, Poly, Part, render  # noqa: E402
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export, vertical  # noqa: E402

OUT = "Content/Underground/"
CU, ST, G, EM, S, LE = RAMP["copper"], RAMP["steel"], RAMP["gilt"], RAMP["ember"], RAMP["steam"], RAMP["leather"]

CELL_W, CELL_H = 30, 24          # 1x
CX, CY = 15, 12                  # the body's centre in the cell: the hitbox's centre
FRAMES = 6
FLAP_TICKS = 4                   # Boombat.FlapTicks
LIFT = (0, 0, -1, -1, 0, 1)      # the body rides a pixel up on the downstroke (whole px: stable pixels)
SHOULDER = (3.0, -1.4)
# The near (right) wing per frame, rig space (the body's centre at 0, 0; y down), hand-set like vanilla's poses:
# wrist, then the three finger tips with the scallops of the trailing edge between them, and the hip it joins the body at.
# The far wing is this mirrored and foreshortened. Frames: up in a V, half down, edge-on, down, wrapped over the body,
# rising folded and edge-on.
NEAR = (
    dict(wrist=(6.2, -6.4), tips=((9.6, -11.2), (12.8, -7.4), (11.6, -2.6)),
         scallops=((10.4, -7.8), (10.4, -4.0), (7.2, -0.8)), hip=(3.6, 1.6)),
    dict(wrist=(7.8, -4.0), tips=((12.6, -7.4), (14.0, -3.2), (11.4, 0.8)),
         scallops=((11.6, -4.6), (11.0, -1.6), (7.8, 1.0)), hip=(3.6, 1.8)),
    dict(wrist=(8.2, -2.6), tips=((14.6, -2.6), (14.0, 0.0), (10.8, 1.0)),
         scallops=((13.2, -1.0), (12.2, 0.4), (7.8, 1.2)), hip=(3.6, 1.2)),
    dict(wrist=(7.4, 1.4), tips=((12.8, 4.6), (12.0, 7.6), (8.8, 7.8)),
         scallops=((11.2, 5.0), (10.2, 6.4), (6.6, 4.8)), hip=(3.4, 2.4)),
    dict(wrist=(6.2, 3.2), tips=((7.8, 9.6), (4.8, 10.0), (2.0, 8.6)),
         scallops=((6.2, 8.0), (3.6, 8.2), (2.2, 5.8)), hip=(1.8, 3.2)),
    dict(wrist=(7.0, -3.0), tips=((11.2, -5.4), (11.8, -3.0), (9.6, -0.8)),
         scallops=((10.4, -3.8), (10.0, -1.8), (6.8, 0.2)), hip=(3.6, 0.8)),
)
FAR_SCALE = 0.78                 # the far wing, foreshortened about its shoulder
FUSE_X = CX - 1                  # the fuse's column, between the ears


def wing_geometry(side, k):
    """One wing's points (side +1: the near, right one; -1: the far, left one), rig space."""
    key = NEAR[k]
    lift = LIFT[k]
    scale = 1.0 if side > 0 else FAR_SCALE

    def P(q):
        x = SHOULDER[0] + (q[0] - SHOULDER[0]) * scale
        return (side * x, q[1] + lift)

    return dict(shoulder=P(SHOULDER), wrist=P(key["wrist"]), tips=[P(t) for t in key["tips"]],
                scallops=[P(t) for t in key["scallops"]], hip=P(key["hip"]))


def wing_part(side, k, z):
    g = wing_geometry(side, k)
    sh, wr, (t1, t2, t3), (s1, s2, s3) = g["shoulder"], g["wrist"], g["tips"], g["scallops"]
    outline = [(sh[0], sh[1] - 0.4), (wr[0], wr[1] - 0.6), t1, s1, t2, s2, t3, s3, g["hip"]]
    return Part("wing%+d" % side, Poly(outline), CU, z, lo=1, hi=2, dither=0.0, ambient=0.5, gain=0.5), g


def model(k):
    """The parts in rig space (origin: the body's centre) and both wings' geometry (far first)."""
    b = LIFT[k]
    far, gfar = wing_part(-1, k, 0)
    near, gnear = wing_part(+1, k, 20 if k == 4 else 6)
    parts = [far, near]
    parts.append(Part("earL", Poly([(-4.4, -2.2 + b), (-4.0, -7.2 + b), (-2.8, -7.2 + b), (-1.4, -3.4 + b)]), CU, 9, lo=1, hi=3, dither=0.0,
                      ambient=0.5, gain=0.8))
    parts.append(Part("earR", Poly([(0.6, -3.6 + b), (2.2, -7.8 + b), (3.4, -7.8 + b), (4.2, -2.2 + b)]), CU, 9, lo=1, hi=3, dither=0.0,
                      ambient=0.35, gain=0.8))
    parts.append(Part("body", Ell(0.0, 0.4 + b, 4.6, 4.4), CU, 10, lo=1, hi=4, gain=1.0, bias=-0.04, dither=0.12,
                      lines=[[(-4.4, 1.6 + b), (-2.0, 2.4 + b), (2.0, 2.4 + b), (4.4, 1.6 + b)]],
                      spots=((2.4, 2.8 + b, 1.6, 1.0, -1), (-2.4, -2.6 + b, 1.0, 0.7, 1))))
    return parts, (gfar, gnear)


def panel_shade(q, g, near):
    """The membrane's panels between the fingers, lightest by the leading edge, darkest by the body (flat: membranes
    are not dome-lit, their tones come from their folds)."""
    wx, wy = g["wrist"][0] + CX, g["wrist"][1] + CY
    vx, vy = q[0] + 0.5 - wx, q[1] + 0.5 - wy
    if vx * vx + vy * vy < 1.0:
        return CU[3] if near else CU[2]
    (t1, t2, t3), sh = g["tips"], g["shoulder"]
    ang = lambda p: math.atan2(p[1] + CY - wy, p[0] + CX - wx)
    a1, a2, a3, aa = ang(t1), ang(t2), ang(t3), ang(sh)
    d1 = (t1[0] + CX - wx, t1[1] + CY - wy)
    d2 = (t2[0] + CX - wx, t2[1] + CY - wy)
    sign = 1.0 if d1[0] * d2[1] - d1[1] * d2[0] > 0 else -1.0
    rel = lambda a: ((a - a1) * sign) % (2 * math.pi)
    r = rel(math.atan2(vy, vx))
    if r <= rel(a2):
        return CU[3] if near else CU[2]
    if r <= rel(a3):
        return CU[2] if near else CU[1]
    return CU[1]


def line_px(a, b):
    """A pixel-perfect line from a to b (cell px)."""
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    out = []
    for i in range(n + 1):
        t = i / max(1, n)
        q = (int(math.floor(x0 + (x1 - x0) * t)), int(math.floor(y0 + (y1 - y0) * t)))
        if not out or out[-1] != q:
            out.append(q)
    clean = []                                           # drop the inside pixel of every L corner
    for i, q in enumerate(out):
        if 0 < i < len(out) - 1:
            p, r = out[i - 1], out[i + 1]
            if (p[0] != r[0] and p[1] != r[1]) and (abs(p[0] - r[0]) == 1 and abs(p[1] - r[1]) == 1):
                continue
        clean.append(q)
    return clean


def frame(k):
    """Frame k: (px, glow) in cell coordinates."""
    parts, wings = model(k)
    px, glow, owner = render(parts, CELL_W, CELL_H, CX, CY)
    b = LIFT[k]
    for g, near in zip(wings, (False, True)):
        name = "wing+1" if near else "wing-1"
        for q, o in owner.items():
            if o == name and px[q] != CU[0]:
                px[q] = panel_shade(q, g, near)
        # the bones (never outside the wing): the leading bone iron, the fingers a lighter rust, the far wing a step darker
        sh, wr = g["shoulder"], g["wrist"]
        for (a, bb), kind in (((sh, wr), "bone"), ((wr, g["tips"][0]), "bone"), ((wr, g["tips"][1]), "finger"),
                              ((wr, g["tips"][2]), "finger")):
            col = (ST[5] if near else ST[3]) if kind == "bone" else (CU[4] if near else CU[3])
            for q in line_px((a[0] + CX, a[1] + CY), (bb[0] + CX, bb[1] + CY)):
                if owner.get(q) == name and px[q] != CU[0]:
                    px[q] = col
        # the wrist: a brass knuckle
        wx, wy = int(math.floor(wr[0] + CX)), int(math.floor(wr[1] + CY))
        for (dx, dy, c) in ((0, 0, G[7] if near else G[5]), (1, 0, G[5] if near else G[4]),
                            (0, 1, G[5] if near else G[4]), (1, 1, G[4] if near else G[3])):
            q = (wx + dx, wy + dy)
            if owner.get(q) == name:
                px[q] = c
    # the ears' inner folds
    for (x0, y0, x1, y1, name) in ((-3.2, -3.4, -3.4, -5.8, "earL"), (2.2, -3.6, 2.6, -6.2, "earR")):
        for q in line_px((x0 + CX, y0 + b + CY), (x1 + CX, y1 + b + CY)):
            if owner.get(q) == name and px[q] != CU[0]:
                px[q] = CU[1]
    # the face (by hand, at the target size): an iron visor, two ember lenses, a grille mouth, two steel fangs
    fx, fy = CX - 1, CY - 1 + b
    for dx in range(-4, 3):
        for dy in (0, 1):
            q = (fx + dx, fy + dy)
            if owner.get(q) == "body":
                px[q] = ST[1] if dy == 1 or dx > 0 else ST[2]
    for (dx, dy, c) in ((-3, 0, G[9]), (-2, 0, EM[3]), (-3, 1, EM[3]), (-2, 1, EM[2]),
                        (0, 0, G[9]), (1, 0, EM[3]), (0, 1, EM[3]), (1, 1, EM[2])):
        q = (fx + dx, fy + dy)
        px[q] = c
        glow[q] = c
    for dx in (-2, -1, 0):
        px[(fx + dx, fy + 3)] = ST[0]
    px[(fx - 2, fy + 4)] = S[1]
    px[(fx - 1, fy + 4)] = ST[1]
    px[(fx, fy + 4)] = S[1]
    # rivets on the seam
    for rx in (-3, 2):
        q = (CX + rx, CY + 2 + b)
        if owner.get(q) == "body":
            px[q] = G[7] if rx < 0 else G[5]
    # the fuse between the ears: a short wick and its spark (the glow sheet flares it as the bat closes in)
    for (dx, dy, c) in ((0, -5, LE[2]), (1, -5, LE[1]), (0, -6, LE[1]), (1, -6, LE[0])):
        px[(FUSE_X + dx, CY + dy + b)] = c
    for (dx, dy, c) in ((0, -7, EM[3]), (1, -7, EM[2]), (0, -8, G[9]), (1, -8, EM[3])):
        q = (FUSE_X + dx, CY + dy + b)
        px[q] = c
        glow[q] = c
    trim(px, glow)
    return px, glow


def trim(px, glow):
    """Drops one-pixel ends that dangle off the silhouette (a tip with one neighbour), twice: no one-pixel limbs."""
    for _ in range(2):
        for q in list(px):
            if q in glow:
                continue
            n = sum((q[0] + dx, q[1] + dy) in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if n <= 1:
                del px[q]


def to_image(px, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
        else:
            raise SystemExit("pixel %s outside the %dx%d cell" % ((x, y), w, h))
    return im


def frames():
    return [frame(k) for k in range(FRAMES)]


# --- the blast, the gores ----------------------------------------------------------------------------------------------
BLAST = 36                       # 1x cell, the blast centred (BoombatBlast.Radius 32 game px = 16 art px at its widest)
BLAST_FRAMES = 6
BLAST_TICKS = 4                  # BoombatBlast.TicksPerFrame
IR = RAMP["iron"]


def blast_frame(k):
    """The detonation, frame k (the Boombot's blast, two thirds its size, with rust shards): a white-hot fireball that
    swells and banks down through the ember ramp, then a ring of smoke puffs drifting out and up, thinning as they go.
    No semi-transparent pixels: the game fades the last frames itself."""
    rng = random.Random(70 + k)
    px = {}
    c = BLAST / 2.0
    radii = (6.0, 11.0, 14.5, 15.5, 15.5, 15.0)
    r = radii[k]
    if k <= 2:
        for y in range(BLAST):
            for x in range(BLAST):
                d = math.hypot(x + 0.5 - c, y + 0.5 - c) / r
                if d > 1.0:
                    continue
                n = rng.random() * 0.12
                px[(x, y)] = (S[3] if d + n < 0.35 - 0.1 * k else EM[3] if d + n < 0.62 else EM[2] if d + n < 0.86 else EM[1])
    if k >= 2:
        puffs = 8
        for j in range(puffs):
            a = 2.0 * math.pi * j / puffs + 0.4
            dist = r * (0.55 + 0.12 * (k - 2))
            pr = max(1.6, 4.6 - 0.9 * (k - 2) + rng.random() * 0.8)
            ox, oy = c + math.cos(a) * dist, c + math.sin(a) * dist - (k - 2) * 1.2
            for y in range(int(oy - pr) - 1, int(oy + pr) + 2):
                for x in range(int(ox - pr) - 1, int(ox + pr) + 2):
                    if not (0 <= x < BLAST and 0 <= y < BLAST):
                        continue
                    d = math.hypot(x + 0.5 - ox + 0.8, y + 0.5 - oy + 0.8) / pr
                    e = math.hypot(x + 0.5 - ox, y + 0.5 - oy) / pr
                    if e <= 1.0:
                        px[(x, y)] = S[1] if d < 0.5 else (S[0] if d < 0.9 else IR[2])
    if 1 <= k <= 3:                                   # rust shards and sparks thrown out
        for j in range(9 - 2 * (k - 1)):
            a = rng.random() * 2 * math.pi
            d = r * (0.75 + 0.25 * rng.random())
            x, y = int(c + math.cos(a) * d), int(c + math.sin(a) * d)
            if 0 <= x < BLAST - 1 and 0 <= y < BLAST:
                px[(x, y)] = CU[3] if j % 2 else EM[3]
                px[(x + 1, y)] = CU[2] if j % 2 else EM[2]
    return px


GORES = ("Wing", "Head", "Cog")


def gore(name):
    """The bits it falls apart into when shot down: a wing, the head with an ear and a lens, its fuse cog."""
    if name == "Cog":
        rows = ("..3.3..",
                ".43444.",
                "345..53",
                ".4.0.4.",
                "343..42",
                ".23332.",
                "..2.2..")
        key = {"0": IR[0], "2": G[3], "3": G[5], "4": G[6], "5": G[7]}
        return {(x, y): key[ch] for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in key}
    px, _ = frame(1)
    if name == "Wing":
        box = (CX + 3, CY - 8, CX + 15, CY + 3)                   # the near wing of frame 1
    else:
        box = (CX - 5, CY - 8, CX + 4, CY + 3)                    # the head: ears, visor, fangs
    out = {}
    for (x, y), col in px.items():
        if box[0] <= x < box[2] and box[1] <= y < box[3]:
            out[(x - box[0], y - box[1])] = col
    return out


def crop_image(px):
    xs = [x for (x, _) in px]
    ys = [y for (_, y) in px]
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    im = Image.new("RGBA", (w + (w % 2), h + (h % 2)), (0, 0, 0, 0))
    for (x, y), c in px.items():
        im.putpixel((x - x0, y - y0), tuple(c) + (255,))
    return im


def write_rig(path):
    L = ["// <auto-generated> by art/underground/make_boombat_art.py - do not edit by hand. </auto-generated>",
         "namespace Cogpunk.Content.Underground.NPCs",
         "{",
         "\t/// <summary>The Boombat's sheets (game px). Boombat.png and _Glow: Frames equal cells, facing left, 2 px under each; the",
         "\t/// origin is the cell's bottom centre, drawn BelowCenter px under the hitbox's centre (the body's centre). The flap:",
         "\t/// up, half down, edge-on, down, wrapped, rising. BoombatBlast.png: BlastFrames squares of BlastCell, 2 px under each,",
         "\t/// the blast centred.</summary>",
         "\tpublic static class BoombatRigData",
         "\t{",
         "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;" % (
             CELL_W * 2, CELL_H * 2, CX * 2, CELL_H * 2, FRAMES),
         "\t\tpublic const int BelowCenter = %d, Flap = 0, FlapFrames = %d;" % ((CELL_H - CY) * 2, FRAMES),
         "\t\tpublic const int BlastCell = %d, BlastFrames = %d;" % (BLAST * 2, BLAST_FRAMES),
         "\t}",
         "}"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", path)


def export_all():
    fr = frames()
    export(vertical([to_image(px, CELL_W, CELL_H) for px, _ in fr]), OUT + "NPCs/Boombat.png")
    export(vertical([to_image(gl, CELL_W, CELL_H) for _, gl in fr]), OUT + "NPCs/Boombat_Glow.png")
    export(vertical([to_image(blast_frame(k), BLAST, BLAST) for k in range(BLAST_FRAMES)]), OUT + "Projectiles/BoombatBlast.png")
    for name in GORES:
        export(crop_image(gore(name)), OUT + "Gores/Boombat_Gore%s.png" % name)
    write_rig(OUT + "NPCs/BoombatRigData.cs")


def preview(path, sc=6):
    fr = frames()
    cols = FRAMES + 1
    out = Image.new("RGBA", (cols * (CELL_W * sc + 6) + 6, 2 * (CELL_H * sc + 6) + 6), (16, 16, 20, 255))
    for half, bg in enumerate(((30, 26, 30), (170, 190, 210))):
        for k in range(cols):
            px, glow = fr[k % FRAMES]
            im = Image.new("RGBA", (CELL_W, CELL_H), bg + (255,))
            im.alpha_composite(to_image(px, CELL_W, CELL_H))
            out.alpha_composite(im.resize((CELL_W * sc, CELL_H * sc), Image.NEAREST),
                                (6 + k * (CELL_W * sc + 6), 6 + half * (CELL_H * sc + 6)))
    out.save(path)
    colors = set()
    for px, _ in fr:
        colors |= set(px.values())
    print("preview", path, "colours", len(colors))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
