"""Source for the Cogspring Bow (D4), 0.31.0 (user, 2026-12-09, with a reference render of a gold compound bow: "add two new
weapons: 1 - "cogspring bow" it should be a evolution of scrappy bow (scrappy bow + brass bar + bones) and shoot a sequence
burst of 3 arrows per attack (consuming only one) ... design referance on image of the prompt"). The reference is a 3D render,
so it gives the parts, proportions and colours, not pixels (the cogpunk-pixel-art skill §1). Run from the repo root:

    python -P art/scrap/make_cogspring_bow_art.py [--preview FILE]

A compound bow facing right with its string on the left, as every bow (D4 rule 8; the Scrappy Bow's layout grown), 14x26 art
(28x52 in game):
- a brass frame drawn as one thick line through the limbs and the riser (the limbs thinner, the riser bowed forward and
  thick), lit from the top-left by the side it faces, a selective lighter outline on the lit side;
- the reference's skeletal limbs: a dark window down the middle of each limb, cross struts every few rows;
- a leather grip on the riser, a wrap every other row;
- the cams: two small brass cogs (four teeth on a ring, an iron hub) at the limb tips, the bow's "cogs";
- the string down the left from cam to cam, steam-grey, with the cable crossing at the cams.
Brass and Leather from make_scrap_art.PAL, Iron for the hubs, at most 16 colours (D4 rule 5).

Output: Content/Scrap/Weapons/CogspringBow.png (28x52).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_scrap_art import Canvas, export  # noqa: E402

OUT = "Content/Scrap/Weapons/CogspringBow.png"
W, H = 14, 26
# the frame's centre line (pixel-centre coordinates) and its half-width at each point: limb, limb, riser, grip, riser, limb, limb
FRAME = ((3.0, 3.5, 1.2), (6.3, 6.6, 1.45), (9.4, 9.6, 1.7), (10.2, 13.0, 1.9), (9.4, 16.4, 1.7), (6.3, 19.4, 1.45), (3.0, 22.5, 1.2))
GRIP = (11, 15)                                        # rows of the leather grip
STRUT = 3                                              # a cross strut every 3 rows of the limbs' open frame
CAMS = ((2.5, 2.5), (2.5, 23.5))                       # the cogs' centres
STRING_X = 1
LIGHT = (-0.45, -0.89)                                 # towards the light: the top-left, mostly from above


def nearest(px, py):
    """The nearest point of the frame's centre line to (px, py): its distance, the half-width there, the unit normal."""
    best = (1e9, 0.0, (0.0, 0.0))
    for (ax, ay, aw), (bx, by, bw) in zip(FRAME, FRAME[1:]):
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
        qx, qy = ax + dx * t, ay + dy * t
        d = math.hypot(px - qx, py - qy)
        if d < best[0]:
            nx, ny = ((px - qx) / d, (py - qy) / d) if d > 1e-6 else (-dy / math.sqrt(length2), dx / math.sqrt(length2))
            best = (d, aw + (bw - aw) * t, (nx, ny))
    return best


def frame(c):
    for y in range(H):
        for x in range(W):
            d, half, (nx, ny) = nearest(x + 0.5, y + 0.5)
            if d > half + 0.45:
                continue
            lit = nx * LIGHT[0] + ny * LIGHT[1]
            grip = GRIP[0] <= y <= GRIP[1] and half >= 1.4
            if d > half - 0.55:                        # the outline: lighter on the lit side
                ch = ("m" if lit > 0.35 else "l") if grip else ("D" if lit > 0.35 else "B")
            elif grip:
                wrap = (y - GRIP[0]) % 2 == 0
                ch = ("n" if wrap else "m") if lit > -0.2 else "m" if wrap else "l"
            elif lit > 0.55:
                ch = "G"
            elif lit > 0.15:
                ch = "F"
            elif lit > -0.35:
                ch = "E"
            else:
                ch = "D"
            c.set(x, y, ch)
    # the skeletal limbs: a dark window down the middle of each limb, a strut every few rows, clear of the cams and the grip
    for y in range(6, H - 6):
        if GRIP[0] - 2 <= y <= GRIP[1] + 2 or y % STRUT == 0:
            continue
        for x in range(W):
            d, half, _ = nearest(x + 0.5, y + 0.5)
            if d < 0.6 and half >= 1.3 and c.get(x, y) not in (".", "B", "D"):
                c.set(x, y, "C")


def cam(c, cx, cy):
    """A small brass cog: a 6-pixel ring lit on its upper-left, an iron hub, its teeth the ring's corners."""
    for y in range(H):
        for x in range(W):
            dx, dy = x + 0.5 - (cx + 0.5), y + 0.5 - (cy + 0.5)
            r = math.hypot(dx, dy)
            if r > 3.05:
                continue
            if r > 2.35:
                sector = int((math.atan2(dy, dx) + math.pi) / (math.pi / 4)) % 8
                if sector % 2:
                    continue                           # a notch between two teeth
                ch = "E" if dx + dy < -1.2 else "B"   # a tooth: lit on the upper-left
            elif r < 0.95:
                ch = "j" if dx + dy > -0.2 else "k"   # the hub, lit on its upper-left corner
            elif dx + dy < -0.8:
                ch = "G" if dx + dy < -2.0 else "F"
            elif dx + dy < 0.9:
                ch = "E"
            else:
                ch = "C"
            c.set(x, y, ch)


def string(c):
    top, bottom = int(CAMS[0][1] + 3), int(CAMS[1][1] - 3)
    for y in range(top, bottom + 1):
        if c.get(STRING_X, y) == ".":
            c.set(STRING_X, y, "s")
    for y in (top, bottom):                            # the cable leaving each cam, a step in
        if c.get(STRING_X + 1, y) == ".":
            c.set(STRING_X + 1, y, "q")


def bow():
    c = Canvas(W, H)
    frame(c)
    string(c)
    for cx, cy in CAMS:
        cam(c, cx, cy)
    return c


def preview(path):
    img = bow().image()
    z = 12
    big = img.resize((W * z, H * z), Image.NEAREST)
    out = Image.new("RGBA", (W * z * 2 + 30, H * z + 20), (60, 60, 70, 255))
    out.alpha_composite(big, (10, 10))
    light = Image.new("RGBA", big.size, (196, 208, 224, 255))
    light.alpha_composite(big)
    out.alpha_composite(light, (W * z + 20, 10))
    out.save(path)
    print("preview", path, "colours", len({px[:3] for px in img.get_flattened_data() if px[3]}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    if args.preview:
        preview(args.preview)
    else:
        export(bow(), OUT)
