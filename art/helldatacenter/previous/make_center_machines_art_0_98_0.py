"""Source for the Hellish Data Center's machines (D4, 0.98.0). Run from the repo root:

    python -P art/helldatacenter/make_center_machines_art.py [--preview FILE] [--only NAME,...]

Things of whole tiles (18 px stride), each kind a column of its sheet, its frames under each other; _Glow: what of it shines, alone.
    ServerRackTile     3x7 x4  a cabinet in a gothic frame; one open with its cables out; one that runs on a mind in a jar; one burnt out. 6 frames of lamps
    TapeMainframeTile  5x6 x2  two reels over gauges and keys; a drum and a paper strip. 8 frames
    CultConsoleTile    4x3 x2  screens over two rows of ivory keys. 4 frames
    LogTerminalTile    2x3     a lectern with a screen: the logs. 3 frames
    HeatPumpTile       6x7     a beam engine that lifts lava through two glasses. 8 frames
    PowerPylonTile     3x9     insulators under a brass ball, fel light jumping off it. 6 frames
    GreatFanTile       8x8     blades in a bolted ring, the fire behind them. 8 frames
    PartsConveyorTile  7x4     brass heads on a belt. 8 frames
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centerkit import *  # noqa: E402,F401,F403
from centerkit import Art, CHAR, COPPER, CORTEX, CRIM, EMBER, FELL, GILT, IVORY, K, NAGA, OAK, STEEL, beam, cage_shadow, disc, edge, export, flame, gear, noise, paper, plate, post, rope, sag, tiled  # noqa: E402

OUT = "Content/HellDataCenter/Tiles/"

BRAIN = ("...kkkkkk...",
         ".kkcdcddckk.",
         "kcddbcedcdbk",
         "kdcbcddbceck",
         "kcbcdcbcddbk",
         "kbcdcbcdcbbk",
         ".kbcbkbbkbk.",
         "..kkkabkkk..",
         "....kaak....",
         ".....kk.....")
BRAIN_KEY = {"k": CORTEX[0], "a": CORTEX[2], "b": CORTEX[3], "c": CORTEX[4], "d": CORTEX[5], "e": CORTEX[7]}


def fluid(a, x0, y0, x1, y1, frame, seed=0):
    """Fel water behind a glass, shining, bubbles in it that rise a loop in `frame` of 6."""
    mid, half = (x0 + x1 + 1) / 2, (x1 - x0 + 1) / 2
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = abs(x + 0.5 - mid) / half + 0.10 * math.sin(y * 0.6 + seed)
            a.set(x, y, FELL[3 if d < 0.35 else 2 if d < 0.74 else 1], True)
    tall = y1 - y0 + 1
    for k in range(3):
        x = x0 + 1 + (seed * 5 + k * 4) % max(1, x1 - x0 - 1)
        y = y1 - (k * tall // 3 + frame * tall // 6 + seed) % tall
        a.set(x, y, FELL[6], True)
        if y + 1 <= y1:
            a.set(x, y + 1, FELL[4], True)


def rack(kind, frame):
    a = Art(24, 56)
    # the frame: two pillars, a pointed head with a cog on it, a plinth
    a.rect(3, 9, 20, 52, STEEL[1])
    for y in range(3, 10):
        half = 2 + (y - 3) * 1.25
        for x in range(24):
            if abs(x + 0.5 - 12) <= half:
                a.set(x, y, NAGA[4 if y == 3 or x + 0.5 < 12 - half + 1.4 else 3 if y < 8 else 2])
    for x0, hi in ((1, 5), (20, 4)):
        post(a, x0, 8, x0 + 2, 52, NAGA, 1, hi)
        for y in (9, 30, 51):
            for k in range(3):
                a.set(x0 + k, y, GILT[(6, 5, 3)[k]])
                a.set(x0 + k, y + 1, GILT[1])
    plate(a, 0, 53, 23, 55, NAGA, 3)
    gear(a, 12, 6.5, 2.6, 6, GILT, 2, 8, hole=0.0, tooth=1.2)
    a.set(11, 6, FELL[6], True), a.set(12, 6, FELL[5], True)
    # its drawers
    dead = kind == 3
    for d in range(8):
        y = 11 + d * 5
        if kind == 1 and d in (2, 3):                           # out: the cables they hung on
            a.rect(4, y, 19, y + 4, K)
            continue
        if kind == 2 and 2 <= d <= 5:
            continue
        m = 2 if not dead else 1
        a.rect(4, y, 19, y + 3, STEEL[m])
        for x in range(4, 20):
            a.set(x, y, STEEL[m + 2])
            a.set(x, y + 4, K)
        a.set(4, y + 1, STEEL[m + 1]), a.set(4, y + 2, STEEL[m + 1])
        for x in range(13, 18):
            for j in (1, 2):
                if (x + j) % 2:
                    a.set(x, y + j, K)
        a.set(6, y + 1, GILT[6] if not dead else GILT[2]), a.set(7, y + 1, GILT[5] if not dead else GILT[1]), a.set(6, y + 2, GILT[2]), a.set(7, y + 2, GILT[2])
        if dead:
            for x, j in ((9, 1), (10, 2), (14, 1), (18, 2)):
                if noise(x + d * 3, j + d, 2) > 0.4:
                    a.set(x, y + j, K)
            continue
        for n, x in enumerate((9, 10, 11)):                     # the lamps: a run of light along the drawers, and their own mind
            k = (frame * 2 + d * 3 + n * (1 + d % 2) + kind) % 6
            c = FELL[7] if k == 0 else FELL[5] if k < 3 else FELL[2] if k < 5 else None
            if n == 2:
                c = EMBER[2] if (d + kind) % 3 == 0 and k % 3 else FELL[4] if k < 4 else None
            a.set(x, y + 1, c or K, c is not None)
    if kind == 1:
        plate(a, 5, 21, 21, 25, STEEL, 4)                        # one drawer pulled, seen from the front, its lamps on
        for x, c in ((8, FELL[6]), (10, FELL[5] if frame % 2 else FELL[3]), (12, EMBER[2] if frame < 3 else EMBER[1])):
            a.set(x, 23, c, True)
        for x0, x1, top, low, r, i in ((7, 4, 26, 50, CRIM, 2), (9, 10, 26, 54, NAGA, 4), (12, 9, 26, 47, FELL, 1), (15, 17, 26, 52, CRIM, 1), (17, 20, 26, 44, NAGA, 5)):
            rope(a, [(x0, top), ((x0 + x1) / 2 + 1, (top + low) / 2), (x1, low)], r, i)
        for x in (3, 4, 11, 12, 13):
            a.set(x, 54, NAGA[5 if x < 5 else 4])
    if kind == 2:                                                # a mind in place of four drawers
        a.rect(4, 21, 19, 40, K)
        fluid(a, 5, 22, 18, 39, frame, 3)
        a.rows(6, 25 + (1 if frame in (2, 3, 4) else 0), BRAIN, BRAIN_KEY)
        for x, y1 in ((9, 39), (12, 39), (14, 38)):
            for y in range(35, y1 + 1):
                a.set(x, y, NAGA[1])
        for y in range(23, 38):
            if y % 9 not in (1, 2):
                a.set(6, y, FELL[5], True)
        for x in range(4, 20):
            a.set(x, 21, GILT[6 if x < 12 else 4]), a.set(x, 40, GILT[3 if x < 12 else 2])
    if dead:
        for x, y in ((6, 27), (7, 26), (8, 27), (8, 28), (9, 29), (10, 28), (11, 30), (12, 31), (12, 32), (13, 33)):
            a.set(x, y, K)
            a.set(x + 1, y, CHAR[1])
        a.set(9, 12, EMBER[1] if frame in (0, 1, 2) else EMBER[0], True)
        if frame == 4:
            for x, y, c in ((12, 31, 3), (13, 30, 2), (11, 33, 2), (14, 32, 3), (15, 34, 2)):
                a.set(x, y, EMBER[c], True)
        cage_shadow(a, 0, 0, 23, 52)
    edge(a)
    return a


def reel(a, cx, cy, r, turn, full):
    """A tape reel: its flange with three windows, the tape on it `full` (0..1) of the way out."""
    disc(a, cx, cy, r, STEEL, 2, 7)
    for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
        for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d, t = math.hypot(dx, dy), (math.degrees(math.atan2(dy, dx)) - turn) % 120
            if r * 0.34 < d < r * 0.82 and 22 < t < 98:
                a.set(x, y, CRIM[1 if d < r * (0.40 + 0.42 * full) else 0] if d < r * (0.44 + 0.40 * full) else K)
    disc(a, cx, cy, r * 0.24, GILT, 3, 8)


def mainframe(kind, frame):
    a = Art(40, 48)
    plate(a, 1, 4, 38, 44, NAGA, 3)
    a.rect(3, 6, 36, 42, NAGA[2])
    for x in range(0, 40):                                         # cornice and foot, brass under them
        for y, i in ((2, 5), (3, 4), (4, 2)):
            a.set(x, y, NAGA[i])
        a.set(x, 5, GILT[6 if x < 20 else 4] if 1 <= x <= 38 else None)
        for y, i in ((45, 4), (46, 3), (47, 1)):
            a.set(x, y, NAGA[i])
    for x in (4, 5, 34, 35):
        a.set(x, 0, GILT[7 if x % 2 == 0 else 5]), a.set(x, 1, GILT[4])
    if kind == 0:
        a.rect(4, 8, 35, 25, K)
        a.rect(5, 9, 34, 24, STEEL[1])
        turn = frame * 15
        rope(a, [(12, 24), (16, 22), (24, 22), (28, 24)], CRIM, 1)
        reel(a, 12.5, 16.5, 7.2, turn, 0.8), reel(a, 27.5, 16.5, 7.2, turn, 0.35)
        plate(a, 17, 20, 22, 24, STEEL, 5)                          # the head it runs through
        a.set(19, 22, FELL[6 if frame % 4 < 2 else 4], True), a.set(20, 22, FELL[4], True)
    else:
        a.rect(4, 8, 35, 25, K)
        for y in range(9, 25):                                      # a drum that turns: its rows of cams move down
            for x in range(6, 26):
                u = (y - 9) / 15
                i = round(1 + 6 * math.sin(math.pi * min(1, u + 0.18)) ** 0.8)
                on = (x * 7 + (y - frame) // 2 * 5) % 8 in (0, 1) and (y - frame) % 2 == 0
                a.set(x, y, GILT[max(0, min(8, i))] if not on else IVORY[4] if i > 3 else IVORY[2])
        for y in range(8, 26):
            a.set(5, y, STEEL[5]), a.set(26, y, STEEL[2])
        for y in range(9, 25):                                      # the strip it writes
            for x in range(29, 34):
                a.set(x, y, IVORY[5 if x == 29 else 4 if (y + frame) % 3 or x in (30, 33) else 1])
        plate(a, 28, 8, 34, 10, STEEL, 5)
    for n, (cx, lit) in enumerate(((8.5, 0), (17.5, 1), (26.5, 2))):          # gauges
        a.ell(cx, 31.5, 3.8, 3.8, lambda u, v: GILT[7 if u + v < -0.3 else 4 if u + v < 0.7 else 2])
        a.ell(cx, 31.5, 2.7, 2.7, lambda u, v: IVORY[5 if v < 0 else 4])
        t = math.radians(-150 + 40 * n + 14 * math.sin((frame / 8 + n * 0.3) * math.tau))
        for k in (0, 1, 2):
            a.set(math.floor(cx + math.cos(t) * k), math.floor(31.5 + math.sin(t) * k), CRIM[2])
    plate(a, 32, 28, 36, 35, STEEL, 1)
    for k in range(3):
        a.set(34, 29 + k * 2, (FELL[6] if (frame // 2 + k) % 3 == 0 else FELL[2]), True)
    for row, y in enumerate((37, 40)):                               # two rows of keys and lamps
        for n in range(8):
            x = 4 + n * 4
            on = (n * 3 + row * 2 + frame // 2) % 4 == 0
            a.set(x, y, FELL[6] if on else K, on)
            a.set(x + 1, y, STEEL[6]), a.set(x + 2, y, STEEL[4]), a.set(x + 1, y + 1, STEEL[2]), a.set(x + 2, y + 1, STEEL[1])
    edge(a)
    return a


def console(kind, frame):
    a = Art(32, 24)
    plate(a, 3, 17, 28, 23, NAGA, 3)                                   # the desk: two feet, a dark middle
    a.rect(9, 18, 22, 23, NAGA[1])
    gear(a, 16, 20.5, 2.2, 6, GILT, 1, 6, hole=0.3, tooth=1.0)
    for y, i, x0, x1 in ((13, 6, 1, 30), (14, 5, 0, 31), (15, 5, 0, 31), (16, 3, 0, 31)):
        for x in range(x0, x1 + 1):
            a.set(x, y, NAGA[max(1, i - 1)])
    for x in range(2, 30):                                             # ivory keys in two rows, a dark one now and then
        up = x % 2
        a.set(x, 13, IVORY[5] if up else IVORY[3])
        a.set(x, 15, (IVORY[4] if up else IVORY[2]) if x % 7 != 3 else K)
    for k, x in enumerate((4, 11, 18, 25)):
        if (k + frame) % 4 == 0:
            a.set(x, 15, FELL[6], True)
    screens = ((1, 3, 9, 11), (11, 0, 20, 11), (22, 3, 30, 11)) if kind == 0 else ((2, 2, 14, 11), (17, 2, 29, 11))
    for n, (x0, y0, x1, y1) in enumerate(screens):
        a.rect(x0, y0, x1, y1, GILT[3])
        for x in range(x0, x1 + 1):
            a.set(x, y0, GILT[6 if x < (x0 + x1) / 2 else 5]), a.set(x, y1, GILT[1])
        a.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, FELL[0], True)
        w, h = x1 - x0 - 1, y1 - y0 - 1
        if (n + kind) % 3 == 0:                                         # lines of text that climb
            for j in range(h):
                row = j + frame
                if row % 2 == 0:
                    for x in range(1 + round(2 * noise(row // 2 % 2 * 2 + (frame // 2) % 2, 3, 5)), w - round(3 * noise(row // 2 % 2, n, 4))):
                        if noise(x // 2, (row // 2) % 2 + n * 3, 7) > 0.25:
                            a.set(x0 + 1 + x, y0 + 1 + j, FELL[5], True)
        elif (n + kind) % 3 == 1:                                       # the stone's own beat
            for x in range(w):
                t = (x + frame * (w // 4)) % w
                y = {w // 2 - 1: -3, w // 2: 2, w // 2 + 1: -1}.get(t, 0)
                a.set(x0 + 1 + x, y0 + 1 + max(0, min(h - 1, h // 2 + y)), FELL[7 if y else 5], True)
        else:                                                           # a figure: bars of a man and what he is becoming
            for x in range(1, w - 1, 2):
                tall = 1 + round((h - 2) * noise(x, frame // 2 + n, 9))
                for j in range(tall):
                    a.set(x0 + 1 + x, y1 - 1 - j, (EMBER[2] if j == tall - 1 else FELL[4]), True)
        for x in ((x0 + x1) // 2, (x0 + x1) // 2 + 1):
            a.set(x, y1 + 1, GILT[3])
    edge(a)
    return a


def lectern(frame):
    a = Art(16, 24)
    plate(a, 2, 21, 13, 23, NAGA, 3)
    post(a, 6, 11, 9, 20, NAGA, 1, 5)
    for x in range(6, 10):
        a.set(x, 15, GILT[(6, 6, 4, 2)[x - 6]])
    plate(a, 1, 1, 14, 10, GILT, 4)
    a.rect(2, 2, 13, 9, FELL[0], True)
    for j in range(4):
        n = (j + frame) % 3
        for x in range(3, (12, 9, 11, 7)[(j * 2 + frame) % 4] + 1):
            if (x + j * 2) % 5:
                a.set(x, 3 + j * 2 - (0 if j < 4 else 0), FELL[6 if n == 0 else 4], True)
    if frame == 1:
        a.set(12, 9, FELL[7], True)
    for x, c in ((3, GILT[7]), (12, GILT[5])):
        a.set(x, 11, c)
    edge(a)
    return a


def pump(frame):
    """A beam engine: a flywheel, a beam that rocks on its post, two glasses whose lava it lifts by turns."""
    a = Art(48, 56)
    t = frame / 8 * math.tau
    rock = math.sin(t)
    plate(a, 0, 50, 47, 55, NAGA, 3, bolts=True)
    for x in range(1, 47, 6):
        a.set(x + 2, 52, GILT[6]), a.set(x + 2, 53, GILT[2])
    for n, x0 in enumerate((3, 14)):                                    # the glasses
        level = 28 + round(10 * (0.5 + 0.5 * math.sin(t + n * math.pi)))
        a.rect(x0, 22, x0 + 8, 47, K)
        for y in range(23, 47):
            for x in range(x0 + 1, x0 + 8):
                if y < level:
                    a.set(x, y, CRIM[0] if x > x0 + 2 else CRIM[1])
                else:
                    k = noise(x + n * 9, y - level + frame, 3)
                    a.set(x, y, EMBER[3] if y == level or k > 0.80 else EMBER[2] if k > 0.30 and x < x0 + 6 else EMBER[1], True)
        a.set(x0 + 2, 25, CRIM[3]), a.set(x0 + 2, 26, CRIM[3])
        for y0 in (20, 46):
            beam(a, x0 - 1, y0, x0 + 9, y0 + 3, GILT, 1, 7)
        rod = 8 + round(4 * (1 if n == 0 else 0.45) * rock) + (0 if n == 0 else 2)
        post(a, x0 + 3, rod, x0 + 5, 20, STEEL, 2, 8)
    rope(a, [(23, 48), (26, 48), (28, 46), (28, 40)], COPPER, 2, 2)
    for y in range(17, 51):                                             # the post
        w = 2 + (y - 17) // 9
        for x in range(29 - w, 30 + w):
            a.set(x, y, NAGA[5 if x == 29 - w else 2 if x > 28 + w - 1 else 4 if (y // 4 + x) % 5 else 3])
    gear(a, 38, 40, 8.4, 14, GILT, 1, 7, turn=frame * 360 / 14 / 8 * 1, hole=0.16, tooth=1.4, spokes=5)
    disc(a, 38, 40, 1.8, STEEL, 3, 8)
    pin = (38 + 5 * math.cos(t), 40 + 5 * math.sin(t))
    end = (43, 13 - 4.5 * rock)
    rope(a, [end, pin], STEEL, 6, 2)
    for k in range(39):                                                 # the beam
        u = k / 38
        x, y = 5 + k, 12 + 4.2 * rock * (0.5 - u) * 2
        half = 2.6 - 1.4 * abs(u - 0.62) * 2
        for j in range(math.floor(y - half), math.ceil(y + half) + 1):
            a.set(x, j, NAGA[6 if j <= y - half + 1 else 2 if j >= y + half - 0.6 else 4])
    disc(a, 29.5, 12.5, 2.6, GILT, 3, 8)
    for x, y in ((8, 12 + 3.6 * rock), (19, 12 + 1.4 * rock), (43, 12 - 4.2 * rock)):
        disc(a, x + 0.5, y + 0.5, 1.4, GILT, 3, 8)
    edge(a)
    return a


def pylon(frame):
    a = Art(24, 72)
    plate(a, 4, 67, 19, 71, NAGA, 3)
    for y in range(26, 67):                                             # a lattice mast
        w = 2.4 + (y - 26) * 0.085
        l, r = math.floor(11.5 - w), math.ceil(11.5 + w)
        for x in range(l, r + 1):
            if x in (l, l + 1):
                a.set(x, y, NAGA[5 if x == l else 3])
            elif x in (r - 1, r):
                a.set(x, y, NAGA[3 if x == r - 1 else 2])
            else:
                u = (x - l - 1) / max(1, r - l - 2)
                v = (y % 10) / 10
                if abs(u - v) < 0.16 or abs(1 - u - v) < 0.16:
                    a.set(x, y, NAGA[4 if abs(u - v) < 0.16 else 2])
        if y % 10 == 6:
            for x in range(l, r + 1):
                a.set(x, y, GILT[5 if x < 11 else 3])
    post(a, 10, 10, 13, 27, STEEL, 1, 6)
    for k, y in enumerate((12, 16, 20, 24)):                            # porcelain
        w = 4 + (k % 2)
        for x in range(12 - w, 12 + w):
            a.set(x, y, IVORY[5 if x < 11 else 4 if x < 14 else 2]), a.set(x, y + 1, IVORY[3 if x < 12 else 1])
    disc(a, 12, 6, 4.6, GILT, 2, 9)
    arcs = (((8, 3), (5, 1), (3, 4), (1, 2)), ((16, 5), (19, 8), (20, 5), (23, 9)), ((9, 9), (6, 12), (7, 15), (3, 17)), ((14, 2), (17, 0), (19, 2), (22, 1)), ((15, 9), (18, 13), (17, 17), (21, 20)),
            ((8, 6), (4, 7), (3, 11), (0, 12)))
    for k in (frame, (frame + 3) % 6):
        rope_lit(a, arcs[k])
    a.set(11, 4, FELL[7], True), a.set(12, 4, FELL[6], True), a.set(11, 5, FELL[5], True)
    a.outline(K, only=lambda x, y: True)
    return a


def rope_lit(a, points):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            a.set(round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n), FELL[7 if k % 3 else 6], True)


def fan(frame):
    a = Art(64, 64)
    c, turn = 32.0, frame * 72 / 8
    for y in range(64):
        for x in range(64):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            d = math.hypot(dx, dy)
            t = math.degrees(math.atan2(dy, dx))
            if d > 31.5:
                continue
            if d > 25.0:                                                 # the ring
                k = 0.58 - 0.34 * (dx + dy) / 32
                band = 5 if d > 30 else 4 if d > 28.4 else 3 if d > 26.4 else 1
                a.set(x, y, NAGA[max(0, min(6, round(band + (k - 0.55) * 4)))])
                continue
            hot = noise(x // 2, y // 2, 40) * 0.5 + 0.5 * (1 - d / 25)
            a.set(x, y, CRIM[1] if hot < 0.34 else CRIM[2] if hot < 0.52 else EMBER[1], True)
            s = (t - turn + (d - 6) * 1.7) % 72                          # a swept blade
            width = 38 - d * 0.35
            if d > 5 and s < width:
                lead = s / width
                a.set(x, y, STEEL[5 if lead < 0.10 else 3 if lead < 0.40 else 2 if lead < 0.8 else 0] if d < 24 else STEEL[0])
    for k in range(12):
        t = math.radians(k * 30 + 15)
        x, y = math.floor(c + 28 * math.cos(t)), math.floor(c + 28 * math.sin(t))
        for i, j, s in ((0, 0, 7), (1, 0, 5), (0, 1, 4), (1, 1, 1)):
            a.set(x + i, y + j, GILT[s])
    for q in (16, 32, 48):                                               # the guard over it
        for p in range(64):
            for x, y in ((p, q), (q, p)):
                if math.hypot(x + 0.5 - c, y + 0.5 - c) < 25.4:
                    a.set(x, y, STEEL[2 if (x if y == q else y) % 9 else 4])
    disc(a, c, c, 5.6, GILT, 1, 7)
    gear(a, c, c, 2.6, 6, STEEL, 2, 7, turn=turn, hole=0.3, tooth=1.0)
    edge(a)
    return a


HEAD = ("..kkkkkk..",
        ".kyYYyyhk.",
        "kyYyyyhhhk",
        "kyyyyyhhhk",
        "kydddhddhk",
        "kydwdhdwhk",
        ".kyyhhhhk.",
        ".kybkbkgk.",
        "..kgkgkk..",
        "...kkkk...")


def conveyor(frame):
    a = Art(56, 32)
    for x in (4, 27, 49):                                                # legs
        post(a, x, 22, x + 2, 31, NAGA, 1, 5)
    beam(a, 0, 16, 55, 17, STEEL, 3, 7)
    for x in range(56):                                                  # the belt: its cleats run
        for y, i in ((18, 2), (19, 1), (20, 1), (21, 2), (22, 1)):
            a.set(x, y, STEEL[i])
        if (x - frame * 2) % 8 == 0:
            a.set(x, 16, STEEL[8]), a.set(x, 17, STEEL[1])
        if (x + frame * 2) % 8 == 0:
            a.set(x, 22, STEEL[5])
    for n in range(6):
        disc(a, 5.5 + n * 9, 19.8, 2.4, GILT, 1, 7)
        t = math.radians(frame * 45 + n * 60)
        a.set(math.floor(5.5 + n * 9 + 1.4 * math.cos(t)), math.floor(19.8 + 1.4 * math.sin(t)), K)
    key = {"k": GILT[0], "y": GILT[5], "Y": GILT[7], "h": GILT[3], "g": GILT[2], "b": GILT[1], "d": K, "w": FELL[6]}
    for n in range(-1, 4):
        x0 = 3 + n * 16 + frame * 2
        for dy, r in enumerate(HEAD):
            for dx, ch in enumerate(r):
                if ch in key and 0 <= x0 + dx < 56:
                    a.set(x0 + dx, 6 + dy, key[ch], ch == "w")
    for x in range(56):                                                  # the arch they pass under, where their eyes were lit
        if 24 <= x <= 33:
            a.set(x, 0, NAGA[5]), a.set(x, 1, NAGA[4]), a.set(x, 2, NAGA[2])
    for x0 in (24, 32):
        post(a, x0, 2, x0 + 1, 15, NAGA, 2, 5)
    a.set(28, 3, FELL[7], True), a.set(29, 3, FELL[6], True), a.set(28, 4, FELL[5], True), a.set(29, 4, FELL[4], True)
    edge(a)
    return a


THINGS = {
    "ServerRackTile": (3, 7, [[rack(k, f) for f in range(6)] for k in range(4)]),
    "TapeMainframeTile": (5, 6, [[mainframe(k, f) for f in range(8)] for k in range(2)]),
    "CultConsoleTile": (4, 3, [[console(k, f) for f in range(4)] for k in range(2)]),
    "LogTerminalTile": (2, 3, [[lectern(f) for f in range(3)]]),
    "HeatPumpTile": (6, 7, [[pump(f) for f in range(8)]]),
    "PowerPylonTile": (3, 9, [[pylon(f) for f in range(6)]]),
    "GreatFanTile": (8, 8, [[fan(f) for f in range(8)]]),
    "PartsConveyorTile": (7, 4, [[conveyor(f) for f in range(8)]]),
}


def main(things):
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    if a.preview:
        items = []
        for name, (_, _, kinds) in things.items():
            if not a.only or name in a.only.split(","):
                for col in kinds:
                    items += [f.image() for f in (col if a.only else col[:1] + col[len(col) // 2:len(col) // 2 + 1])]
        paper(items, a.preview, 3)
        return
    for name, (w, h, kinds) in things.items():
        export(tiled(kinds, w, h), OUT + name + ".png")
        if any(art.lit for col in kinds for art in col):
            export(tiled(kinds, w, h, lit=True), OUT + name + "_Glow.png")


if __name__ == "__main__":
    main(THINGS)
