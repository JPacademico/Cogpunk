"""Fundamental Spring buff icon (0.62.0, user: "make so the waters on fundamental ruins increase mana regen").

A drop of the ruins' light cyan water (the palette's RuinsWater ramp, lit from the top-left, its darkest step as the outline)
holding a small four-point mana star (the Aether ramp). Drawn at 16x16 and exported 2x nearest-neighbour (32x32, vanilla's buff
size) to Content/Secrets/Water/FundamentalSpringBuff.png.

    python -P art/secrets/make_fundamental_spring_icon.py
"""
import math
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Content", "Secrets", "Water", "FundamentalSpringBuff.png")

WATER = [(46, 128, 160), (96, 196, 212), (156, 230, 232), (220, 250, 242)]     # RuinsWater 0-3
AETHER = [(34, 26, 69), (70, 58, 147), (124, 107, 224), (198, 189, 255)]      # Aether 0-3
N = 16


def inside(x, y):
    """The drop: a circle of radius 5.2 round (7.5, 9.6) with a point rising to (7.5, 1.5)."""
    cx, cy, r = 7.5, 9.8, 5.0
    px, py = x + 0.5, y + 0.5
    if math.hypot(px - cx, py - cy) <= r:
        return True
    if py < cy and py >= 1.6:
        half = r * (py - 1.6) / (cy - 1.6) * 0.92
        return abs(px - cx) <= half
    return False


def main():
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    px = img.load()
    cells = {(x, y) for y in range(N) for x in range(N) if inside(x, y)}
    for (x, y) in cells:
        edge = any((x + dx, y + dy) not in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            px[x, y] = WATER[0] + (255,)
            continue
        lit = (x - 7.5) + (y - 9.8)                    # the top-left is lit
        px[x, y] = (WATER[3] if lit < -4.5 else WATER[2] if lit < -0.5 else WATER[1]) + (255,)
    # a glint up on the lit side
    for (x, y) in ((5, 7), (5, 8), (6, 6)):
        if (x, y) in cells:
            px[x, y] = WATER[3] + (255,)
    # the mana star in the drop's belly: a four-point sparkle, a bright core
    sx, sy = 8, 10
    for (dx, dy, k) in ((0, 0, 3), (1, 0, 2), (-1, 0, 2), (0, 1, 2), (0, -1, 2), (2, 0, 1), (-2, 0, 1), (0, 2, 1), (0, -2, 1)):
        px[sx + dx, sy + dy] = AETHER[k] + (255,)
    img.resize((N * 2, N * 2), Image.NEAREST).save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT), "(32x32)")


if __name__ == "__main__":
    main()
