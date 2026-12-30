"""What the Hellish Data Center's things are painted with (D4, 0.98.0): the facility's pixel canvas (Art: pixels at 1x and which of them shine) and the shapes its iron, brass, glass and cable share."""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("disposalfacility", os.path.join("bosses", "trashtr0m")):
    sys.path.insert(0, os.path.join(HERE, "..", d))
from make_facility_props_art import Art, tiled  # noqa: E402,F401
from make_facility_blocks_art import export, noise  # noqa: E402,F401
from rig import RAMP  # noqa: E402

NAGA, STEEL, GILT, EMBER, FELL, CRIM, COPPER, IVORY, CORTEX, CHAR, OAK, FEL, AETHER = (RAMP[k] for k in (
    "nagascale", "steel", "gilt", "ember", "fellfire", "crimson", "copper", "ivory", "cortex", "charcoal", "oak", "fel", "aether"))
K = STEEL[0]


def plate(a, x0, y0, x1, y1, ramp, m, bolts=False):
    """A flat plate: a light edge above and left, a dark one below and right."""
    a.rect(x0, y0, x1, y1, ramp[m])
    for x in range(x0, x1 + 1):
        a.set(x, y0, ramp[min(len(ramp) - 1, m + 2)])
        a.set(x, y1, ramp[max(0, m - 2)])
    for y in range(y0 + 1, y1):
        a.set(x0, y, ramp[min(len(ramp) - 1, m + 1)])
        a.set(x1, y, ramp[max(0, m - 1)])
    if bolts:
        for x, y in ((x0 + 2, y0 + 2), (x1 - 2, y0 + 2), (x0 + 2, y1 - 2), (x1 - 2, y1 - 2)):
            a.set(x, y, ramp[min(len(ramp) - 1, m + 3)])
            a.set(x, y + 1, ramp[max(0, m - 2)])


def post(a, x0, y0, x1, y1, ramp, lo, hi):
    """An upright round bar."""
    a.bar(x0, y0, x1, y1, ramp, lo, hi)


def beam(a, x0, y0, x1, y1, ramp, lo, hi):
    """A lying round bar."""
    a.bar(x0, y0, x1, y1, ramp, lo, hi, up=True)


def disc(a, cx, cy, r, ramp, lo, hi, glow=False):
    """A round boss, lit from the top left."""
    a.ell(cx, cy, r, r, lambda u, v: (ramp[max(lo, min(hi, round(lo + (hi - lo) * (0.62 - 0.42 * (u + v)))))], glow))


def gear(a, cx, cy, r, teeth, ramp, lo, hi, turn=0.0, hole=0.35, tooth=1.6, spokes=0):
    """A cog of `teeth`, turned by `turn` degrees; spokes: how many windows are cut out of it."""
    for y in range(math.floor(cy - r - tooth), math.ceil(cy + r + tooth) + 1):
        for x in range(math.floor(cx - r - tooth), math.ceil(cx + r + tooth) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d, t = math.hypot(dx, dy), (math.degrees(math.atan2(dy, dx)) - turn) % 360
            on = (t * teeth / 360) % 1
            if d > r + (tooth if 0.22 < on < 0.78 else 0) or d < r * hole:
                continue
            if spokes and r * (hole + 0.16) < d < r * 0.74 and 0.2 < (t * spokes / 360) % 1 < 0.8:
                continue
            k = 0.60 - 0.36 * (dx + dy) / r + (0.18 if d > r * 0.86 else 0)
            a.set(x, y, ramp[max(lo, min(hi, round(lo + (hi - lo) * k)))])


def rope(a, points, ramp, i, wide=1, dark=None):
    """A cable through `points` (straight between them), `wide` px thick, its lower side darker."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, round(max(abs(x1 - x0), abs(y1 - y0))))
        for k in range(n + 1):
            x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
            for d in range(wide):
                over = abs(x1 - x0) >= abs(y1 - y0)
                a.set(x + (0 if over else d), y + (d if over else 0), ramp[i if d == 0 else (max(0, i - 1) if dark is None else dark)])


def sag(x0, y0, x1, y1, drop, n=10):
    """The points of something hung between two ends."""
    return [(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n + drop * 4 * (k / n) * (1 - k / n)) for k in range(n + 1)]


def flame(a, cx, foot, tall, wide, phase, hot=(FELL[7], FELL[6], FELL[4], FELL[2])):
    """A small flame, all of it shining: its tongue leans with `phase` (0..1)."""
    for j in range(tall):
        v = j / max(1, tall - 1)
        half = wide / 2 * math.sin(math.pi * min(1.0, 0.24 + 0.80 * v)) ** 0.9 * (1 - 0.12 * v)
        lean = math.sin((phase + v * 0.6) * math.tau) * 0.9 * v
        for x in range(math.floor(cx + lean - half), math.ceil(cx + lean + half)):
            d = abs(x + 0.5 - cx - lean) / max(0.5, half)
            if d <= 1:
                k = d * 0.8 + v * 0.75
                a.set(x, foot - j, hot[0 if k < 0.36 else 1 if k < 0.66 else 2 if k < 1.15 else 3], True)


def cage_shadow(a, x0, y0, x1, y1, d=1):
    """A step darker, in each pixel's own ramp."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = a.px.get((x, y))
            if c is None or (x, y) in a.lit:
                continue
            for r in (NAGA, STEEL, GILT, CRIM, COPPER, IVORY, CORTEX, OAK):
                if c in r:
                    a.set(x, y, r[max(0, r.index(c) - d)])
                    break


def edge(a, c=K):
    """The dark outline, where there is a body behind it: rods and wires one or two pixels thick keep their own colours."""
    ends = ((1, 0), (-1, 0), (0, 1), (0, -1))
    rim = {p for p in a.px if any((p[0] + i, p[1] + j) not in a.px for i, j in ends)}
    for x, y in rim:
        if (x, y) not in a.lit and any((x + i, y + j) in a.px and (x + i, y + j) not in rim for i, j in ends):
            a.set(x, y, c)


def paper(items, path, scale=3, back=((34, 26, 34), (92, 40, 24)), wide=1500):
    """Pictures on a dark and on a hot ground, in rows."""
    rows, row, x = [], [], 8
    for im in items:
        if x + im.width * scale + 8 > wide:
            rows.append(row)
            row, x = [], 8
        row.append((x, im))
        x += im.width * scale + 8
    rows.append(row)
    high = sum(max(i.height for _, i in r) * scale + 10 for r in rows if r) + 10
    page = Image.new("RGB", (wide, high), back[0])
    y = 8
    for n, r in enumerate(rows):
        tall = max(i.height for _, i in r) * scale
        if n % 2:
            page.paste(back[1], (0, y - 4, wide, y + tall + 4))
        for x, im in r:
            big = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            page.paste(big, (x, y + tall - big.height), big)
        y += tall + 10
    page.save(path)
