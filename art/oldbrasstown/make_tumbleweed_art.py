"""Generator for Westworld's passing tumbleweed sprite strip (0.6.0 visual quality update, D4).
Run from the repo root:

    python -P art/oldbrasstown/make_tumbleweed_art.py

Outputs Content/OldBrassTown/Visuals/WestworldTumbleweed.png (28x224 at 2x = 8 vertical spin frames
of 28x28 game px, 14x14 art px per frame): an airy intertwined ball of dry desert twigs, oak thorns,
and tarnished brass wire bits, rotated in 45-degree increments with world-space top-left lighting
so highlights remain on top while rolling (zero mixels, cogpunk.gpl palette only).
"""
import math
import os
from PIL import Image

ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "Content", "OldBrassTown", "Visuals")

# Exact RGB tuples from art/palettes/cogpunk.gpl
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42), (180, 116, 60), (212, 154, 90)]
HIDE = [(47, 27, 20), (91, 54, 38), (113, 70, 47), (138, 90, 60), (165, 113, 76), (194, 142, 98), (222, 180, 132)]
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78)]


def rgba(c):
    return (c[0], c[1], c[2], 255)


def make_frame(rot_deg):
    size = 14
    c = 6.5
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    twig_pts = set()
    brass_pts = set()

    # Intersecting elliptical bramble arcs in local tumbleweed space so it reads as a hollow, tangled bush ball!
    arcs = [
        (0.0, 0.0, 5.4, 4.4, 0.25),
        (0.0, 0.0, 4.3, 5.3, -0.55),
        (0.3, -0.3, 3.6, 2.4, 0.95),
        (-0.3, 0.3, 2.5, 3.8, -0.2),
    ]
    for cx0, cy0, rx, ry, tilt in arcs:
        ct, st = math.cos(tilt), math.sin(tilt)
        for step in range(44):
            a = (step / 44.0) * 2.0 * math.pi
            # Leave small natural gaps so it looks branchy rather than solid
            if step % 11 in (4, 5):
                continue
            lx0 = cx0 + rx * math.cos(a)
            ly0 = cy0 + ry * math.sin(a)
            lx = lx0 * ct - ly0 * st
            ly = lx0 * st + ly0 * ct
            # Rotate by spin frame angle
            wx = c + lx * ca - ly * sa
            wy = c + lx * sa + ly * ca
            ix, iy = int(round(wx)), int(round(wy))
            if 0 <= ix < size and 0 <= iy < size and math.hypot(ix - c, iy - c) <= 6.2:
                twig_pts.add((ix, iy))
                if step in (0, 22) and rx > 5.0:
                    brass_pts.add((ix, iy))

    # Small thorny spurs jutting out round the rim
    for k in range(7):
        a = rad + k * (2.0 * math.pi / 7.0)
        for r in (4.8, 5.8):
            ix = int(round(c + math.cos(a) * r))
            iy = int(round(c + math.sin(a) * r))
            if 0 <= ix < size and 0 <= iy < size:
                twig_pts.add((ix, iy))

    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()

    for (x, y) in twig_pts:
        dx, dy = x - c, y - c
        dist = math.hypot(dx, dy)
        light = (-dx * 0.58 - dy * 0.81) / 6.0  # Fixed top-left lighting!
        if (x, y) in brass_pts:
            col = BRASS[4] if light > 0.1 else BRASS[2]
        elif dist > 5.2 and light < -0.15:
            col = OAK[0]
        elif light > 0.38:
            col = HIDE[6]
        elif light > 0.08:
            col = OAK[5]
        elif light > -0.25:
            col = OAK[3]
        else:
            col = OAK[1]
        px[x, y] = rgba(col)

    return im


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    frames = 8
    strip = Image.new("RGBA", (14, 14 * frames), (0, 0, 0, 0))
    for f in range(frames):
        strip.paste(make_frame(f * (360.0 / frames)), (0, f * 14))
    out = strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST)
    path = os.path.join(OUT_DIR, "WestworldTumbleweed.png")
    out.save(path)
    print(f"wrote Content/OldBrassTown/Visuals/WestworldTumbleweed.png ({out.width}x{out.height})")


if __name__ == "__main__":
    main()
