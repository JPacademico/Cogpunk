"""The Lethal Learning Mechanism's eye (0.87.0): a dark steel visor with a glowing field, a dark pupil and two sliding lids.

The game draws the lids itself, a column (an art px) at a time, from two plates that are pictures: each lid is three heights (left, middle, right) and a bend (0 a round edge, 1 a
sharp V), so every look there is between two moods exists, and none of them is a picture of its own. `face` here does the same as Content/Bosses/LethalLearningMechanism/MindEye.cs.
Everything in art px, y down, the origin in the middle of the eye.
"""
import math

from mind_model import EMPEROR, STEEL, GILT

HALF_W, HALF_H = 22, 15                                       # the opening: 44 columns, at most 30 rows
INK = (21, 22, 28)
# darkest to lightest: the field's edge, its shade, itself, its light, its hottest
COLOURS = {
    "Red": [(84, 7, 16), (151, 14, 21), (216, 30, 62), (232, 86, 86), (255, 214, 214)],
    "Orange": [(77, 20, 10), (163, 48, 26), (236, 113, 40), (243, 175, 47), (255, 233, 126)],
    "Amber": [(105, 61, 16), (182, 104, 10), (250, 187, 45), (255, 228, 85), (255, 250, 222)],
    "Green": [(12, 40, 22), (30, 120, 40), (72, 204, 62), (140, 228, 88), (226, 252, 150)],
    "Cyan": [(5, 69, 75), (4, 155, 157), (7, 249, 248), (156, 230, 232), (220, 250, 242)],
    "Blue": [(18, 21, 38), (36, 80, 141), (74, 136, 244), (92, 172, 237), (238, 241, 243)],
    "Violet": [(36, 12, 40), (78, 22, 88), (184, 58, 190), (228, 112, 230), (248, 184, 248)],
    "White": [(79, 85, 98), (138, 144, 150), (224, 230, 236), (238, 241, 243), (255, 255, 255)],
    "Off": [(14, 12, 24), (20, 20, 34), (26, 30, 46), (32, 40, 56), (46, 50, 59)],
}
NAMES = list(COLOURS)


def rows(c):
    """The opening's first and last row in column c (0..43): a wide visor, rounder below than above."""
    u = abs((c + 0.5 - HALF_W) / (HALF_W + 0.4))
    top = -HALF_H * (1 - u ** 3.2) ** (1 / 2.6)
    low = HALF_H * (1 - u ** 2.4) ** (1 / 1.9)
    return int(round(top)), int(round(low)) - 1


def field(name):
    ramp = COLOURS[name]
    out = {}
    for c in range(2 * HALF_W):
        a, b = rows(c)
        for y in range(a, b + 1):
            x = c - HALF_W
            d = math.hypot((x + 0.5) / 21.0, (y + 0.5) / 14.5)
            i = 3 if d < 0.40 else 2 if d < 0.80 else 1 if d < 0.97 else 0
            if y % 3 == 0 and i in (2, 3):
                i -= 1                                               # the lines of a screen
            out[(x, y)] = ramp[i]
    return out


# the pupil's sizes: half width, half height
PUPILS = [(1.6, 2.2), (2.2, 3.2), (2.9, 4.2), (3.6, 5.4), (4.4, 6.6), (5.2, 7.8), (6.2, 9.0), (7.4, 10.4)]


def pupil(size):
    a, b = PUPILS[size]
    out = {}
    for y in range(-12, 12):
        for x in range(-9, 9):
            d = math.hypot((x + 0.5) / a, (y + 0.5) / b)
            if d <= 1.0:
                out[(x, y)] = INK
                if 0.52 < d < 0.76 and a > 3 and (x + 0.5) * 0.5 + (y + 0.5) * 0.8 > 0:
                    out[(x, y)] = STEEL[2]                            # the lens in it, caught from below
    if a > 2.5:
        gx, gy = -int(a * 0.45) - 1, -int(b * 0.5) - 1
        for q in ((gx, gy), (gx + 1, gy), (gx, gy + 1)) + (((gx + 1, gy + 1),) if a > 4 else ()):
            out[q] = (255, 255, 255)
    return out


def lid(upper=True):
    """A plate 44 wide, 34 deep; its lip is at row 0 and the plate runs away from it (up for the upper one: rows -1, -2...)."""
    out = {}
    for c in range(2 * HALF_W):
        for k in range(34):
            r = EMPEROR
            if k == 0:
                i = 0
            elif k == 1:
                i = 8 if upper else 7
            elif k == 2:
                i = 6
            else:
                i = 4
                if (k - 3) % 6 == 0:
                    i = 2                                             # the slats of a shutter
                elif (k - 3) % 6 == 1:
                    i = 5
            if c in (0, 1, 42, 43) and k > 1:
                i = max(1, i - 1)
            if k >= 3 and (k - 3) % 6 == 3 and c in (6, 21, 22, 37):
                i = 7 if c != 22 else 3
            out[(c - HALF_W, -k if upper else k)] = r[i]
    return out


def rim():
    """The visor's frame: dark steel, bolted, with a hinge block at either end."""
    hole = set()
    for c in range(2 * HALF_W):
        a, b = rows(c)
        hole |= {(c - HALF_W, y) for y in range(a, b + 1)}
    out = {}
    def dist(x, y):
        return min(math.hypot(x - i, y - j) for i, j in edge)
    edge = [q for q in hole if any((q[0] + i, q[1] + j) not in hole for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    for y in range(-24, 25):
        for x in range(-32, 32):
            if (x, y) in hole:
                continue
            d = dist(x, y)
            thick = 4.6 + (1.3 if y < -6 else 0.0)
            if d <= thick:
                lit = (-(x + 0.5) * 0.42 - (y + 0.5) * 0.9) / 20.0
                if d <= 1.0:
                    i = 1
                elif d > thick - 1.0:
                    i = 0 if lit < 0.15 else 2
                elif d > thick - 2.0:
                    i = 8 if lit > 0.35 else 6 if lit > -0.2 else 3
                else:
                    i = 5 if lit > 0.25 else 4 if lit > -0.35 else 3
                out[(x, y)] = EMPEROR[i]
    # hinge blocks
    for side in (-1, 1):
        for y in range(-7, 8):
            for x in range(23, 31):
                q = (x if side > 0 else -1 - x, y)
                rx, ry = x - 23, abs(y + 0.5)
                if ry > 7 - max(0, rx - 5):
                    continue
                e = rx >= 7 or ry > 6 - max(0, rx - 5)
                left_lit = (side < 0 and rx >= 6) or y <= -5
                out[q] = EMPEROR[0] if e else EMPEROR[8] if y == -6 or (side < 0 and rx == 6) else EMPEROR[6 if left_lit else 4]
        for by in (-4, 3):
            bx = 26 if side > 0 else -28
            for (i, j), c in {(0, 0): GILT[8], (1, 0): GILT[6], (0, 1): GILT[5], (1, 1): GILT[2]}.items():
                out[(bx + i, by + j)] = c
    for (x, y) in ((-12, -18), (11, -18), (-12, 15), (11, 15), (0, -19)):
        for (i, j), c in {(0, 0): GILT[8], (1, 0): GILT[6], (0, 1): GILT[5], (1, 1): GILT[2]}.items():
            if (x + i, y + j) in out:
                out[(x + i, y + j)] = c
    return out


GLOSS = {(-15, -8): 1, (-14, -9): 1, (-13, -10): 1, (-12, -10): 1, (-16, -7): 1, (-16, -6): 1, (-14, -8): 1, (-13, -9): 1, (-10, -11): 1, (-9, -11): 1}

# mood: upper lid (left, middle, right, bend), lower lid (left, middle, right, bend), pupil size, looks (x, y)
MOODS = {
    "Rest": ((-13, -7, -13, 1.0), (12, 16, 12, 0.0), 4, (0, 1)),
    "Angry": ((-12, -1, -12, 1.0), (9, 11, 9, 0.0), 3, (0, 3)),
    "Furious": ((-13, 1, -13, 1.0), (6, 8, 6, 0.3), 1, (0, 4)),
    "Wide": ((-16, -16, -16, 0.0), (16, 16, 16, 0.0), 1, (0, 0)),
    "Curious": ((-15, -14, -6, 0.0), (14, 16, 12, 0.0), 6, (4, -1)),
    "Sly": ((-4, -5, -9, 0.0), (9, 8, 6, 0.0), 4, (7, 1)),
    "Bored": ((-2, -3, -2, 0.0), (14, 16, 14, 0.0), 5, (0, 4)),
    "Laugh": ((-5, -13, -5, 0.0), (6, -2, 6, 0.0), 5, (0, -6)),
    "Sad": ((-3, -13, -3, 0.0), (12, 14, 12, 0.0), 6, (0, 5)),
    "Pain": ((-1, -4, -1, 0.0), (4, 3, 4, 0.0), 2, (0, 0)),
    "Aim": ((-7, -5, -7, 0.6), (5, 6, 5, 0.0), 0, (0, 0)),
    "Shut": ((1, 2, 1, 0.0), (2, 3, 2, 0.0), 4, (0, 2)),
}


def edge(l, m, r, bend, c):
    """A lid's edge in column c: a round line through its three heights, or two straight ones."""
    u = (c + 0.5 - HALF_W) / HALF_W
    side = l if u < 0 else r
    a = abs(u)
    curve = m + (side - m) * (a * a * (1 - bend) + a * bend)
    return int(math.floor(curve + 0.5))


def face(colour, up, low, size, look, parts):
    """The eye as the game puts it together."""
    out = dict(parts["field"][colour])
    px, py = look
    for (x, y), c in parts["pupil"][size].items():
        q = (x + px, y + py)
        if q in out:
            out[q] = c
    for q in GLOSS:
        if q in out:
            out[q] = COLOURS[colour][4]
    for c in range(2 * HALF_W):
        a, b = rows(c)
        x = c - HALF_W
        e = edge(*up, c)                                          # the first row it leaves free
        for y in range(a, min(b + 1, e)):
            out[(x, y)] = parts["upper"][(x, y - (e - 1))]
        f = edge(*low, c)                                         # the first row it covers
        for y in range(max(a, f), b + 1):
            out[(x, y)] = parts["lower"][(x, y - f)]
    out.update(parts["rim"])
    return out


def parts():
    return {"field": {n: field(n) for n in NAMES}, "pupil": [pupil(k) for k in range(len(PUPILS))], "upper": lid(True), "lower": lid(False), "rim": rim()}


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    from mind_model import Half, skin
    kit = parts()
    base = {}
    for side in (1, -1):
        base.update(skin(Half(side)))
    looks = list(MOODS)
    cols = ["Red", "Red", "Red", "Orange", "Amber", "Green", "Red", "Green", "Blue", "White", "Cyan", "Red"]
    w, h, z = 126, 106, 3
    sheet = Image.new("RGB", (w * z * 4, h * z * 3), (58, 60, 78))
    for k, m in enumerate(looks):
        im = Image.new("RGB", (w, h), (58, 60, 78))
        cells = dict(base)
        cells.update(face(cols[k], *MOODS[m], kit))
        for (x, y), c in cells.items():
            im.putpixel((x + w // 2, y + 53), c)
        ImageDraw.Draw(im).text((2, 1), m, fill=(255, 255, 255))
        sheet.paste(im.resize((w * z, h * z), Image.NEAREST), (k % 4 * w * z, k // 4 * h * z))
    sheet.save(sys.argv[1])
