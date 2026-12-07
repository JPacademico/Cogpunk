"""Generator for the backdrop under every Cogpunk buff icon (0.22.0, D4).
Run from the repo root:

    python -P art/ui/make_buff_backdrop.py

User (2026-12-07): "some of the mod buffs icons (like pets for example) do not have a background and it renders hard to see
under the player hotbar when compared to base game buffs". Every vanilla 1.4 buff icon (decompressed from Terraria's
Content/Images/Buff_*.xnb and read on its 2x grid) is 16x16 art px: a 1 px frame (black) with its four corner pixels cut, a
2 px decorative band (dark segments, a lighter accent ring) and a light hatched field the subject sits on, blue for buffs and
red for debuffs. Cogpunk's icons are bare sprites. This draws that same structure from the Cogpunk palette (no black: the
frame is the darkest step of each ramp), and Core/UI/BuffBackdrop.cs draws it under every Cogpunk buff icon and its frame
over it (CogpunkBuff.PreDraw / PostDraw), so every current and future buff gets it with no change to its own PNG.

Outputs Core/UI/BuffBackdrop.png: a vertical sheet of 32x32 cells (16x16 art px at 2x) with 2 px of padding:
    0 buff field (band + hatch + frame)    1 debuff field
    2 buff frame only (drawn over the icon) 3 debuff frame only
Strictly cogpunk.gpl colours, 200% nearest-neighbour export.
"""
import os

from PIL import Image

ROOT = os.getcwd()
OUT = os.path.join(ROOT, "Core", "UI", "BuffBackdrop.png")

N = 16          # art px
PAD = 1         # art px (2 game px) between cells

# Ramps from art/palettes/cogpunk.gpl: frame, d (dark segments), e (accent), c (light), b (lightest)
BUFF = {"a": (18, 21, 38), "d": (66, 86, 136), "e": (96, 122, 172), "c": (144, 168, 208), "b": (224, 230, 236)}   # Denim 0/3/4/5, Steel 8
DEBUFF = {"a": (44, 12, 18), "d": (168, 44, 42), "e": (206, 74, 56), "c": (236, 122, 88), "b": (233, 160, 107)}   # Crimson 0/3/4/5, Copper 4

# The 2 px band, along each side (positions 1..14), the way vanilla's runs: dark segments with light gaps at the corners and
# the middle (ring 1), short accents near the corners (ring 2).
RING1 = "bcddddccddddcb"
RING2 = "ceecccccceec"                # positions 2..13
assert len(RING1) == 14 and len(RING2) == 12


def cell(ramp, frame_only):
    px = {}
    for y in range(N):
        for x in range(N):
            corner = x in (0, N - 1) and y in (0, N - 1)
            if corner:
                continue
            if x in (0, N - 1) or y in (0, N - 1):
                px[(x, y)] = ramp["a"]
                continue
            if frame_only:
                continue
            ring = min(x, y, N - 1 - x, N - 1 - y)
            if ring == 1:
                # the side this pixel is on: its position along that side picks the band's letter
                pos = x if y in (1, N - 2) else y
                px[(x, y)] = ramp[RING1[pos - 1]]
            elif ring == 2:
                pos = x if y in (2, N - 3) else y
                px[(x, y)] = ramp[RING2[pos - 2]]
            else:
                # the field: a mid-light tone with a light diamond lattice (both diagonals every 5 px), the lattice brightest
                # towards the top-left light. A mid tone (not vanilla's near-white) keeps pale subjects (sparkles, stars)
                # readable as well as dark ones.
                lattice = (x + y) % 5 == 0 or (x - y) % 5 == 0
                px[(x, y)] = ramp["b"] if lattice else ramp["c"]
    return px


def sheet():
    cells = [cell(BUFF, False), cell(DEBUFF, False), cell(BUFF, True), cell(DEBUFF, True)]
    h = len(cells) * N + (len(cells) - 1) * PAD
    im = Image.new("RGBA", (N, h), (0, 0, 0, 0))
    p = im.load()
    for k, c in enumerate(cells):
        for (x, y), rgb in c.items():
            p[x, y + k * (N + PAD)] = rgb + (255,)
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out = sheet()
    out.save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT), out.size)
