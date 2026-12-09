"""The rat thief of Loot Stolen, his grawlix bubble and the Rat Note (D4), 0.29.0 (user: "a small (0.75x of player) rat thief must
spawn digging out of the ground (reference for rat design on image of the prompt for you to follow)"). Run from the repo root:

    python -P art/secrets/make_rat_thief_art.py [--preview FILE]

The rat follows the user's reference sheet (a chibi rat thief seen from the side): a big olive-brown head with a long snout, a
dark nose and one white buck tooth, a big yellow eye, a round ear pink inside at the back of the head, a dusky violet hooded
cloak with a lighter collar over a red-brown vest and a green belt, little dark feet and a long pink tail. Drawn again in the
Cogpunk palette (the cloak's dusky violet added as the "rogue" ramp; the fur from the palette's olive golds, its shadow the
ivory's grey-brown so it cools as it darkens), modelled with art/templates/sculpt.py (shapes with normals at 4 x 4 samples an
art pixel, one light from the top-left, ramp outlines), the eye, nose and tooth placed by hand. Facing right, 24 x 20 art
cells (his body 16 px tall: 32 game px, about 0.75 of the player's 42), exported 2x and stacked with 2 px between them:

    0-1   idle (a breath)                     11-14 swearing (fist up and shaking, a stamp, angry brow)
    2-7   sneaking on tiptoe (6 steps)         15-16 digging (crouched, paws down)
    8-10  rummaging (leaning in, paw reaching) 17-18 carrying the loot over his head (the game draws the item)

The bubble (20 x 13 art, 4 frames): a white speech bubble with its tail down to the left, grawlix in it (# @ $ % ! *) shuffled
every frame. The note (12 x 13 art): a torn scrap of parchment, a rat's face scrawled in ink, a paw print, a bite out of a corner.

Outputs: Content/Secrets/RatThief/RatThief.png, RatThief_Bubble.png, RatNote.png.
Constants the game uses (Content/Secrets/RatThief/RatThief.cs): CellW/CellH 48 x 40, Gap 2, Frames 19, FootX 24, the frame
ranges above, HeadTop, BubbleW/BubbleH 40 x 26.
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import Pix, export, sheet, preview  # noqa: E402
from rig import RAMP  # noqa: E402
from sculpt import Ell, Part, Poly, Tube, render  # noqa: E402

OUT = "Content/Secrets/RatThief/"
W, H = 24, 20
OX, OY = 12.0, 19.6                      # the rig origin: between his feet, on the ground

JG = RAMP["jadey_gold"]
FUR = [JG[0], RAMP["ivory"][1], JG[1], JG[2], JG[3], JG[5]]     # outline, shadow (cool grey-brown), mid, light, lit, highlight
ROGUE = RAMP["rogue"]
BLOOM = RAMP["bloom"]
COPPER = RAMP["copper"]
CACTUS = RAMP["cactus"]
IRON = RAMP["iron"]
EMBER = RAMP["ember"]
STEAM = RAMP["steam"]
IVORY = RAMP["ivory"]
CRIMSON = RAMP["crimson"]
BRASS = RAMP["brass"]


class Union:
    """Several shapes as one surface (the front-most normal wins): a head and its snout shaded as one form."""

    def __init__(self, *shapes):
        self.shapes = shapes

    def bbox(self):
        boxes = [s.bbox() for s in self.shapes]
        return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)

    def sample(self, lx, ly):
        best = None
        for s in self.shapes:
            n = s.sample(lx, ly)
            if n is not None and (best is None or n[2] > best[2]):
                best = n
        return best


def pose(bob=0, lean=0, head_dx=0, head_dy=0, front=(2, 0), back=(-2, 0), arm=None, arm2=None, tail=0, crouch=0,
         arm_behind=False):
    """The parts for one frame. Every offset is whole art pixels (a part moved by a fraction would re-band its shading in
    place: flicker), and nothing is dithered (at 16 px a checker is noise). bob/crouch lower the body; lean moves the upper
    body forward; front/back: the feet's (x, lift); arm/arm2: the near and far paw's points (whole-pixel offsets from the
    shoulder) or None for the rest pose; tail swings its tip; arm_behind puts the near arm behind the head (raised over it:
    only the paw shows above the head)."""
    uy = bob + crouch                                   # the body's drop
    ux = lean                                           # the upper body's lean
    hx, hy = 1.4 + lean + head_dx, -12.6 + uy + head_dy
    parts = []

    def part(name, shape, ramp, z, **kw):
        kw.setdefault("dither", 0.0)
        parts.append(Part(name, shape, ramp, z, **kw))

    # the tail: from under the cloak's back, a curl up behind him (2 px thick to the tip)
    part("tail", Tube([(-2.8, -2.6 + uy), (-6.2, -1.6 + uy), (-8.8 + tail, -3.4 + uy), (-9.6 + tail * 2, -6.4 + uy)],
                      [1.25, 1.15, 1.05, 1.0]), BLOOM, 0, lo=1, hi=4, gain=1.1)
    # the far foot, the far arm (a sleeve and a paw), the body
    part("footb", Ell(back[0], -0.95 - back[1], 1.6, 1.0), IRON, 1, lo=1, hi=3)
    sx, sy = 0.4 + ux, -7.0 + uy
    if arm2:
        pts = [(sx - 0.6, sy)] + [(sx + p[0], sy + p[1]) for p in arm2]
        part("arm2", Tube(pts, [1.0] * len(pts)), ROGUE, 2, lo=1, hi=3)
        px, py = pts[-1]
        part("paw2", Ell(px + 0.4, py, 0.95, 0.9), FUR, 2.5, lo=1, hi=3)
    part("cloak", Ell(0.0 + ux, -4.4 + uy, 3.9, 4.0), ROGUE, 3, lo=1, hi=4, gain=1.15)
    part("vest", Poly([(0.9 + ux, -7.6 + uy), (3.6 + ux, -6.8 + uy), (3.9 + ux, -3.0 + uy), (1.2 + ux, -2.4 + uy)], tilt=(0.3, -0.2)),
         COPPER, 4, lo=1, hi=3)
    part("belt", Poly([(0.4 + ux, -3.7 + uy), (4.2 + ux, -3.5 + uy), (4.2 + ux, -2.5 + uy), (0.4 + ux, -2.7 + uy)]), CACTUS, 5, lo=1, hi=3)
    part("footf", Ell(front[0], -0.95 - front[1], 1.7, 1.0), IRON, 6, lo=1, hi=3)
    # the hood's collar round his neck (the reference's lighter band)
    part("collar", Tube([(-3.6 + ux, -8.0 + uy), (0.0 + ux, -8.9 + uy), (3.4 + ux, -8.0 + uy)], [1.25, 1.45, 1.15]), ROGUE, 7,
         lo=2, hi=5, gain=1.2)
    # the head: a round skull and a long snout, one surface (the fur kept to its mid tones: olive, as in the reference)
    head = Union(Ell(hx, hy, 4.9, 4.2), Ell(hx + 4.7, hy + 1.6, 3.4, 2.1))
    part("head", head, FUR, 8, lo=1, hi=4, gain=1.0, ambient=0.16, bumps=((hx - 2.0, hy - 1.6, 1.5),))
    # the ear, big and round at the back of the head, pink inside (no outline round the pink: a soft face part)
    ex, ey = hx - 3.3, hy - 3.5
    part("ear", Ell(ex, ey, 2.6, 2.8, flat=0.55), FUR, 9, lo=1, hi=3)
    part("earin", Ell(ex + 0.25, ey + 0.25, 1.6, 1.8, flat=0.85), BLOOM, 10, lo=4, hi=6, outline=False)
    # the near arm: a sleeve lighter than the cloak (it is in front of it) and a paw
    nx, ny = 1.4 + ux, -6.9 + uy
    pts = [(nx - 0.6, ny)] + [(nx + p[0], ny + p[1]) for p in (arm or [(1, 1), (2, 2)])]
    za = 7.5 if arm_behind else 11
    part("arm", Tube(pts, [1.05] * len(pts)), ROGUE, za, lo=2, hi=5)
    px, py = pts[-1]
    part("paw", Ell(px + 0.45, py, 1.0, 0.95), FUR, za + 0.5, lo=2, hi=4)
    return parts, (hx, hy)


def prune(px):
    """Silhouette clean-up (the pixel-art skill: no 1 px bumps or nubs): a pixel with one or no opaque 4-neighbours goes, twice
    over (a two-pixel nub)."""
    for _ in range(2):
        gone = [q for q in px if sum((q[0] + dx, q[1] + dy) in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) <= 1]
        for q in gone:
            del px[q]
    return px


def frame_image(parts, head, angry=False, blink=False):
    px, _glow, owner = render(parts, W, H, OX, OY)
    px = prune(dict(px))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < W and 0 <= y < H:
            img.putpixel((x, y), tuple(c) + (255,))
    hx, hy = head
    cx, cy = int(round(hx + OX)), int(round(hy + OY))

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            img.putpixel((x, y), tuple(c) + (255,))

    def is_head(x, y):
        return owner.get((x, y)) == "head"

    # the eye: 2 wide, 3 tall, yellow, the pupil at its front, a glint at its top-left; a dark socket under and behind it
    ex, ey = cx + 2, cy - 2
    for (x, y) in ((ex - 1, ey), (ex - 1, ey + 1), (ex - 1, ey + 2), (ex, ey + 3), (ex + 1, ey + 3)):
        if is_head(x, y):
            put(x, y, FUR[1])
    if blink:
        put(ex, ey + 2, FUR[0])
        put(ex + 1, ey + 2, FUR[0])
    else:
        for (x, y) in ((ex, ey), (ex + 1, ey), (ex, ey + 1), (ex, ey + 2)):
            put(x, y, EMBER[3])
        put(ex + 1, ey + 1, IRON[0])
        put(ex + 1, ey + 2, IRON[0])
        put(ex, ey, STEAM[3] if not angry else EMBER[3])
        if angry:                                        # a heavy brow pressed down over it
            put(ex, ey, FUR[0])
            put(ex + 1, ey, FUR[0])
            put(ex - 1, ey - 1, FUR[0])
    # the snout: its tip (the head's rightmost pixel on the snout's rows), a dark nose on top, the mouth under it, the tooth
    rows = range(cy, cy + 4)
    tip = max((x for (x, y) in px if is_head(x, y) and y in rows), default=cx + 8)
    top = min((y for (x, y) in px if is_head(x, y) and x == tip), default=cy + 1)
    put(tip, top, BLOOM[1])
    put(tip - 1, top, BLOOM[2])
    low = max((y for (x, y) in px if is_head(x, y) and x == tip - 1), default=cy + 3)
    put(tip - 1, low, IVORY[5])                          # the buck tooth, hanging under the snout (its outline is the mouth)
    return img


def frames():
    out = []
    # 0-1 idle: a breath (the body and head down a pixel), the tail's tip swaying
    for k in range(2):
        parts, head = pose(bob=k, tail=k)
        out.append(frame_image(parts, head))
    # 2-7 sneaking on tiptoe: leaning in, paws up at his chest, long careful steps (feet: x, lift)
    steps = [((3, 1), (-2, 0)), ((2, 1), (-2, 0)), ((1, 0), (-1, 0)), ((-1, 0), (2, 1)), ((-1, 0), (2, 1)), ((0, 0), (1, 0))]
    for k, (f, b) in enumerate(steps):
        parts, head = pose(bob=-1 if k in (1, 4) else 0, lean=1, front=f, back=b, arm=[(2, -1), (3, 0)],
                           arm2=[(2, -1), (3, 0)], tail=(0, 1, 1, 0, -1, -1)[k])
        out.append(frame_image(parts, head))
    # 8-10 rummaging: leaning far in, the paw reaching down into the chest and back
    reach = [[(2, 2), (4, 3)], [(2, 3), (4, 5)], [(2, 1), (3, 2)]]
    for k in range(3):
        parts, head = pose(bob=0, lean=2, head_dy=1 + (k == 1), arm=reach[k], arm2=[(2, 1), (3, 3)], tail=1)
        out.append(frame_image(parts, head))
    # 11-14 swearing: rearing back, the fist punched out and shaking, a stamp of the front foot, an angry brow
    fists = [[(3, 0), (6, 0)], [(3, 0), (7, 0)], [(3, 0), (5, 0)], [(3, 0), (7, 0)]]   # shaken out and back
    stamp = [(-2, 0), (-2, 1), (-2, 0), (-2, 0)]                  # the far foot stamps
    for k in range(4):
        parts, head = pose(bob=0, lean=0, back=stamp[k], arm=fists[k], arm2=[(0, 1), (-1, 2)],
                           tail=(-1, 0, 1, 0)[k])
        out.append(frame_image(parts, head, angry=True))
    # 15-16 digging: crouched, both paws down at the ground in turn
    digs = [([(2, 2), (3, 5)], [(1, 3), (2, 6)]), ([(2, 3), (3, 6)], [(1, 2), (2, 5)])]
    for k in range(2):
        a, b = digs[k]
        parts, head = pose(crouch=1, lean=1, arm=a, arm2=b, tail=1 - k * 2)
        out.append(frame_image(parts, head))
    # 17-18 carrying: both paws up over his head (the loot goes there), stepping
    for k in range(2):
        parts, head = pose(bob=k, arm=[(0, -4), (1, -11)], arm2=[(-1, -4), (-1, -11)], front=(2, 1 - k), back=(-2, k),
                           tail=k, arm_behind=True)
        out.append(frame_image(parts, head))
    return out


# the bubble ---------------------------------------------------------------------------------------------------------------

GLYPHS = {
    "#": ["1.1", "111", "1.1", "111", "1.1"],
    "@": ["111", "1.1", "111", "1..", "111"],
    "$": [".1.", "111", "11.", ".11", "111"],
    "%": ["1.1", "..1", ".1.", "1..", "1.1"],
    "!": ["1", "1", "1", ".", "1"],
    "*": ["1.1", ".1.", "1.1", "...", "..."],
}
LINES = ["#@$!", "%*#!", "$#@!", "@%$!"]


def bubble(k):
    p = Pix(20, 13)
    # the bubble: a rounded white box, lit from the top-left, its tail down to the left
    for y in range(0, 10):
        for x in range(0, 20):
            corner = (x in (0, 19) and y in (0, 9))
            if corner:
                continue
            p.put(x, y, STEAM, 3 if x + y < 6 else 2 if y < 8 else 1)
    for (x, y) in ((3, 10), (4, 10), (5, 10), (3, 11), (4, 11), (2, 12)):
        p.put(x, y, STEAM, 1)
    p.outline(lit=True)
    # an outline of iron instead of the steam's own (white needs a dark edge to read on bright skies)
    img = p.image()
    out = img.copy()
    for y in range(13):
        for x in range(20):
            c = img.getpixel((x, y))
            if c[3] and c[:3] in (STEAM[0], STEAM[1]) and any(not (0 <= x + dx < 20 and 0 <= y + dy < 13) or
                                                              img.getpixel((x + dx, y + dy))[3] == 0
                                                              for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.putpixel((x, y), tuple(IRON[1] if c[:3] == STEAM[0] else IRON[2]) + (255,))
    # the grawlix: four 3 x 5 glyphs, red-black, a pixel of jitter each frame
    x = 2
    for n, ch in enumerate(LINES[k]):
        rows = GLYPHS[ch]
        jy = 2 + ((k + n) % 2)
        colour = CRIMSON[3] if ch != "!" else IRON[0]
        for dy, row in enumerate(rows):
            for dx, c in enumerate(row):
                if c == "1":
                    out.putpixel((x + dx, jy + dy), tuple(colour) + (255,))
        x += len(rows[0]) + 1
    return out


# the note -----------------------------------------------------------------------------------------------------------------

def note():
    p = Pix(12, 13)
    for y in range(1, 13):
        for x in range(1, 11):
            i = 4
            if x + y <= 4:
                i = 5
            if x == 10 or y == 12:
                i = 3
            p.put(x, y, IVORY, i)
    for (x, y) in ((10, 1), (9, 1), (10, 2), (1, 12), (2, 12), (6, 12), (10, 12)):
        p.clear(x, y)                                    # a bite out of the top-right corner, a torn bottom edge
    p.put(9, 2, IVORY, 3)
    p.put(1, 7, IVORY, 3)
    p.outline(lit=True)
    img = p.image()
    put = lambda x, y, c: img.putpixel((x, y), tuple(c) + (255,))
    ink = IVORY[1]
    # a rat's face scrawled in ink: a round ear, the head, a long snout
    for (x, y) in ((3, 3), (4, 3), (3, 4), (5, 4), (6, 4), (7, 5), (8, 5), (4, 5), (5, 6), (6, 6), (7, 6), (8, 6)):
        put(x, y, ink)
    put(6, 5, IRON[0])                                   # its eye
    put(9, 6, BLOOM[3])                                  # its nose
    # lines of scrawl, and a paw print
    for x in range(2, 9):
        if x not in (5,):
            put(x, 8, IVORY[2])
    for x in range(2, 7):
        put(x, 10, IVORY[2])
    for (x, y) in ((8, 10), (7, 9), (9, 9), (8, 11)):
        put(x, y, ink)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    rat = frames()
    export(sheet(rat, pad=1), OUT + "RatThief.png")
    bubbles = [bubble(k) for k in range(4)]
    export(sheet(bubbles, pad=1), OUT + "RatThief_Bubble.png")
    export(note(), OUT + "RatNote.png")
    if args.preview:
        preview(rat + bubbles + [note()], args.preview, scale=6)


if __name__ == "__main__":
    main()
