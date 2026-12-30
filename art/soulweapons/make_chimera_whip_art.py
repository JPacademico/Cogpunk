"""The Chimera Whip (D4), 0.96.0 (user: "add a new hardmode whip weapon crafted using the tar whip the jadey whip and the cactus whip and souls of insight"). Run from the repo root:

    python -P art/soulweapons/make_chimera_whip_art.py [--preview FILE]

Three cords, the tar's, the jade's and the cactus's, braided on Jadey's red grip with an eye of the Lethal Learning Mechanism in its pommel. Half way out the braid comes apart into three tails, each with
the tip of the whip it was: a tyrant's fang, a rope dart, a spined bud. The lash that is swung is art/whips/make_lashes_art.py's since 0.97.0.

Outputs, Content/SoulWeapons/:
    ChimeraWhip.png, ChimeraWhip_Glow.png           the item, and its eyes alone
    ChimeraMark.png                                 the tag's icon
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..")
for _p in ("templates", "bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(ART, _p))
from pixkit import export, preview  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
OUT = "Content/SoulWeapons/"
TAR = [R["steel"][0], R["leather"][0], R["leather"][1], R["steel"][3], R["steel"][5], R["steel"][7]]      # wet: its gloss is cold
JADE, CACTUS, GILT, RED, IVORY, PINK = R["ghost"], R["cactus"], R["gilt"], R["crimson"], R["ivory"], R["bloom"]
CORDS = (TAR, JADE, CACTUS)

EYE = (GILT[8], (255, 255, 255), (163, 48, 26))


class Art:
    def __init__(self, w, h):
        self.w, self.h, self.px = w, h, {}

    def put(self, x, y, c, glow=False):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(int(x), int(y))] = (tuple(c[:3]), glow)

    def rows(self, rows, key, x0=0, y0=0):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in key:
                    c, glow = key[ch] if isinstance(key[ch][0], tuple) else (key[ch], False)
                    self.put(x0 + x, y0 + y, c, glow)

    def image(self, only_glow=False):
        im = Image.new("RGBA", (self.w, self.h))
        for (x, y), (c, glow) in self.px.items():
            if glow or not only_glow:
                im.putpixel((x, y), c + (255,))
        return im


def spline(pts, n):
    p = [pts[0]] + list(pts) + [pts[-1]]
    out, seg = [], len(pts) - 1
    for i in range(n + 1):
        t = i / n * seg
        k = min(seg - 1, int(t))
        t -= k
        a, b, c, d = p[k:k + 4]
        out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out


def braid(art, line, thick=1.35, swing=1.75, period=9.0, start=0.0):
    """The three cords plaited along a line: each swings from side to side a third of a turn after the one before, and is over the others while it crosses. One light, from the top left."""
    along = [0.0]
    for a, b in zip(line, line[1:]):
        along.append(along[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    reach, got = thick + swing + 1, {}
    for y in range(art.h):
        for x in range(art.w):
            best = None
            for sx, sy in ((0.3, 0.3), (0.7, 0.3), (0.3, 0.7), (0.7, 0.7)):
                px, py = x + sx, y + sy
                for k, (a, b) in enumerate(zip(line, line[1:])):
                    ex, ey = b[0] - a[0], b[1] - a[1]
                    ln = math.hypot(ex, ey) or 1e-6
                    u = max(0.0, min(1.0, ((px - a[0]) * ex + (py - a[1]) * ey) / (ln * ln)))
                    dx, dy = px - a[0] - ex * u, py - a[1] - ey * u
                    if dx * dx + dy * dy > reach * reach:
                        continue
                    side, s = (-ey * dx + ex * dy) / ln, start + along[k] + ln * u
                    for c in range(3):
                        phase = math.tau * (s / period + c / 3)
                        off = side - swing * math.sin(phase)
                        if abs(off) > thick:
                            continue
                        z = math.cos(phase * 2 if swing == 0 else phase) + 0.3 * math.sqrt(1 - (off / thick) ** 2)
                        nx, ny = -ey / ln * off / thick, ex / ln * off / thick
                        light = 0.52 - 0.40 * (nx * 0.6 + ny * 0.8) + 0.16 * math.cos(phase)
                        edge = abs(off) > thick - 0.55
                        if best is None or z > best[0]:
                            best = (z, c, light, edge, s)
            if best:
                got[(x, y)] = best
    for (x, y), (z, c, light, edge, s) in got.items():
        ramp = CORDS[c]
        open_ = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) not in got]
        level = 1 + light * (len(ramp) - 2)
        if open_:
            level = 1 if all(o in ((-1, 0), (0, -1)) for o in open_) else 0
        elif edge:
            level = 1
        art.put(x, y, ramp[max(0, min(len(ramp) - 1, int(round(level))))])
    return got


# ---- small parts, by hand ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
KEY = {"g": GILT[0], "h": GILT[2], "G": GILT[4], "H": GILT[6], "K": GILT[8], "r": RED[0], "s": RED[1], "R": RED[2], "S": RED[3], "T": RED[4], "e": (EYE[0], True), "w": (EYE[1], True), "p": EYE[2],
       "0": TAR[0], "1": TAR[1], "2": TAR[2], "3": TAR[3], "4": TAR[4], "5": TAR[5], "i": IVORY[1], "I": IVORY[3], "J": IVORY[5], "j": JADE[0], "k": JADE[1], "a": JADE[2], "b": JADE[3], "c": JADE[4], "d": JADE[5],
       "m": CACTUS[0], "n": CACTUS[1], "o": CACTUS[2], "q": CACTUS[3], "u": CACTUS[4], "x": PINK[1], "y": PINK[3], "z": PINK[5]}
GRIP = ("..gggggg..",
        ".gGHHGhg..",
        "gGHgggGhg.",
        "gHgeewgGg.",
        "gHgepegGg.",
        "gGgweeghg.",
        "ghGgggGhg.",
        ".ghGGGhg..",
        "..rSTSr...",
        "..sRSRr...",
        "..rSTSr...",
        "..sRSRr...",
        "..rSTSr...",
        "..sRSRr...",
        "..rSTSr...",
        ".gGHKHGg..",
        "..ghGhg...",
        "...ggg....")
COLLAR = ("..gggggg..",
          ".gGHKHGhg.",
          "gGgeewgGhg",
          "gHgepegGhg",
          "gGgweeghhg",
          ".ghGGGhhg.",
          "..gggggg..")
TAR_TIP = ("..00000...",
           ".0145210..",
           ".0124110..",
           "..iIJi....",
           "..iIJi....",
           "...iJIi...",
           "...iJIi...",
           "....iJi...",
           "....iIi...",
           ".....i....")
JADE_TIP = ("...sRr....",
            "..gGHGg...",
            ".jbcaakj..",
            ".jcdbakj..",
            "..jdbaj...",
            "..jcbaj...",
            "..jcbkj...",
            "...jbj....",
            "...jbj....",
            "....j.....")
CACTUS_TIP = ("...mnm..I.",
              "J.mqonmI..",
              ".IqquonmJ.",
              "ImquqonnmI",
              ".mqqononm.",
              "JmqonnnmI.",
              ".IxyzyxmJ.",
              "J.xzyzx.I.",
              "...xyx....",
              "..........")


def stamp(art, rows, at, angle, pivot):
    """A small part turned about `pivot` (its own px) and laid with it at `at`; at 0 it hangs down as in the sheet, and `angle` turns it clockwise. The commonest pixel of four takes each place."""
    c, s = math.cos(angle), math.sin(angle)
    for y in range(art.h):
        for x in range(art.w):
            votes = {}
            for sx, sy in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)):
                dx, dy = x + sx - at[0], y + sy - at[1]
                q = (math.floor(pivot[0] + dx * c + dy * s), math.floor(pivot[1] - dx * s + dy * c))
                if 0 <= q[1] < len(rows) and 0 <= q[0] < len(rows[q[1]]) and rows[q[1]][q[0]] in KEY:
                    ch = rows[q[1]][q[0]]
                    votes[ch] = votes.get(ch, 0) + 1
            if votes and sum(votes.values()) >= 2:
                ch = max(votes, key=votes.get)
                colour, glow = KEY[ch] if isinstance(KEY[ch][0], tuple) else (KEY[ch], False)
                art.put(x, y, colour, glow)


def item():
    """The grip at the bottom left, the braid up and over from it, and the three tails out of it, each to its own tip."""
    a = Art(33, 34)
    tails = ((CACTUS, [(16.5, 6.5), (21.0, 10.0), (23.0, 15.0), (21.5, 19.5)], CACTUS_TIP, 0.35), (JADE, [(17.0, 6.0), (22.0, 7.8), (26.0, 11.5), (27.3, 14.0)], JADE_TIP, -0.30),
             (TAR, [(16.5, 5.5), (21.0, 4.0), (24.5, 4.5), (26.0, 5.5)], TAR_TIP, -1.05))
    for cord, line, tip, angle in tails:
        got = set()
        for x, y in spline(line, 60):
            got |= {(int(x), int(y)), (int(x), int(y) + 1)}
        for x, y in got:
            a.put(x, y, cord[0] if (x, y + 1) not in got else cord[2])
        stamp(a, tip, line[-1], angle, (4.7, 1.0))
    braid(a, spline([(10.5, 22.0), (8.0, 16.5), (8.2, 10.5), (12.0, 6.2), (17.5, 6.0)], 80), period=8.0)
    stamp(a, COLLAR, (17.0, 6.0), -1.45, (4.7, 3.5))
    stamp(a, GRIP, (10.3, 21.0), math.radians(214), (4.6, 0.6 + 16.0))
    return a


def mark():
    """The tag: the three cords through an open eye."""
    a = Art(16, 16)
    for y in range(16):
        for x in range(16):
            edge = x in (0, 15) or y in (0, 15)
            corner = (x in (0, 15)) and (y in (0, 15))
            if not corner:
                a.put(x, y, GILT[1] if edge else R["plum"][0] if (x + y) % 7 else R["plum"][1])
    braid(a, [(1.0, 14.0), (15.0, 2.0)], swing=2.3, thick=1.6)
    a.rows(("..gggg..", ".gHKKHg.", "gHeewwHg", "gHepppHg", ".gHKKHg.", "..gggg.."), {**KEY, "H": GILT[6]}, 4, 5)
    return a


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--preview")
    args = p.parse_args()
    icon, tag = item(), mark()
    files = {"ChimeraWhip": icon.image(), "ChimeraWhip_Glow": icon.image(True), "ChimeraMark": tag.image()}
    for name, im in files.items():
        export(im, OUT + name + ".png")
    if args.preview:
        preview([files["ChimeraWhip"], files["ChimeraMark"]], args.preview, scale=8)


if __name__ == "__main__":
    main()
