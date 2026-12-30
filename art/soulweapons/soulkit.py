"""What the generators of the weapons made with the mechanical bosses' souls share (0.96.0): relief planes (art/templates/relief.py) to pictures, turned copies, sheets of cells side by side."""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..")
for _p in ("templates", "bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(ART, _p))
from pixkit import export, preview  # noqa: E402,F401
from relief import Plane, Relief, Turned, know, paint, rolling, rounded  # noqa: E402,F401
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
know(*R.values())
FLAT = Turned((0.0, 0.0), 0.0)
INSIGHT = [(43, 26, 14), (138, 93, 34), (223, 185, 78), (246, 231, 161), (255, 250, 222), (255, 255, 255)]           # the light of a Soul of Insight


def picture(plane, w, h, ox=0, oy=0, only_glow=False):
    """A plane's pixels as an image of w x h, its (ox, oy) at the top left."""
    im = Image.new("RGBA", (w, h))
    for (x, y), c in (plane.glow if only_glow else plane.px).items():
        if 0 <= x - ox < w and 0 <= y - oy < h:
            im.putpixel((x - ox, y - oy), tuple(c) + (255,))
    return im


def cells(images, gap=1):
    """Pictures of any size side by side, `gap` px apart, their tops on one line; and where each starts."""
    w, h = sum(im.width + gap for im in images) - gap, max(im.height for im in images)
    out, at, x = Image.new("RGBA", (w, h)), [], 0
    for im in images:
        out.paste(im, (x, 0))
        at.append(x)
        x += im.width + gap
    return out, at


def turned(im, degrees, size, pivot, at, sub=3):
    """The picture turned clockwise by `degrees` about `pivot`, which lands on `at` in a canvas of `size`: the commonest colour takes the pixel, so nothing is blurred."""
    c, s, out = math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), Image.new("RGBA", size)
    src = im.load()
    for y in range(size[1]):
        for x in range(size[0]):
            votes = {}
            for j in range(sub):
                for i in range(sub):
                    dx, dy = x + (i + 0.5) / sub - at[0], y + (j + 0.5) / sub - at[1]
                    u, v = math.floor(pivot[0] + dx * c + dy * s), math.floor(pivot[1] - dx * s + dy * c)
                    p = src[u, v] if 0 <= u < im.width and 0 <= v < im.height else (0, 0, 0, 0)
                    votes[p] = votes.get(p, 0) + 1
            best = max(votes, key=votes.get)
            solid = sum(n for p, n in votes.items() if p[3])
            if best[3] == 0 and solid * 2 > sub * sub:
                best = max((p for p in votes if p[3]), key=votes.get)
            if best[3]:
                out.putpixel((x, y), best)
    return out


def dots(plane, points, colours, glow=True):
    """Single pixels put by hand, after the painting."""
    for (x, y), c in zip(points, colours):
        plane.put(x, y, c, glow)
