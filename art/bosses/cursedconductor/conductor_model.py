"""The Cursed Conductor's body (0.81.0, user: "now redesign/improve cursed conductor sprites and animations so it cooler and smoother"): what one pose of him looks
like. `conductor_moves.py` moves him, `make_conductor_art.py` writes his sheets.

What the user settled before, kept: a robot train conductor (2026-11-04), big and menacing (11-05), on a turbine that pumps smoke (11-05b), his torso to the screen
(11-06), at rest the lantern held up before his chest by the arm across his body and the whistle low at his other side, and no arm in the lantern's attack (11-09).

What is new: a greatcoat over broad shoulders, dark, lined with crimson, that the turbine's wash keeps in motion; a face of steel in the shadow of his cap, eyes that
burn there, a walrus moustache, and for a jaw a locomotive's cowcatcher with ghost fire behind its slats; two exhaust stacks behind his shoulders with lids that clap;
a jet of a turbine; a big railway lantern with a soul in it.

What must read (his face, his cap, his hands, the lantern, the turbine) is a map typed by hand, moved by whole pixels and leant by shifting its rows, never turned; his
sleeves and his coat are shaped in code. Planes, back to front: Tail (the coat's back, behind the turbine), Stack (the stacks, his collar's back), Hem (the turbine and
the coat's skirt), Body (torso, head, cap), Near (arms, whistle, lantern). Hem and Tail run on a clock of their own under everything he does above the belt.
His head is before his shoulders (0.81.1, user: "the face should be in front of the shoulder in perspective"): on the Near plane an epaulette and a sleeve leave out
what his head covers (`tuck`); before his face there is only what his hand takes there, with its forearm (`AT_FACE`), and the lantern he holds out.
Everything at 1x (art px), facing left, y down, the origin under the turbine's bell.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
from partkit import bend  # noqa: E402
from relief import Plane, Relief, darker, know, noise, paint, smooth  # noqa: E402
from rig import RAMP  # noqa: E402

R = {n: [tuple(c[:3]) for c in RAMP[n]] for n in ("steel", "gilt", "ivory", "ghost", "denim", "crimson", "leather", "copper", "wolf")}
ST, GI, IV, GH, DE, CR, LE, CO = (R[n] for n in ("steel", "gilt", "ivory", "ghost", "denim", "crimson", "leather", "copper"))
WHITE = (255, 255, 255)
know(*R.values())
CLOTH = [DE[0], DE[1], DE[2], DE[3], DE[4], DE[5]]

KEY = {str(k): c for k, c in enumerate(ST)}
KEY.update({c: GI[k] for k, c in enumerate("ABCDEFGHIJ")})
KEY.update({c: IV[k] for k, c in enumerate("pqrstu")})
KEY.update({c: DE[k] for k, c in enumerate("abcdef")})
KEY.update({c: CR[k] for k, c in enumerate("klmno")})
KEY.update({"i": LE[0], "j": LE[1], "h": LE[2]})
KEY.update({"v": GH[1], "w": GH[2], "x": GH[3], "y": GH[4], "z": GH[5], "*": WHITE})
LAMPS = set("wxyz*")                                               # letters that give light

BELT = -36                                                        # the belt's row: above it he moves, below it the coat and the turbine have their own time
SINK = 4                                                          # everything above the belt is drawn as if it stood at BELT, then set down this much
WAIST = BELT + SINK                                               # where the belt is
SHOULDER = -56
NEAR, FAR = -1, 1                                                 # his right arm (our left: the whistle), his left (the lantern)


# ---- maps ---------------------------------------------------------------------------------------------------------------------------------------------

def check(rows):
    w = max(len(r) for r in rows)
    bad = [k for k, r in enumerate(rows) if len(r) != w]
    if bad:
        raise ValueError("rows %s are not %d wide" % (bad, w))
    return rows


def stamp(pl, rows, x0, y0, lean=None, dark=0, flip=False, only=None):
    """A typed map with its top left corner at (x0, y0); `lean(y)`: px its row at y is moved sideways."""
    n = len(rows[0])
    for dy, row in enumerate(rows):
        y = y0 + dy
        off = lean(y) if lean else 0
        for dx, ch in enumerate(row):
            c = KEY.get(ch)
            if c is None:
                continue
            x = x0 + (n - 1 - dx if flip else dx) + off
            if only and not only(x, y):
                continue
            glow = ch in LAMPS
            pl.put(x, y, c if glow or not dark else down(c, dark), glow)


def down(c, n):
    for r in R.values():
        if c in r:
            return r[max(0, min(len(r) - 1, r.index(c) - n))]
    return c


def leaner(px, top, foot):
    """Rows between `foot` (not moved) and `top` (moved `px`), by whole px."""
    span = float(foot - top)
    return lambda y: int(round(px * max(0.0, min(1.3, (foot - y) / span))))


FACE = check([                                                     # brow, slanted eyes, nose, moustache; the cowcatcher is drawn (`grille`)
    "...00000000000000....",
    "..0011222211122330...",
    "..0100123321011344C0.",
    ".0y000124420000y3550.",
    ".0xz*0003300z*zx0460C",
    ".00xy*z0420z*yx004540",
    ".0200wx0540xw00035430",
    "..0320034543003456420",
    "..0453345665445675310",
    "..tuuttssrsttuuts4320",
    ".tuuuuuttstuuuuuts220",
    "tuutuuutsrstuuutusr10",
    "stssttrsqqqrsstttsrq0",
    "qrqqsrqq000pqrrsrqq0.",
    ".pp0pq0.....0pqpp0...",
])
FACE_AT = (-12, -72)                                              # its corner, his head level
CAP = check([
    ".........aaaaaaaaaaaa......",
    "......aaabcccccccbbbaaa....",
    "....aabcddeeeeddddccbbbaa..",
    "...abcdeeffeeeedddccccbbba.",
    "..abcdeeGeeHIHeeGdcccccbba.",
    "..abcdFHIHIJ*JIHIHGcccbbba.",
    "..abccdFGHHIJIHHGFcccbbba..",
    "...abccdddGHIHGddcccbbba...",
    "...aabccccdFGFdcccbbbbaa...",
    "....BEGHIIJJIIHHGGFFEDCB...",
    "....ABDEFFGGFFFEEDDDCCBA...",
    ".000000000000000000000000..",
    "0456788765432100000000000..",
    "01234566543210000..........",
    ".0001222100000.............",
    "....00000..................",
])
CAP_AT = (-16, -85)

def both(rows):
    """A map from its left half, the middle column last."""
    return check([r + r[-2::-1] for r in check(rows)])


FACE_FRONT = both([                                                # he looks at you: the middle of a turn, the same from both sides
    "....0000000",
    "..001122221",
    ".0C01233211",
    ".0530y00124",
    "C0640xz*000",
    "0C5400xy*z0",
    ".0453000wx0",
    "..024530034",
    "..013456654",
    "..0tuutsrrs",
    ".tuuuuuutst",
    "tuuutuuutss",
    "stsstttrsqq",
    "qrqqssrrq00",
    ".pp0qpq0...",
])
CAP_FRONT = both([
    "........aaaaa",
    ".....aaabcccc",
    "...aabccddeee",
    "..abcdeeffeee",
    ".abcdeGeeeHHI",
    ".abcdFHIHHIJ*",
    ".abccdFGGHHIJ",
    "..abccccddGHI",
    "..aabbcccccFG",
    "...BEGHIIJJJI",
    "...ABDEFFGGGG",
    "..00000000000",
    ".045678888765",
    ".012345666543",
    "..00122222110",
    "....000000000",
])

LANTERN = check([                                                # the globe is drawn (`flame`)
    "....0GHG0....",
    "...0H000F0...",
    "...0G0.0E0...",
    "..000EGE000..",
    "...0EHIHFD0..",
    "..0DGIJIHFEC0",
    ".0CEFHHGGFEDB",
    ".000000000000",
    ".0G.........C",
    ".0G.........C",
    ".0F.........C",
    ".0F.........B",
    ".0F.........B",
    ".0E.........B",
    ".000000000000",
    ".0DFHIIHGFEDB",
    "..0ACDEEDCBA.",
])
GLOBE = (3, 8, 11, 14)                                            # the glass in it: columns and rows
GRIP = (6, 1)                                                     # where a hand holds its bail

FIST = check([                                                    # knuckles to us, holding something that hangs from it
    ".00000.",
    "0466530",
    "0675640",
    "0563540",
    "0342430",
    ".01230.",
])
FIST_DOWN = check([                                               # at the end of a hanging arm, round the whistle
    ".0000..",
    "046530.",
    "0575420",
    "0463530",
    "0352420",
    ".00000.",
])
WHISTLE = check([
    "000000...",
    "GIJH0EFE0",
    "DFGFEH0F0",
    "0000DFEC0",
    "...0ABA0.",
])
POINT = check([                                                    # the finger that sends the train
    "......0000000.",
    "00000005676540",
    "07765466765430",
    "05543435654320",
    "00000003543200",
    "......02432000",
    "......0000000.",
])
VISOR = check([                                                    # fingers over a rim, the thumb under it
    ".000000.",
    "06655430",
    "05765540",
    "04654430",
    "00343200",
    "..00000.",
])
DANGLE = check([                                                   # the whistle on its chain, from a hand that holds something else
    ".0H.",
    ".0F.",
    "0GIE",
    "0HFD",
    "0GEC",
    "0FD0",
    ".00.",
])


def turned(rows, angle, pivot):
    """A map turned about a point of its own: brought to pixels again (the colour most of a pixel gets, never a mix), its line drawn anew."""
    ca, sa = math.cos(-angle), math.sin(-angle)
    w, h = len(rows[0]), len(rows)
    ink = {(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch in "0a" and any(
        not (0 <= x + i < w and 0 <= y + j < h) or rows[y + j][x + i] == "." for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    reach = int(math.hypot(w, h)) + 2
    out = {}
    for y in range(-reach, reach):
        for x in range(-reach, reach):
            votes = {}
            for i in (0.125, 0.375, 0.625, 0.875):
                for j in (0.125, 0.375, 0.625, 0.875):
                    dx, dy = x + i, y + j
                    u, v = math.floor(dx * ca - dy * sa + pivot[0] + 0.5), math.floor(dx * sa + dy * ca + pivot[1] + 0.5)
                    ch = rows[v][u] if 0 <= u < w and 0 <= v < h and (u, v) not in ink else "."
                    votes[ch] = votes.get(ch, 0) + 1
            ch = max(votes, key=votes.get)
            if ch != "." and ch in KEY:
                out[(x, y)] = ch
    return out


def lay_turned(pl, rows, at, angle, pivot, ink=None):
    got = turned(rows, angle, pivot)
    for (x, y) in got:
        for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if q not in got:
                pl.put(at[0] + q[0], at[1] + q[1], ink or ST[0])
    for (x, y), ch in got.items():
        pl.put(at[0] + x, at[1] + y, KEY[ch], ch in LAMPS)


def grille(pl, x0, y0, opened, heat, beat, lean, dark=0):
    """The cowcatcher he has for a jaw: a wedge of gilt slats, ghost fire behind them. `opened`: px it hangs open; `heat` 0-1: how bright the fire is."""
    wide = (6, 6, 6, 5, 5, 4, 3, 2, 1, 0)
    mid = x0 + 10
    for k in range(opened):                                        # the throat, between the moustache and the wedge
        for x in range(mid - 5, mid + 6):
            y = y0 + k
            hot = 3 + int(round(2 * heat)) - (abs(x - mid) > 3) - (k == 0)
            pl.put(x + lean(y), y, GH[max(1, min(5, hot))], True)
        for x in (mid - 6, mid + 6):
            pl.put(x + lean(y0 + k), y0 + k, ST[0])
        if k < 2 and opened > 2:                                    # teeth, short ones
            for x in range(mid - 4, mid + 5, 2):
                pl.put(x + lean(y0 + k), y0 + k, ST[(7, 5)[k] - (x > mid)])
    for k, w in enumerate(wide):
        y = y0 + opened + k
        for x in range(mid - w, mid + w + 1):
            edge = abs(x - mid) == w or k == 0
            if edge:
                t = 7 - (x - mid + 6) // 3 - (k > 5)
                c, glow = GI[max(2, min(8, t + (1 if k == 0 else 0)))], False
            elif (x - mid) % 2 == 0:
                c, glow = GI[max(2, 7 - (x - mid + 6) // 3 - k // 4)], False
            else:
                hot = 2.4 + 2.2 * heat - 0.30 * k + (0.6 if (x * 3 + k + beat // 4) % 5 < 2 else 0.0)
                c, glow = GH[max(1, min(5, int(round(hot))))], True
            pl.put(x + lean(y), y, c if glow or not dark else down(c, dark), glow)
        for x in (mid - w - 1, mid + w + 1):
            pl.put(x + lean(y), y, ST[0])
    y = y0 + opened + len(wide)
    pl.put(mid + lean(y), y, ST[0])


# ---- cloth --------------------------------------------------------------------------------------------------------------------------------------------

def sleeve_skin(folds, cuff):
    """Dark cloth with its creases where the arm bends; the last px a gilt cuff."""
    def skin(s, w, t, v):
        if t > cuff:
            k = (t - cuff) / (1.0 - cuff)
            return (GI, 2.2, 7.8, 0, False) if k < 0.34 or k > 0.62 else (CLOTH, 0.4, 2.6, 0, False)
        a = 0
        for f, d in folds:
            if abs(s - f - 0.35 * w * d) < 0.6:
                a = -1
            elif abs(s - f - 0.35 * w * d - 1.0) < 0.5:
                a = 1
        return CLOTH, 0.7, 4.3, a, False
    return skin


def arm(pl, shoulder, hand, upper, lower, side, below=None, z=(6, 9), dark=0, elbow=None):
    """A sleeve from the shoulder to the wrist; the elbow goes out to `side`, or where it is said to be (an arm that comes towards you). The elbow's place."""
    elbow = elbow or bend(shoulder, hand, upper, lower, side)[0]
    f = Relief(soft=0.5)
    ux, uy = hand[0] - elbow[0], hand[1] - elbow[1]
    ln = math.hypot(ux, uy) or 1.0
    wrist = (hand[0] - ux / ln * 1.6, hand[1] - uy / ln * 1.6)
    f.tube("upper", [(shoulder[0], shoulder[1], 4.4, z[0]), ((shoulder[0] + elbow[0]) / 2, (shoulder[1] + elbow[1]) / 2, 4.1, z[0] + 0.6), (elbow[0], elbow[1], 3.5, z[0] + 1)])
    f.tube("lower", [(elbow[0], elbow[1], 3.5, z[0] + 1), ((elbow[0] + wrist[0]) / 2, (elbow[1] + wrist[1]) / 2, 3.3, (z[0] + z[1]) / 2 + 1), (wrist[0], wrist[1], 3.5, z[1])],
           caps=(True, False))
    a, b = math.dist(shoulder, elbow), math.dist(elbow, wrist)
    paint(pl, f, {"upper": sleeve_skin(((a * 0.62, 1), (a * 0.86, -1)), 9.0), "lower": sleeve_skin(((1.6, -1), (3.6, 1)), 1.0 - 3.6 / max(4.0, b))}, (DE[0], DE[0]),
          below=below, gap=3.2, rim=1, shadow=1)
    return elbow


def skirt(pl, phase, trail, flare, lean, back=False):
    """The coat from the belt down: a flared bell of cloth in folds that run down it (`phase` 0-1), its hem pushed `trail` px behind him and `flare` px out by the
    turbine's wash; open in the middle, crimson where its lining shows. `back`: the longer tails behind the turbine instead."""
    top, foot = WAIST + 1, (-5 if back else -14)
    n = 7 if back else 8
    waist, hem = 8.6, (15.5 if back else 13.2) + flare
    rows = {}
    for y in range(top, foot + 7):
        v = (y + 0.5 - top) / (foot - top)
        half = waist + (hem - waist) * smooth(min(1.0, v)) ** 0.85
        shift = trail * v ** 1.7 + lean(y)
        swing = 1.5 * v * v * math.sin(math.tau * (phase - 0.42 * v))
        rows[y] = (v, half, shift + swing)
    for y, (v, half, mid) in rows.items():
        for x in range(math.floor(mid - half) - 2, math.ceil(mid + half) + 3):
            u = (x + 0.5 - mid) / half
            if abs(u) >= 1.0:
                continue
            a = math.asin(u)                                        # round him: -90 degrees his right side, 0 his front
            turn = n * a - math.tau * (phase - 0.55 * v) + (1.1 if back else 0.0)
            depth = math.cos(turn) * min(1.0, v * 1.5)
            piece = math.floor(a * 4.2 + 40)
            torn = 1.9 * noise(piece, 3 if back else 7, 11) + (2.6 if noise(piece, 5, 23 + back) > 0.72 else 0.0)
            low = foot + 1.7 * math.cos(a) + 1.0 * depth - torn + (3.4 * abs(u) ** 1.5 if back else 0.0)
            if y + 0.5 > low:
                continue
            slit = 0.0 if back else max(0.0, (v - 0.10)) * 0.34 + 0.05 * math.sin(turn)
            if not back and abs(a - 0.10) < slit:                   # the coat stands open: its lining, then nothing (the turbine)
                if abs(a - 0.10) > slit - 0.12 - 0.05 * v and y + 1.5 < low:
                    k = 1 + (2 if a > 0.10 else 1) - (1 if v < 0.25 else 0)
                    pl.put(x, y, CR[k])
                continue
            lit = -0.62 * u - 0.55 * math.sin(turn) * min(1.0, 0.35 + v) + 0.15
            tone = 1.75 + 1.25 * lit + 0.35 * depth
            if back:
                tone -= 0.9
            if v > 0.55:                                            # ghost light from the turbine under it
                tone += 0.0
            tone = max(0.0, min(4.0, tone))
            k = math.floor(tone)
            if tone - k > 0.62 or tone - k > 0.40 and (x + y) % 2 == 0:
                k += 1
            edge = y + 1.5 > low
            if edge:
                pl.put(x, y, DE[0])
                continue
            if y + 2.5 > low and not back:                          # the hem's braid, worn away in places
                worn = noise(piece, 9, 31)
                if worn > 0.16:
                    pl.put(x, y, GI[max(2, min(7, 3 + k))])
                    continue
            pl.put(x, y, DE[max(1 if not back else 0, min(5, k))])
    outline(pl, set(q for q in pl.px), DE[0]) if back else None


def outline(pl, body, col):
    for (x, y) in list(body):
        for q in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if q not in body and q not in pl.px:
                pl.put(q[0], q[1], col)


# ---- metal --------------------------------------------------------------------------------------------------------------------------------------------

def drum(pl, cx, half, y, ramp, lo, hi, lean=0, edge=True, add=0):
    """A row of a cylinder: lit left of its middle, a thin light thrown back on its far side."""
    a, b = math.ceil(cx - half), math.floor(cx + half)
    for x in range(a, b + 1):
        u = (x - cx) / half
        k = 1.0 - min(1.0, abs(u + 0.42) / 1.25) ** 1.3
        t = lo + (hi - lo) * k
        i = math.floor(t)
        i += 1 if t - i > 0.62 or t - i > 0.38 and (x + y) % 2 == 0 else 0
        if u > 0.80:
            i += 1
        pl.put(x + lean, y, ramp[max(0, min(len(ramp) - 1, i + add))])
    if edge:
        pl.put(a - 1 + lean, y, ST[0])
        pl.put(b + 1 + lean, y, ST[0])


def turbine(pl, lean, glow=1.0, beat=0):
    """What carries him: a steel drum in gilt bands with a window on its vanes (drawn over it by the game, on their own clock), a collar of pipes above, a flared
    nozzle under it with the ghost fire in it."""
    cx = 0.0
    prof = [(-23, 7.0, ST, 1, 5), (-22, 7.5, ST, 1, 6), (-21, 8.6, GI, 2, 8), (-20, 8.6, GI, 1, 6), (-19, 8.0, ST, 1, 6), (-18, 8.6, ST, 1, 7), (-17, 9.2, ST, 1, 7), (-16, 9.4, GI, 2, 9),
            (-15, 9.4, GI, 1, 6)] + [(y, 9.4, ST, 1, 7) for y in range(-14, -8)] + [(-8, 9.4, GI, 2, 9), (-7, 9.4, GI, 1, 6), (-6, 8.4, ST, 1, 5), (-5, 8.0, ST, 0, 4), (-4, 8.8, GI, 1, 7),
            (-3, 9.6, GI, 2, 8), (-2, 10.4, GI, 2, 9), (-1, 10.8, GI, 1, 7)]
    for y, half, ramp, lo, hi in prof:
        drum(pl, cx, half, y, ramp, lo, hi, lean(y))
    for x in range(-11, 12):                                       # its lip, and the fire just inside
        pl.put(x + lean(0), 0, ST[0])
    for x in range(-9, 10):
        k = 5 - abs(x) // 3 - (1 if (x + beat) % 4 == 0 else 0)
        pl.put(x + lean(0), 0, GH[max(1, min(5, int(round(k * (0.4 + 0.6 * glow)))))], glow > 0.05)
    l_ = lean(-11)                                                 # the window: left open, the game draws the vanes under it
    for y in range(-13, -9):
        for x in range(-7, 7):
            pl.px.pop((x + l_, y), None)
    for x in (-8, 7):
        for y in range(-13, -9):
            pl.put(x + l_, y, GI[6 if x < 0 else 3])
    for x in (-9, 9):                                              # rivets
        for y in (-13, -10):
            pl.put(x + lean(y), y, ST[7 if x < 0 else 4])
    for x in (-6, -2, 2, 6):                                       # the nozzle's petals
        for y in (-4, -3, -2):
            pl.put(x + (x > 0) * (y + 4) // 2 - (x < 0) * (y + 4) // 2 + lean(y), y, GI[1])


ROTOR = (-7, -13, 14, 4)                                          # the window the game draws the vanes in: x, y, wide, high


def stack(pl, side, lid, top, lean, dark=1):
    """An exhaust stack behind a shoulder, leaning out; its lid stands `lid` px open (0 shut)."""
    foot = SHOULDER + 4
    for y in range(top, foot + 1):
        f = (foot - y) / float(foot - top)
        cx = side * (12.0 + 7.4 * f) + lean(y)
        r = y - top
        if r in (2, 3):
            drum(pl, cx, 3.4, y, GI, 1, 7, add=-dark)
        elif r in (9, 10):
            drum(pl, cx, 3.0, y, GI, 1, 6, add=-dark)
        elif r < 2:
            drum(pl, cx, 3.0 + (r == 0) * 0.4, y, ST, 0, 3, add=-dark)
        else:
            drum(pl, cx, 2.6, y, ST, 1, 6, add=-dark)
    cx = side * 19.4 + lean(top)
    for x in range(math.ceil(cx - 3), math.floor(cx + 3) + 1):
        pl.put(x, top - 1, ST[0])
    for k, x in enumerate(range(math.ceil(cx - 3), math.floor(cx + 3) + 1)):      # the lid turns on its outer edge
        up = int(round(lid * ((6 - k) if side > 0 else k) / 6.0))
        pl.put(x, top - 1 - up, ST[4 if k < 3 else 2])
        pl.put(x, top - 2 - up, ST[0])


SOULS = (                                                          # the ghost in the globe, eight looks of it: its hood, its eyes, its hem
    ("...33...", "..4553..", ".305403.", ".405504.", ".355553.", ".2.33.2."),
    ("..33....", "..4553..", ".305403.", ".405504.", ".345554.", ".33.2.3."),
    ("..3.....", ".34553..", "3054043.", "4055054.", "3455543.", ".23.32.."),
    ("..33....", ".34553..", "3054043.", "4055054.", ".355553.", ".3.33.2."),
    ("...33...", "..3554..", ".304503.", ".405504.", ".355543.", ".2.23.3."),
    ("....33..", "..35543.", ".3404503", ".4505504", ".3455543", "..23.32."),
    (".....3..", "..35543.", ".3404503", ".4505504", ".355553.", ".2.33.3."),
    ("....33..", "..3554..", ".304503.", ".405504.", ".345553.", ".3.32.2."),
)
WAIL = (                                                           # as the light swells: it cries out
    ("..3453..", ".355553.", "35005004", "45555554", "45500554", "3550055."),
    ("..3543..", ".355553.", "45005003", "45555554", "45500554", ".5500553"),
)


def flame(pl, x0, y0, beat, power, swing=0, dead=False):
    """The soul in the lantern's globe: a small ghost turning in there; its light fills the glass as `power` goes from 0 to 1, and it cries out."""
    a, b, c, d = GLOBE
    rows = WAIL[beat % 2] if power > 0.45 else SOULS[beat % 8]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            px, py = x0 + a + i, y0 + b + j
            if dead:
                pl.put(px, py, ST[2 if i < 2 and j < 3 else 1 if i < 5 else 0])
            elif ch == ".":
                near = abs(i - 3.5) < 3 and j > 0
                k = 1 + (1 if near else 0) + int(round(1.6 * power))
                pl.put(px, py, GH[min(3, k)], True)
            elif ch == "0":
                pl.put(px, py, GH[0])
            else:
                pl.put(px, py, GH[min(5, int(ch) + (1 if power > 0.7 else 0))], True)
    if not dead:                                                    # the glass
        pl.put(x0 + a + 1, y0 + b, WHITE, True)


def lantern(pl, hand, swing, beat, power=0.0, dead=False, below=None):
    """Hanging by its bail from `hand`; `swing`: px its foot is off to one side. The middle of its glass."""
    x0, y0 = hand[0] - GRIP[0], hand[1] - GRIP[1]
    ln = lambda y: int(round(swing * (y - hand[1]) / 14.0))        # noqa: E731
    rows = LANTERN
    body = Plane()
    a, b, c, d = GLOBE
    glass = Plane()
    flame(glass, 0, 0, beat, power, dead=dead)
    for (x, y), col in glass.px.items():
        body.put(x0 + x + ln(y0 + y), y0 + y, col, (x, y) in glass.glow)
    stamp(body, rows, x0, y0, ln)
    for y in range(b, d):                                          # the cage: a bar at each side, clear of its face
        body.put(x0 + a - 1 + ln(y0 + y), y0 + y, GI[6 if y < 11 else 5])
        body.put(x0 + c + ln(y0 + y), y0 + y, GI[3 if y < 12 else 2])
    pl.lay(body)
    return x0 + 6 + ln(y0 + 11), y0 + 11


# ---- the man ------------------------------------------------------------------------------------------------------------------------------------------

def chest(pl, lean, breath, dark=0, press=0.3):
    """The coat's front: broad, drawn in at the belt; a panel between two rows of buttons, gilt piping, a gauge, a watch chain, two tears with the light behind."""
    top = SHOULDER - breath
    half = {}
    for y in range(top, BELT + 1):
        v = (y - top) / float(BELT - top)
        w = 8.0 + 5.4 * smooth(min(1.0, (y - top + 1) / 4.0)) if v < 0.2 else 13.4 - 4.8 * smooth((v - 0.2) / 0.8)
        half[y] = w
    for y, w in half.items():
        v = (y - top) / float(BELT - top)
        o = lean(y)
        for x in range(-math.floor(w), math.floor(w) + 1):
            u = x / w
            bulge = math.exp(-((u + 0.42) / 0.42) ** 2 - ((v - 0.30) / 0.30) ** 2) * 1.1 + math.exp(-((u - 0.38) / 0.36) ** 2 - ((v - 0.30) / 0.26) ** 2) * 0.55
            tone = 1.55 - 0.85 * u + bulge - 0.9 * max(0.0, v - 0.55)
            seam = x + 0.18 * (y - top)
            tone += 0.45 * math.sin(seam * 1.25 + v * 5.0) * max(0.0, v - 0.35)      # drawn together at the belt
            k = math.floor(tone)
            k += 1 if tone - k > 0.62 or tone - k > 0.40 and (x + y) % 2 == 0 else 0
            pl.put(x + o, y, DE[max(1, min(4, k)) if dark == 0 else max(0, min(4, k) - dark)])
        pl.put(-math.floor(w) - 1 + o, y, DE[0])
        pl.put(math.floor(w) + 1 + o, y, DE[0])
    for y in range(top + 2, BELT):                                 # the panel's piping
        v = (y - top) / float(BELT - top)
        o = lean(y)
        for side in (-1, 1):
            x = side * int(round(7.4 - 3.2 * v))
            pl.put(x + o, y, GI[5 if side < 0 else 3])
            if (y - top) % 5 == 4:                                  # buttons
                b = x - side * 2
                for dx, dy, c in ((0, 0, 8), (1, 0, 6), (0, 1, 5), (1, 1, 3)):
                    pl.put(b + dx + o, y + dy, GI[c])
                pl.put(b + o, y + 2, DE[0])
                pl.put(b + 1 + o, y + 2, DE[0])
    # tears with the ghost light behind them
    for x, y, c in ((-9, top + 14, 3), (-8, top + 15, 4), (-8, top + 16, 3), (7, top + 15, 3), (6, top + 16, 2)):
        pl.put(x + lean(y), y, GH[c], True)
    # a pressure gauge on his breast, its needle where the fire has it
    gauge = (".0EGF0.", "0GutsE0", "FuustsD", "GutttrD", "0Dssr10", ".0CCB0.")
    gx, gy = -11 + lean(top + 8), top + 6
    stamp(pl, gauge, gx, gy)
    a = math.radians(205 + 130 * press)
    for r in (1, 2):
        pl.put(gx + 3 + int(round(r * math.cos(a))), gy + 3 + int(round(r * math.sin(a))), CR[3])
    pl.put(gx + 3, gy + 3, ST[0])


def belt(pl, lean):
    o = lean(BELT)
    for x in range(-9, 10):
        pl.put(x + o, BELT - 1, LE[2 if x < -2 else 1])
        pl.put(x + o, BELT, LE[1 if x < 3 else 0])
        pl.put(x + o, BELT + 1, DE[0])
    for x in (-10, 10):
        pl.put(x + o, BELT - 1, DE[0])
        pl.put(x + o, BELT, DE[0])
    buckle = ("0GIH0", "HE0FG", "GD0CE", "0FED0")
    stamp(pl, buckle, -2 + o, BELT - 2)


def epaulette(pl, side, at, sway=0):
    """A gilt board on the shoulder, its fringe hanging over the sleeve."""
    x0 = at[0] - 4
    y0 = at[1]
    board = ("..HIIHG..", ".FHIJIHG.", "0EFGGFFE0") if side < 0 else ("..GHHGF..", ".EGHIHGE.", "0DEFFEDC0")
    stamp(pl, board, x0, y0)
    for k in range(8):
        n = 3 + (k * 5 + (side > 0)) % 2
        for j in range(n):
            pl.put(x0 + k + (1 if side > 0 else 0) + (sway if j > 1 else 0), y0 + 3 + j, GI[(6 if k % 2 == 0 else 3) - (1 if side > 0 else 0) - (j == n - 1)])


def collar(back, front, lean, breath):
    """A standing collar, open under his jaw: its crimson inside behind his head, its points before it."""
    y0 = SHOULDER - breath
    for y in range(y0 - 8, y0 + 2):
        k = y - (y0 - 8)
        o = lean(y)
        a, b = 11 - k // 3, 7 - (k + 1) // 3
        for x in range(b, a + 1):
            for side in (-1, 1):
                c = CR[2 if side < 0 else 1] if x < a - 2 else DE[(3 if side < 0 else 2) if x == a - 1 else 1]
                back.put(side * x + o, y, c)
        for side in (-1, 1):
            back.put(side * (a + 1) + o, y, DE[0])
            back.put(side * a + o, y, GI[6 if side < 0 else 3] if k < 7 else DE[1])
    for side in (-1, 1):
        for x in range(7, 13):
            back.put(side * x + lean(y0 - 9), y0 - 9, DE[0]) if 6 < x < 12 else None


def head(pl, at, tilt, opened, heat, beat, cap=True, cap_off=(0, 0), dark=0, eyes=1.0, front=False):
    """His face at `at` (px from where it is at rest), leant `tilt` px at the crown."""
    x, y = (-10 if front else FACE_AT[0]) + at[0], FACE_AT[1] + at[1]
    ln = leaner(tilt, y - 12, y + 13)
    if not cap:
        crown(pl, x, y, ln, beat, heat)
    grille(pl, x, y + 14, opened, heat, beat, ln, dark)
    face = FACE_FRONT if front else FACE
    rows = face
    if eyes < 0.99:                                                 # the light in them going
        fade = {"*": "z", "z": "y", "y": "x", "x": "w", "w": "v"} if eyes > 0.5 else {"*": "x", "z": "w", "y": "w", "x": "v", "w": "v"} if eyes > 0.15 else {c: "1" for c in "vwxyz*"}
        rows = [("".join(fade.get(ch, ch) for ch in r) if 2 < k < 7 else r) for k, r in enumerate(face)]
    stamp(pl, rows, x, y, ln, dark)
    if cap and front:
        stamp(pl, CAP_FRONT, -12 + at[0] + cap_off[0], CAP_AT[1] + at[1] + cap_off[1], ln, dark)
    elif cap:
        stamp(pl, CAP, CAP_AT[0] + at[0] + cap_off[0], CAP_AT[1] + at[1] + cap_off[1], ln, dark)


def crown(pl, x, y, ln, beat, heat):
    """What the cap hides: an open boiler, ghost fire standing out of it."""
    rows = ("....0344566554310...", "...034556776654320..", "...0GHIIHHGGFFEDC0..", "...0000000000000000.")
    stamp(pl, rows, x + 1, y - 3, ln)
    for k in range(13):
        h = 5.5 + 4.5 * heat - abs(k - 6) * 0.75 + 1.6 * math.sin(k * 1.9 + beat * 0.785)
        for j in range(int(max(0, h))):
            q = j / max(1.0, h)
            pl.put(x + 4 + k + ln(y - 4 - j) + int(round(1.2 * q * math.sin(beat * 0.785 + k))), y - 4 - j, GH[5 if q < 0.25 else 4 if q < 0.55 else 3 if q < 0.8 else 2], True)


class Pose:
    """Everything above the belt. Hands in px from the origin."""

    def __init__(self, **kw):
        self.lean = 0.0                                            # px his shoulders are off to one side (his head a little more)
        self.breath = 0
        self.head, self.tilt, self.opened, self.heat, self.eyes = (0, 0), 0, 0, 0.35, 1.0
        self.cap, self.cap_off = True, (0, 0)
        self.near, self.near_kind, self.near_side = (-18, -35), "low", 1
        self.elbow, self.cap_turn, self.front = None, 0.0, False
        self.lamp, self.swing, self.power, self.dead = (3, -46), 0.0, 0.0, False
        self.lids = (0, 0)
        self.press = 0.3                                           # the gauge
        self.beat = 0
        self.fringe = 0
        self.__dict__.update(kw)

    def but(self, **kw):
        p = Pose(**self.__dict__)
        p.__dict__.update(kw)
        return p


def lower(phase, lean=0.0, trail=0.0, flare=0.0, glow=1.0, beat=0):
    """(Tail, Hem): below the belt. `lean`: px the bell swings behind him."""
    tail, hem = Plane(1), Plane()
    ln = lambda y: int(round(lean * max(0.0, (y - WAIST) / -float(WAIST))))      # noqa: E731
    skirt(tail, phase + 0.35, trail * 1.5, flare * 1.2, ln, back=True)
    turbine(hem, ln, glow, beat)
    skirt(hem, phase, trail, flare, ln)
    watch(hem, phase, trail, ln)
    return tail, hem


def watch(pl, phase, trail, lean):
    """A pocket watch that got away: on its chain from the belt, swinging."""
    a = 0.16 * trail + 0.28 * math.sin(math.tau * phase)
    x0, y0 = 7 + lean(WAIST + 1), WAIST + 1
    for k in range(1, 9):
        x, y = x0 + k * math.sin(a * (0.5 + 0.06 * k)), y0 + k * math.cos(a)
        pl.put(round(x), round(y), GI[7 if k % 2 else 4])
    x, y = round(x0 + 9 * math.sin(a)), round(y0 + 9 * math.cos(a))
    stamp(pl, (".0GF0.", "0HuuE0", "GuusuD", "FutsuD", "0EssC0", ".0DC0."), x - 3, y)


AT_FACE = ("mouth", "visor", "cap")                                 # what a hand does before his face: only then is its forearm before it too


def tuck(pl, part, face):
    """A part behind his head, laid on a plane: it doesn't show where his head is. A line round his head parts them (ivory on gilt would run together), and under it his
    head's shadow."""
    head = face.px
    for (x, y), c in part.px.items():
        if (x, y) in head:
            continue
        if (x - 1, y) in head or (x + 1, y) in head or (x, y - 1) in head or (x, y + 1) in head:
            c = DE[0]
        elif (x, y - 2) in head or (x - 1, y - 1) in head or (x - 2, y) in head:
            c = darker(c, 2)
        pl.put(x, y, c, (x, y) in part.glow and c != DE[0])


def off_line(x, y, a, b):
    """How far a pixel is from the line between two points."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    u = max(0.0, min(1.0, ((x + 0.5 - a[0]) * ex + (y + 0.5 - a[1]) * ey) / (ex * ex + ey * ey or 1e-9)))
    return math.hypot(x + 0.5 - a[0] - ex * u, y + 0.5 - a[1] - ey * u)


def limb(pl, coat, face, before, shoulder, hand, *how, **more):
    """An arm beside and behind his head, its shadow on his coat. `before`: his hand is at his face, so the forearm (not the shoulder) is before it, its shadow on it."""
    part = Plane()
    elbow = arm(part, shoulder, hand, *how, below=coat, **more)
    tuck(pl, part, face)
    if before:
        part = Plane()
        arm(part, shoulder, hand, *how, below=flat((coat, face)), **more)
        for (x, y), c in part.px.items():
            if off_line(x, y, elbow, hand) < off_line(x, y, shoulder, elbow):
                pl.put(x, y, c)


def upper(p):
    """(Stack, Body, Near) and the points the game needs: above the belt."""
    back, body, near = Plane(), Plane(), Plane()
    ln = leaner(p.lean, SHOULDER - 4, BELT)
    hx, hy = whole(p.head)
    p = p.but(breath=int(round(p.breath)), tilt=int(round(p.tilt)), opened=int(round(p.opened)), fringe=int(round(p.fringe)), lamp=whole(p.lamp), cap_off=whole(p.cap_off))
    for side in (-1, 1):
        stack(back, side, p.lids[0 if side < 0 else 1], SHOULDER - 22 - p.breath, ln)
    collar(body, near, ln, p.breath)
    chest(body, ln, p.breath, press=p.press)
    belt(body, ln)
    over = int(round(p.lean * 1.25))
    face = Plane()
    head(face, (over + hx, hy - p.breath), p.tilt, p.opened, p.heat, p.beat, p.cap is True, p.cap_off, eyes=p.eyes, front=p.front)
    o = ln(SHOULDER)
    sh_near, sh_far = (-13 + o, SHOULDER + 3 - p.breath), (13 + o, SHOULDER + 3 - p.breath)
    boards = Plane(), Plane()
    for k, side in enumerate((-1, 1)):
        epaulette(boards[k], side, (side * 15 + o, SHOULDER - 2 - p.breath), p.fringe)
    limb(near, body, face, p.near_kind in AT_FACE, sh_near, (p.near[0], p.near[1]), 11.0, 10.5, p.near_side, elbow=p.elbow and (p.elbow[0] + o, p.elbow[1] - p.breath))
    tuck(near, boards[0], face)
    hand_near(near, p)
    glass = lantern(near, (p.lamp[0], p.lamp[1]), p.swing, p.beat, p.power, p.dead, below=body)
    limb(near, body, face, False, sh_far, (p.lamp[0] + 5, p.lamp[1] + 1), 10.5, 11.0, -1, z=(7, 10))
    tuck(near, boards[1], face)
    stamp(near, FIST, p.lamp[0] - 3, p.lamp[1] - 3)
    body.lay(face)
    x, y = (-10 if p.front else FACE_AT[0]) + over + hx, FACE_AT[1] + hy - p.breath
    lids = [(side * 19 + ln(SHOULDER - 22), SHOULDER - 24 - p.breath) for side in (-1, 1)]
    mouth = whole(p.near)
    points = {"glass": glass, "eye": (x + 4 + p.tilt // 2, y + 5), "eye2": (x + (16 if p.front else 13) + p.tilt // 2, y + 5), "jaw": (x + 9, y + 15 + p.opened // 2),
              "lid": lids[0], "lid2": lids[1], "hand": (mouth[0] - (10 if p.near_kind == "point" else 0), mouth[1] - (3 if p.near_kind == "mouth" else 1 if p.near_kind == "point" else 0)),
              "crown": (x + 10, y - 6) if p.cap is not True else (0, -999)}
    return tuple(set_down(q) for q in (back, body, near)), {k: (a, b + SINK) for k, (a, b) in points.items()}


def set_down(pl):
    pl.px = {(x, y + SINK): c for (x, y), c in pl.px.items()}
    pl.glow = {(x, y + SINK): c for (x, y), c in pl.glow.items()}
    return pl


def hand_near(pl, p):
    x, y = whole(p.near)
    if p.near_kind == "low":
        stamp(pl, WHISTLE, x - 8, y + 2)
        stamp(pl, FIST_DOWN, x - 3, y - 1)
    elif p.near_kind == "mouth":                                    # its mouthpiece to him, over the fist that holds it
        stamp(pl, FIST, x - 5, y - 1)
        stamp(pl, WHISTLE, x - 5, y - 5, flip=True)
    elif p.near_kind == "point":
        stamp(pl, POINT, x - 10, y - 3)
    elif p.near_kind in ("visor", "cap"):
        stamp(pl, DANGLE, x - (4 if p.near_kind == "visor" else -1), y + 2)      # from the outside of his hand: not before his eye
        if p.near_kind == "cap":
            lay_turned(pl, CAP, (x, y), p.cap_turn, (4, 11), DE[0])
        stamp(pl, VISOR, x - 3, y - 2)
    elif p.near_kind == "fist":
        stamp(pl, DANGLE, x - 1, y + 2)
        stamp(pl, FIST, x - 3, y - 3)


def whole(q):
    return int(round(q[0])), int(round(q[1]))


def flat(planes):
    out = Plane()
    for q in planes:
        out.lay(q)
    return out
