"""The Fungimancer's mushrooms (0.82.0, user: "now improve fungimancer lasers mushroons and explosion visuals"): the ones he rains, the caps that circle him, the rainbow one
he holds up, his missile; and with them his rainbow spores and what he burps. Solids (art/templates/toadstool3d.py), so they turn, open and lean smoothly. Run from the repo root:

    python -P art/bosses/fungimancer/make_mushrooms_art.py [--only drifter,cap,rainbow,missile,spells]

Writes Content/Bosses/Fungimancer/NPCs/{Floaty,Orbit,Channel}Mushroom.png + _Glow, Projectiles/MushroomMissile.png + _Glow, and MushroomArtData.cs: how each sheet is laid
out (equal cells, 2 px between them; game px). Before them: previous/fungimancer_fight_0-81-1.py.
"""
import argparse
import math
import os
import sys
from multiprocessing import Pool

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
from rig import RAMP  # noqa: E402
from toadstool3d import Paint, Solids, direction  # noqa: E402

OUT = "Content/Bosses/Fungimancer/"
R = {k: [tuple(c[:3]) for c in RAMP[k]] for k in ("crimson", "ivory", "amethyst", "ghedalar_spirit", "ember", "gilt", "fel", "witch", "aether", "bloom", "charcoal")}
CR, IV, AM, SP, GI = R["crimson"], R["ivory"], R["amethyst"], R["ghedalar_spirit"], R["gilt"]
WHITE = (255, 255, 255)


def near(n, spots, turn=0.0):
    """Is this point of a cap in one of `spots` [(theta, lat, cosine of its half width)]?"""
    for theta, lat, wide in spots:
        d = direction(theta + turn, lat)
        if n[0] * d[0] + n[1] * d[1] + n[2] * d[2] > wide:
            return True
    return False


# ---- the ones he rains: a cap that opens and closes like a jellyfish as it sinks, its gills full of spores, threads trailing under it ---------------------

DRIFT_PHASES, DRIFT_LEANS = 16, 5
DRIFT_CELL = (24, 27)                                             # art px
DRIFT_AT = (12, 20)                                               # its foot's middle in the cell
SPOTS = [(k * math.tau / 5 + 0.55, 0.66, 0.968) for k in range(5)] + [(k * math.tau / 5 - 0.08, 0.16, 0.980) for k in range(5)]


def drifter(job):
    phase, lean = job
    a = math.tau * phase / DRIFT_PHASES
    open_ = 0.5 - 0.5 * math.cos(a)                                # 0 drawn in .. 1 spread
    late = 0.5 - 0.5 * math.cos(a - 0.9)
    way = (lean - DRIFT_LEANS // 2) / (DRIFT_LEANS // 2)           # -1 it goes left .. 1 right: its foot hangs back
    s = Solids(pitch=0.40, roll=0.17 * way)
    lift = 0.8 * open_
    top = 6.6 + lift

    def cap(theta, lat, n):
        if near(n, SPOTS, 0.25 * math.sin(a)):
            return Paint([SP[3], SP[4], (196, 250, 214), WHITE], 1.4, 3.3, 0, True, SP)
        return Paint(SP, 0.4, 3.5 if lat > 0.12 else 2.6)

    def gills(theta, r):
        rib = math.cos(theta * 14) > 0.0
        lit = 5 if r < 0.30 else 4 if rib else 3 if r < 0.80 else 2
        return Paint(AM, lit, lit, 0, True)

    s.cap(top, 6.6 + 1.4 * open_, 6.9 - 2.0 * open_, 2.3 - 0.7 * open_, cap, gills)
    s.stalk([(-0.4, 1.0), (2.0, 1.45), (top + 0.6, 1.2)], lambda theta, y: Paint(IV, 1.4 if y > 4.5 else 2.0, 4.9), lambda y: -way * 0.9 * ((top - y) / top) ** 2)
    px, glow = s.picture(*DRIFT_CELL, *DRIFT_AT)
    # threads: from under the rim, a pixel wide, each a wave behind the last, a drop of light at its end
    foot = DRIFT_AT[1]
    for k, (x0, long0) in enumerate(((-4.2, 5), (-1.9, 7), (1.6, 7), (4.0, 5))):
        n = long0 - int(round(1.6 * late))
        for j in range(n):
            y = foot - 5 - int(round(lift)) + j + (2 if abs(x0) < 3 else 0)
            q = j / max(1, n - 1)
            x = DRIFT_AT[0] + x0 * (0.86 + 0.2 * open_) + math.sin(a + k * 1.7 - j * 0.55) * 0.9 * q - way * 2.6 * q * q
            at = (int(math.floor(x + way * 1.2)), y)
            if at in px and px[at] not in (SP[0], SP[1], AM[0], AM[1]):
                continue
            c = AM[5] if j == n - 1 else AM[4] if q > 0.6 else AM[3]
            px[at] = c
            glow[at] = c
    return px, glow


# ---- the caps that circle him: fly agarics that spin; in their last second something in them throbs, and opens its eyes ---------------------------------

SPIN, CAP_LEANS, SWELL = 16, 3, 20
CAP_CELL = (26, 27)
CAP_AT = (13, 25)
WARTS = [(k * math.tau / 6, 0.62, 0.9745) for k in range(6)] + [(k * math.tau / 6 + math.pi / 6, 0.20, 0.9845) for k in range(6)] + [(k * math.tau / 3 + math.pi / 6, 1.10, 0.978) for k in range(3)]


def agaric(s, a, b, high, turn, eyes=0.0, thick=1.0):
    def cap(theta, lat, n):
        if near(n, WARTS, turn):
            return Paint(IV, 2.4, 5.4, ink=CR)
        return Paint(CR, 1.0, 5.4 if lat > 0.10 else 3.9)

    def gills(theta, r):
        rib = math.cos((theta - turn) * 13) > -0.1
        return Paint(IV, 1.0 + (1.6 if rib else 0.0) - (0.8 if r > 0.85 else 0.0), 2.0 + (1.6 if rib else 0.0))

    def stem(theta, y):
        if y < 3.0 and math.sin(y * 4.2 + 0.4 * math.cos((theta - turn) * 3)) > 0.55:
            return Paint(IV, 0.8, 3.0)                              # the warty rings of its bulb
        return Paint(IV, 1.6, 5.2)

    s.cap(high, a, b, 2.0, cap, gills)
    s.stalk([(0.0, 2.2 * thick), (1.8, 3.1 * thick), (4.0, 2.1), (high + 0.5, 1.8)], stem)
    s.stalk([(high * 0.56, 3.1), (high * 0.70, 1.7)], lambda theta, y: Paint(IV, 1.2 if math.cos((theta - turn) * 9) > 0 else 0.6, 4.6))      # the ring on its stem


def cap_spin(job):
    k, lean = job
    s = Solids(pitch=0.26, roll=0.13 * (lean - 1))
    agaric(s, 8.4, 7.4, 8.2, -math.tau / 3 * k / SPIN)
    return s.picture(*CAP_CELL, *CAP_AT)


def cap_swell(k):
    """`k` of SWELL: it throbs, each throb bigger than the last; two eyes come up under its skin, open, and look about."""
    t = k / (SWELL - 1)
    beat = max(0.0, math.sin(t * math.tau * 4.0 - 0.6)) ** 2 * (0.35 + 0.65 * t)
    big = 0.10 * t + 0.13 * beat
    s = Solids(pitch=0.22, roll=0.05 * math.sin(t * math.tau * 6.0) * t)
    a, b, high = 8.4 * (1 + big), 7.4 * (1 + big * 1.1), 8.2
    agaric(s, a, b, high, 0.0, thick=1.0 + big)
    px, glow = s.picture(*CAP_CELL, *CAP_AT)
    up = min(1.0, max(0.0, (t - 0.22) / 0.30))
    if up > 0:
        eye = Solids(pitch=0.22)
        look = 0.34 * math.sin(t * math.tau * 2.0)
        lid = min(1.0, max(0.0, (t - 0.45) / 0.16)) * (0.0 if 0.74 < t < 0.80 else 1.0)       # shut, open, a blink, open
        for side in (-1, 1):
            r = 2.75 * (0.5 + 0.5 * up)

            def ball(u, v, w, side=side):
                if v > -0.75 + 1.75 * lid or lid < 0.05:
                    return Paint(CR, 2.0, 5.6)                      # the skin over it
                p = math.hypot((u - look) * 1.0, v * 0.42)
                return Paint(R["charcoal"], 0, 0) if p < 0.24 else Paint([GI[4], GI[6], GI[7], GI[8], GI[9]], 1.2, 4.4, 0, True)
            eye.ball((side * 3.9, high + b * 0.40 + 0.6 * up, a * 0.72), r, ball)
        ep, eg = eye.picture(*CAP_CELL, *CAP_AT)
        px.update(ep)
        for q in ep:
            glow.pop(q, None)
        glow.update(eg)
    return px, glow


# ---- the rainbow one he holds up: five seconds in which it grows in six spurts, its colours running down over it faster and faster, then cracks with the light in it ------

GROW = 60                                                          # pictures over Fungimancer.ChannelTicks
RAIN_CELL = (50, 40)
RAIN_AT = (25, 38)
STAGES = ((16, 11), (20, 15), (26, 18), (30, 22), (36, 26), (42, 29))      # ChannelMushroom.StageSize in art px: what can be hit
EMD, AET, AMB = ([tuple(c[:3]) for c in RAMP[k]] for k in ("emerald", "aether", "amber"))
FEL = R["fel"]
BANDS = ([CR[1], CR[2], CR[3], CR[4], CR[5]], [CR[2], (163, 48, 26), AMB[1], AMB[2], AMB[4]], [GI[2], GI[4], GI[6], (255, 199, 90), GI[8]], [FEL[2], FEL[4], FEL[5], FEL[6], FEL[7]],
         [EMD[1], EMD[2], EMD[3], EMD[4], EMD[5]], [SP[0], SP[1], SP[2], SP[3], SP[4]], [AET[0], AET[1], AET[1], AET[2], AET[3]], [AM[1], AM[2], AM[3], AM[4], AM[5]])
JEWELS = [(k * math.tau / 7 + 0.30, 0.70, 0.985) for k in range(7)] + [(k * math.tau / 7 - 0.12, 0.27, 0.9895) for k in range(7)] + [(k * math.tau / 4 + 0.5, 1.12, 0.988) for k in range(4)]


def grown(t):
    """(width, height, how much it is stretched) at `t` (0 .. 1): a spurt at the start of each sixth, a little too far and back."""
    i = min(5, int(t * 6))
    f = t * 6 - i
    was, now = ((7, 5) if i == 0 else STAGES[i - 1]), STAGES[i]
    q = min(1.0, f / 0.42)
    e = 1 - (1 - q) ** 3 + 0.34 * math.sin(math.pi * q) * q ** 0.5 * (1 - q)
    tall = 0.10 * math.sin(math.tau * min(1.0, f / 0.5)) * (1 - f)
    return was[0] + (now[0] - was[0]) * e, was[1] + (now[1] - was[1]) * e, tall


def rainbow(k):
    t = k / GROW
    wide, high, tall = grown(t)
    breath = 0.020 * math.sin(math.tau * k / 6.0)
    wide, high = wide * (1 - tall * 0.6 + breath), high * (1 + tall - breath)
    a = wide / 2.0 - 1.0
    b = max(2.2, high * 0.53)
    rim = 0.9 + 0.075 * a
    stem = max(1.2, high - b - 1.0)
    run = 5.0 * t + 9.0 * t * t                                    # its colours, down over it
    crack = max(0.0, (t - 0.66) / 0.34)
    s = Solids(pitch=0.24)

    def cap(theta, lat, n):
        if crack > 0:
            for m in range(7):
                mid = m * math.tau / 7 + 0.55 + 0.17 * math.sin(lat * 7.0 + m * 2.1) + 0.10 * math.sin(lat * 17.0 + m)
                gap = abs((theta - mid + math.pi) % math.tau - math.pi)
                if gap * math.cos(lat) * a < 0.30 + 0.75 * crack * crack and lat < 0.15 + 1.35 * crack + 0.25 * math.sin(m * 5.0) and lat > 0.55 - 0.9 * crack:
                    return Paint([IV[5], WHITE], 1, 1, 0, True, AM)
        if a > 7 and near(n, JEWELS):
            return Paint([AET[3], IV[5], WHITE], 0.4, 2.4, 0, True, AM)
        band = (1.0 - lat / (math.pi / 2)) ** 0.86 * 8.2 + 0.24 * math.sin(theta * 5.0) - run
        return Paint(BANDS[int(math.floor(band)) % 8], 0.5, 4.5 + 0.4 * crack, ink=AM)

    def gills(theta, r):
        rib = int(math.floor(theta / math.tau * 32))
        c = BANDS[(rib // 2 - int(run)) % 8]
        lit = (3 if rib % 2 == 0 else 1) + (1 if r < 0.45 else 0)
        return Paint(c, lit, lit, 0, True, AM)

    def trunk(theta, y):
        q = y / max(0.1, stem)
        if a > 8 and abs(math.sin(theta * 2.0 + q * 7.0 - t * 40.0)) < 0.16 + 0.10 * t:
            return Paint([AM[4], AM[5], WHITE], 0.0, 2.0, 0, True, IV)     # what he feeds it climbs up it
        return Paint(IV, 1.5, 5.3)

    s.cap(stem, a, b, rim, cap, gills)
    r0 = 0.9 + a * 0.15
    s.stalk([(0.0, r0 * 1.75), (stem * 0.28, r0 * 1.45), (stem * 0.62, r0), (stem + b * 0.35, r0 * 1.05)], trunk)
    if a > 9:
        s.stalk([(stem * 0.55, r0 * 2.05), (stem * 0.76, r0 * 1.02)], lambda theta, y: Paint(IV, 1.0 if math.cos(theta * 8) > 0 else 0.2, 4.8))
    return s.picture(*RAIN_CELL, *RAIN_AT, n=3 if a > 14 else 4)


# ---- his missile: a toadstool with a shark's mouth painted on its nose, spores burning out of its stalk ---------------------------------------------------------

NOSE = 11.0                                                        # px from its cap's rim to its tip
HEADS, FLAMES = 25, 5                                              # straight up to straight down, facing right (7.5 degrees apart); waiting, then four of its flame
MISS_CELL = (36, 36)


def missile(job):
    head, flame = job
    turn = math.radians(-90.0 + 7.5 * head)                        # on the screen: 0 to the right, down as it grows
    s = Solids(pitch=0.20, roll=math.pi / 2 + turn)
    base = -9.0                                                    # its tail; its middle at the origin

    def cap(theta, lat, n):
        # its face, laid on its side in px: `along` from the rim to the nose, `up` whichever way it flies
        along, up, seen = n[1] * NOSE, -n[0] * 6.4, n[2] > 0.05
        if seen:
            if abs(up - (4.75 - 0.36 * (along - 3.2))) < 0.55 and 2.4 < along < 7.3:                        # a hard brow
                return Paint([AM[0]], 0, 0, ink=AM)
            if ((along - 5.1) / 2.1) ** 2 + ((up - 2.35) / 1.45) ** 2 < 1.0:                                # an eye under it
                return Paint([AM[0]], 0, 0, ink=AM) if abs(along - 5.7) < 0.62 and up < 3.2 else Paint([(255, 199, 90), GI[8], GI[9]], 0.6, 2.4, 0, True, AM)
            wide = 2.15 * math.sqrt(max(0.0, min(1.0, (along - 1.9) / 2.4)))                                 # a mouth, open to its nose
            off = abs(up + 1.75)
            if off < wide and along < 9.9:
                tooth = 1.0 - abs(((along - 2.2) / 2.0) % 1.0 - 0.5) * 2.0
                if off > wide - 0.25 - 1.15 * tooth:
                    return Paint([IV[4], IV[5], WHITE], 0.8, 2.4, ink=AM)
                return Paint([CR[0], CR[1], CR[2]], 0.6, 2.0, ink=AM)
            if off < wide + 0.75 and 1.4 < along < 9.6:
                return Paint([AM[0], AM[1]], 0.8, 1.0, ink=AM)       # its lips
        if near(n, [(-1.5, 0.12, 0.962), (2.4, 0.40, 0.955), (-2.6, 0.7, 0.955), (-0.75, 1.13, 0.985)]):
            return Paint([AM[4], AM[5], IV[5], WHITE], 0.4, 3.2, ink=AM)
        return Paint(AM, 1.3, 4.9)

    def gills(theta, r):
        lit = 5 if math.cos(theta * 11) > 0 else 4
        return Paint(AM, lit, lit, 0, True)

    def body(theta, y):
        if abs(y - (base + 4.6)) < 0.55:
            return Paint(GI, 2.0, 7.8)
        return Paint(IV, 1.3, 5.2)

    s.cap(base + 7.6, 6.4, NOSE, 1.9, cap, gills)
    s.stalk([(base, 3.7), (base + 1.4, 3.2), (base + 3.6, 2.9), (base + 9.0, 3.1)], body)
    fin = lambda u, v, w: Paint(SP, 0.8, 4.2)                          # noqa: E731
    for x, z in ((-4.3, 0.0), (4.3, 0.0), (0.0, 3.6)):
        s.egg((x, base + 1.4, z), (2.9, 2.5, 0.9) if z == 0 else (0.9, 2.5, 2.4), fin, lambda X, Y, Z: Y < base + 3.2)
    s.egg((0.0, base + 0.2, 0.0), (2.6, 0.7, 2.6), lambda u, v, w: Paint(AM, 5, 5, 0, True))
    if flame:
        wag = (0.0, 0.5, -0.4, 0.2)[flame - 1]
        far = (9.0, 11.0, 8.4, 10.2)[flame - 1]

        def burn(u, v, w):
            q = (1.0 - v) / 2.0                                    # 0 at the nozzle .. 1 at its tip
            heat = 1.25 - q * 1.25 - abs(u) * 0.95
            c = [AM[2], AM[3], AM[4], AM[5], IV[5], WHITE]
            k = max(0, min(5, int(heat * 6.0)))
            return Paint(c, k, k, 0, True, False)
        s.egg((wag, base - far * 0.42, 0.0), (2.5, far * 0.56, 2.5), burn, lambda X, Y, Z: Y < base + 0.1)
    return s.picture(*MISS_CELL, MISS_CELL[0] // 2, MISS_CELL[1] // 2)


# ---- his rainbow spores: a grain with a thorn wherever a colour ends, turning; and what he burps: a bubble with somebody's next shape in it ------------------

SPORE_TURNS, SPORE_CELL = 16, (15, 15)
THORNS = [(k * math.tau / 5, 0.0) for k in range(5)] + [(k * math.tau / 3 + 0.5, 0.95) for k in range(3)] + [(k * math.tau / 3 + 1.4, -0.95) for k in range(3)]
BUBBLES, BUBBLE_CELL = 12, (18, 18)
TOAD = (".gG.gG.",                                                  # looking out at you
        "GyGGGyG",
        "GGGGGGG",
        "gGrrrGg",
        ".gwwwg.")
TOADY = {"g": R["fel"][2], "G": R["fel"][4], "y": GI[8], "r": CR[2], "w": IV[4]}


def spore(k):
    turn = math.tau * k / SPORE_TURNS
    s = Solids(pitch=0.42, roll=0.35)

    def grain(theta, lat, n):
        band = (theta + turn) / math.tau * 8 + lat * 1.5
        return Paint(BANDS[int(math.floor(band)) % 8], 1.4, 4.9, 0, True, AM)
    s.ball((0, 0, 0), 4.5, lambda u, v, w: grain(math.atan2(u, w), math.asin(max(-1.0, min(1.0, v))), (u, v, w)))
    for m, (theta, lat) in enumerate(THORNS):
        d = direction(theta - turn, lat)
        c = BANDS[int(math.floor(theta / math.tau * 8 + lat * 1.5)) % 8]
        s.ball(tuple(q * 5.1 for q in d), 0.85, lambda u, v, w, c=c: Paint([c[3], c[4], WHITE], 0.0, 1.8, 0, True, AM))
    return s.picture(*SPORE_CELL, 7.5, 7.5)


def bubble(k):
    a = math.tau * k / BUBBLES
    rx, ry = 7.3 + 0.45 * math.sin(a), 7.3 - 0.45 * math.sin(a)
    px, glow = {}, {}
    w, h = BUBBLE_CELL
    for j in range(h):
        for i in range(w):
            u, v = (i + 0.5 - w / 2) / rx, (j + 0.5 - h / 2) / ry
            r = math.hypot(u, v)
            if r > 1.0:
                continue
            swirl = math.sin(math.atan2(v, u) * 3 + r * 5.0 - a * 2) * 0.10
            tone = 1 if r < 0.62 + swirl else 2 if r < 0.76 + swirl else 3
            if r > 0.86:
                tone = 5 if u + v < -0.75 else 4 if u + v < 0.4 else 3
            px[(i, j)] = AM[tone]
            glow[(i, j)] = AM[tone]
    for q in [q for q in px if sum((q[0] + dx, q[1] + dy) in px for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))) < 2]:
        del px[q], glow[q]                                         # no nubs
    bob = int(round(0.8 * math.sin(a + 0.8)))
    for y, row in enumerate(TOAD):
        for x, ch in enumerate(row):
            if ch != ".":
                q = (w // 2 - 4 + x + (1 if math.sin(a) > 0.5 else 0), h // 2 - 2 + y + bob)
                px[q] = glow[q] = TOADY[ch]
    for q in ((5, 4), (6, 3), (4, 5)):                               # the window on its skin
        px[q] = glow[q] = WHITE
    for (i, j) in list(px):
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            q = (i + dx, j + dy)
            if q not in px and 0 <= q[0] < w and 0 <= q[1] < h:
                px[q] = AM[0] if dx > 0 or dy > 0 else AM[1]
    return px, glow


def settle(pictures, loop=True, but=()):
    """No flicker (D4 rule 17): a pixel inside it that is another colour for one picture only, where nothing of that colour moves past, stays what it was. `but`: pictures
    left alone (a blink)."""
    n = len(pictures)
    for _ in range(3):
        for k in range(n) if loop else range(1, n - 1):
            if k in but:
                continue
            (a, ga), (b, gb), (c, _) = pictures[(k - 1) % n], pictures[k], pictures[(k + 1) % n]
            for q in list(b):
                if a.get(q) is None or a[q] != c.get(q) or a[q] == b[q]:
                    continue
                x, y = q
                if any(p.get((x + dx, y + dy)) == b[q] for p in (a, c) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    continue
                b[q] = a[q]
                gb.pop(q, None)
                if q in ga:
                    gb[q] = a[q]
    return pictures


# ---- sheets -------------------------------------------------------------------------------------------------------------------------------------------------

def sheet(pictures, cell, cols):
    """Equal cells in rows of `cols`, one art px apart."""
    w, h = cell
    rows = -(-len(pictures) // cols)
    im = Image.new("RGBA", (cols * (w + 1), rows * (h + 1)))
    for k, px in enumerate(pictures):
        for (x, y), c in px.items():
            if 0 <= x < w and 0 <= y < h:
                im.putpixel((k % cols * (w + 1) + x, k // cols * (h + 1) + y), tuple(c) + (255,))
    return im


def export(im, path):
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(path, optimize=True)
    print("wrote", path, "%dx%d" % (im.width * 2, im.height * 2))


def write(pool, name, jobs, draw, cell, cols, runs=()):
    """`runs`: (first, how many, whether it is a loop, pictures left alone) of the sequences in it."""
    got = pool.map(draw, jobs, chunksize=2)
    for first, many, loop, but in runs:
        got[first:first + many] = settle(got[first:first + many], loop, but)
    export(sheet([p for p, _ in got], cell, cols), OUT + name + ".png")
    export(sheet([g for _, g in got], cell, cols), OUT + name + "_Glow.png")


def write_data():
    e, d, c, r, m = (tuple(2 * v for v in q) for q in (SPORE_CELL, DRIFT_CELL, CAP_CELL, RAIN_CELL, MISS_CELL))
    b = tuple(2 * v for v in BUBBLE_CELL)
    text = """// <auto-generated> by art/bosses/fungimancer/make_mushrooms_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Bosses.Fungimancer
{
	/// <summary>How the sheets of the Fungimancer's mushrooms and spells are laid out (game px; equal cells, 2 px between them; the origins are their feet's middle).</summary>
	public static class MushroomArtData
	{
		/// <summary>FloatyMushroom.png: a row for each lean (going left .. going right), a column for each step of opening and closing.</summary>
		public const int DriftWidth = %d, DriftHeight = %d, DriftX = %d, DriftY = %d, DriftSteps = %d, DriftLeans = %d;
		/// <summary>OrbitMushroom.png: three rows of turning (leant left, upright, leant right), then its last second.</summary>
		public const int CapWidth = %d, CapHeight = %d, CapX = %d, CapY = %d, CapTurns = %d, CapLeans = %d, CapSwell = %d;
		/// <summary>ChannelMushroom.png: its whole growth, <see cref="RainColumns"/> to a row.</summary>
		public const int RainWidth = %d, RainHeight = %d, RainX = %d, RainY = %d, RainPictures = %d, RainColumns = 12;
		/// <summary>MushroomMissile.png: a column for each heading from straight up to straight down, facing right; the first row waits, the others are its flame.</summary>
		public const int MissileCell = %d, MissileHeadings = %d, MissileFlames = %d;
		public const int SporeCell = %d, SporeTurns = %d, BubbleCell = %d, Bubbles = %d;
	}
}
""" % (*d, 2 * DRIFT_AT[0], 2 * DRIFT_AT[1], DRIFT_PHASES, DRIFT_LEANS, *c, 2 * CAP_AT[0], 2 * CAP_AT[1], SPIN, CAP_LEANS, SWELL, *r, 2 * RAIN_AT[0], 2 * RAIN_AT[1], GROW, m[0], HEADS, FLAMES - 1, e[0], SPORE_TURNS, b[0], BUBBLES)
    with open(OUT + "MushroomArtData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def caps(job):
    return cap_spin(job) if isinstance(job, tuple) else cap_swell(job)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="drifter,cap,rainbow,missile,spells")
    want = ap.parse_args().only.split(",")
    with Pool(min(10, os.cpu_count() or 4)) as pool:
        if "drifter" in want:
            write(pool, "NPCs/FloatyMushroom", [(p, n) for n in range(DRIFT_LEANS) for p in range(DRIFT_PHASES)], drifter, DRIFT_CELL, DRIFT_PHASES,
                  [(n * DRIFT_PHASES, DRIFT_PHASES, True, ()) for n in range(DRIFT_LEANS)])
        if "cap" in want:
            write(pool, "NPCs/OrbitMushroom", [(k, n) for n in range(CAP_LEANS) for k in range(SPIN)] + list(range(SWELL)), caps, CAP_CELL, SPIN,
                  [(n * SPIN, SPIN, True, ()) for n in range(CAP_LEANS)] + [(CAP_LEANS * SPIN, SWELL, False, (14, 15))])
        if "rainbow" in want:
            write(pool, "NPCs/ChannelMushroom", list(range(GROW)), rainbow, RAIN_CELL, 12, [(0, GROW, False, ())])
        if "missile" in want:
            write(pool, "Projectiles/MushroomMissile", [(h, f) for f in range(FLAMES) for h in range(HEADS)], missile, MISS_CELL, HEADS)
        if "spells" in want:
            export(sheet([spore(k)[0] for k in range(SPORE_TURNS)], SPORE_CELL, SPORE_TURNS), OUT + "Projectiles/RainbowSpore.png")
            export(sheet([bubble(k)[0] for k in range(BUBBLES)], BUBBLE_CELL, BUBBLES), OUT + "Projectiles/PolymorphBolt.png")
    write_data()
