"""A gear drawn as pixel art at any angle (D4), 0.83.0: for cogs that spin in the game from drawn pictures, never turned at runtime.

What is where on it is asked of its own space, SUB x SUB times a pixel, and the commonest answer takes the pixel (as `common` in art/bloodmoon/mechromancer_parts.py), so its
teeth stay whole at every angle. How light a pixel is comes from where it is on the picture, not on the gear: the light stays top-left while the gear turns, so nothing on
it flickers but what really moves.

    Gear(teeth, tip, root, inner, hub, bore, spokes, runes)     radii in art px; `runes`: how many ember marks sit on the ring, 0 for none
    gear.frame(size, angle, ramp, ember)  ->  {(x, y): (colour, glows)}
    strip(frames, size), glow(frames, size)                     images, frames under each other, 1 px apart (2 in the game)
"""
import math
from collections import Counter

from PIL import Image

SUB = 5
LIGHT = (-0.62, -0.78)


class Gear:
    def __init__(self, teeth, tip, root, inner, hub=0.0, bore=0.0, spokes=0, runes=0, spoke=0.9, tooth=0.52, rune=(0.42, 0.62), flat=0.72, marks=None):
        self.teeth, self.tip, self.root, self.inner, self.hub, self.bore = teeth, tip, root, inner, hub, bore
        self.spokes, self.runes, self.spoke, self.tooth, self.rune, self.flat, self.marks = spokes, runes, spoke, tooth, rune, flat, marks

    def at(self, x, y):
        """What is at a point of its own space: T a tooth, R the ring, S a spoke, H the hub, E an ember mark, O the light in its bore, None nothing."""
        r = math.hypot(x, y)
        a = math.atan2(y, x) % math.tau
        if r > self.tip:
            return None
        if r > self.root:
            k = (a / math.tau * self.teeth) % 1.0
            half = self.tooth * 0.5 * (1.0 - (1.0 - self.flat) * (r - self.root) / max(0.01, self.tip - self.root))
            return "T" if abs(k - 0.5) < half else None
        if r >= self.inner:
            if self.runes:
                k = (a / math.tau * self.runes) % 1.0 - 0.5
                u, v = k * math.tau / self.runes * r, (r - self.inner) / max(0.01, self.root - self.inner)
                if self.marks:
                    if self.marks(u, v * (self.root - self.inner), int(a / math.tau * self.runes)):
                        return "E"
                elif abs(u) < self.rune[0] and abs(v - 0.5) < self.rune[1] * 0.5:
                    return "E"
            return "R"
        if r < self.bore:
            return "O"
        if r < self.hub:
            return "H"
        if self.spokes:
            k = (a / math.tau * self.spokes) % 1.0 - 0.5
            if abs(k * math.tau / self.spokes) * r < self.spoke:
                return "S"
        return None

    def frame(self, size, angle, ramp, ember, hi=None, centre=None):
        hi = len(ramp) - 1 if hi is None else hi
        cx, cy = centre or (size / 2, size / 2)
        ca, sa = math.cos(-angle), math.sin(-angle)
        what = {}
        for y in range(size):
            for x in range(size):
                votes = Counter()
                for j in range(SUB):
                    for i in range(SUB):
                        px, py = x + (i + 0.5) / SUB - cx, y + (j + 0.5) / SUB - cy
                        votes[self.at(px * ca - py * sa, px * sa + py * ca)] += 1
                best = max(votes.items(), key=lambda q: (q[1], q[0] is not None))[0]
                if best is None and votes[None] <= SUB * SUB * 0.55:
                    best = max(((k, v) for k, v in votes.items() if k), key=lambda q: q[1])[0]
                if best:
                    what[(x, y)] = best
        out = {}
        for (x, y), k in what.items():
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            r = math.hypot(dx, dy) or 0.01
            if k == "E":
                out[(x, y)] = (ember[2], True)
                continue
            if k == "O":
                out[(x, y)] = (ember[3] if r < self.bore * 0.55 else ember[2], True)
                continue
            lit = (dx * LIGHT[0] + dy * LIGHT[1]) / r
            open_ = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in what]
            level = 0.54 + 0.24 * lit
            if k == "R":
                mid = (self.inner + self.root) * 0.5
                level += (0.20 if (r - mid) * lit > 0 else -0.06) * min(1.0, abs(lit) * 1.4)       # a bevel: its outer lip catches the light, its inner one on the far side
            elif k == "H":
                level += 0.16 * lit + 0.10
            elif k == "S":
                level -= 0.10
            if open_:                                                           # the edge: lit where it faces the light, dark only where it turns its back on it
                away = sum(i * LIGHT[0] + j * LIGHT[1] for i, j in open_) / len(open_)
                level = max(level, 0.70) if away > 0.3 else level - 0.14 if away > -0.3 else 0.02 if k in "RT" and len(open_) < 3 else 0.14
            i = level * hi
            out[(x, y)] = (ramp[max(0, min(hi, int(round(i))))], False)
        return out


def picture(cells, size, only_glow=False):
    im = Image.new("RGBA", (size, size))
    for (x, y), (c, glows) in cells.items():
        if glows or not only_glow:
            im.putpixel((x, y), tuple(c[:3]) + (255,))
    return im


def strip(frames, size, only_glow=False):
    out = Image.new("RGBA", (size, len(frames) * (size + 1) - 1))
    for k, cells in enumerate(frames):
        out.paste(picture(cells, size, only_glow), (0, k * (size + 1)))
    return out
