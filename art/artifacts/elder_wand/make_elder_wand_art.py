"""Elder Wand (0.66.0): the artifact the witch of "Shes Mocking You!" drops, and the white-silver spell it casts.

The wand follows the user's photo of the prop (a long, thin elder shaft with a pitted knob every so often, a cream band of runes
under the biggest knob, a dark handle with two more knobs and a flared pommel) for its shape, its proportions along the length and
its colours; every pixel is placed by hand in WAND, nothing is traced or sampled from the photo. The tip points to the top right, as
vanilla's staffs. Measured on the photo from the tip to the pommel: knobs at 0.11, 0.25, 0.41 and 0.60 of the length, the band at
0.63-0.70, the handle's knobs at 0.78 and 0.92 (the last one is the pommel here); the knobs are drawn a little wider than life so
they read at 2x, the shaft two pixels thin so it stays a wand. 22 x 22 on purpose: drafts of 31 and 25 looked like a staff and a
rifle in the player's hand (vanilla's Wand of Sparking is 14 x 14, its Staff of Earth 21 x 21).

The spell is a jolt of light, not a ball: a head that crackles, a stream that thins out behind it, little arcs jumping off its
sides, a flash at the wand's tip and a burst where it lands. White at the heart, the Steel ramp's silver round it, a darker silver
edge so it also reads against a daytime sky.

Writes (2x nearest-neighbour unless noted; Content/Secrets/Witch/):

    ElderWand.png          the item (22 x 22 at 1x)
    ElderBolt.png          the spell's head, 6 crackling frames (a column)
    ElderBoltStream.png    round stamps the stream is laid down with: 6 sizes (rows) x 3 tones (columns: edge, silver, white)
    ElderBoltArc.png       little arcs that jump off the stream: 8 shapes (columns) x 2 ages (rows)
    ElderBolt_Glow.png     its light: a soft round gradient at 1x, opaque on black, drawn additively (D4 rule 21)
    ElderFlash.png         the flash at the wand's tip, 5 frames (a column)
    ElderBurst.png         where it lands, 8 frames (a column)

    python -P art/artifacts/elder_wand/make_elder_wand_art.py [--preview DIR]
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "Content", "Secrets", "Witch")
sys.path.insert(0, os.path.join(ROOT, "art", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402

OAK, HIDE, COPPER, IVORY, STEEL, STEAM = (
    [tuple(c) for c in RAMP[k]] for k in ("oak", "hide", "copper", "ivory", "steel", "steam"))
PIT = (30, 16, 24)                          # Naga scale 0: the plum-black of the knobs' pits

# --- the wand -------------------------------------------------------------------------------------------------------------------
KEY = {
    "a": COPPER[0], "c": OAK[2], "d": OAK[3], "e": OAK[4],                                         # the shaft: warm, reddish
    "k": PIT, "h": HIDE[0], "m": HIDE[1], "n": HIDE[2], "o": HIDE[3], "p": HIDE[4],                # the knobs and the handle
    "u": IVORY[2], "v": IVORY[3], "w": IVORY[4], "x": IVORY[5],                                    # the band of runes
}
WAND = """
....................ea
...................da.
.................mea..
................mpna..
................nka...
...............da.....
.............mea......
............mpna......
............pkna......
...........dnaa.......
.........mmda.........
........mpkna.........
........mknka.........
.......vnnka..........
......vxkaa...........
.....mxkwu............
....mpxwu.............
..mmkna...............
..mpnka...............
..mnka................
mona..................
.pnka.................
""".split()
WAND_SIZE = 22


def wand():
    im = Image.new("RGBA", (WAND_SIZE, WAND_SIZE), (0, 0, 0, 0))
    assert len(WAND) == WAND_SIZE
    for y, row in enumerate(WAND):
        assert len(row) == WAND_SIZE, (y, row)
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), KEY[ch] + (255,))
    return im


# --- the spell ------------------------------------------------------------------------------------------------------------------
WHITE, PALE, SILVER, GREY, EDGE, DEEP = STEAM[3], STEEL[8], STEEL[7], STEEL[6], STEEL[4], STEEL[3]
HEAD, HEAD_FRAMES = 19, 6
STREAM_SIZES = (7, 6, 5, 4, 3, 2)           # art px across, the head's end first
STREAM_CELL = 10
ARC, ARC_SHAPES = 13, 8
FLASH, FLASH_FRAMES = 25, 5
BURST, BURST_FRAMES = 51, 8
GLOW = 96                                   # 1x


def blank(n):
    return [[None] * n for _ in range(n)]


def jag(rng, x0, y0, angle, length, sway, step=2.0):
    """Points of a crackling line: it heads along `angle` and swerves a little at every step, always back towards its course."""
    pts, x, y, side = [(x0, y0)], x0, y0, rng.choice((-1, 1))
    gone = 0.0
    while gone < length:
        gone += step
        off = side * sway * rng.uniform(0.45, 1.0) * min(1.0, 0.35 + gone / length)
        side = -side
        x = x0 + math.cos(angle) * gone - math.sin(angle) * off
        y = y0 + math.sin(angle) * gone + math.cos(angle) * off
        pts.append((x, y))
    return pts


def line(cells, a, b, tone, order):
    """A pixel-perfect line; a brighter tone wins where two cross."""
    n = len(cells)
    steps = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) + 0.5))
    for i in range(steps + 1):
        x = int(round(a[0] + (b[0] - a[0]) * i / steps))
        y = int(round(a[1] + (b[1] - a[1]) * i / steps))
        if 0 <= x < n and 0 <= y < n and (cells[y][x] is None or order.index(tone) < order.index(cells[y][x])):
            cells[y][x] = tone


ORDER = (WHITE, PALE, SILVER, GREY, EDGE, DEEP)


def bolt_line(cells, pts, tones):
    for i in range(len(pts) - 1):
        line(cells, pts[i], pts[i + 1], tones[min(len(tones) - 1, i * len(tones) // max(1, len(pts) - 1))], ORDER)


def disc(cells, cx, cy, r, tone):
    n = len(cells)
    for y in range(max(0, int(cy - r - 1)), min(n, int(cy + r + 2))):
        for x in range(max(0, int(cx - r - 1)), min(n, int(cx + r + 2))):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r and (cells[y][x] is None or ORDER.index(tone) < ORDER.index(cells[y][x])):
                cells[y][x] = tone


def rim(cells, tone):
    """One pixel of a darker silver round everything: the edge that keeps white light readable on a bright sky."""
    n = len(cells)
    add = []
    for y in range(n):
        for x in range(n):
            if cells[y][x] is None and any(
                    0 <= x + i < n and 0 <= y + j < n and cells[y + j][x + i] in (WHITE, PALE)
                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                add.append((x, y))
    for x, y in add:
        cells[y][x] = tone


def to_image(cells):
    n = len(cells)
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    for y in range(n):
        for x in range(n):
            if cells[y][x] is not None:
                im.putpixel((x, y), cells[y][x] + (255,))
    return im


def head(k):
    """The spell's head: a small hard core and five to six rays that jump about it, each frame its own."""
    rng = random.Random(6600 + k * 17)
    cells = blank(HEAD)
    c = HEAD // 2
    turn = k * 0.66                          # the rays walk round between frames, never the same star twice in a row
    rays = 6 if k % 2 else 5
    for i in range(rays):
        a = turn + math.tau * i / rays + rng.uniform(-0.22, 0.22)
        long = 8.2 if (i + k) % 3 == 0 else 5.6
        bolt_line(cells, jag(rng, c, c, a, long, 1.1), (WHITE, PALE, SILVER, GREY))
    disc(cells, c, c, 3.3, SILVER)
    disc(cells, c - 0.2, c - 0.2, 2.7, PALE)
    disc(cells, c, c, 2.1, WHITE)
    rim(cells, EDGE)
    return to_image(cells)


def stream():
    """Round stamps, the size falling by rows; one flat tone each, so stamps laid along a path merge into clean bands."""
    im = Image.new("RGBA", (3 * (STREAM_CELL + 1), len(STREAM_SIZES) * (STREAM_CELL + 1)), (0, 0, 0, 0))
    for row, size in enumerate(STREAM_SIZES):
        # each band is thinner than the one under it: the edge shows a pixel round the silver, the silver round the white
        for col, (tone, less) in enumerate(((EDGE, 0), (SILVER, 2), (WHITE, 4))):
            s = size - less
            if s <= 0:
                continue
            half = s / 2.0
            x0 = col * (STREAM_CELL + 1) + (STREAM_CELL - s) // 2
            y0 = row * (STREAM_CELL + 1) + (STREAM_CELL - s) // 2
            for y in range(s):
                for x in range(s):
                    if s < 3 or (x + 0.5 - half) ** 2 + (y + 0.5 - half) ** 2 <= (half + 0.12) ** 2:
                        im.putpixel((x0 + x, y0 + y), tone + (255,))
    return im


def arc(shape, age):
    """A little arc that jumps off the stream: heading `shape` of 8 round the compass, forked, bright then fading."""
    rng = random.Random(910 + shape * 31)
    cells = blank(ARC)
    c = ARC // 2
    a = math.tau * shape / ARC_SHAPES + 0.2
    pts = jag(rng, c - math.cos(a) * 5.0, c - math.sin(a) * 5.0, a, 10.0, 1.9)
    tones = (WHITE, PALE, SILVER) if age == 0 else (SILVER, GREY, EDGE)
    if age:
        bolt_line(cells, pts[:len(pts) * 2 // 3], tones)     # it dies back to the stream
        return to_image(cells)
    bolt_line(cells, pts, tones)
    mid = pts[len(pts) // 2]
    fork = jag(rng, mid[0], mid[1], a + (0.95 if shape % 2 else -0.95), 3.6, 0.8)
    bolt_line(cells, fork, tones[1:])
    return to_image(cells)


def flash(k):
    """The flash at the tip of the wand: a four-pointed glint that opens, turns to sparks and is gone in a few ticks."""
    rng = random.Random(4100 + k * 7)
    cells = blank(FLASH)
    c = FLASH // 2
    long = (7.0, 11.5, 9.0, 0.0, 0.0)[k]
    short = (3.5, 6.0, 7.0, 0.0, 0.0)[k]
    core = (2.6, 3.6, 2.4, 0.0, 0.0)[k]
    for i in range(8):
        a = math.tau * i / 8 + 0.13
        reach = long if i % 2 == 0 else short
        if reach > 0:
            bolt_line(cells, jag(rng, c, c, a, reach, 0.7), (WHITE, WHITE, PALE, SILVER, GREY))
    if core > 0:
        disc(cells, c, c, core + 1.0, SILVER)
        disc(cells, c, c, core, WHITE)
        rim(cells, EDGE)
    # sparks thrown out along the rays, spreading and dying
    if k >= 1:
        far = (0, 7.5, 9.5, 10.8, 11.6)[k]
        for i in range(9):
            a = math.tau * i / 9 + 0.4 + 0.35 * math.sin(i * 2.3)
            r = far * (0.72 + 0.28 * ((i * 5) % 4) / 3.0)
            x, y = int(round(c + math.cos(a) * r)), int(round(c + math.sin(a) * r))
            size = 2 if k < 3 or (k == 3 and i % 2 == 0) else 1
            if k == 4 and i % 3 == 1:
                continue
            tone = (WHITE, WHITE, PALE, SILVER, GREY)[k]
            for j in range(size):
                for m in range(size):
                    if 0 <= x + m < FLASH and 0 <= y + j < FLASH and cells[y + j][x + m] is None:
                        cells[y + j][x + m] = tone if (j + m) == 0 else (SILVER if k < 3 else GREY)
    return to_image(cells)


# The burst's rays: heading, length and half width at the root (art px), the long ones between short ones, none alike.
RAYS = [(0.10, 23.5, 2.5), (0.62, 13.5, 1.9), (1.02, 20.0, 2.3), (1.55, 12.5, 1.8), (2.02, 24.0, 2.6), (2.62, 13.0, 1.8),
        (3.16, 21.5, 2.4), (3.66, 14.5, 1.9), (4.22, 24.0, 2.6), (4.74, 12.0, 1.8), (5.20, 18.5, 2.2), (5.74, 14.0, 1.9)]
# per frame: the core's radius, how far out the rays start and end (of their length), their width, the ring's radius and thickness
BURST_TIMING = [
    (4.6, 0.00, 0.52, 1.00, 0.0, 0.0),
    (6.8, 0.00, 1.00, 1.15, 0.0, 0.0),
    (5.0, 0.22, 1.04, 0.90, 12.5, 2.2),
    (2.8, 0.50, 1.06, 0.72, 17.0, 1.7),
    (0.0, 0.70, 1.07, 0.55, 20.2, 1.3),
    (0.0, 0.86, 1.07, 0.40, 22.4, 1.0),
    (0.0, 1.00, 1.00, 0.00, 0.0, 0.0),
    (0.0, 1.00, 1.00, 0.00, 0.0, 0.0),
]


def burst(k):
    """Where it lands: a star of tapering, crooked rays bursts out of a white core; the rays let go of it and fly out past a broken
    ring, burning off from the root, and the sparks they shed go out last."""
    cells = blank(BURST)
    c = BURST // 2
    core, root, tip, width, ring, thick = BURST_TIMING[k]
    late = k >= 4
    for y in range(BURST):
        for x in range(BURST):
            dx, dy = x - c, y - c
            d = math.hypot(dx, dy)
            best = 0.0
            for i, (a, length, half) in enumerate(RAYS):
                along = dx * math.cos(a) + dy * math.sin(a)
                if along <= 0 or along < root * length or along > tip * length:
                    continue
                # crooked, not straight: a kink every few pixels that grows with the distance, the same in every frame
                kink = 1.25 * min(1.0, along / 9.0) * (1.0 if int(along / 4.2 + i * 0.6) % 2 else -1.0)
                across = abs(-dx * math.sin(a) + dy * math.cos(a) - kink)
                wide = half * width * (1.0 - along / (tip * length)) + 0.62
                if root > 0:                 # a ray that let go tapers at its root too
                    wide = min(wide, 0.62 + 0.34 * (along - root * length))
                if across <= wide:
                    best = max(best, 1.0 - across / (wide + 0.35) * 0.55 - 0.42 * along / (tip * length) * (0.5 if k < 2 else 1.0))
            if best > 0:
                if late:
                    cells[y][x] = SILVER if best > 0.52 else GREY
                    if k == 5:
                        cells[y][x] = GREY if best > 0.52 else EDGE
                else:
                    cells[y][x] = WHITE if best > 0.66 else PALE if best > 0.50 else SILVER
            if ring > 0 and cells[y][x] is None:
                a = math.atan2(dy, dx)
                e = d - ring - 0.9 * math.sin(a * 5 + 0.7) - 0.5 * math.sin(a * 9 + 1.1)
                if abs(e) <= thick * 0.5 + 0.2 and math.sin(a * 6 + 1.9) + 0.55 * math.sin(a * 11 + 0.4) > (0, 0, -0.75, -0.1, 0.45, 0.85)[k]:
                    cells[y][x] = (SILVER if e < 0 else GREY) if k < 4 else (GREY if e < 0 else EDGE)
    if core > 0:
        for i in range(6):                   # a lumpy core, not a ball
            a = math.tau * i / 6 + k * 0.45
            disc(cells, c + math.cos(a) * core * 0.45, c + math.sin(a) * core * 0.45, core * (0.72 if i % 2 else 0.60), PALE)
        disc(cells, c, c, core * 0.80, WHITE)
    if k < 4:
        rim(cells, EDGE if k < 2 else GREY)
    if k >= 2:                               # the sparks the rays shed: they ride out ahead, sink a little and go out last
        for i, (a, length, _) in enumerate(RAYS):
            for m in range(2):
                n = i * 2 + m
                if k == 7 and n % 4 != 0 or k == 6 and n % 4 == 3:
                    continue
                far = (length if i % 2 == 0 else length + 6.0) * (0.55 + 0.15 * (k - 2)) if k < 5 else (length if i % 2 == 0 else length + 6.0)
                r = min(BURST * 0.49, far * (1.02 if m else 0.82) + (k - 5 if k > 5 else 0) * 0.6)
                b = a + (0.17 if m else -0.21) * (1 if i % 2 else -1)
                x = int(round(c + math.cos(b) * r))
                y = int(round(c + math.sin(b) * r + max(0, k - 3) * 0.7))
                size = 2 if n % 5 == 0 and k < 6 else 1
                tone = WHITE if k < 5 else PALE if k == 5 else SILVER
                for j in range(size):
                    for q in range(size):
                        if 0 <= x + q < BURST and 0 <= y + j < BURST and cells[y + j][x + q] is None:
                            cells[y + j][x + q] = tone if j + q == 0 else SILVER
    return to_image(cells)


def glow():
    """The light round it: a soft round gradient, 1x, opaque on black (black adds nothing when it is drawn additively)."""
    im = Image.new("RGBA", (GLOW, GLOW), (0, 0, 0, 255))
    c = (GLOW - 1) / 2.0
    for y in range(GLOW):
        for x in range(GLOW):
            d = math.hypot(x - c, y - c) / c
            if d >= 1.0:
                continue
            v = (1.0 - d) ** 2.4
            im.putpixel((x, y), (int(168 * v), int(190 * v), int(232 * v), 255))
    return im


# --- writing --------------------------------------------------------------------------------------------------------------------
def column(frames, gap=1):
    n = frames[0].width
    out = Image.new("RGBA", (n, len(frames) * (n + gap)), (0, 0, 0, 0))
    for i, im in enumerate(frames):
        out.paste(im, (0, i * (n + gap)))
    return out


def export(im, name):
    big = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    big.save(os.path.join(OUT, name + ".png"))
    return big.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="folder for a preview sheet instead of the export")
    args = ap.parse_args()
    heads = [head(k) for k in range(HEAD_FRAMES)]
    arcs = [[arc(s, age) for s in range(ARC_SHAPES)] for age in (0, 1)]
    flashes = [flash(k) for k in range(FLASH_FRAMES)]
    bursts = [burst(k) for k in range(BURST_FRAMES)]
    if args.preview:
        s = 6
        rows = [[wand()] + heads, flashes + [stream()], arcs[0] + arcs[1], bursts[:4], bursts[4:]]
        width = max(sum(im.width * s + 10 for im in row) for row in rows)
        height = sum(max(im.height for im in row) * s + 10 for row in rows)
        sheet = Image.new("RGBA", (width * 2, height), (24, 28, 58, 255))
        sheet.paste((150, 190, 235, 255), (width, 0, width * 2, height))
        y = 0
        for row in rows:
            x = 5
            for im in row:
                b = im.resize((im.width * s, im.height * s), Image.NEAREST)
                sheet.alpha_composite(b, (x, y + 5))
                sheet.alpha_composite(b, (x + width, y + 5))
                x += b.width + 10
            y += max(im.height for im in row) * s + 10
        sheet.save(os.path.join(args.preview, "elder_wand_sheet.png"))
        return
    sheet = Image.new("RGBA", (ARC_SHAPES * (ARC + 1), 2 * (ARC + 1)), (0, 0, 0, 0))
    for r, row in enumerate(arcs):
        for i, im in enumerate(row):
            sheet.paste(im, (i * (ARC + 1), r * (ARC + 1)))
    print("ElderWand", export(wand(), "ElderWand"))
    print("ElderBolt", export(column(heads), "ElderBolt"))
    print("ElderBoltStream", export(stream(), "ElderBoltStream"))
    print("ElderBoltArc", export(sheet, "ElderBoltArc"))
    print("ElderFlash", export(column(flashes), "ElderFlash"))
    print("ElderBurst", export(column(bursts), "ElderBurst"))
    glow().save(os.path.join(OUT, "ElderBolt_Glow.png"))


if __name__ == "__main__":
    main()
