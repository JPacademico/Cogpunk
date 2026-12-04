"""Draw the elite crowns and the two reusable effect rings. Run from the repo root:

    python -P art/elites/make_elite_art.py [--preview FILE]

Three static royal markers (Bronze, Silver, Gold: one 16x12 row each of EliteCrowns.png) and the Infernal crown
(EliteCrownInfernal.png), redesigned 2026-12-03 (user: "rename this tier to "infernal" and redesign the crown so it looks
like a small infernall crown and has some fire effect animation"; the Eldritch marker it replaces is kept in
previous/make_elite_art_2026-12-03.py).

The Infernal crown (16x18 at 1x, 8 frames, 1 px under each): a band of blackened iron with a molten seam, two devil
horns hooked outwards and up and a low middle point, all sculpted (art/templates/sculpt.py: lit from the top left, a
selective outline) and drawn in front of a fire that burns inside the crown. The fire is built, not drawn (the
cogpunk-pixel-art skill): three tongues rising from inside the band, each a teardrop whose height and tip sway follow
their own hand-set keys (out of step, so the crown never pulses as one), its value banded from a dark crimson rim
through the ember ramp to a white-hot core at the base. The metal that faces the fire is red-hot: the horns' inner edges
and the band's lip, worked out once from where the fire reaches in any frame, so the body never flickers (D4 rule 17);
only the fire changes between frames. Hostile effects use the ember ramp (D3).
"""

import argparse
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "templates"))
sys.path.insert(0, str(HERE.parent / "bosses" / "trashtr0m"))
from sculpt import Tube, Part, render  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = Path("Content/Elites")
PALETTE = Path("art/palettes/cogpunk.gpl")
WIDTH, HEIGHT = 16, 12
INF_W, INF_H, INF_FRAMES = 16, 18, 8          # EliteVisuals.InfernalWidth / InfernalHeight = 2x; InfernalFrames
RING_SIZE, RING_RADIUS = 64, 30

ST, EM, K, G = RAMP["steel"], RAMP["ember"], RAMP["crimson"], RAMP["gilt"]
WHITE_HOT = G[9]

# All silhouettes are 1x. The crown band carries the metal's brightest stripe on its upper left.
BRONZE = (
    "................",
    "................",
    ".......01.......",
    "..01...230..01..",
    "..120.0340.023..",
    "..034044230340..",
    "...0343322340...",
    "...0234223210...",
    "....14433310....",
    "....13432210....",
    "....00000000....",
    "................",
)

SILVER = (
    "................",
    ".......01.......",
    "......0340......",
    "..01..0340..10..",
    "..130023430031..",
    "..044344443440..",
    "...044aabb430...",
    "...023abbb210...",
    "....34433320....",
    "....13432210....",
    "....00000000....",
    "................",
)

GOLD = (
    ".......01.......",
    "......0340......",
    ".01...0450...10.",
    ".130..0340..031.",
    ".04400125300240.",
    "..04543ab34440..",
    "..0344acbb4320..",
    "...0454bb3430...",
    "...1444533320...",
    "....13443210....",
    "....00000000....",
    "................",
)

# The Infernal crown's fire: tongues rising from inside the band, behind its body. Centre x, base y, half width at the
# base, then per frame (height, sway of the tip): a lick up, a sway, a fall back. The three run out of step.
TONGUES = (
    (7.5, 13.0, 2.4, ((9.0, 0.0), (9.8, 0.5), (10.4, 0.9), (9.8, 0.6), (9.0, 0.0), (8.6, -0.6), (8.8, -0.9), (9.0, -0.4))),
    (4.9, 13.0, 1.55, ((5.6, -0.4), (5.0, -0.6), (4.6, -0.3), (5.0, 0.2), (5.8, 0.4), (6.4, 0.2), (6.2, -0.2), (5.8, -0.4))),
    (10.1, 13.0, 1.55, ((5.0, 0.3), (5.6, 0.5), (6.2, 0.3), (6.4, -0.1), (5.8, -0.4), (5.2, -0.3), (4.6, 0.0), (4.6, 0.2))),
)
assert all(len(t[3]) == INF_FRAMES for t in TONGUES)


def load_colors():
    colors = {}
    for row in PALETTE.read_text(encoding="utf-8").splitlines():
        words = row.split()
        if len(words) >= 6 and all(word.isdigit() for word in words[:3]):
            colors[" ".join(words[3:-1])] = tuple(int(word) for word in words[:3]) + (255,)
    return colors


def static_crowns(colors):
    sheet = Image.new("RGBA", (WIDTH, HEIGHT * 3))
    crowns = (
        (BRONZE, dict(zip("01234", (f"Copper {i}" for i in range(5))))),
        (SILVER, dict(zip("01234ab", ("Iron 0", "Steel 2", "Iron 3", "Steel 6", "Steel 8", "Denim 3", "Denim 5")))),
        (GOLD, dict(zip("012345abc", ("Brass 0", "Brass 1", "Brass 3", "Gilt 6", "Brass 5", "Gilt 9",
                                       "Crimson 2", "Crimson 4", "Crimson 5")))),
    )
    for i, (rows, key) in enumerate(crowns):
        assert len(rows) == HEIGHT and all(len(row) == WIDTH for row in rows)
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if char != ".":
                    sheet.putpixel((x, i * HEIGHT + y), colors[key[char]])
    return sheet


# --- the Infernal crown -----------------------------------------------------------------------------------------------
def fire_value(x, y, k):
    """How deep inside a tongue the pixel's centre lies (0 outside, 1 at a tongue's core), frame k."""
    best = 0.0
    for (cx, base, half, keys) in TONGUES:
        height, sway = keys[k]
        t = (base - (y + 0.5)) / height                     # 0 at the base, 1 at the tip
        if t < -0.25 or t > 1.0:
            continue
        tc = max(0.0, t)
        centre = cx + sway * tc * tc                         # the tip sways, the base stays put
        hw = half * (1.0 - tc) ** 0.62 * (1.0 + 0.25 * math.sin(tc * math.pi))
        if hw <= 0.05:
            continue
        d = abs(x + 0.5 - centre) / hw
        best = max(best, (1.0 - d * d) * (1.0 - tc) ** 0.45)
    return best


def fire(k):
    """The fire's pixels in frame k: a white-hot core low down, the ember ramp, a dark crimson rim; no lone specks."""
    px = {}
    for y in range(INF_H):
        for x in range(INF_W):
            v = fire_value(x, y, k)
            if v > 0.9 and y >= 11:
                px[(x, y)] = WHITE_HOT
            elif v > 0.66:
                px[(x, y)] = EM[3]
            elif v > 0.40:
                px[(x, y)] = EM[2]
            elif v > 0.16:
                px[(x, y)] = EM[1]
            elif v > 0.02:
                px[(x, y)] = K[2]
    for _ in range(2):
        for q in list(px):
            n = sum((q[0] + dx, q[1] + dy) in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if n < 2:
                del px[q]
    return px


def infernal_body():
    """The crown in front of the fire (the same in every frame): blackened iron, the molten seam, the ember eye, and
    red-hot metal wherever it faces the fire of any frame."""
    parts = [
        Part("band", Tube([(3.9, 14.4), (11.1, 14.4)], [2.25, 2.25]), ST, 2, lo=1, hi=4, dither=0.0),
        Part("hornL", Tube([(4.0, 12.9), (2.3, 11.3), (1.5, 9.4), (1.9, 7.3)], [1.75, 1.3, 0.85, 0.4]), ST, 3, lo=1, hi=5,
             dither=0.0, gain=1.0),
        Part("hornR", Tube([(11.0, 12.9), (12.7, 11.3), (13.5, 9.4), (13.1, 7.3)], [1.75, 1.3, 0.85, 0.4]), ST, 3, lo=1,
             hi=5, dither=0.0, gain=1.0),
        Part("point", Tube([(7.5, 12.8), (7.5, 8.6)], [1.65, 0.5]), ST, 3, lo=1, hi=5, dither=0.0, gain=1.0),
    ]
    px, _, owner = render(parts, INF_W, INF_H, 0.0, 0.0)
    for x in range(2, 14):                                   # the molten seam: ember with crimson rivets every third px
        q = (x, 14)
        if owner.get(q) == "band" and px[q] != ST[0]:
            px[q] = EM[1] if x % 3 else K[3]
    for (q, c) in (((7, 13), EM[2]), ((8, 13), EM[1]), ((7, 14), WHITE_HOT), ((8, 14), EM[3]), ((7, 15), EM[2]),
                   ((8, 15), EM[1])):
        px[q] = c                                            # the ember eye under the point
    zone = set()
    for k in range(INF_FRAMES):
        zone |= set(fire(k))
    for q, c in list(px.items()):
        if c == ST[0] or owner.get(q) is None:
            continue
        near = sum((q[0] + dx, q[1] + dy) in zone and (q[0] + dx, q[1] + dy) not in px
                   for dx, dy in ((1, 0), (-1, 0), (0, -1)))
        if near:
            px[q] = K[3] if near > 1 else K[2]
    return px


def infernal_frame(k, body):
    im = Image.new("RGBA", (INF_W, INF_H), (0, 0, 0, 0))
    for (x, y), c in fire(k).items():
        im.putpixel((x, y), c + (255,))
    for (x, y), c in body.items():
        if 0 <= x < INF_W and 0 <= y < INF_H:
            im.putpixel((x, y), c + (255,))
    return im


def infernal_frames():
    body = infernal_body()
    return [infernal_frame(k, body) for k in range(INF_FRAMES)]


def vertical(frames, pad=1):
    w, h = frames[0].size
    out = Image.new("RGBA", (w, (h + pad) * len(frames)), (0, 0, 0, 0))
    for k, im in enumerate(frames):
        out.alpha_composite(im, (0, k * (h + pad)))
    return out


# --- rings ------------------------------------------------------------------------------------------------------------
def rings(colors):
    sheet = Image.new("RGBA", (RING_SIZE * 2, RING_SIZE))
    for y in range(RING_SIZE):
        for x in range(RING_SIZE):
            dx, dy = x + 0.5 - RING_SIZE / 2, y + 0.5 - RING_SIZE / 2
            distance = math.hypot(dx, dy)
            phase = (math.atan2(dy, dx) + math.pi) / math.tau
            if RING_RADIUS - 1.35 <= distance <= RING_RADIUS:
                band = "Steel 6" if dy + dx * 0.6 > 15 else "Steam 2"
                sheet.putpixel((x, y), colors[band])
            if RING_RADIUS - 1.0 <= distance <= RING_RADIUS and phase * 32 % 1 < 0.59:
                sheet.putpixel((x + RING_SIZE, y), colors["Steam 3"])
    return sheet


def save2x(im, name):
    path = OUT / name
    im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST).save(path)
    print(f"wrote {path} ({im.width * 2}x{im.height * 2})")


def preview(path, colors):
    """Every crown at 8x over a cave and a sky: the Infernal crown's frames with the first again after the last."""
    z = 8
    frames = infernal_frames()
    static = static_crowns(colors)
    cols = INF_FRAMES + 1 + 3
    sheet = Image.new("RGBA", (cols * (INF_W * z + 8) + 8, 2 * (INF_H * z + 8) + 8), (0, 0, 0, 255))
    draw = ImageDraw.Draw(sheet)
    for row, bg in enumerate(((28, 32, 44, 255), (176, 196, 220, 255))):
        y0 = 8 + row * (INF_H * z + 8)
        draw.rectangle((0, y0 - 4, sheet.width, y0 + INF_H * z + 4), fill=bg)
        for k, f in enumerate(frames + [frames[0]]):
            sheet.alpha_composite(f.resize((INF_W * z, INF_H * z), Image.Resampling.NEAREST), (8 + k * (INF_W * z + 8), y0))
        for r in range(3):
            c = static.crop((0, r * HEIGHT, WIDTH, (r + 1) * HEIGHT)).resize((WIDTH * z, HEIGHT * z), Image.Resampling.NEAREST)
            sheet.alpha_composite(c, (8 + (INF_FRAMES + 1 + r) * (INF_W * z + 8), y0 + (INF_H - HEIGHT) * z))
    sheet.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    palette = load_colors()
    if args.preview:
        preview(args.preview, palette)
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        save2x(static_crowns(palette), "EliteCrowns.png")
        save2x(vertical(infernal_frames()), "EliteCrownInfernal.png")
        rings_sheet = rings(palette)
        rings_sheet.resize((RING_SIZE * 4, RING_SIZE * 2), Image.Resampling.NEAREST).save(OUT / "EliteRings.png")
        print(f"wrote {OUT / 'EliteRings.png'}")
