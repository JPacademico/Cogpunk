"""Horacio's fel portal (0.62.0, user: "make horacio introduction animation faster and more smoother, also it should be different:
he should come running from a green portal").

A tall oval gate of fel fire standing on the ground (his soul fire's green: the palette's Fel ramp), its rim a bright ring that
burns brightest on the inside edge, its heart a dark green void with three spiral arms of fel light turning in it. Drawn at 1x
and exported 2x nearest-neighbour; every pixel opaque (an energy gate, drawn full-bright by the game; no translucency).

Frames (one vertical strip, CELL_W x CELL_H each, 2 px between them in game):
    0-3   the opening: a slit of light that widens into the oval (played backwards, it closes)
    4-9   the open portal, its arms turning 20 degrees a frame (three arms: six frames make a seamless loop)

Writes Content/Bosses/Horacio/HoracioPortal.png. The C# reads PortalFrames, PortalOpenFrames, PortalW, PortalH from
Horacio.Visuals.cs (kept in step by hand: 10, 4, 96, 176).

    python -P art/bosses/horacio/make_horacio_portal.py
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "art", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402

FEL = RAMP["fel"]                      # 0 darkest .. 7 palest
CELL_W, CELL_H = 48, 88                # 1x: 96 x 176 in game (Horacio stands ~150 px)
CX, CY = 23.5, 44.0                    # the oval's centre (its bottom row on the ground)
RX, RY = 21.5, 42.5
OPEN = (0.12, 0.38, 0.70, 1.0)         # the opening frames' width, against the open oval
OPEN_H = (0.62, 0.80, 0.93, 1.0)       # and their height
LOOP = 6
OUT = os.path.join(ROOT, "Content", "Bosses", "Horacio", "HoracioPortal.png")


def frame(sx, sy, turn):
    """One frame: the oval at sx, sy of its open size; the arms turned by `turn` radians."""
    img = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    px = img.load()
    rx, ry = max(1.2, RX * sx), RY * sy
    cy = CELL_H - 1 - ry                                   # standing on the ground
    for y in range(CELL_H):
        for x in range(CELL_W):
            dx, dy = (x + 0.5 - (CX + 0.5)) / rx, (y + 0.5 - cy) / ry
            d = math.hypot(dx, dy)
            if d > 1.0:
                continue
            rim = 1.0 - d                                  # 0 at the edge, 1 at the heart
            if rim < 0.06:
                k = 3                                      # the outer edge: the ramp's middle (a selective outline)
            elif rim < 0.13:
                k = 6                                      # the ring's bright inner band
            elif rim < 0.19:
                k = 5 if (x + y) % 2 == 0 and rim > 0.16 else 7   # its hottest line, dithered into the next band
            else:
                # the heart: a dark void with three spiral arms (the angle wound by the distance), brighter near the ring
                a = math.atan2(dy, dx) * 3.0 + d * 7.0 - turn * 3.0
                arm = 0.5 + 0.5 * math.cos(a)
                if d < 0.28:
                    k = 0 if arm < 0.75 else 1
                elif arm > 0.80:
                    k = 4 if d > 0.6 else 3
                elif arm > 0.55:
                    k = 2 if d > 0.45 else 1
                else:
                    k = 1 if d > 0.7 else 0
            px[x, y] = FEL[k] + (255,)
    return img


def main():
    frames = [frame(OPEN[i], OPEN_H[i], 0.0) for i in range(len(OPEN))]
    frames += [frame(1.0, 1.0, 2.0 * math.pi / 3.0 * i / LOOP) for i in range(LOOP)]
    W, H = CELL_W * 2, CELL_H * 2
    sheet = Image.new("RGBA", (W, (H + 2) * len(frames) - 2), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        sheet.alpha_composite(f.resize((W, H), Image.NEAREST), (0, i * (H + 2)))
    sheet.save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT), sheet.size, "%d frames of %dx%d" % (len(frames), W, H))


if __name__ == "__main__":
    main()
