"""Generator for the Merchant NPC shop pagination arrows & tab pill sprites (0.6.0, D4).
Run from the repo root:

    python -P art/ui/make_shop_tabs_art.py

Outputs Content/Research/MerchantShopArrows.png (48x52 at 2x = 2 cols x 2 rows of 24x26 game-px
buttons: Left normal, Right normal on row 0; Left hover, Right hover on row 1) and
Content/Research/MerchantShopTab.png (32x52 at 2x = 1 col x 2 rows of 32x26 game-px tab pills:
inactive row 0, active/lit row 1). Strictly cogpunk.gpl colours, 200% nearest-neighbour export.
"""
import os
from PIL import Image

ROOT = os.getcwd()
OUT_DIR = os.path.join(ROOT, "Content", "Research")

BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
IRON = [(21, 22, 28), (46, 50, 59), (79, 85, 98), (127, 135, 148)]


def rgba(c):
    return (c[0], c[1], c[2], 255)


def draw_bevel_box(px, x0, y0, w, h, active):
    border_hi = BRASS[5] if active else BRASS[3]
    border_mid = BRASS[4] if active else BRASS[2]
    border_lo = BRASS[2] if active else BRASS[1]
    fill_top = COPPER[2] if active else IRON[2]
    fill_bot = COPPER[1] if active else IRON[1]

    for dy in range(h):
        for dx in range(w):
            # Chamfered 1px corners
            if (dx in (0, w - 1)) and (dy in (0, h - 1)):
                continue
            outer = (
                dx == 0 or dx == w - 1 or dy == 0 or dy == h - 1
                or (dx in (1, w - 2) and dy in (1, h - 2))
            )
            if outer:
                px[x0 + dx, y0 + dy] = rgba(BRASS[0])
            elif dy == 1 or dx == 1:
                px[x0 + dx, y0 + dy] = rgba(border_hi if (dx + dy) < w else border_mid)
            elif dy == h - 2 or dx == w - 2:
                px[x0 + dx, y0 + dy] = rgba(border_lo)
            else:
                px[x0 + dx, y0 + dy] = rgba(fill_top if dy < h // 2 else fill_bot)


def draw_chevron(px, x0, y0, right_dir, active):
    col_hi = BRASS[5] if active else BRASS[4]
    col_lo = BRASS[4] if active else BRASS[3]
    # Centered inside 12x13 1x button (center y=6)
    rows = [
        (-1, 0),
        (-2, -1), (-1, -1),
        (-2, 1), (-1, 1),
        (0, -2), (1, -2),
        (0, 2), (1, 2),
        (1, -3), (2, -3),
        (1, 3), (2, 3),
        (-3, 0), (-2, 0),
    ]
    cx, cy = x0 + 6, y0 + 6
    for dx, dy in rows:
        rx = -dx if right_dir else dx
        px[cx + rx, cy + dy] = rgba(col_hi if dy <= 0 else col_lo)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    # Arrows: 2 cols x 2 rows of 12x13 1x -> 24x26 2x (total 48x52)
    arr = Image.new("RGBA", (24, 26), (0, 0, 0, 0))
    apx = arr.load()
    for row, hov in enumerate((False, True)):
        for col, is_right in enumerate((False, True)):
            bx, by = col * 12, row * 13
            draw_bevel_box(apx, bx, by, 12, 13, hov)
            draw_chevron(apx, bx, by, is_right, hov)

    out_a = arr.resize((arr.width * 2, arr.height * 2), Image.NEAREST)
    out_a.save(os.path.join(OUT_DIR, "MerchantShopArrows.png"))
    print(f"wrote Content/Research/MerchantShopArrows.png ({out_a.width}x{out_a.height})")

    # Tab pill: 1 col x 2 rows of 16x13 1x -> 32x26 2x (total 32x52)
    tab = Image.new("RGBA", (16, 26), (0, 0, 0, 0))
    tpx = tab.load()
    for row, act in enumerate((False, True)):
        draw_bevel_box(tpx, 0, row * 13, 16, 13, act)
    out_t = tab.resize((tab.width * 2, tab.height * 2), Image.NEAREST)
    out_t.save(os.path.join(OUT_DIR, "MerchantShopTab.png"))
    print(f"wrote Content/Research/MerchantShopTab.png ({out_t.width}x{out_t.height})")


if __name__ == "__main__":
    main()
