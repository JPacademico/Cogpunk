"""The Last Ghedalari's lesson balloon (D4), 0.78.0. Run from the repo root:

    python -P art/town/make_ghedalari_lesson_art.py [--preview FILE]

User, 2026-12-26: "Make so on some of his baloon interaction with other npcs he compares a rune with its corresponding human meaning". A talking balloon of
vanilla's shape (its emote sheet: a pale oval, a violet edge that darkens below, a tail at its left foot), wide enough for a rune, a sign for "is" and the
picture, which the code lays on it (Content/Town/GhedalariLesson.cs) from the script's sheet. 40 x 21 art px; the tail's tip at (TAIL, 19).

Output: Content/Town/GhedalariLesson.png (80 x 42 px).
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../templates", "../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

AE, SM, DN = (RAMP[k] for k in ("aether", "steam", "denim"))
W, H, BODY, TAIL = 40, 21, 17, 6
# how far the balloon's edge is drawn in on each row, from its top: an oval's shoulders
INSET = (5, 3, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 5)


def balloon():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    body = {(x, y) for y in range(BODY) for x in range(INSET[y], W - INSET[y])}
    tail = {(TAIL + 2 + i, BODY - 1) for i in range(5)} | {(TAIL + 1 + i, BODY) for i in range(4)} | {(TAIL + i, BODY + 1) for i in range(3)}
    all0 = body | tail
    for (x, y) in all0:
        edge = any(q not in all0 for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        if edge:
            c = AE[1] if y < 6 else DN[1] if y > 11 or x > W - 4 else AE[1]
        elif y >= BODY - 3 and y < BODY or x > W - 4 or (x, y) in tail and y > BODY - 1:
            c = SM[1]
        else:
            c = SM[2]
        im.putpixel((x, y), tuple(c) + (255,))
    for x in (TAIL - 1, TAIL, TAIL + 1):                        # the tail's tip
        im.putpixel((x, BODY + 2), tuple(DN[1]) + (255,))
    for y in (7, 10):                                          # the sign: this is that
        for x in range(17, 23):
            im.putpixel((x, y), tuple(DN[2]) + (255,))
            im.putpixel((x, y - 1), tuple(DN[3]) + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    im = balloon()
    if a.preview:
        bg = Image.new("RGBA", (W + 8, H + 8), (90, 140, 190, 255))
        bg.alpha_composite(im, (4, 4))
        bg.resize((bg.width * 8, bg.height * 8), Image.NEAREST).save(a.preview)
        return
    export(im, "Content/Town/GhedalariLesson.png")


if __name__ == "__main__":
    main()
