"""Source for the Hellsparkler (D4), 2026-12-08. Run from the repo root:

    python -P art/mechanist/make_hellsparkler_art.py [--preview FILE]

User, 2026-12-08: "add a new weapon that is a direct upgrade of the sparkler for hardmode ... It should shoot a burst of 5
sparks ... and perform a slash with the right click (just like bandit's dream) ... Design reference on the image of the
prompt." The reference (a concept picture, used for its parts, proportions and colours only; nothing traced) is a
blunderbuss pointing left: a flared brass barrel with two vent slots, double gold bands, a purple barrel sleeve under a
silver slotted shroud, a red gem in a gold ring, a steel cock at the back, gold scrollwork with a teal inlay, a slate grip
wound with gold wire and a gold butt, a steel trigger guard, an orange lantern hung under the sleeve, and a curved
bayonet with a teal wrap hung under the barrel. Here it points right like every gun (D4 rule 8), drawn at 1x (42 x 21)
and exported 2x, lit from the top-left, outlined from its own ramps.

The lantern is the hellstone furnace (the recipe's Hellstone Bars) and glows: its core and the gem go on a _Glow sheet
that the game adds full-bright. The steel cock is the Sparkler's striker hammer as a flintlock: Hellsparkler_Held.png is
the Sparkler's four beats (Strike, Rebound, Cocked, Poised, SparklerLayer's frames), the hammer turned about its pivot
and the flint's sparks and the bore's flash on the strike; the inventory icon is Poised.

HellsparklerSlashTrail.png: the right click's phantom slash (the Bandit's Dream's crescents, make_bandits_slash_art.py)
round the grip, out to the bayonet's track, in the Aether ramp (a friendly effect, SKILL D3; drawn added in game, so a
darker step is a fainter one).

Outputs (2x): Content/Mechanist/Weapons/Hellsparkler.png (84 x 42), Hellsparkler_Held.png + Hellsparkler_Held_Glow.png
(4 frames of 84 x 42, 2 px under each), HellsparklerSlashTrail.png (TRAIL_FRAMES crescents). The game's constants are
printed (Hellsparkler.cs, HellsparklerSlash).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "oldbrasstown"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from westbots import RAMP, Xf, Poly, Ellipse, Capsule, Canvas, finish  # noqa: E402
from rig import cyl  # noqa: E402
from make_trashtr0m_art import export, to_image, vertical  # noqa: E402

OUT = "Content/Mechanist/Weapons/"
W, H = 42, 21
GI, AM, ST, EM, GH = (RAMP[k] for k in ("gilt", "amethyst", "steel", "ember", "ghost"))
AE = RAMP["aether"]

STRIKE, REBOUND, COCKED, POISED = range(4)
GRIP = (5.0, 12.0)                 # 1x: the hand on the grip (the slash turns the weapon about it)
PIVOT = (6.2, 6.4)                 # 1x: the cock's pivot behind the gem
HAMMER_DEG = {STRIKE: -36.0, REBOUND: -64.0, COCKED: -152.0, POISED: -128.0}   # screen degrees from +x (up is negative)
HAMMER_LEN = 4.4
MUZZLE = (41.0, 4.0)               # 1x: the bore's centre
BLADE = [(26.8, 7.2), (34.0, 7.6), (41.8, 7.0), (40.4, 9.6), (38.0, 12.8), (35.0, 15.2), (31.8, 16.6), (28.8, 17.0),
         (26.8, 15.8)]
BLADE_TIP = (41.4, 7.4)
BLADE_IN = 22.0                    # 1x: where the bayonet starts, from the grip (the trail's inner edge)

TRAIL_FRAMES = 8
TRAIL_STEP = 12                    # degrees: frame k spans (k + 1) * TRAIL_STEP (HellsparklerSlash.TrailStep)
TRAIL_PAD = 2
PHANTOM = [AE[1], AE[2], AE[2], AE[3]]


def lit(lo, mid, hi, cx, cy, tilt=0.6):
    """Screen-space top-left light round a centre: hi on the lit side, lo on the shadow side (flat plates)."""
    def shade(i):
        d = (i.x + 0.5 - cx) * tilt + (i.y + 0.5 - cy)
        return hi if d < -1.2 else mid if d < 1.0 else lo
    return shade


def put_if(cv, x, y, col):
    """A detail stamp only where the weapon already is (never a stray pixel off its silhouette)."""
    if (x, y) in cv.px:
        cv.put(x, y, col)


def rows(table, default):
    """Shading by rig row (a part that never moves: the light stays painted on it)."""
    def shade(i):
        return table.get(i.y, default)
    return shade


def hammer_head(pose):
    a = math.radians(HAMMER_DEG[pose])
    return PIVOT[0] + math.cos(a) * HAMMER_LEN, PIVOT[1] + math.sin(a) * HAMMER_LEN


def steel_stroke(cv, p0, p1, wide=True):
    """A small steel rod drawn by hand (a part this thin would be all outline): its pixels along the line, lit on the
    top-left one of each pair and shadowed under it."""
    n = int(math.ceil(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1])) * 2)) + 1
    seen = []
    for k in range(n + 1):
        t = k / n
        x = int(math.floor(p0[0] + (p1[0] - p0[0]) * t))
        y = int(math.floor(p0[1] + (p1[1] - p0[1]) * t))
        if (x, y) not in seen:
            seen.append((x, y))
    for (x, y) in seen:
        cv.put(x, y, ST[6])
    if wide:
        for (x, y) in seen:
            if (x, y + 1) not in seen:
                cv.put(x, y + 1, ST[3])
    return seen


def gun(pose):
    """The Hellsparkler in one of the four hammer beats; returns (canvas, glow pixels)."""
    cv = Canvas()
    glow = {}
    I = Xf()
    # --- the grip (slate wood wound with gold wire) and its gold butt, behind everything ----------------------------
    cv.part(I, Poly([(3.2, 10.8), (8.6, 10.8), (6.0, 19.0), (0.8, 19.0)]), "steel", lit(2, 3, 4, 4.6, 14.0), rust=0.0)
    cv.part(I, Poly([(0.2, 18.2), (6.8, 18.2), (6.4, 20.9), (0.0, 20.9)]), "gilt", rows({19: 7, 20: 4}, 5), rust=0.0)
    # --- the back plate: gold scrollwork round a teal inlay, under the cock -----------------------------------------
    cv.part(I, Poly([(2.4, 6.8), (10.8, 5.6), (11.2, 11.6), (8.8, 11.6), (3.0, 11.2)]), "gilt",
            rows({6: 7, 7: 6, 8: 6, 9: 5, 10: 4}, 4), rust=0.0)
    inlay = cv.part(I, Poly([(3.4, 8.0), (7.0, 7.8), (7.4, 10.8), (3.8, 11.0)]), "ghost", rows({8: 4, 9: 4, 10: 2}, 2), rust=0.0,
                    outline=False)
    # --- the lantern (the hellstone furnace) hung under the sleeve: a gold cage round a fire ---------------------------
    cv.part(I, Poly([(12.4, 9.4), (19.6, 9.4), (19.6, 17.0), (19.0, 18.9), (13.0, 18.9), (12.4, 17.0)]), "gilt",
            rows({10: 7, 11: 5, 17: 6, 18: 4}, 5), rust=0.0)
    core = set()
    for y in range(12, 17):
        for x in range(13, 19):
            c = EM[3] if (x <= 15 and y <= 13) else EM[2]
            if x == 18 or y == 16:
                c = EM[1]
            cv.put(x, y, c)
            core.add((x, y))
    # --- the bayonet: a curved cleaver blade, edge down and forward, its base in a teal wrap -------------------------
    blade = cv.part(I, Poly(BLADE), "steel", lit(5, 6, 7, 34.0, 11.0, tilt=0.3), rust=0.0)
    wrap = cv.part(I, Poly([(26.6, 7.2), (35.6, 7.6), (32.8, 13.4), (26.6, 14.4)]), "ghost",
                   rows({}, 4), rust=0.0)
    # --- the barrel: flared brass, two vent slots, the bore ---------------------------------------------------------
    cv.part(I, Poly([(25.2, 1.0), (38.4, 0.8), (40.0, 0.0), (41.8, 0.0), (41.8, 9.0), (40.0, 9.0), (38.4, 8.2), (25.2, 8.2)]),
            "gilt", rows({1: 8, 2: 7, 3: 6, 4: 6, 5: 5, 6: 5, 7: 3}, 5), rust=0.0)
    # the double gold band where the barrel meets the sleeve
    bands = cv.part(I, Poly([(20.2, 1.0), (25.8, 1.0), (25.8, 10.0), (20.2, 10.0)]), "gilt", rows({}, 5), rust=0.0)
    # --- the purple sleeve and the slotted steel shroud on its back half -------------------------------------------
    cv.part(I, Poly([(10.4, 3.2), (20.6, 3.0), (20.6, 9.8), (10.4, 10.0)]), "amethyst",
            rows({4: 5, 5: 4, 6: 4, 7: 3, 8: 2, 9: 2}, 3), rust=0.0)
    shroud = cv.part(I, Poly([(10.6, 0.8), (17.6, 0.8), (17.6, 6.0), (10.6, 6.0)]), "steel", rows({}, 6), rust=0.0)
    # --- the gem's gold ring ----------------------------------------------------------------------------------------
    cv.part(I, Ellipse(8.6, 6.4, 2.45, 2.45), "gilt", lit(4, 6, 7, 8.6, 6.4), rust=0.0)
    finish(cv)

    # ================== details after the finish (so it never eats them) ==================
    # the lantern's fire: no outline of its own (the gold cage is its rim); the dark X of the cage over it; it glows
    for (x, y) in core:
        c = cv.px.get((x, y))
        if c in EM[2:]:
            glow[(x, y)] = c
    for (x, y) in ((14, 12), (15, 13), (16, 14), (17, 15), (17, 12), (16, 13), (15, 14), (14, 15)):
        cv.put(x, y, EM[1] if (x, y) not in ((15, 13), (16, 13), (15, 14), (16, 14)) else EM[0])
        glow.pop((x, y), None)
    for x in (12, 19):                                      # the cage's gold posts
        for y in range(12, 17):
            put_if(cv, x, y, GI[5] if x == 12 else GI[3])
    # grip: gold wire wound round it (two turns), the wood's grain between
    for (x, y) in ((7, 12), (6, 13), (5, 14), (6, 16), (5, 17), (4, 18), (7, 15)):
        put_if(cv, x, y, GI[6])
    for (x, y) in ((4, 13), (3, 15), (5, 12)):
        put_if(cv, x, y, ST[4])
    # butt: a steel heel spur and the cap's lit corner
    for (x, y, c) in ((0, 20, ST[5]), (1, 20, ST[6]), (0, 19, ST[4])):
        put_if(cv, x, y, c)
    put_if(cv, 3, 19, GI[8])
    # back plate: the inlay's facets and the scroll's dark curls
    for (x, y, c) in ((4, 9, GH[5]), (5, 9, GH[4]), (6, 10, GH[2]), (5, 10, GH[3])):
        if (x, y) in inlay:
            cv.put(x, y, c)
    for (x, y) in ((3, 7), (8, 10), (9, 11), (2, 8), (10, 10)):
        put_if(cv, x, y, GI[2])
    # the gem: a 3 x 3 cut stone in its ring, a glint on its lit corner (it glows)
    for (x, y, c) in ((7, 5, EM[3]), (8, 5, EM[3]), (9, 5, EM[2]), (7, 6, EM[3]), (8, 6, EM[2]), (9, 6, EM[1]),
                      (7, 7, EM[2]), (8, 7, EM[1]), (9, 7, EM[1])):
        cv.put(x, y, c)
        if c != EM[1]:
            glow[(x, y)] = c
    # the bands: two raised gold rings, a groove between them; lit high, round to a shadow low
    ring = {2: GI[8], 3: GI[7], 4: GI[7], 5: GI[6], 6: GI[6], 7: GI[5], 8: GI[3]}
    for (x, y) in bands:
        if x == 23:
            cv.put(x, y, GI[1] if 2 <= y <= 8 else GI[3])
        elif y in ring:
            cv.put(x, y, ring[y] if x not in (22, 25) else (GI[5] if y < 7 else GI[3]))
    # shroud: a lit lip, three dark slots, its lower face in shadow
    for (x, y) in shroud:
        cv.put(x, y, {2: ST[8], 3: ST[6], 4: ST[6], 5: ST[5]}.get(y, ST[5]) if x > 11 else ST[6])
    for x in (12, 14, 16):
        put_if(cv, x, 3, ST[0])
        put_if(cv, x, 4, ST[3])
    for x in range(12, 18):                                 # its lower edge sits on the sleeve: a shadow, not an outline
        put_if(cv, x, 5, ST[3])
    for y in range(2, 5):
        put_if(cv, 17, y, ST[5])
    # sleeve: a gloss streak along its lit top
    for x in (12, 15, 18, 19):
        put_if(cv, x, 6, AM[5] if x != 19 else AM[4])
    # barrel: two oblique vent slots, the flare's lit rim, the bore's dark mouth
    for (x0, y0) in ((30, 2), (34, 2)):
        for (dx, dy) in ((1, 0), (1, 1), (0, 2), (0, 3)):
            put_if(cv, x0 + dx, y0 + dy, GI[1])
        put_if(cv, x0 + 2, y0, GI[8])
    for y in range(1, 8):
        put_if(cv, 39, y, GI[8] if y < 3 else GI[6] if y < 6 else GI[4])
    for y in range(1, 8):
        put_if(cv, 41, y, GI[0] if 2 <= y <= 6 else GI[3])
        put_if(cv, 40, y, GI[1] if 2 <= y <= 6 else GI[6])
    put_if(cv, 40, 0, GI[8])
    put_if(cv, 41, 0, GI[6])
    # bayonet: a lit top on the wrap, the cutting edge's bright bevel, the steel claw holding it to the bands
    for (x, y) in wrap:
        if (x - y) % 3 == 0:
            cv.put(x, y, GH[2])
        elif y == 8:
            cv.put(x, y, GH[5])
    edge = [(40, 9), (39, 10), (39, 11), (38, 12), (37, 13), (36, 14), (35, 14), (34, 15), (33, 15), (32, 16), (31, 16),
            (30, 16)]
    for (x, y) in edge:
        if (x, y) in blade:
            cv.put(x, y, ST[8])
    steel_stroke(cv, (22.5, 9.5), (26.5, 11.0))
    steel_stroke(cv, (24.5, 12.0), (23.5, 13.5), wide=False)
    # the trigger guard and the trigger
    for (x, y, c) in ((8, 12, ST[6]), (8, 13, ST[4]), (9, 14, ST[3]), (10, 14, ST[3]), (11, 13, ST[4]), (11, 12, ST[5]),
                      (9, 12, ST[7]), (9, 13, ST[5])):
        cv.put(x, y, c)
    # the cock (the Sparkler's striker hammer as a flintlock's): an arm from the pivot, a jaw holding the flint
    hx, hy = hammer_head(pose)
    steel_stroke(cv, PIVOT, (hx, hy))
    a = math.radians(HAMMER_DEG[pose])
    jx, jy = int(math.floor(hx + math.cos(a) * 0.6)), int(math.floor(hy + math.sin(a) * 0.6))
    for (dx, dy, c) in ((0, 0, ST[8]), (1, 0, ST[6]), (-1, 0, ST[6]), (0, 1, ST[5]), (1, 1, ST[3]), (-1, 1, ST[3])):
        cv.put(jx + dx, jy + dy, c)
    cv.put(int(PIVOT[0]), int(PIVOT[1]), GI[7])            # its brass pivot pin
    # the frizzen it strikes, on the shroud's back end
    for (x, y, c) in ((11, 0, ST[8]), (12, 0, ST[5])):
        cv.put(x, y, c)
    # the strike: the flint's sparks off the frizzen, a flash in the bore (all glow)
    if pose == STRIKE:
        for (x, y, c) in ((13, 0, EM[3]), (14, 0, EM[2]), (10, 0, EM[2]), (41, 3, EM[3]), (41, 4, EM[3]), (41, 5, EM[2]),
                          (40, 3, EM[2]), (40, 4, EM[3]), (40, 5, EM[2])):
            cv.put(x, y, c)
            glow[(x, y)] = c
    elif pose == REBOUND:
        for (x, y, c) in ((41, 4, EM[2]), (14, 0, EM[2])):
            cv.put(x, y, c)
            glow[(x, y)] = c
    restrict(cv.px)
    restrict(glow)
    return cv, glow


ALLOWED = {"gilt": (0, 1, 3, 5, 6, 7, 8), "steel": (0, 3, 5, 6, 8), "amethyst": (0, 2, 3, 4, 5), "ember": (0, 1, 2, 3),
           "ghost": (0, 2, 4, 5)}


def restrict(px):
    """Each material keeps to its chosen steps (the colour budget: about two dozen for the whole weapon, the Bandit's
    Dream's count): a pixel on another step takes the nearest chosen one of its ramp, the lighter on a tie."""
    for name, keep in ALLOWED.items():
        r = RAMP[name]
        for (x, y), c in list(px.items()):
            if c in r and r.index(c) not in keep:
                i = r.index(c)
                best = min(keep, key=lambda k: (abs(k - i), -k))
                px[(x, y)] = r[best]


def glow_image(glow):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = img.load()
    for (x, y), c in glow.items():
        if 0 <= x < W and 0 <= y < H:
            p[x, y] = tuple(c) + (255,)
    return img


# --- the phantom slash (the Bandit's Dream's crescents, its geometry from the bayonet) --------------------------------
def blade_track():
    """(inner, outer, band_in) radii in 1x px from the grip: where the bayonet starts, its tip's track, and the band's
    inside at the blade (the blade's outer part lights the slash; the tip moves fastest)."""
    gx, gy = GRIP
    outer = math.hypot(BLADE_TIP[0] - gx, BLADE_TIP[1] - gy)
    return BLADE_IN, outer, BLADE_IN + (outer - BLADE_IN) * 0.45


def trail_geometry():
    inner, outer, _ = blade_track()
    span = math.radians(TRAIL_FRAMES * TRAIL_STEP)
    left = int(math.ceil(max(0.0, -outer * math.cos(span)))) + TRAIL_PAD
    w = left + int(math.ceil(outer)) + TRAIL_PAD
    top = int(math.ceil(outer)) + TRAIL_PAD
    return w, top + TRAIL_PAD, left, top


def crescent(k):
    inner_r, outer, band_in = blade_track()
    w, h, px0, py0 = trail_geometry()
    span = math.radians((k + 1) * TRAIL_STEP)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = img.load()
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - px0, y + 0.5 - py0
            r = math.hypot(dx, dy)
            ang = math.atan2(-dy, dx)
            if ang < -0.02 or ang > span or r > outer:
                continue
            u = max(0.0, ang) / span
            inner = band_in + (outer - band_in) * 0.86 * u ** 0.8
            if r < inner:
                continue
            depth = (r - inner) / max(1.0, outer - inner)
            level = (1.0 - u) ** 1.15 * (0.2 + 0.8 * depth ** 1.4)
            if r > outer - 1.3:
                if u < 0.25:
                    p[x, y] = PHANTOM[-1] + (255,)
                    continue
                level = max(level, 1.0 - u * 0.85)
            if ang * r < 1.2 and u < 0.2:
                level = max(level, 0.5 * depth + 0.45)
            n = len(PHANTOM)
            idx = int(level * n + 0.1)
            if idx <= 0:
                continue
            p[x, y] = PHANTOM[min(n, idx) - 1] + (255,)
    return img


def constants():
    gx, gy = GRIP
    tip_dx, tip_dy = BLADE_TIP[0] - gx, BLADE_TIP[1] - gy
    tilt = math.atan2(tip_dy, tip_dx)                       # screen radians: negative = the tip sits above the grip's line
    mx, my = MUZZLE[0] + 0.5 - gx, MUZZLE[1] + 0.5 - gy
    w, h, tx, ty = trail_geometry()
    inner, outer, _ = blade_track()
    print("frame %dx%d 1x = %dx%d game px" % (W, H, 2 * W, 2 * H))
    print("grip (%.1f, %.1f) 1x = GripX %d, GripY %d" % (gx, gy, round(2 * gx), round(2 * gy)))
    print("bayonet tip %.1f px from the grip (2x), %.3f rad off its line: TipTilt = %.3f (the drawing turns by -tilt)"
          % (2 * math.hypot(tip_dx, tip_dy), tilt, -tilt))
    print("bayonet from %.1f to %.1f px (2x)" % (2 * inner, 2 * outer))
    print("muzzle from the grip: (%.1f, %.1f) 2x px, %.1f px out" % (2 * mx, 2 * my, 2 * math.hypot(mx, my)))
    print("trail: frame %dx%d 1x = TrailW %d, TrailH %d; pivot (%d, %d) 1x = TrailPivotX %d, TrailPivotY %d"
          % (w, h, 2 * w, 2 * h, tx, ty, 2 * tx, 2 * ty))


def export_all():
    frames, glows = [], []
    for pose in (STRIKE, REBOUND, COCKED, POISED):
        cv, glow = gun(pose)
        frames.append(to_image(cv.px, 0, 0, W, H))
        glows.append(glow_image(glow))
    export(frames[POISED], OUT + "Hellsparkler.png")
    export(vertical(frames), OUT + "Hellsparkler_Held.png")
    export(vertical(glows), OUT + "Hellsparkler_Held_Glow.png")
    export(vertical([crescent(k) for k in range(TRAIL_FRAMES)]), OUT + "HellsparklerSlashTrail.png")
    constants()
    cols = set()
    for im in frames:
        cols |= {c for c in im.getdata() if c[3]}
    print("colours over the four frames:", len(cols))
    return frames, glows


def preview(path, frames, glows):
    """The four beats and the icon at 8x over a dark and a light backdrop (glow added on the dark one), and the
    crescents."""
    sc = 8
    gap = 12
    w = (W * sc + gap) * 4 + gap
    trails = [crescent(k) for k in range(TRAIL_FRAMES)]
    tw, th = trails[0].size
    hgt = (H * sc + gap) * 2 + gap + th * 4 + gap
    out = Image.new("RGBA", (w, hgt), (0, 0, 0, 255))
    for row, bg in enumerate(((30, 30, 36), (196, 214, 232))):
        band = Image.new("RGBA", (w, H * sc + gap), bg + (255,))
        out.alpha_composite(band, (0, row * (H * sc + gap)))
        for k, (im, gl) in enumerate(zip(frames, glows)):
            big = im.resize((W * sc, H * sc), Image.NEAREST)
            x, y = gap + k * (W * sc + gap), row * (H * sc + gap) + gap // 2
            out.alpha_composite(big, (x, y))
            if row == 0:
                gb = gl.resize((W * sc, H * sc), Image.NEAREST)
                op, gp = out.load(), gb.load()
                for yy in range(H * sc):
                    for xx in range(W * sc):
                        r, g, b, a = gp[xx, yy]
                        if a:
                            q = op[x + xx, y + yy]
                            op[x + xx, y + yy] = (min(255, q[0] + r // 3), min(255, q[1] + g // 3), min(255, q[2] + b // 3), 255)
    y0 = (H * sc + gap) * 2 + gap
    band = Image.new("RGBA", (w, th * 4 + gap), (24, 26, 32, 255))
    out.alpha_composite(band, (0, y0 - gap // 2))
    for k, im in enumerate(trails[1::2]):
        out.alpha_composite(im.resize((tw * 4, th * 4), Image.NEAREST), (gap + k * (tw * 4 + 8), y0))
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    fr, gl = export_all()
    if a.preview:
        preview(a.preview, fr, gl)
