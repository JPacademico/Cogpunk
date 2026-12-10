"""Source for the Jade Nova's recharge buff icon (D4), 0.34.0. Run from the repo root:

    python -P art/research/make_jade_nova_icon.py [--preview FILE]

A bare 16x16 icon (32x32 in game; CogpunkBuff draws the field and the frame round it): the nova's shockwave, a jade ring lit on
its upper-left with eight short shards round it and the Behemoth's seal (a square ring round a lime heart) in the middle. Fel,
the jade weapons' ramp, at most 16 colours (D4 rule 5).

Output: Content/Research/Summons/JadeNovaCooldown.png (32x32).
"""
import argparse
import math
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = "Content/Research/Summons/JadeNovaCooldown.png"
FEL = [(12, 40, 22), (16, 76, 33), (30, 120, 40), (40, 168, 52), (72, 204, 62), (140, 228, 88), (196, 246, 48), (226, 252, 150)]
N = 16
C = 8.0


def icon():
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    for y in range(N):
        for x in range(N):
            dx, dy = x + 0.5 - C, y + 0.5 - C
            r = math.hypot(dx, dy)
            lit = -(dx + dy) / max(r, 1e-6)
            ang = math.atan2(dy, dx)
            shard = math.cos(ang * 8.0) > 0.82
            col = None
            if 5.2 <= r <= 7.6 and shard:
                col = FEL[5] if lit > 0.3 else FEL[3] if r < 6.6 else FEL[2]     # the shards beyond the ring
            if 4.0 <= r < 5.4:
                col = FEL[7] if lit > 0.7 else FEL[6] if lit > 0.0 else FEL[4]    # the ring, lit on its upper-left
            elif 3.4 <= r < 4.0:
                col = FEL[1]                                                       # its inner shadow
            elif r < 3.4:
                col = FEL[2]                                                       # the field inside
            if col:
                im.putpixel((x, y), col + (255,))
    for (x, y) in ((6, 6), (7, 6), (8, 6), (9, 6), (6, 9), (7, 9), (8, 9), (9, 9), (6, 7), (6, 8), (9, 7), (9, 8)):
        im.putpixel((x, y), FEL[0] + (255,))                                      # the seal's square ring
    for (x, y) in ((7, 7), (8, 7), (7, 8), (8, 8)):
        im.putpixel((x, y), FEL[6] + (255,))                                      # its lime heart
    # the outline: Fel's darkest round the silhouette
    pix = im.load()
    edge = []
    for y in range(N):
        for x in range(N):
            if pix[x, y][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x + dx < N and 0 <= y + dy < N and pix[x + dx, y + dy][3] and pix[x + dx, y + dy][:3] != FEL[0]:
                    edge.append((x, y))
                    break
    for x, y in edge:
        pix[x, y] = FEL[0] + (255,)
    return im


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    im = icon()
    if a.preview:
        big = Image.new("RGBA", (N * 16, N * 16), (40, 40, 52, 255))
        big.alpha_composite(im.resize((N * 16, N * 16), Image.NEAREST))
        big.save(a.preview)
    else:
        im.resize((N * 2, N * 2), Image.NEAREST).save(os.path.join(ROOT, OUT))
        print("wrote", OUT)
