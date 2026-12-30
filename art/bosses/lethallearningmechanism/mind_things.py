"""The Lethal Learning Mechanism's small things (0.87.0): the typewriter keys he writes his sentences with, the neurons of his net, the signs his pupil turns into, the current on his
wire gates, the Soul of Insight, the Mechanical Brain that calls him, his head on the map, his debris. In art px."""
import math

from mind_eye import COLOURS, INK
from mind_model import CORTEX, EMPEROR, GILT, STEEL, WOUND, noise, rolling

# --- the pupil's signs: dark shapes on the glowing field -------------------------------------------
SIGNS = {
    "Swap": ("....#............", "...##............", "..###............", ".################", "..###............", "...##........#...", "....#........##..", ".............###.",
             "################.", ".............###.", ".............##..", ".............#..."),
    "Flip": (".....#.....###...", "....###....###...", "...#####...###...", "..#######..###...", "....###....###...", "....###....###...", "....###....###...", "....###....###...",
             "....###..#######.", "....###...#####..", "....###....###...", "....###.....#...."),
    "Which": ("....######....", "...########...", "..###....###..", "..##.....###..", ".........###..", "........###...", "......####....", "......###.....", "......##......", "..............",
              "......###.....", "......###....."),
    "Dots1": ("..............", "..............", "..............", "..............", "###...........", "###...........", "###...........", "..............", "..............", ".............."),
    "Dots2": ("..............", "..............", "..............", "..............", "###...###.....", "###...###.....", "###...###.....", "..............", "..............", ".............."),
    "Dots3": ("..............", "..............", "..............", "..............", "###...###..###", "###...###..###", "###...###..###", "..............", "..............", ".............."),
    "Frown": ("..............###", "............####.", "..###......###...", "..###.....###....", "..###.....##.....", "..........##.....", "..........##.....", "..###.....##.....", "..###.....###....",
              "..###......###...", "............####.", "..............###"),
    "Spiral": (".....######....", "...##########..", "..###......###.", ".###...###..###", ".##..#######.##", ".##.###..###.##", ".##.##...###.##", ".##.###.###..##", ".###.#####..###", "..###......###.",
               "...##########..", ".....######...."),
}
SIGN_NAMES = list(SIGNS)


def sign(name):
    rows = SIGNS[name]
    h, w = len(rows), max(len(r) for r in rows)
    return {(x - w // 2, y - h // 2): INK for y, r in enumerate(rows) for x, ch in enumerate(r) if ch == "#"}


# --- the keys -------------------------------------------------------------------------------------
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"), "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."), "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."), "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"), "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."), "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"), "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."), "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"), "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"), "N": ("#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"), "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."), "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"), "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."), "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."), "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."), "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"), "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."), "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
}
KEY = 13


def key(ch, hot):
    """A typewriter key, 13 x 13: a brass ring round a dark face, the letter burning on it. hot 0 (just typed), 1 (falling)."""
    out, m = {}, KEY / 2
    for y in range(KEY):
        for x in range(KEY):
            dx, dy = x + 0.5 - m, y + 0.5 - m
            d = max(abs(dx), abs(dy), (abs(dx) + abs(dy)) * 0.72)
            if d > m:
                continue
            lit = -(dx * 0.5 + dy * 0.85) / m
            if d > m - 1.0:
                out[(x, y)] = GILT[0]
            elif d > m - 2.1:
                out[(x, y)] = GILT[max(1, min(9, int(round(5.0 + 4.0 * lit))))]
            else:
                out[(x, y)] = EMPEROR[1 if d > m - 2.9 and lit > 0 else 2]
    ramp = COLOURS["Orange"]
    for j, r in enumerate(FONT[ch]):
        for i, q in enumerate(r):
            if q == "#":
                out[(4 + i, 3 + j)] = ramp[4 if hot else 3] if j < 4 else ramp[3 if hot else 2]
    return out


# --- the neurons ----------------------------------------------------------------------------------
NODE = 15


def node(k):
    """0..3: asleep, charging, charged, firing."""
    out, m = {}, NODE / 2
    ramp = COLOURS["Cyan"]
    core = (1.8, 2.6, 3.4, 4.4)[k]
    for y in range(NODE):
        for x in range(NODE):
            dx, dy = x + 0.5 - m, y + 0.5 - m
            d = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            lit = -(dx * 0.5 + dy * 0.85) / m
            if d <= core:
                out[(x, y)] = ramp[4 if d < core * 0.45 else 3 if d < core * 0.8 else 2] if k else ramp[1]
            elif d <= 5.2:
                out[(x, y)] = EMPEROR[max(1, min(9, int(round(4.6 + 3.8 * lit))))] if d > 3.6 or k < 1 else EMPEROR[0]
            elif d <= 6.2:
                out[(x, y)] = EMPEROR[0]
            elif d <= 7.4 and abs(math.sin(a * 2)) > 0.90:
                out[(x, y)] = GILT[6 if lit > 0 else 3]
    return out


# --- the current on a gate --------------------------------------------------------------------------
def current(k):
    """A piece of blue lightning round an upright cable, 14 x 16, of 4: light to add."""
    ramp, out = COLOURS["Blue"], {}
    for strand in range(2):
        for y in range(16):
            a = math.tau * (y / 16.0) + strand * math.pi + k * math.pi / 2
            x = 6.5 + 5.2 * math.sin(a) + (rolling(y / 2.0, k * 3 + strand, 9) - 0.5) * 2.4
            if math.cos(a) < -0.35:
                continue
            out[(int(x), y)] = ramp[4]
            for q in ((int(x) - 1, y), (int(x) + 1, y)):
                out.setdefault(q, ramp[2])
    return out


# --- the soul -------------------------------------------------------------------------------------
SOUL = [(105, 61, 16), (182, 104, 10), (208, 134, 13), (250, 187, 45), (255, 228, 85), (255, 250, 222)]


def soul(k):
    """The Soul of Insight, 11 x 14, of 4: an eye of light that opens and turns, as vanilla's souls swirl."""
    out, cx, cy = {}, 5.5, 6.5
    turn = k * math.pi / 4
    for y in range(14):
        for x in range(11):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d, a = math.hypot(dx, dy), math.atan2(dy, dx)
            if d <= 1.6:
                out[(x, y)] = SOUL[5]
                continue
            if d > 5.6:
                continue
            arm = math.cos(2 * (a - turn) + d * 0.62)                   # two arms round it
            i = 5 if arm > 0.93 and d > 2.4 else 4 if arm > 0.62 else 3 if arm > 0.15 else 2 if arm > -0.35 else 1 if d < 5.0 else None
            if 1.6 < d <= 2.5:
                i = 0 if arm < 0.4 else 2
            if i is not None and not (d > 4.7 and arm < 0.05):
                out[(x, y)] = SOUL[i]
    return out


# --- pictures from the brain itself ------------------------------------------------------------------
def shrink(cells, k, w, h, at=(0.0, 0.0), keep=()):
    """A picture made k times smaller, the commonest colour of each cell; `keep`: colours that win when a quarter of a cell has them."""
    from collections import Counter
    out = {}
    for y in range(h):
        for x in range(w):
            votes = Counter()
            for j in range(int(math.floor((y - h / 2) * k + at[1])), int(math.floor((y + 1 - h / 2) * k + at[1]))):
                for i in range(int(math.floor((x - w / 2) * k + at[0])), int(math.floor((x + 1 - w / 2) * k + at[0]))):
                    votes[cells.get((i, j))] += 1
            if not votes:
                continue
            best, n = votes.most_common(1)[0]
            for c in keep:
                if votes[c] * 4 >= sum(votes.values()):
                    best = c
            if best is not None:
                out[(x, y)] = best
    return out


BRAIN = (                                                       # the Mechanical Brain, 21 x 15, with vanilla's wind-up key in its side
    "....00000000.........",
    "..007650076500.......",
    ".076654066554300.....",
    ".0654406544443300.kk.",
    "076555eeeee44333.k..k",
    "06544eRRHRRe43330K..g",
    "0554eRRrirRRe343GK..g",
    "0444eRRrirRRe343GK..g",
    "03444eRRrRRe33330k..g",
    ".04434eeeee43330.k..g",
    ".003333m33m33300..gg.",
    "...000mm00mm00.......",
    "....n..n..n..n.......",
    "...n..nn...n..n......",
    "...n...n..n...n......",
)


def brain_item():
    key_ = {"e": EMPEROR[5], "R": (216, 30, 62), "r": (151, 14, 21), "H": (255, 214, 214), "i": INK, "k": GILT[8], "K": GILT[6], "g": GILT[5], "G": GILT[3], "m": EMPEROR[4], "n": EMPEROR[6]}
    out = {}
    for y, r in enumerate(BRAIN):
        for x, ch in enumerate(r):
            if ch != ".":
                out[(x, y)] = key_[ch] if ch in key_ else CORTEX[int(ch)]
    return out


HEAD = (                                                        # his head on the map and in his bar, 17 x 15
    "e...0000000000..e",
    ".ee07665076650ee.",
    ".e0766540665440e.",
    "..07654406544330.",
    ".0765eeeeeee4330.",
    ".075eRRRRRRRe330.",
    "076eRRRHHRRRRe330",
    "065eRRRHiRRRRe330",
    "055eRRRiirRRRe320",
    ".054eRRRRRRRe320.",
    ".0444eeeeeee3320.",
    "..04433333333200.",
    "...003m3mm3m300..",
    ".....n.nn.n......",
    "....n..n..n......",
)


def head():
    key_ = {"e": EMPEROR[5], "R": (216, 30, 62), "r": (151, 14, 21), "H": (255, 214, 214), "i": INK, "m": EMPEROR[4], "n": EMPEROR[6]}
    return {(x, y): key_[ch] if ch in key_ else CORTEX[int(ch)] for y, r in enumerate(HEAD) for x, ch in enumerate(r) if ch != "."}


if __name__ == "__main__":
    import sys
    from PIL import Image
    w, h, z = 250, 120, 6
    im = Image.new("RGB", (w, h), (58, 60, 78))
    def put(cells, x0, y0, clear=()):
        for (x, y), c in cells.items():
            if 0 <= x + x0 < w and 0 <= y + y0 < h:
                im.putpixel((x + x0, y + y0), c)
    for k, ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        put(key(ch, k % 2), 2 + (k % 17) * 14, 2 + (k // 17) * 15)
    for k in range(4):
        put(node(k), 2 + k * 17, 34)
        put(current(k), 74 + k * 16, 34)
        put(soul(k), 142 + k * 13, 34)
    put(brain_item(), 200, 34); put(head(), 226, 34)
    for k, n in enumerate(SIGN_NAMES):
        for y in range(20):
            for x in range(24):
                im.putpixel((2 + k * 26 + x, 56 + y), COLOURS["Violet" if k == 0 else "Blue" if k in (1, 6) else "Green" if k == 2 else "Amber"][2])
        put(sign(n), 14 + k * 26, 66)
    im.resize((w * z, h * z), Image.NEAREST).save(sys.argv[1])
