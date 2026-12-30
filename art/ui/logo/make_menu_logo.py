"""The main menu's logo (0.98.0), the user's own drawing ("chance the main menu logo to be the cogpunk logo i give on this prompt"). Run from the repo root:

    python -P art/ui/logo/make_menu_logo.py [--from PICTURE] [--preview FILE]

--from: the picture as the user sent it (the drawing stretched to 1400 x 1200, its columns 3 to 6 px wide and its rows 4 to 6): every column and row of the drawing is a run of equal ones there, so it comes back whole.
Kept as cogpunk_logo_1x.png (240 x 75), pixel for pixel as drawn; nothing of it is redrawn or recoloured. Output: Content/Menu/CogpunkLogo.png, at 2x, and CogpunkLogo_Steam.png: the puffs that rise from its
chimney in the menu (6 frames of 12 x 12: they grow, open and break up).
"""
import argparse
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
KEPT, OUT = os.path.join(HERE, "cogpunk_logo_1x.png"), "Content/Menu/CogpunkLogo.png"


def runs(lines, pitch):
    """One index for each line of the drawing: equal neighbours are one line, or as many as fit when several alike follow each other."""
    out, start = [], 0
    for k in range(1, len(lines) + 1):
        if k == len(lines) or lines[k] != lines[start]:
            many = max(1, round((k - start) / pitch))
            out += [start + int((n + 0.5) * (k - start) / many) for n in range(many)]
            start = k
    return out


def recover(path):
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getbbox())
    w, h = im.size
    px = im.load()
    xs = runs([tuple(px[x, y] for y in range(h)) for x in range(w)], 5.03)
    ys = runs([tuple(px[x, y] for x in range(w)) for y in range(h)], 5.33)
    out = Image.new("RGBA", (len(xs), len(ys)))
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            r, g, b, a = px[x, y]
            out.putpixel((i, j), (r, g, b, 255) if a >= 128 else (0, 0, 0, 0))
    return out


STEAM = [(138, 144, 150), (195, 200, 205), (238, 241, 243)]
# each frame: discs (x, y, radius), then what has opened again in it
PUFFS = [([(5.5, 9, 1.6)], []), ([(5, 8, 2.2), (7, 7, 1.6)], []), ([(4.5, 7.5, 2.4), (7.4, 6.4, 2.4), (6, 5, 1.6)], []), ([(4, 7, 2.6), (7.6, 6.2, 2.8), (5.6, 4.2, 2.1)], [(6, 7.6, 0.9)]),
         ([(3.4, 7, 2.3), (8, 6, 2.6), (5.4, 3.6, 2.2)], [(5.8, 6.4, 1.7), (8.4, 6.8, 0.8)]), ([(2.6, 6.6, 1.6), (8.8, 5.4, 1.8), (5.4, 2.6, 1.6)], [(3, 7.2, 0.8), (8.4, 6.2, 1.1), (5.6, 3.4, 1.0)])]


def steam():
    out = Image.new("RGBA", (12, 12 * len(PUFFS)))
    for f, (discs, holes) in enumerate(PUFFS):
        for y in range(12):
            for x in range(12):
                near = max(r - ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for cx, cy, r in discs)
                if near < 0 or any((x - cx) ** 2 + (y - cy) ** 2 < r * r for cx, cy, r in holes):
                    continue
                lit = near * 0.55 + (6 - y) * 0.10 + (6 - x) * 0.07                  # light from the top left
                out.putpixel((x, f * 12 + y), STEAM[2 if lit > 0.95 else 1 if lit > 0.15 else 0] + (255,))
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--from", dest="source")
    a.add_argument("--preview")
    args = a.parse_args()
    if args.source:
        im = recover(args.source)
        im.save(KEPT)
        print("kept", KEPT, im.size, len(im.getcolors()), "colours")
    im = Image.open(KEPT).convert("RGBA")
    big = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    big.save(OUT)
    print("wrote", OUT, big.size)
    puffs = steam()
    puffs = puffs.resize((puffs.width * 2, puffs.height * 2), Image.NEAREST)
    puffs.save(OUT.replace(".png", "_Steam.png"))
    print("wrote", OUT.replace(".png", "_Steam.png"), puffs.size)
    if args.preview:
        page = Image.new("RGB", (im.width * 6 + 40, im.height * 6 + 40), (40, 44, 62))
        big = im.resize((im.width * 6, im.height * 6), Image.NEAREST)
        page.paste(big, (20, 20), big)
        page.save(args.preview)


if __name__ == "__main__":
    main()
