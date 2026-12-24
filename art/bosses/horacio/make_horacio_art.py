"""Art generator for Horacio, Co'ghuun Prelate (0.58.1 redesign, 2026-12-18).

Reworked directly from the user's two prompt sprites (standing 3/4 front-side pose and charging sprint pose):
  - Wide peaked gothic crimson cowl with an inverted-V brow opening and sharp V-collar point over the sternum;
  - Recessed steel skull-mask / iron visor deep inside the hood's shadow (dark brow, lit steel nasal bridge, two dark eye
    sockets with glowing fel-green pupils, and vertical glowing fel-green jaw grill bars);
  - Sculpted gothic "demon-visor" breastplate with a sharp central keel ridge, shadowed eye-cavities with diagonal glowing
    fel-green slits, tapered segmented abdominal rib-plates, and a deep recessed belly furnace with vertical fel-green bars;
  - Massive angled three-spiked domed juggernaut near pauldron (inner hood horn, tall central horn, angled outer horn with
    dark base collars, arched gothic bottom trim, rivets, front battle-scar notch, and fel-green armpit leak);
  - Chunky hollow-ring half-cog far pauldron arching behind the far shoulder and hood with wide trapezoidal gear teeth;
  - Distinct segmented upper-arm lames, tapered dark-steel vambraces with crisp ridge lighting, rolled wrist cuffs, tall
    upward-swept forearm blade-spike, and dark-separated clawed armored gauntlets (clenched battle-fists on punches/slams);
  - Angled leather belt with a large steel-crowned bronze V-chevron shield buckle, wide crimson near-hip skirt, and long
    three-pleat crimson center tabard streaming diagonally behind during runs and dashes;
  - Multi-banded dark-steel thigh cuisses, bevelled round knee-cops (fel-green rune & side hinge plate on near knee),
    tapered shin greaves, compact rolled ankle cuffs, and low muted-crimson armored sabatons with toe-highlight bars.

Run from the repo root:
    python -P art/bosses/horacio/make_horacio_art.py [--preview FOLDER] [--no-export]
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "art", "templates"))
from sculpt import Frame, Ell, Tube, Poly  # noqa: E402

OUT = os.path.join(ROOT, "Content", "Bosses", "Horacio")

STEEL = [(32, 20, 28), (48, 32, 38), (64, 45, 50), (82, 60, 64), (101, 77, 79), (122, 96, 96), (146, 118, 115),
         (172, 146, 139), (203, 178, 167), (232, 214, 200)]
CLOTH = [(32, 6, 22), (52, 8, 30), (70, 11, 38), (92, 14, 46), (116, 18, 56), (140, 28, 66), (166, 44, 78),
         (196, 72, 94)]
FEL = [(12, 40, 22), (16, 76, 33), (30, 120, 40), (40, 168, 52), (72, 204, 62), (140, 228, 88), (196, 246, 48),
       (226, 252, 150)]
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42), (180, 116, 60), (212, 154, 90)]
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
VOID = (26, 14, 26)
VOIDS = [VOID, VOID, VOID]

CELL = 110                       # the render canvas (art px); every pose is rendered round the origin OX, OY in it
OX, OY = 55, 101
PAD = 2
# 0.61.0: the sheets' cells (art px) and their origin. 0.58.1 exported the 110 px render canvas whole, 9 to a row: 80 frames
# filled the 2048 px sheet. Every pose fits in 100 px round this origin (the union of all frames: -51..+38 across, -82..+1 up),
# so 10 cells a row and 10 rows hold 100 frames in 2018 x 2018 px. export_sheets refuses a pixel that would fall outside.
EXPORT_CELL = 100
EXPORT_OX, EXPORT_OY = 54, 92
COLUMNS = 10

LIGHT = (-0.55, -0.70, 0.46)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)
_h = (LIGHT[0], LIGHT[1], LIGHT[2] + 1.0)
_hl = math.sqrt(sum(c * c for c in _h))
HALF = tuple(c / _hl for c in _h)

METAL_DIM, METAL_SPEC, METAL_SKY = 0.62, 0.84, 0.50


# =============================================================================================================================
# Shapes
# =============================================================================================================================

class Union:
    def __init__(self, *shapes):
        self.shapes = shapes

    def bbox(self):
        bs = [s.bbox() for s in self.shapes]
        return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)

    def sample(self, lx, ly):
        for s in self.shapes:
            n = s.sample(lx, ly)
            if n is not None:
                return n
        return None


class Bevel(Poly):
    def __init__(self, pts, bevel=1.4, tilt=(0.0, 0.0), strength=0.75):
        super().__init__(pts, tilt)
        self.bevel, self.strength = bevel, strength
        self.edges = []
        n = len(pts)
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            ex, ey = bx - ax, by - ay
            ln = math.hypot(ex, ey) or 1e-9
            nx, ny = ey / ln, -ex / ln
            mx, my = (ax + bx) / 2 + nx * 0.05, (ay + by) / 2 + ny * 0.05
            if Poly.sample(self, mx, my) is not None:
                nx, ny = -nx, -ny
            self.edges.append((ax, ay, ex, ey, ln, nx, ny))

    def sample(self, lx, ly):
        base = Poly.sample(self, lx, ly)
        if base is None:
            return None
        best = None
        for (ax, ay, ex, ey, ln, nx, ny) in self.edges:
            t = max(0.0, min(1.0, ((lx - ax) * ex + (ly - ay) * ey) / (ln * ln)))
            d = math.hypot(lx - (ax + ex * t), ly - (ay + ey * t))
            if best is None or d < best[0]:
                best = (d, nx, ny)
        d, nx, ny = best
        bx, by, bz = base
        if d < self.bevel:
            k = (1.0 - d / self.bevel) * self.strength
            bx, by = bx + nx * k, by + ny * k
        m = math.sqrt(bx * bx + by * by + bz * bz)
        return bx / m, by / m, bz / m


class HollowCog:
    """Chunky industrial half-cog pauldron with wide blocky gear teeth (3-4 px wide) and a hollow crescent slot."""

    def __init__(self, cx, cy, r_inner_hub, r_cut0, r_cut1, r_root, r_tip, teeth, phase=0.0):
        self.cx, self.cy = cx, cy
        self.rhub, self.rc0, self.rc1 = r_inner_hub, r_cut0, r_cut1
        self.r0, self.r1, self.n, self.phase = r_root, r_tip, teeth, phase

    def bbox(self):
        return self.cx - self.r1, self.cy - self.r1, self.cx + self.r1, self.cy + self.r1

    def sample(self, lx, ly):
        dx, dy = lx - self.cx, ly - self.cy
        r = math.hypot(dx, dy)
        if r > self.r1:
            return None
        ang = math.atan2(dy, dx)
        if r > self.r0:
            frac = ((ang + self.phase) / (2 * math.pi) * self.n) % 1.0
            # Wide blocky trapezoidal gear teeth matching Prompt 1's industrial cog arch
            half = 0.30 - 0.05 * (r - self.r0) / max(1e-6, self.r1 - self.r0)
            if abs(frac - 0.5) > half:
                return None
        if self.rc0 <= r <= self.rc1:
            if abs(math.sin(1.5 * ang + 0.30)) >= 0.24:
                return None
        ux, uy = dx / (r or 1.0), dy / (r or 1.0)
        if r <= self.rhub:
            u = r / max(1e-6, self.rhub)
            nz = math.sqrt(max(0.0, 1.0 - u * u))
            return ux * 0.75, uy * 0.75, nz + 0.25
        if r > self.r0 - 1.8:
            return ux * 0.58, uy * 0.58, 0.80
        if abs(r - self.rc1) < 1.3:
            return -ux * 0.55, -uy * 0.55, 0.83
        return -0.18, -0.22, 0.96


class Spike(Tube):
    def __init__(self, base, tip, rb):
        super().__init__([base, tip], [rb, 0.90])


FIXED_LIGHT = {
    "body", "rib_l1", "rib_l2", "rib_r1", "rib_r2", "furnace_arch",
    "cuirass_left", "cuirass_right", "cuirass_keel", "gorget", "belt", "buckle_plate",
    "hood_left", "hood_right", "hood_collar", "hood_void", "skull_face",
    "tabard", "flap", "far_tasset",
    "far_pauldron", "near_pauldron", "near_rim", "near_inner_rim",
    "spike_top", "spike_back", "spike_inner", "collar_top", "collar_back", "collar_inner",
    "smear",
}


def light_mode(name):
    return "fixed" if name in FIXED_LIGHT else "snap"


# Keep the rose-grey shadows legible after the soul goes out without lifting the outlines or recesses.
GLOBAL_LIFT = 0.35

PART_BIAS = {
    "body": -0.70, "furnace_arch": -0.66,
    "rib_l1": -0.34, "rib_l2": -0.38, "rib_r1": -0.32, "rib_r2": -0.36,
    "cuirass_left": +0.10, "cuirass_right": +0.04, "cuirass_keel": +0.24,
    "far_pauldron": +0.10,
    "near_pauldron": +0.02, "near_rim": +0.10, "near_inner_rim": +0.08,
    "collar_top": -0.36, "collar_back": -0.36, "collar_inner": -0.36,
    "spike_top": +0.22, "spike_back": +0.18, "spike_inner": +0.14,
    "spike_arm": +0.18, "spike_arm2": +0.12,
    "near_upper": -0.32, "near_lame": -0.04, "near_elbow": +0.00,
    "near_vambrace": +0.08, "near_cuff": +0.12, "near_palm": -0.02, "near_fingers": -0.06, "near_hand": +0.00,
    "far_upper": -0.44, "far_elbow": -0.18, "far_vambrace": -0.08, "far_cuff": -0.02,
    "far_palm": -0.18, "far_fingers": -0.22, "far_hand": -0.16,
    "hood_left": -0.08, "hood_right": -0.24, "hood_collar": -0.14,
    "tabard": -0.12, "flap": -0.08, "far_tasset": -0.06,
    "near_thigh": -0.42, "near_cuisse1": -0.04, "near_cuisse2": +0.00,
    "near_knee": +0.10, "near_hinge": +0.00, "near_shin": +0.06,
    "near_ankle_cuff": +0.12, "near_boot_heel": -0.10, "near_boot_toe": -0.18,
    "far_thigh": -0.48, "far_cuisse1": -0.16, "far_cuisse2": -0.12,
    "far_knee": +0.02, "far_shin": -0.08,
    "far_ankle_cuff": +0.04, "far_boot_heel": -0.20, "far_boot_toe": -0.24,
}

DARK = dict(ambient=0.03, kd=0.32, ks=0.22, sky=0.10, lo=1, hi=4, dither=0.0)
PLATE = dict(ambient=0.08, kd=0.52, ks=0.62, sky=0.28)


class Part:
    def __init__(self, name, shape, ramp, z, frame=None, plane="mid", mat="metal", lo=1, hi=None, ambient=0.06, kd=0.5,
                 ks=0.55, shin=7.5, sky=0.22, bias=0.0, dither=0.12, spots=(), lines=(), outline=True, glow_from=None,
                 glint=True, horizon=0.0):
        self.name, self.shape, self.ramp, self.z, self.plane, self.mat = name, shape, ramp, z, plane, mat
        self.frame = frame or Frame()
        self.lo, self.hi = lo, (len(ramp) - 1 if hi is None else hi)
        self.ambient, self.kd, self.ks, self.shin, self.sky = ambient, kd, ks, shin, sky
        self.bias = bias + PART_BIAS.get(name, 0.0) + GLOBAL_LIFT
        self.dither, self.spots, self.lines, self.outline, self.glow_from = dither, spots, lines, outline, glow_from
        self.glint = glint and mat == "metal"
        self.horizon = horizon

    def world_bbox(self):
        x0, y0, x1, y1 = self.shape.bbox()
        pts = [self.frame.to_world(x, y) for x in (x0, x1) for y in (y0, y1)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def normal_at(self, wx, wy):
        lx, ly = self.frame.to_local(wx, wy)
        n = self.shape.sample(lx, ly)
        if n is None:
            return None
        nx, ny, nz = n
        mode = light_mode(self.name)
        if mode == "snap":
            a = round(self.frame.a / (math.pi / 4)) * (math.pi / 4)
            c, s_ = math.cos(a), math.sin(a)
            nx, ny = nx * c - ny * s_, nx * s_ + ny * c
        elif mode == "world":
            nx, ny = self.frame.rot(nx, ny)
        m = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        return nx / m, ny / m, nz / m

    def value(self, n):
        lit = n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]
        v = self.ambient + self.kd * max(0.0, lit) + self.bias
        if self.mat == "metal":
            sp = max(0.0, n[0] * HALF[0] + n[1] * HALF[1] + n[2] * HALF[2])
            v = v * METAL_DIM + self.ks * METAL_SPEC * sp ** (self.shin * 1.4) + self.sky * METAL_SKY * max(0.0, -n[1])
            if self.horizon:
                hb = n[1] - 0.12
                v -= self.horizon * math.exp(-(hb * hb) / 0.02)
        return max(0.0, min(0.999, v))


def render(parts, w, h, ox, oy, ss=4):
    parts = sorted(parts, key=lambda p: p.z)
    top = {}
    for idx, part in enumerate(parts):
        x0, y0, x1, y1 = part.world_bbox()
        sx0, sy0 = max(0, int(math.floor((x0 + ox) * ss))), max(0, int(math.floor((y0 + oy) * ss)))
        sx1, sy1 = min(w * ss - 1, int(math.ceil((x1 + ox) * ss))), min(h * ss - 1, int(math.ceil((y1 + oy) * ss)))
        for sy in range(sy0, sy1 + 1):
            wy = (sy + 0.5) / ss - oy
            for sx in range(sx0, sx1 + 1):
                wx = (sx + 0.5) / ss - ox
                n = part.normal_at(wx, wy)
                if n is not None:
                    top[(sx, sy)] = (idx, n)
    owner, normal = {}, {}
    half = ss * ss // 2
    cells = {}
    for (sx, sy), (idx, n) in top.items():
        c = cells.setdefault((sx // ss, sy // ss), {})
        e = c.get(idx)
        if e is None:
            c[idx] = [1, n[0], n[1], n[2]]
        else:
            e[0] += 1
            e[1] += n[0]
            e[2] += n[1]
            e[3] += n[2]
    for q, c in cells.items():
        if sum(e[0] for e in c.values()) < half:
            continue
        idx = max(c, key=lambda k: (c[k][0], parts[k].z))
        e = c[idx]
        m = math.sqrt(e[1] ** 2 + e[2] ** 2 + e[3] ** 2) or 1.0
        owner[q] = idx
        normal[q] = (e[1] / m, e[2] / m, e[3] / m)
    index = {}
    for (x, y), idx in owner.items():
        part = parts[idx]
        v = part.value(normal[(x, y)])
        span = part.hi - part.lo + 1
        f = v * span
        k = int(f)
        frac = f - k
        lx, ly = part.frame.to_local(x - ox + 0.5, y - oy + 0.5)
        if part.dither > 0.0 and ((int(math.floor(lx)) + int(math.floor(ly))) & 1) == 0:
            if frac > 1.0 - part.dither:
                k += 1
            elif frac < part.dither:
                k -= 1
        k = part.lo + max(0, min(span - 1, k))
        for (sx_, sy_, rx, ry, steps) in part.spots:
            if ((lx - sx_) / rx) ** 2 + ((ly - sy_) / ry) ** 2 <= 1.0:
                k += steps
        index[(x, y)] = max(1, min(len(part.ramp) - 1, k))
    for idx, part in enumerate(parts):
        for line in part.lines:
            for (a, b) in zip(line, line[1:]):
                ax, ay = part.frame.to_world(*a)
                bx, by = part.frame.to_world(*b)
                steps = int(max(abs(bx - ax), abs(by - ay))) + 1
                last = None
                for k in range(steps + 1):
                    t = k / max(1, steps)
                    q = (int(math.floor(ax + (bx - ax) * t + ox)), int(math.floor(ay + (by - ay) * t + oy)))
                    if q == last or owner.get(q) != idx:
                        continue
                    index[q] = max(1, index[q] - 1)
                    last = q
    out = {}
    for (x, y), idx in owner.items():
        part = parts[idx]
        k = index[(x, y)]
        if part.outline:
            outer_lit = outer_dark = inner_lit = inner_dark = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                o = owner.get((x + dx, y + dy))
                if o is None:
                    if (dx * LIGHT[0] + dy * LIGHT[1]) > 0.30:
                        outer_lit = True
                    else:
                        outer_dark = True
                elif o != idx and parts[o].z < part.z - 0.15:
                    if (dx * LIGHT[0] + dy * LIGHT[1]) > 0.20:
                        inner_lit = True
                    else:
                        inner_dark = True
            if outer_dark:
                k = 0
            elif outer_lit:
                k = 1
            elif inner_dark:
                k = 0
            elif inner_lit:
                k = min(k, max(1, part.lo))
        out[(x, y)] = k
    for (x, y), idx in owner.items():
        part = parts[idx]
        if out[(x, y)] <= 1 or not part.outline:
            continue
        for dx, dy in ((-1, 0), (0, -1)):
            q = (x + dx, y + dy)
            if owner.get(q) == idx and out[q] <= 1:
                out[(x, y)] = min(part.hi, out[(x, y)] + 1)
                break
    for (x, y), idx in owner.items():
        part = parts[idx]
        for dx, dy in ((1, 1), (0, 1)):
            q = (x + dx, y + dy)
            o = owner.get(q)
            if o is not None and o != idx and parts[o].z < part.z - 0.15 and out[q] > 1:
                out[q] = max(1, out[q] - 1)
    best = {}
    for (x, y), idx in owner.items():
        part = parts[idx]
        if not part.glint or out[(x, y)] == 0:
            continue
        v = part.value(normal[(x, y)])
        if idx not in best or v > best[idx][0]:
            best[idx] = (v, (x, y))
    for idx, (v, q) in best.items():
        if v > 0.62:
            out[q] = min(len(parts[idx].ramp) - 1, parts[idx].hi)
    px, glow = {}, {}
    for (x, y), idx in owner.items():
        part = parts[idx]
        c = part.ramp[out[(x, y)]]
        px[(x, y)] = c
        if part.glow_from is not None and out[(x, y)] >= part.glow_from:
            glow[(x, y)] = c
    return px, glow, {q: parts[i].name for q, i in owner.items()}


# =============================================================================================================================
# Skeleton & Rest Pose (72 art px standing height, heroically proportioned to match Prompt 1 & Prompt 2)
# =============================================================================================================================

WAIST = (-4.0, -34.5)
NECK = (-6.2, -53.5)
SH_FAR, SH_NEAR = (-13.2, -49.5), (12.2, -51.2)
HIP_FAR, HIP_NEAR = (-9.0, -28.0), (6.0, -28.0)
UPPER_ARM, FORE_ARM = 11.4, 12.6
THIGH, SHIN = 12.0, 11.6

REST = {
    "far_hand": (-22.0, -28.0), "near_hand": (22.5, -28.0),
    "far_foot": (-15.5, -4.5), "near_foot": (16.5, -4.5),
}


class Pose:
    def __init__(self, **kw):
        self.root = (0.0, 0.0)
        self.pelvis = (0.0, 0.0)
        self.lean = 0.0
        self.head = 0.0
        self.head_off = (0.0, 0.0)
        self.far_hand = REST["far_hand"]
        self.near_hand = REST["near_hand"]
        self.far_bend, self.near_bend = -1, -1
        self.far_claw, self.near_claw = True, True
        self.far_foot = REST["far_foot"]
        self.near_foot = REST["near_foot"]
        self.far_toe, self.near_toe = 0.0, 0.0
        self.tabard = 0.0
        self.flap = 0.0
        self.pauldron_lift = 0.0
        self.far_hip = (0.0, 0.0)
        self.near_hip = (0.0, 0.0)
        self.joint_glow = 1
        self.pauldron_off = (0.0, 0.0, 0.0)
        self.cog_off = (0.0, 0.0, 0.0)
        self.clamp = False
        self.torso_off = (0.0, 0.0)
        self.soul = 2
        self.smear = None
        for k, v in kw.items():
            setattr(self, k, v)


def rot(p, about, a):
    x, y = p[0] - about[0], p[1] - about[1]
    c, s = math.cos(a), math.sin(a)
    return about[0] + x * c - y * s, about[1] + x * s + y * c


def add(p, d):
    return p[0] + d[0], p[1] + d[1]


def lerp(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def ik(shoulder, target, upper, fore, bend):
    sx, sy = shoulder
    tx, ty = target
    dx, dy = tx - sx, ty - sy
    d = max(1e-3, min(upper + fore - 0.05, math.hypot(dx, dy)))
    a = math.atan2(dy, dx)
    cos_b = max(-1.0, min(1.0, (upper * upper + d * d - fore * fore) / (2 * upper * d)))
    b = math.acos(cos_b) * bend
    j = (sx + math.cos(a + b) * upper, sy + math.sin(a + b) * upper)
    ux, uy = tx - j[0], ty - j[1]
    ul = math.hypot(ux, uy) or 1.0
    end = (j[0] + ux / ul * min(fore, ul), j[1] + uy / ul * min(fore, ul))
    return j, end


def bone_frame(a, b, rest_a, rest_b):
    ra = math.atan2(rest_b[1] - rest_a[1], rest_b[0] - rest_a[0])
    na = math.atan2(b[1] - a[1], b[0] - a[0])
    return Frame(a[0], a[1], na - ra), rest_a


def local(pts, origin):
    return [(x - origin[0], y - origin[1]) for (x, y) in pts]


def S(lo, hi):
    return dict(lo=lo, hi=hi)


# =============================================================================================================================
# The Model (v2 sculpted plates, V-tapered rib lames, deep furnace arch, peaked cowl, chunky cog, 3-spiked angled pauldron)
# =============================================================================================================================

def model(p):
    parts = []
    pts = {}
    rx, ry = p.root
    pv = (p.pelvis[0] + rx, p.pelvis[1] + ry)
    waist = add(WAIST, pv)
    to = p.torso_off

    def T(q):
        return add(rot(add(q, pv), waist, p.lean), to)

    torso_frame = Frame(waist[0] + to[0], waist[1] + to[1], p.lean)

    def TP(name, shape, ramp, z, plane="mid", **kw):
        parts.append(Part(name, shape, ramp, z, frame=torso_frame, plane=plane, **kw))

    def tl(q):
        return q[0] - WAIST[0], q[1] - WAIST[1]

    def tls(points):
        return [tl(q) for q in points]

    # --- 1. Deeply shadowed V-tapered core waist + subtle mechanical flank ribs + recessed belly furnace cavity ---
    TP("body", Bevel(tls([(-12.2, -50.8), (5.2, -51.8), (3.4, -34.5), (-10.2, -34.5)]), bevel=1.3),
       STEEL, 30, **dict(DARK, lo=0, hi=2))
    TP("rib_l1", Tube(tls([(-11.2, -44.2), (-9.0, -42.8)]), [1.45, 1.35]), STEEL, 37.2, **PLATE, **S(1, 4))
    TP("rib_l2", Tube(tls([(-10.4, -39.8), (-8.4, -38.5)]), [1.40, 1.30]), STEEL, 37.3, **PLATE, **S(1, 4))
    TP("rib_r1", Tube(tls([(-0.8, -43.5), (4.4, -45.2)]), [1.65, 1.55]), STEEL, 37.4, **PLATE, **S(1, 5))
    TP("rib_r2", Tube(tls([(-1.0, -39.2), (3.8, -40.8)]), [1.55, 1.45]), STEEL, 37.5, **PLATE, **S(1, 4))
    TP("furnace_arch", Ell(*tl((-6.2, -42.6)), 4.6, 4.8, flat=0.4), STEEL, 37.8, **dict(DARK, lo=0, hi=2))

    # Far steel hip tasset
    TP("far_tasset", Bevel(tls([(-14.2, -34.5), (-9.2, -35.0), (-10.6, -27.0), (-15.6, -28.6)]), bevel=1.3, tilt=(-0.2, 0.0)),
       STEEL, 36, **PLATE, **S(1, 7))

    # --- 2. Wide Protruding Gothic "Demon-Visor" Breastplate (thick steel wing ridges below eye-slits!) ---
    TP("gorget", Ell(*tl((-6.5, -54.2)), 7.5, 3.0, flat=0.5), STEEL, 41.0, **DARK)
    TP("cuirass_left", Bevel(tls([(-15.0, -53.8), (-7.8, -54.6), (-7.8, -44.2), (-12.2, -45.4), (-15.2, -48.8)]),
                             bevel=1.7, tilt=(-0.24, -0.16)), STEEL, 42.0, **PLATE, **S(1, 8))
    TP("cuirass_right", Bevel(tls([(-8.0, -54.6), (4.6, -55.2), (5.2, -47.4), (0.8, -44.4), (-4.2, -45.8), (-8.0, -44.2)]),
                              bevel=1.8, tilt=(0.10, -0.16)), STEEL, 42.1, **PLATE, **S(1, 8))
    TP("cuirass_keel", Tube(tls([(-7.9, -53.4), (-7.9, -44.6)]), [1.35, 1.15]), STEEL, 42.5, **PLATE, **S(2, 8))

    # --- 3. Angled leather belt + Wide V-Chevron Shield Buckle ---
    TP("belt", Tube(tls([(-13.2, -35.2), (-5.6, -34.6), (7.4, -37.8)]), [1.65, 1.7, 1.65]), OAK, 44.0, mat="cloth",
       ambient=0.20, kd=0.72, **S(1, 4))
    TP("buckle_plate", Bevel(tls([(-9.8, -36.8), (-1.4, -36.8), (-1.8, -32.8), (-5.6, -28.8), (-9.4, -32.8)]),
                             bevel=1.3, tilt=(-0.1, -0.15)), BRASS, 44.6, mat="cloth", ambient=0.24, kd=0.74, **S(1, 4))

    pts["buckle"] = T((-5.6, -33.4))
    pts["slit_near"] = T((-2.0, -50.8))
    pts["slit_far"] = T((-11.8, -50.6))
    pts["grille"] = T((-6.2, -41.2))

    # --- 4. Wide Crimson Near-Hip Skirt (flap) & Long Forked-Swallowtail 3-Pleat Center Tabard ---
    ftop = T((0.5, -35.5))
    flap = [(-2.6, -34.4), (4.4, -36.4), (9.2, -37.6), (14.4, -26.4), (9.2, -27.2), (3.8, -29.4), (-1.0, -32.0)]
    ff = Frame(ftop[0], ftop[1], p.flap)
    parts.append(Part("flap", Bevel(local(flap, (0.5, -35.5)), bevel=1.3, strength=0.55), CLOTH, 43.6, frame=ff,
                      mat="cloth", ambient=0.26, kd=0.82, dither=0.04, **S(2, 7),
                      lines=([(2.2, 0.5), (7.0, 6.4)], [(5.8, -0.5), (11.0, 7.4)])))

    top = T((-5.6 + (5.5 if p.tabard < -0.6 else 0.0), -32.6))
    strip = [(-9.2, -32.6), (-2.0, -32.6), (-1.7, -18.5), (-1.8, -9.4), (-3.8, -9.8), (-4.6, -13.6),
             (-5.6, -9.6), (-6.6, -13.6), (-7.4, -9.8), (-9.3, -9.4), (-9.5, -18.5)]
    sf = Frame(top[0], top[1], p.tabard)
    tabard_z = 24.5 if p.tabard < -0.6 else 45.2
    parts.append(Part("tabard", Bevel(local(strip, (-5.6, -32.6)), bevel=1.2, strength=0.5), CLOTH, tabard_z, frame=sf,
                      mat="cloth", ambient=0.25, kd=0.80, dither=0.04, **S(2, 6),
                      lines=([(-1.8, 2.8), (-1.8, 20.5)], [(1.7, 2.8), (1.7, 20.5)])))

    # --- 5. Wide Triangular Peaked Gothic Crimson Hood & Sculpted Iron Skull-Mask ---
    neck = T(NECK)
    hf = Frame(neck[0] + p.head_off[0], neck[1] + p.head_off[1], p.lean + p.head)

    def hl(q):
        return q[0] - NECK[0], q[1] - NECK[1]

    def hls(points):
        return [hl(q) for q in points]

    # Wide triangular cowl peaking sharply at (-6.2, -72.8), flaring broadly to (-15.2, -60.2) and (+6.8, -61.4),
    # with a generous arched void opening so the full steel skull-mask sits cleanly inside!
    parts.append(Part("hood_right", Bevel(hls([(-6.2, -72.8), (1.0, -68.6), (6.8, -61.4), (4.8, -56.4), (-1.6, -53.4),
                                               (-7.6, -51.4), (-6.4, -66.2)]),
                                          bevel=1.0, tilt=(0.20, -0.18)), CLOTH, 49.8, frame=hf, mat="cloth",
                      ambient=0.23, kd=0.82, dither=0.04, **S(1, 6),
                      lines=(hls([(-2.4, -68.6), (3.0, -60.0)]), hls([(-0.2, -63.6), (3.6, -57.2)]))))
    parts.append(Part("hood_left", Bevel(hls([(-6.2, -72.8), (-11.2, -68.4), (-15.2, -60.2), (-13.4, -55.4),
                                              (-7.6, -51.4), (-7.4, -55.4), (-11.8, -61.0), (-7.8, -67.8)]),
                                         bevel=1.0, tilt=(-0.26, -0.24)), CLOTH, 50.0, frame=hf, mat="cloth",
                      ambient=0.29, kd=0.86, dither=0.04, **S(2, 7)))
    parts.append(Part("hood_void", Poly(hls([(-8.8, -66.8), (-5.2, -66.8), (-2.6, -61.4), (-3.0, -55.6),
                                             (-7.4, -53.6), (-10.8, -55.2), (-11.8, -61.0)])),
                      VOIDS, 50.5, frame=hf, outline=False, mat="cloth", ambient=0.999, kd=0.0, **S(1, 1)))
    parts.append(Part("hood_collar", Bevel(hls([(-13.2, -55.8), (-7.6, -51.2), (-1.0, -54.8), (-2.2, -56.8),
                                                (-7.6, -53.4), (-11.8, -57.0)]),
                                           bevel=1.0, tilt=(-0.05, 0.25)), CLOTH, 51.6, frame=hf, mat="cloth",
                      ambient=0.26, kd=0.84, dither=0.0, **S(2, 7)))

    pts["face"] = hf.to_world(*hl((-7.2, -60.6)))
    pts["hood_vent"] = hf.to_world(*hl((-3.6, -68.2)))

    # --- 6. Tall Chunky Hollow-Ring Half-Cog Far Pauldron (arching behind far elbow up past mid-hood!) ---
    def piece(rest_centre, off):
        c = T(rest_centre)
        return Frame(c[0] + off[0], c[1] + off[1], p.lean + off[2])

    cf = piece((-11.2, -52.2 - p.pauldron_lift), p.cog_off)
    parts.append(Part("far_pauldron", HollowCog(0.0, 0.0, 3.2, 5.0, 7.4, 10.2, 13.8, 8, phase=0.16), STEEL, 12,
                      frame=cf, plane="far", ambient=0.12, kd=0.58, ks=0.62, sky=0.32, **S(1, 8)))

    # --- 7. Massive Angled 3-Spiked Domed Juggernaut Near Pauldron (true spherical 3D dome shading!) ---
    nf = piece((12.2, -57.6 - p.pauldron_lift), p.pauldron_off)
    dome = Union(
        Ell(1.4, -0.8, 10.2, 6.4, flat=0.08),
        Bevel([(-7.8, -2.6), (-2.6, -6.2), (6.4, -5.0), (11.8, 3.6), (4.6, 4.6), (-3.4, 6.6), (-7.6, 3.2)],
              bevel=2.6, tilt=(-0.14, -0.18), strength=0.9),
    )
    bot_rim = Tube([(-7.4, 3.2), (-3.2, 6.6), (4.6, 4.6), (12.2, 3.8)], [1.7, 1.9, 1.75, 1.7])
    in_rim = Tube([(-7.8, -3.8), (-8.4, -0.2), (-7.4, 3.2)], [1.55, 1.7, 1.6])
    parts.append(Part("near_pauldron", dome, STEEL, 62.0, frame=nf, plane="near", ambient=0.07, kd=0.52, ks=0.68, sky=0.28,
                      **S(1, 8), horizon=0.18))
    parts.append(Part("near_rim", bot_rim, STEEL, 62.6, frame=nf, plane="near", ambient=0.12, kd=0.58, ks=0.70, sky=0.36,
                      **S(2, 8), spots=((-3.0, 6.4, 0.8, 0.8, 2), (4.4, 4.6, 0.8, 0.8, 2), (10.2, 3.9, 0.8, 0.8, 2))))
    parts.append(Part("near_inner_rim", in_rim, STEEL, 62.7, frame=nf, plane="near", ambient=0.12, kd=0.58, ks=0.68, sky=0.34,
                      **S(2, 8), spots=((-8.0, -1.6, 0.75, 0.75, 2), (-7.6, 1.8, 0.75, 0.75, 2))))

    # Dark base mounting collars + 3 bold conical steel horns!
    parts.append(Part("collar_inner", Ell(-5.2, -5.2, 2.5, 1.6, flat=0.3), STEEL, 61.1, frame=nf, plane="near", **DARK))
    parts.append(Part("spike_inner", Spike((-5.2, -5.4), (-7.4, -10.2), 2.4), STEEL, 61.2, frame=nf, plane="near",
                      ambient=0.13, kd=0.60, ks=0.68, glint=False, **S(1, 8)))

    parts.append(Part("collar_top", Ell(1.0, -6.6, 4.0, 2.0, flat=0.3), STEEL, 61.3, frame=nf, plane="near", **DARK))
    parts.append(Part("spike_top", Spike((1.0, -6.8), (1.6, -14.6), 3.9), STEEL, 61.5, frame=nf, plane="near",
                      ambient=0.15, kd=0.64, ks=0.72, glint=False, **S(1, 9)))

    parts.append(Part("collar_back", Ell(7.6, -3.4, 2.9, 2.1, flat=0.3), STEEL, 61.2, frame=nf, plane="near", **DARK))
    parts.append(Part("spike_back", Spike((7.6, -3.6), (13.4, -8.2), 2.9), STEEL, 61.4, frame=nf, plane="near",
                      ambient=0.14, kd=0.62, ks=0.70, glint=False, **S(1, 8)))

    pts["slit"] = nf.to_world(-1.8, 1.0)
    pts["pauldron_glow"] = nf.to_world(-6.8, 6.2)
    pts["near_pauldron"] = nf.to_world(0.0, 0.0)
    pts["cog"] = cf.to_world(0.0, 0.0)

    # --- 8. Arms: Segmented Bicep Lames, Angular Trapezoidal Vambraces, Tall Forearm Blade-Spike & Articulated Claws ---
    def arm(side, shoulder_rest, hand, bend, claw, plane, zb, dim):
        sh = T(shoulder_rest)
        elbow, fist = ik(sh, hand, UPPER_ARM, FORE_ARM, bend)
        rest_el, rest_fist = ik(shoulder_rest, REST[side + "_hand"], UPPER_ARM, FORE_ARM, bend)
        uf, uo = bone_frame(sh, elbow, shoulder_rest, rest_el)
        ff, fo = bone_frame(elbow, fist, rest_el, rest_fist)
        hi = 8 - dim
        near = side == "near"

        parts.append(Part(side + "_upper", Tube(local([shoulder_rest, rest_el], uo), [3.8 if near else 3.3, 3.4 if near else 2.9]),
                          STEEL, zb, frame=uf, plane=plane, **dict(DARK, hi=4, kd=0.40)))
        if near:
            b0, b1 = lerp(shoulder_rest, rest_el, 0.40), lerp(shoulder_rest, rest_el, 0.72)
            parts.append(Part("near_lame", Tube(local([b0, b1], uo), [4.1, 3.8]), STEEL, zb + 0.6,
                              frame=uf, plane=plane, **PLATE, **S(1, 6)))
        el = local([rest_el], uo)[0]
        parts.append(Part(side + "_elbow", Ell(el[0], el[1], 3.5 if near else 3.0, 3.1 if near else 2.7, flat=0.2),
                          STEEL, zb + 1.4, frame=uf, plane=plane, **PLATE, **S(1, 6)))

        # Angular trapezoidal bevelled forearm vambrace (crisp armored plates instead of a round balloon!)
        el_f = local([rest_el], fo)[0]
        fr = local([rest_fist], fo)[0]
        ax_f, ay_f = fr[0] - el_f[0], fr[1] - el_f[1]
        fl = math.hypot(ax_f, ay_f) or 1.0
        ux, uy = ax_f / fl, ay_f / fl
        px_n, py_n = -uy, ux  # perpendicular outward (+x for downward-pointing forearm)
        if near and px_n < 0:
            px_n, py_n = -px_n, -py_n
        elif not near and px_n > 0:
            px_n, py_n = -px_n, -py_n

        def fpt(along, out_w):
            return el_f[0] + ux * (fl * along) + px_n * out_w, el_f[1] + uy * (fl * along) + py_n * out_w

        w_top = 3.5 if near else 3.1
        w_bot = 4.9 if near else 4.2
        zf = 63.0 if near else zb
        vam_poly = [fpt(0.10, -w_top * 0.92), fpt(0.08, w_top), fpt(0.62, w_bot), fpt(0.62, -w_bot * 0.90)]
        parts.append(Part(side + "_vambrace", Bevel(vam_poly, bevel=1.6, strength=0.85), STEEL, zf + 1.0,
                          frame=ff, plane=plane, **PLATE, **S(1, hi),
                          lines=([fpt(0.20, -1.1), fpt(0.54, -1.3)], [fpt(0.20, 1.4), fpt(0.54, 1.7)])))
        parts.append(Part(side + "_cuff", Tube([fpt(0.60, -w_bot * 0.78), fpt(0.60, w_bot * 0.85)], [1.65, 1.65]),
                          STEEL, zf + 2.6, frame=ff, plane=plane, **PLATE, **S(2, hi)))

        if near:
            # Bold upward-swept forearm blade-spike + secondary lower barb (matching Prompt 1 & Prompt 2!)
            parts.append(Part("spike_arm", Spike(fpt(0.24, w_top * 0.82),
                                                 (fpt(0.24, w_top * 0.82)[0] + px_n * 3.8 - ux * 6.8,
                                                  fpt(0.24, w_top * 0.82)[1] + py_n * 3.8 - uy * 6.8), 2.8),
                              STEEL, zf + 1.6, frame=ff, plane=plane, ambient=0.14, kd=0.62, ks=0.72, **S(1, 8)))
            parts.append(Part("spike_arm2", Spike(fpt(0.46, w_bot * 0.82),
                                                  (fpt(0.46, w_bot * 0.82)[0] + px_n * 2.6 - ux * 3.2,
                                                   fpt(0.46, w_bot * 0.82)[1] + py_n * 2.6 - uy * 3.2), 1.9),
                              STEEL, zf + 1.5, frame=ff, plane=plane, ambient=0.13, kd=0.60, ks=0.68, **S(1, 8)))

        # Hand: separated cleanly below the rolled cuff with dark outlined fingers!
        fx_, fy_ = fr
        if claw:
            palm = [fpt(0.68, -3.6), fpt(0.68, 3.6), fpt(0.92, 4.0), fpt(1.00, 1.6), fpt(0.96, -3.2)]
            parts.append(Part(side + "_palm", Bevel(palm, bevel=1.2), STEEL, zf + 2.2, frame=ff, plane=plane,
                              **PLATE, **S(1, hi - 1)))
            # Opposing inner thumb (-px_n) + 3 spaced outer curved talons (+px_n) with distinct z so dark creases separate them!
            thumb = Tube([fpt(0.84, -3.0), fpt(1.02, -5.0), fpt(1.22, -3.8)], [1.45, 1.25, 0.90])
            f1 = Tube([fpt(0.96, -0.8), fpt(1.18, -0.4), fpt(1.36, -1.5)], [1.35, 1.15, 0.85])
            f2 = Tube([fpt(0.95, 1.5), fpt(1.18, 2.0), fpt(1.36, 0.9)], [1.35, 1.15, 0.85])
            flist = [thumb, f1, f2]
            if near:
                f3 = Tube([fpt(0.90, 3.6), fpt(1.12, 4.2), fpt(1.28, 3.1)], [1.25, 1.05, 0.80])
                flist.append(f3)
            for idx_f, fg_shape in enumerate(flist):
                parts.append(Part(side + "_fingers", fg_shape, STEEL, zf + 2.8 + idx_f * 0.25, frame=ff, plane=plane,
                                  **PLATE, **S(1, hi - 1)))
        else:
            hw, hh = (4.8, 4.6) if near else (4.2, 4.2)
            box = [(fx_ - hw + 1.2, fy_ - hh + 0.8), (fx_ + hw - 1.0, fy_ - hh + 0.8), (fx_ + hw, fy_ - hh + 2.0),
                   (fx_ + hw, fy_ + hh - 1.2), (fx_ + hw - 1.2, fy_ + hh), (fx_ - hw + 1.0, fy_ + hh),
                   (fx_ - hw, fy_ + hh - 1.2), (fx_ - hw, fy_ - hh + 2.0)]
            knuckle = fy_ - hh * 0.05
            fingers = [[(fx_ + dx, knuckle + 1.0), (fx_ + dx, fy_ + hh - 0.6)] for dx in (-hw * 0.5, 0.0, hw * 0.5)]
            parts.append(Part(side + "_hand", Bevel(box, bevel=1.5, strength=0.82), STEEL, zf + 2.4, frame=ff, plane=plane,
                              **PLATE, **S(1, hi), lines=[[(fx_ - hw + 0.6, knuckle), (fx_ + hw - 0.6, knuckle)]] + fingers))

        pts[side + "_fist"] = fist
        pts[side + "_elbow"] = elbow
        return fist

    arm("far", SH_FAR, p.far_hand, p.far_bend, p.far_claw, "far", 14, 1)
    arm("near", SH_NEAR, p.near_hand, p.near_bend, p.near_claw, "near", 56, 0)

    # --- 9. Thick Juggernaut Legs: Multi-Lame Cuisses, Bevelled Knee-Cops + Side Hinge, Flared Greaves & Wide Sabatons ---
    def leg(side, hip_rest, foot, toe, zb, r_thigh, r_shin, shift):
        near = side == "near"
        hip = add(add(hip_rest, pv), shift)
        knee, ankle = ik(hip, foot, THIGH, SHIN, 1)
        rest_knee, rest_ankle = ik(hip_rest, REST[side + "_foot"], THIGH, SHIN, 1)
        tf, to_ = bone_frame(hip, knee, hip_rest, rest_knee)
        sf_, so = bone_frame(knee, ankle, rest_knee, rest_ankle)

        parts.append(Part(side + "_thigh", Tube(local([hip_rest, rest_knee], to_), [r_thigh, r_thigh * 0.90]), STEEL,
                          zb, frame=tf, **DARK))
        ca0, ca1 = lerp(hip_rest, rest_knee, 0.14), lerp(hip_rest, rest_knee, 0.44)
        cb0, cb1 = lerp(hip_rest, rest_knee, 0.48), lerp(hip_rest, rest_knee, 0.80)
        parts.append(Part(side + "_cuisse1", Tube(local([ca0, ca1], to_), [r_thigh * 0.96, r_thigh * 0.92]), STEEL, zb + 0.4,
                          frame=tf, **PLATE, **S(1, 6)))
        parts.append(Part(side + "_cuisse2", Tube(local([cb0, cb1], to_), [r_thigh * 0.92, r_thigh * 0.88]), STEEL, zb + 0.8,
                          frame=tf, **PLATE, **S(1, 7)))

        # Thick flared armored shin greave (wider bevelled front plate + rear calf guard)
        g0, g1 = lerp(rest_knee, rest_ankle, 0.14), lerp(rest_knee, rest_ankle, 0.88)
        lg0, lg1 = local([g0], so)[0], local([g1], so)[0]
        parts.append(Part(side + "_shin", Tube([lg0, lg1], [r_shin * 1.06, r_shin * 0.90]), STEEL, zb + 1.0,
                          frame=sf_, **PLATE, **S(1, 7), lines=([(lg0[0] - 0.8, lg0[1]), (lg1[0] - 0.6, lg1[1])],)))

        # Round bevelled knee-cop + mechanical outer-side hinge pod on near knee
        kn = local([rest_knee], to_)[0]
        kr = r_thigh * (0.98 if near else 0.90)
        if near:
            parts.append(Part("near_hinge", Ell(kn[0] + kr * 0.92, kn[1] + 0.8, 2.4, 2.8, flat=0.2), STEEL, zb + 1.8,
                              frame=tf, **PLATE, **S(1, 7)))
        parts.append(Part(side + "_knee", Ell(kn[0] - 0.6, kn[1], kr, kr * 0.94, flat=0.14), STEEL, zb + 2.4,
                          frame=tf, ambient=0.12, kd=0.58, ks=0.72, sky=0.32, **S(1, 8), horizon=0.14))

        # Wide rolled ankle cuff + substantial steel-and-crimson armored sabaton!
        # In 3/4 standing poses (lean >= -0.20), the near foot steps outward (+x) matching Prompt 1;
        # during forward sprints/lunges (lean < -0.20), both boots point forward (-x) matching Prompt 2!
        bf = Frame(ankle[0], ankle[1], toe)
        out_dir = 1.0 if (near and p.lean >= -0.20) else -1.0
        cuff = Tube([(-3.5, -0.6), (3.5, -0.6)], [1.65, 1.65])
        if out_dir > 0:
            heel = [(-4.4, 0.2), (1.0, -0.2), (1.2, 4.6), (-4.6, 4.6)]
            toe_cap = [(-1.2, 0.6), (3.8, 0.4), (6.6, 2.0), (7.0, 4.6), (-1.4, 4.6)]
            glint_x = 2.8
        else:
            heel = [(-0.8, -0.2), (4.8, 0.4), (5.0, 4.6), (-1.2, 4.6)]
            toe_cap = [(-7.4, 4.6), (-7.0, 2.0), (-4.0, 0.4), (1.2, 0.6), (1.4, 4.6)]
            glint_x = -3.6
        parts.append(Part(side + "_boot_heel", Bevel(heel, bevel=1.2), STEEL, zb + 2.8, frame=bf, **PLATE, **S(1, 6)))
        parts.append(Part(side + "_boot_toe", Bevel(toe_cap, bevel=1.4, tilt=(-0.14, -0.22)), CLOTH, zb + 3.1, frame=bf,
                          mat="cloth", ambient=0.22, kd=0.72, dither=0.0, **S(1, 6)))
        parts.append(Part(side + "_ankle_cuff", cuff, STEEL, zb + 3.5, frame=bf, **PLATE, **S(2, 8)))

        pts[side + "_ankle"] = ankle
        pts[side + "_knee"] = knee
        pts[side + "_toe_glint"] = bf.to_world(glint_x, 2.4)

    leg("far", HIP_FAR, add(p.far_foot, (rx, ry)), p.far_toe, 20, 4.9, 4.3, p.far_hip)
    leg("near", HIP_NEAR, add(p.near_foot, (rx, ry)), p.near_toe, 26, 5.4, 4.8, p.near_hip)
    return parts, pts


# =============================================================================================================================
# Hand-placed detail stamps
# =============================================================================================================================

def stamp(planes, glow, p, pts):
    mid, near = planes["mid"], planes["near"]

    def put(cv, x, y, c, g=False):
        q = (int(math.floor(x)), int(math.floor(y)))
        if q in cv:
            cv[q] = c
            if g:
                glow[q] = c
            else:
                glow.pop(q, None)

    s = p.soul
    lift = {0: -4, 1: -2, 2: 0, 3: 1}[min(3, max(0, s))]

    # 1. Sculpted Steel Skull-Mask inside the peaked hood opening (only inside VOID cavity; face-down shadow when collapsed!)
    fx, fy = pts["face"]
    void_mask = {q for q, col in mid.items() if col == VOID}
    if p.lean < -0.65 and s == 0:
        SKULL = (
            ".1221.",
            "12321.",
            ".121..",
        )
        sx_off, sy_off = -2.5, -1.5
    elif p.lean < -0.20:
        SKULL = (
            ".35763.",
            "20e70e2",
            "2038023",
            "3578652",
            "0g0G0g1",
            "0G0W0g.",
            ".g1G1..",
        )
        sx_off, sy_off = -3.8, -3.5
    else:
        SKULL = (
            ".357642.",
            "2478753.",
            "10e70e2.",
            "2038023.",
            "3578753.",
            "1g0G0g2.",
            "0G0W0G1.",
            ".g1G1g..",
        )
        sx_off, sy_off = -3.8, -4.0
    for r, row in enumerate(SKULL):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            q = (int(math.floor(fx + c + sx_off)), int(math.floor(fy + r + sy_off)))
            if q not in void_mask:
                continue
            if ch.isdigit():
                put(mid, q[0], q[1], STEEL[int(ch)])
            elif s > 0:
                base_k = 7 if ch == "W" else (6 if ch in ("e", "G") else 4)
                put(mid, q[0], q[1], FEL[max(2, min(7, base_k + lift))], True)
            else:
                put(mid, q[0], q[1], STEEL[1])
    if p.lean < -0.20 and s > 0:
        vx_, vy_ = pts["hood_vent"]
        put(mid, vx_, vy_, FEL[max(2, min(6, 5 + lift))], True)
        put(mid, vx_, vy_ + 1, FEL[max(1, min(5, 3 + lift))], True)

    # 2. Breastplate diagonal demon-visor eye-slits set inside deep dark cavities!
    nx, ny = pts["slit_near"]
    NEAR_SLIT = ((-2, 1, 5), (-1, 1, 7), (-1, 0, 6), (0, 0, 7), (1, -1, 6), (2, -2, 5))
    for dx, dy, _ in NEAR_SLIT:
        for ox_, oy_ in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (0, 2)):
            put(mid, nx + dx + ox_, ny + dy + oy_, STEEL[0] if oy_ <= 0 else STEEL[1])
    for dx, dy, k in NEAR_SLIT:
        if s > 0:
            put(mid, nx + dx, ny + dy, FEL[max(2, min(7, k + lift))], True)
        else:
            put(mid, nx + dx, ny + dy, STEEL[0])

    ex, ey = pts["slit_far"]
    FAR_SLIT = ((-1, -1, 4), (-1, 0, 5), (0, 0, 7), (0, 1, 5))
    for dx, dy, _ in FAR_SLIT:
        for ox_, oy_ in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            put(mid, ex + dx + ox_, ey + dy + oy_, STEEL[0] if oy_ <= 0 else STEEL[1])
    for dx, dy, k in FAR_SLIT:
        if s > 0:
            put(mid, ex + dx, ey + dy, FEL[max(2, min(7, k + lift))], True)
        else:
            put(mid, ex + dx, ey + dy, STEEL[0])

    # 3. Recessed Abdominal Furnace: arched 3-bar glowing fel-green core (compact side-core during deep forward charge!)
    gx, gy = pts["grille"]
    if p.lean < -0.20:
        FURNACE = (
            ".0000.",
            "04650.",
            "06760.",
            "04640.",
            ".0000.",
        )
        fx_off, fy_off = -3.2, -2.4
    else:
        FURNACE = (
            ".00000.",
            "0406040",
            "0507050",
            "0507050",
            "0305030",
            ".00000.",
        )
        fx_off, fy_off = -3.5, -2.8
    for r, row in enumerate(FURNACE):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = gx + c + fx_off, gy + r + fy_off
            if ch == "0":
                put(mid, x, y, STEEL[0])
            elif s > 0:
                put(mid, x, y, FEL[max(2, min(7, int(ch) + lift))], True)
            else:
                put(mid, x, y, STEEL[1])

    # 4. Wide 8x7 Steel-Crowned Bronze V-Chevron Shield Buckle + green under-gem!
    bx, by = pts["buckle"]
    BUCKLE = (
        ((-3, -3), STEEL[5]), ((-2, -3), STEEL[7]), ((-1, -3), STEEL[8]), ((0, -3), STEEL[9]), ((1, -3), STEEL[8]), ((2, -3), STEEL[6]), ((3, -3), STEEL[4]),
        ((-4, -2), STEEL[4]), ((-3, -2), BRASS[3]), ((-2, -2), STEEL[0]), ((-1, -2), STEEL[0]), ((0, -2), STEEL[1]), ((1, -2), STEEL[0]), ((2, -2), BRASS[2]), ((3, -2), STEEL[3]),
        ((-4, -1), OAK[3]),   ((-3, -1), BRASS[4]), ((-2, -1), BRASS[3]), ((-1, -1), STEEL[0]), ((0, -1), STEEL[7]), ((1, -1), BRASS[2]), ((2, -1), OAK[2]),   ((3, -1), OAK[1]),
        ((-3, 0), OAK[3]),    ((-2, 0), BRASS[4]),  ((-1, 0), BRASS[3]),  ((0, 0), STEEL[8]),   ((1, 0), BRASS[2]),  ((2, 0), OAK[2]),
        ((-2, 1), OAK[2]),    ((-1, 1), BRASS[3]),  ((0, 1), STEEL[7]),   ((1, 1), OAK[2]),
        ((-1, 2), OAK[1]),    ((0, 2), STEEL[6]),
    )
    for (dx, dy), col in BUCKLE:
        put(mid, bx + dx, by + dy, col)
    if s > 0:
        put(mid, bx, by + 3, FEL[max(2, min(6, 5 + lift))], True)

    # 5. Near Pauldron sculpted dark eye-scar emblem & fel-green under-armpit leak!
    sx, sy = pts["slit"]
    for dx, dy, col in ((-2, -1, STEEL[2]), (-1, -1, STEEL[0]), (0, -1, STEEL[1]),
                        (-2, 0, STEEL[0]), (-1, 0, STEEL[8]), (0, 0, STEEL[0]), (1, 0, STEEL[2]),
                        (-1, 1, STEEL[0]), (0, 1, STEEL[0]), (1, 1, STEEL[4])):
        put(near, sx + dx, sy + dy, col)
    if s > 0:
        px_g, py_g = pts["pauldron_glow"]
        put(mid, px_g, py_g, FEL[max(2, min(6, 5 + lift))], True)
        put(mid, px_g + 1, py_g, FEL[max(1, min(5, 3 + lift))], True)

    # 6. Near Knee-Cop subtle fel-green rune core & boot toe-highlight bar!
    if s > 0:
        kx, ky = pts["near_knee"]
        put(mid, kx - 0.5, ky, FEL[max(2, min(5, 4 + lift))], True)
    for tkey in ("far_toe_glint", "near_toe_glint"):
        tx, ty = pts[tkey]
        put(mid, tx - 1, ty, CLOTH[6])
        put(mid, tx, ty, STEEL[7])
        put(mid, tx + 1, ty, CLOTH[5])


# =============================================================================================================================
# Rendering
# =============================================================================================================================

def render_pose(p):
    parts, pts = model(p)
    for (plane, a, b, r, z) in (p.smear or ()):
        parts.append(Part("smear", Tube([a, b], [0.4, r * 0.42]), STEEL, z, plane=plane, mat="cloth", outline=False,
                          ambient=0.62, kd=0.45, dither=0.0, lo=6, hi=8))
    planes = {}
    glow = {}
    for plane in ("far", "mid", "near"):
        sel = [q for q in parts if q.plane == plane]
        px, gl, _ = render(sel, CELL, CELL, OX, OY)
        planes[plane] = dict(px)
        for q, c in gl.items():
            glow[q] = c
    cpts = {k: (v[0] + OX, v[1] + OY) if len(v) == 2 else v for k, v in pts.items()}
    stamp(planes, glow, p, cpts)
    if p.clamp:
        low = max((y for pl in planes.values() for (_, y) in pl), default=OY)
        if low > OY:
            d = low - OY
            planes = {k: {(x, y - d): c for (x, y), c in v.items()} for k, v in planes.items()}
            glow = {(x, y - d): c for (x, y), c in glow.items()}
            cpts = {k: (v[0], v[1] - d) if len(v) == 2 else v for k, v in cpts.items()}
    if p.joint_glow and p.soul > 0:
        for key, plane in (("far_elbow", "far"), ("near_elbow", "near")):
            ex, ey = cpts[key]
            cells = ((0, 0, 6), (1, 0, 4), (0, 1, 4), (-1, 0, 3), (0, -1, 3)) if p.joint_glow >= 2 else ((0, 0, 5), (1, 0, 3))
            for (dx, dy, k) in cells:
                q = (int(math.floor(ex)) + dx, int(math.floor(ey)) + dy)
                if q in planes[plane]:
                    planes[plane][q] = FEL[k]
                    glow[q] = FEL[k]
    return planes, glow, cpts


def to_image(px, scale=1, bg=None):
    img = Image.new("RGBA", (CELL * scale, CELL * scale), bg or (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < CELL and 0 <= y < CELL:
            img.paste(tuple(c) + (255,), (x * scale, y * scale, x * scale + scale, y * scale + scale))
    return img


def composite(planes):
    out = {}
    for plane in ("far", "mid", "near"):
        out.update(planes[plane])
    return out


# =============================================================================================================================
# Animations (80 frames)
# =============================================================================================================================

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


def blend(pa, pb, t, **over):
    q = Pose()
    for k in ("root", "pelvis", "lean", "head", "head_off", "far_hand", "near_hand", "far_foot", "near_foot", "far_toe",
              "near_toe", "tabard", "flap", "pauldron_lift", "far_hip", "near_hip", "pauldron_off", "cog_off", "torso_off"):
        setattr(q, k, mix(getattr(pa, k), getattr(pb, k), t))
    q.far_claw = pa.far_claw if t < 0.5 else pb.far_claw
    q.near_claw = pa.near_claw if t < 0.5 else pb.near_claw
    q.clamp = pa.clamp or pb.clamp
    q.soul = pa.soul if t < 0.5 else pb.soul
    q.joint_glow = pa.joint_glow if t < 0.5 else pb.joint_glow
    for k, v in over.items():
        setattr(q, k, v)
    return q


def whole(p):
    p.pelvis = (round(p.pelvis[0]), round(p.pelvis[1]))
    p.torso_off = (round(p.torso_off[0]), round(p.torso_off[1]))
    p.root = (round(p.root[0]), round(p.root[1]))
    return p


IDLE_F, WALK_F, RUN_F = 6, 8, 8
WALK_STEP = 4
RUN_STEP = 7


def idle_frames():
    out = []
    rise = [0, 0, 1, 1, 1, 0]
    sway = [0.0, 0.025, 0.045, 0.025, 0.0, -0.02]
    for i in range(IDLE_F):
        r = rise[i]
        out.append(Pose(pelvis=(0, -r), far_hand=add(REST["far_hand"], (0, -r)), near_hand=add(REST["near_hand"], (0, -r)),
                        tabard=sway[i], flap=sway[(i + 5) % IDLE_F] * 0.8))
    return out


def walk_frames():
    near_x = [-7, -3, 1, 5, 9, 6, 1, -4]
    near_lift = [0, 0, 0, 0, 0, 3, 5, 3]
    far_x = [3, 0, -5, -10, -14, -10, -6, -2]
    far_lift = [0, 3, 5, 3, 0, 0, 0, 0]
    bob = [2, 1, -1, 0, 2, 1, -1, 0]
    out = []
    for i in range(WALK_F):
        t = i / WALK_F
        c = math.cos(2 * math.pi * t)
        sw = math.sin(2 * math.pi * t)
        b = bob[i]
        p = Pose(pelvis=(-1, b),
                 near_foot=(near_x[i], -5.0 - near_lift[i]), far_foot=(far_x[i], -5.0 - far_lift[i]),
                 near_toe=(-0.3 if i == 5 else 0.15 if i == 7 else 0.0), far_toe=(-0.3 if i == 1 else 0.15 if i == 3 else 0.0),
                 near_hip=(-1.5 * c, 0.0), far_hip=(1.5 * c, 0.0),
                 near_hand=(21 + 5 * c, -28 - 1.5 * c * c + b), far_hand=(-21 - 5 * c, -28.5 - 1.5 * c * c + b),
                 tabard=-0.05 * sw - 0.04, flap=-0.04 * math.sin(2 * math.pi * t - 0.9) - 0.02)
        out.append(whole(p))
    return out


def run_frames():
    """A heavy armoured jog (0.61.0, user, 2026-12-21: "His walk/running animation should also be a bit slower (just the animation
    not the speed, so he feels a bit heavier and not cartoonishly fast walking)"): two long strides over 8 frames at 7 art px a
    frame (14 game px: 112 a cycle; 0.58.1 ran 6 frames of 12 px, 72), so at his unchanged 4.6 px a tick the legs turn 36%
    slower. Each foot stays down half the cycle (contact, load, drive, push-off: 7 px back a frame, exactly the body's step, so
    nothing slides) and swings through the other half (the lift, the knee passing high, the reach, the drop); the body sinks into
    each loading frame (the weight) and rises off the push-off. The arms pump against the legs and the tabard streams behind:
    the prompt's sprint (the lean, the bent near arm, its fist) is kept. The far foot runs half a cycle behind; its stance sits
    12.5 px further forward, under its own hip (the three-quarter view puts the far hip 15 px ahead of the near one), so both
    planted feet stay within reach of their legs (checked: every planted ankle lands on its target)."""
    near_ft = [(-9.0, -4.5), (-2.0, -4.5), (5.0, -4.5), (12.0, -5.0),          # contact, load, drive, push-off
               (15.5, -9.0), (7.0, -14.0), (-4.5, -13.0), (-11.5, -8.0)]       # lift, pass, reach, drop
    far_ft = [(-21.5, -4.5), (-14.5, -4.5), (-7.5, -4.5), (-0.5, -5.0),
              (2.5, -9.0), (-6.5, -14.0), (-17.0, -13.0), (-24.0, -8.0)]
    near_toe = [0.0, 0.0, -0.15, -0.55, -0.70, -0.35, 0.05, 0.20]
    bob = [1, 3, 2, 0, 1, 3, 2, 0]
    out = []
    for i in range(RUN_F):
        t = i / RUN_F
        c = math.cos(2 * math.pi * t)
        s_ = math.sin(2 * math.pi * t)
        j = (i + RUN_F // 2) % RUN_F
        b = bob[i]
        p = Pose(lean=-0.26, pelvis=(-2, b + 2), head=0.10,
                 near_foot=near_ft[i], far_foot=far_ft[j],
                 near_toe=near_toe[i], far_toe=near_toe[j],
                 near_hip=(-2.2 * c, 0.0), far_hip=(2.4 * c, 0.0),
                 near_hand=(8.0 + 6.0 * c, -34.75 + 1.75 * c + b),
                 far_hand=(-17.25 - 5.25 * c, -34.75 - 2.25 * c + b),
                 near_claw=False, far_claw=True,
                 pauldron_off=(-0.5, 0.5, -0.14),
                 cog_off=(3.8, -1.8, 0.16),
                 tabard=-1.18 + 0.06 * s_, flap=-0.82 + 0.05 * s_,
                 joint_glow=1)
        out.append(whole(p))
    return out


WIDE = dict(far_foot=(-20.0, -5.0), near_foot=(16.0, -5.0), pelvis=(0.0, 2.0))


def P(base, **kw):
    d = dict(base)
    d.update(kw)
    return Pose(**d)


def grab_frames():
    reach = Pose(pelvis=(-1.0, -4.0), lean=-0.22, head=0.05, far_hand=(-36.0, -63.0), near_hand=(-20.0, -50.0),
                 far_foot=(-10.0, -12.0), near_foot=(11.0, -10.0), far_toe=0.3, near_toe=-0.4, soul=3, joint_glow=2,
                 far_claw=True, near_claw=True, tabard=0.45, flap=0.35, pauldron_lift=1)
    clutch = Pose(pelvis=(0.0, -4.0), lean=-0.1, far_hand=(-27.0, -52.0), near_hand=(-15.0, -54.0),
                  far_foot=(-11.0, -11.0), near_foot=(10.0, -11.0), far_toe=0.2, near_toe=-0.2, soul=3, joint_glow=1,
                  far_claw=False, near_claw=False, tabard=0.2, flap=0.15)
    return [whole(reach), whole(clutch)]


def summon_frames():
    lift = P(WIDE, torso_off=(1, 0), far_hand=(-20.0, -32.0), near_hand=(20.0, -42.0), soul=2)
    rise = P(WIDE, lean=0.06, far_hand=(-19.0, -33.0), near_hand=(18.0, -68.0), soul=3, pauldron_lift=1, joint_glow=1)
    high = P(WIDE, lean=0.1, head=0.12, far_hand=(-18.0, -34.0), near_hand=(16.0, -78.0), soul=3, pauldron_lift=1,
             joint_glow=2, tabard=-0.04)
    hold = P(WIDE, lean=0.1, head=0.12, far_hand=(-18.0, -35.0), near_hand=(16.0, -79.0), soul=3, pauldron_lift=1,
             joint_glow=2, tabard=-0.06, flap=-0.04)
    sweep = P(WIDE, lean=-0.08, torso_off=(-2, 0), far_hand=(-21.0, -32.0), near_hand=(-12.0, -45.0), soul=3, joint_glow=1,
              tabard=0.06)
    sweep.smear = (("near", (15.0, -72.0), (-6.0, -49.0), 4.0, 63),)
    hold.pelvis = (0.0, 1.0)
    settle = blend(sweep, P(WIDE), 0.6)
    return [whole(lift), whole(rise), whole(high), whole(hold), whole(sweep), whole(settle)]


def hadouken_frames():
    draw = P(WIDE, torso_off=(2, 0), pelvis=(2.0, 2.0), lean=0.05, far_hand=(1.0, -35.0), near_hand=(13.0, -34.0), soul=3,
             near_bend=-1, far_bend=-1, tabard=0.04)
    charge = P(WIDE, torso_off=(2, 1), pelvis=(3.0, 4.0), lean=0.08, far_hand=(2.0, -32.0), near_hand=(13.0, -31.0), soul=3,
               joint_glow=1, tabard=0.06)
    charge2 = P(WIDE, torso_off=(2, 1), pelvis=(3.0, 4.0), lean=0.08, far_hand=(2.0, -32.0), near_hand=(13.0, -31.0), soul=3,
                joint_glow=2, pauldron_lift=1, tabard=0.06)
    push = P(WIDE, torso_off=(-1, 1), pelvis=(0.0, 3.0), lean=-0.04, far_hand=(-26.0, -41.0), near_hand=(-9.0, -43.0), soul=3,
             joint_glow=2, tabard=-0.02)
    thrust = P(WIDE, torso_off=(-4, 1), pelvis=(-3.0, 3.0), lean=-0.14, far_hand=(-40.0, -45.0), near_hand=(-28.0, -47.0),
               far_foot=(-22.0, -5.0), soul=3, joint_glow=2, tabard=0.12, flap=0.08)
    push.smear = (("far", (-6.0, -37.0), (-22.0, -41.0), 3.6, 13), ("near", (7.0, -36.0), (-6.0, -42.0), 4.0, 63))
    hold = P(WIDE, torso_off=(-4, 1), pelvis=(-3.0, 3.0), lean=-0.14, far_hand=(-39.0, -45.0), near_hand=(-27.0, -47.0),
             far_foot=(-22.0, -5.0), soul=2, joint_glow=1, tabard=0.08, flap=0.05)
    recover = blend(hold, P(WIDE), 0.6)
    return [whole(q) for q in (draw, charge, charge2, push, thrust, hold, recover)]


def dash_punch_frames():
    def coil(fist_back):
        far = (-5.0, -37.0) if fist_back == "far" else (-25.0, -39.0)
        near = (7.0, -41.0) if fist_back == "far" else (21.0, -44.0)
        return P(WIDE, pelvis=(3.0, 5.0), lean=-0.32, head=0.08, far_hand=far, near_hand=near,
                 far_claw=False, near_claw=False, far_foot=(-21.0, -5.0), near_foot=(17.0, -5.0),
                 soul=3, joint_glow=1, tabard=0.12, flap=0.08, pauldron_lift=1 if fist_back == "near" else 0)

    def lunge(fist):
        if fist == "far":
            far, near = (-47.0, -40.0), (14.0, -36.0)
            smear = (("far", (-15.0, -40.0), (-41.0, -40.0), 4.4, 13),)
            lean = -0.48
        else:
            far, near = (-11.0, -34.0), (-33.0, -39.0)
            smear = (("near", (-6.0, -49.0), (-26.0, -41.0), 4.8, 63),)
            lean = -0.50
        q = Pose(pelvis=(-3.0, 3.0), lean=lean, head=0.14, torso_off=(-4, 1), far_hand=far, near_hand=near,
                 far_claw=False, near_claw=False,
                 far_foot=(-13.0, -8.5), near_foot=(20.0, -9.5), far_toe=-0.3, near_toe=-0.7, soul=3, joint_glow=2,
                 tabard=-1.02, flap=-0.72)
        q.smear = smear
        return q

    recover = P(WIDE, pelvis=(1.0, 3.0), lean=-0.16, far_hand=(-24.0, -37.0), near_hand=(10.0, -38.0),
                far_claw=False, near_claw=False, soul=2, tabard=0.2, flap=0.12)
    return [whole(q) for q in (coil("far"), lunge("far"), coil("near"), lunge("near"), recover)]


def flurry_frames():
    guard = P(WIDE, torso_off=(-1, 0), lean=-0.08, far_hand=(-25.0, -44.0), near_hand=(4.0, -47.0),
              far_claw=False, near_claw=False, soul=3)
    far_out = P(WIDE, torso_off=(-3, 1), lean=-0.12, far_hand=(-42.0, -45.0), near_hand=(7.0, -44.0),
                far_claw=False, near_claw=False, soul=3, joint_glow=2, far_hip=(-1.0, 0.0))
    far_out.smear = (("far", (-23.0, -45.0), (-38.0, -45.0), 3.8, 13),)
    mid = P(WIDE, torso_off=(-2, 0), lean=-0.10, far_hand=(-29.0, -44.0), near_hand=(-4.0, -47.0),
            far_claw=False, near_claw=False, soul=3, joint_glow=1)
    near_out = P(WIDE, torso_off=(-4, 1), lean=-0.20, far_hand=(-20.0, -37.0), near_hand=(-29.0, -44.0),
                 far_claw=False, near_claw=False, soul=3, joint_glow=2, near_hip=(-1.0, 0.0), pauldron_lift=1)
    near_out.smear = (("near", (-6.0, -47.0), (-23.0, -44.5), 4.4, 63),)
    mid2 = P(WIDE, torso_off=(-2, 0), lean=-0.12, far_hand=(-28.0, -43.0), near_hand=(-6.0, -47.0),
             far_claw=False, near_claw=False, soul=3, joint_glow=1)
    end = blend(guard, P(WIDE), 0.6)
    return [whole(q) for q in (guard, far_out, mid, near_out, mid2, end)]


def slam_frames():
    """The slam, 11 frames (0.61.0, user: "his slam animation ... has to feel more impactfull instead of feeling like he is casualy
    puting the player down"): crouch, raise and apex as before; a wind-up that arches him back past the apex (the anticipation:
    the held player swung behind his hood); the swing down in two smeared frames (high in front, then low); the impact buried at
    his feet in a deep crouch, the cloth thrown forward by the stop and the pauldron jolted; a rebound frame as the hit shakes up
    through him; then the hold, the rise and the settle (0.58.1's). Key frames: SlamApex 2, SlamWindup 3, SlamSwing 4,
    SlamSwing2 5, SlamImpact 6, SlamRebound 7, SlamHold 8."""
    crouch = Pose(pelvis=(1.0, 3.0), lean=-0.10, far_hand=(-17.0, -36.0), near_hand=(11.0, -37.0),
                  far_claw=False, near_claw=False, far_foot=(-15.5, -4.5), near_foot=(15.5, -4.5))
    raise_ = Pose(pelvis=(0.0, -1.0), lean=0.06, far_hand=(-12.0, -71.0), near_hand=(5.0, -73.0),
                  far_claw=False, near_claw=False, far_foot=(-15.5, -4.5), near_foot=(15.5, -4.5),
                  pauldron_lift=1, soul=3, joint_glow=1)
    apex = Pose(pelvis=(1.0, -2.0), lean=0.12, far_hand=(-10.0, -77.0), near_hand=(6.0, -78.0),
                far_claw=False, near_claw=False, far_foot=(-15.5, -4.5), near_foot=(15.5, -4.5),
                pauldron_lift=1, soul=3, joint_glow=2)
    windup = Pose(pelvis=(3.0, 1.0), lean=0.32, head=0.16, far_hand=(1.0, -75.0), near_hand=(16.0, -72.0),
                  far_claw=False, near_claw=False, far_foot=(-16.0, -4.5), near_foot=(15.5, -4.5),
                  pauldron_lift=1, soul=3, joint_glow=2, tabard=-0.14, flap=-0.08)
    swing = Pose(pelvis=(-1.0, 1.0), lean=-0.16, far_hand=(-27.0, -62.0), near_hand=(-17.0, -64.0),
                 far_claw=False, near_claw=False, far_foot=(-16.0, -4.5), near_foot=(15.5, -4.5),
                 soul=3, joint_glow=2, tabard=0.04)
    swing.smear = (("far", (0.0, -73.0), (-24.0, -63.0), 4.2, 13), ("near", (14.0, -70.0), (-15.0, -64.0), 4.8, 63))
    swing2 = Pose(pelvis=(-2.0, 4.0), lean=-0.42, head=0.06, far_hand=(-32.0, -32.0), near_hand=(-23.0, -33.0),
                  far_claw=False, near_claw=False, far_foot=(-16.5, -4.5), near_foot=(15.5, -4.5),
                  soul=3, joint_glow=1, tabard=0.18, flap=0.10)
    swing2.smear = (("far", (-26.0, -60.0), (-31.0, -36.0), 4.2, 13), ("near", (-17.0, -62.0), (-22.0, -37.0), 4.8, 63))
    impact = Pose(pelvis=(-3.0, 9.0), lean=-0.64, head=0.14, far_hand=(-31.0, -5.0), near_hand=(-22.0, -5.0),
                  far_claw=False, near_claw=False, far_foot=(-17.0, -4.5), near_foot=(16.0, -4.5),
                  soul=3, joint_glow=2, pauldron_lift=1, tabard=0.36, flap=0.26)
    rebound = Pose(pelvis=(-3.0, 6.0), lean=-0.56, head=0.08, far_hand=(-30.0, -7.0), near_hand=(-21.0, -7.0),
                   far_claw=False, near_claw=False, far_foot=(-17.0, -4.5), near_foot=(16.0, -4.5),
                   soul=3, joint_glow=1, tabard=0.24, flap=0.16)
    hold = Pose(pelvis=(-3.0, 7.0), lean=-0.55, head=0.1, far_hand=(-30.0, -6.0), near_hand=(-21.0, -6.0),
                far_claw=False, near_claw=False, far_foot=(-16.0, -4.5), near_foot=(15.5, -4.5),
                soul=2, tabard=0.14, flap=0.1)
    rise = Pose(pelvis=(-1.0, 3.0), lean=-0.25, far_hand=(-24.0, -23.0), near_hand=(-11.0, -25.0),
                far_claw=False, near_claw=False, far_foot=(-16.0, -4.5), near_foot=(15.5, -4.5))
    return [crouch, raise_, apex, windup, swing, swing2, impact, rebound, hold, rise, blend(rise, Pose(), 0.6)]


def leap_frames():
    crouch = Pose(pelvis=(1.0, 8.0), lean=-0.30, far_hand=(-14.0, -18.0), near_hand=(18.0, -20.0),
                  far_claw=False, near_claw=False, far_foot=(-15.0, -5.0), near_foot=(14.0, -5.0), tabard=0.05)
    launch = Pose(pelvis=(0.0, -3.0), lean=0.02, far_hand=(-14.0, -60.0), near_hand=(2.0, -63.0),
                  far_claw=False, near_claw=False, far_foot=(-12.0, -6.5), near_foot=(10.0, -8.5),
                  far_toe=-0.5, near_toe=-0.6, soul=3, tabard=-0.18, flap=-0.12)
    tuck = Pose(pelvis=(0.0, -4.0), lean=0.10, far_hand=(-10.0, -69.0), near_hand=(4.0, -70.0),
                far_claw=False, near_claw=False, far_foot=(-13.0, -12.0), near_foot=(9.0, -11.0),
                far_toe=0.2, near_toe=0.1, soul=3, joint_glow=2, tabard=-0.38, flap=-0.32)
    fall = Pose(pelvis=(-1.0, -2.0), lean=-0.20, far_hand=(-27.0, -51.0), near_hand=(-18.0, -53.0),
                far_claw=False, near_claw=False, far_foot=(-14.0, -6.5), near_foot=(11.0, -7.5),
                far_toe=0.1, soul=3, joint_glow=1, tabard=0.35, flap=0.3)
    fall.smear = (("far", (-13.0, -69.0), (-24.0, -53.0), 3.8, 13), ("near", (0.0, -71.0), (-16.0, -55.0), 4.4, 63))
    return [crouch, launch, tuck, fall]


def burst_frames():
    rear = Pose(torso_off=(2, -1), pelvis=(1.0, 0.0), far_hand=(-16.0, -34.0), near_hand=(25.0, -36.0), pauldron_lift=1, soul=3)
    deeper = Pose(torso_off=(3, -1), pelvis=(2.0, 0.0), far_hand=(-14.0, -36.0), near_hand=(27.0, -39.0), pauldron_lift=1,
                  soul=3, joint_glow=1)
    thrust = Pose(torso_off=(-3, 1), pelvis=(-2.0, 1.0), far_hand=(-9.0, -25.0), near_hand=(28.0, -27.0), soul=3,
                  joint_glow=2, far_foot=(-15.0, -5.0), near_foot=(14.0, -5.0))
    hold = Pose(torso_off=(-3, 1), pelvis=(-2.0, 1.0), far_hand=(-9.0, -25.0), near_hand=(28.0, -27.0), soul=3,
                joint_glow=2, far_foot=(-15.0, -5.0), near_foot=(14.0, -5.0))
    back1 = Pose(torso_off=(-2, 1), pelvis=(-1.0, 1.0), far_hand=(-14.0, -26.0), near_hand=(25.0, -27.0), soul=2,
                 far_foot=(-14.0, -5.0), near_foot=(14.5, -5.0))
    back2 = Pose(torso_off=(-1, 0), far_hand=(-19.0, -27.0), near_hand=(23.0, -27.0))
    return [whole(q) for q in (rear, deeper, thrust, hold, back1, back2)]


KNEEL = dict(pelvis=(1.0, 13.0), far_foot=(-13.5, -5.0), near_foot=(17.0, -2.5), near_toe=-1.25, near_hip=(1.0, 0.0),
             clamp=True)


def intro_frames():
    """The intro (0.62.0, user: "make horacio introduction animation faster and more smoother, also it should be different: he
    should come running from a green portal"): he runs out of a fel portal on his run cycle (the Run sequence), and these eight
    frames take him from that sprint to the roar: the brace (upright, the far heel thrown forward, the arms swinging up for
    balance: the in-between out of any run frame), the skid (the weight back, both heels dug in, the tabard swinging past him),
    the plant (feet wide, catching the weight), the rise, the gather (arms drawn in, the soul flaring), the swing up into the roar,
    the roar (kept: index 6, IntroRoar) and the settle (kept). The kneeling awakening of 0.58.0 is gone (its frames were only the
    intro's)."""
    brace = Pose(lean=0.0, pelvis=(-1.0, 4.0), head=0.04,
                 far_foot=(-20.0, -6.0), near_foot=(10.0, -7.0), far_toe=0.30, near_toe=-0.40,
                 far_hip=(1.2, 0.0), near_hip=(-1.0, 0.0),
                 far_hand=(-25.0, -39.0), near_hand=(-2.0, -40.0), near_claw=False,
                 tabard=-0.55, flap=-0.35, pauldron_off=(-0.5, 0.0, -0.06), cog_off=(2.0, -1.0, 0.08))
    skid = Pose(lean=0.16, pelvis=(0.0, 7.0), head=-0.04,
                far_foot=(-23.0, -5.0), near_foot=(13.0, -5.0), far_toe=0.45, near_toe=0.10,
                far_hand=(-27.0, -33.0), near_hand=(-5.0, -35.0), near_claw=False,
                tabard=0.28, flap=0.22)
    plant = Pose(lean=0.08, pelvis=(0.0, 5.0),
                 far_foot=(-19.0, -5.0), near_foot=(15.0, -5.0), far_toe=0.10,
                 far_hand=(-22.0, -27.0), near_hand=(17.0, -25.0),
                 tabard=0.16, flap=0.10)
    gather = Pose(pelvis=(0.0, 1.0), lean=0.06, far_hand=(-17.0, -36.0), near_hand=(16.0, -37.0), soul=3, pauldron_lift=1)
    roar = Pose(pelvis=(0.0, -1.0), lean=0.14, head=0.12, far_hand=(-33.0, -52.0), near_hand=(33.0, -54.0), soul=3,
                pauldron_lift=1, joint_glow=2, far_foot=(-15.0, -5.0), near_foot=(15.0, -5.0), tabard=-0.08, flap=-0.06)
    rise = blend(plant, gather, 0.5, soul=3)
    swing = blend(gather, roar, 0.5, soul=3)
    return [whole(brace), whole(skid), whole(plant), whole(rise), gather, whole(swing), roar, blend(roar, Pose(), 0.6)]


def death_frames():
    """The death, 18 frames (0.61.0, user: "add more frames to horacio death animation so it is more seamless (follow the current
    design deatils)"): 0.58.1's eight key poses (stagger, reel, kneel, slump, out, two falling frames, the heap) kept, with
    in-betweens: the killing blow's recoil (the flame flaring), the stagger easing into the reel, the knees buckling and
    dropping before the kneel, the sag into the slump, the flame guttering out, the tip off the knees into the fall, the
    tumble between the falling frames, and the heap landing with its loose armour still bouncing before it settles. Key frames:
    DeathBuckleAt 4 (the leave starts here), DeathKneelAt 6, DeathHeapAt 15."""
    recoil = Pose(lean=0.30, pelvis=(2.0, -1.0), head=0.28, far_hand=(-30.0, -44.0), near_hand=(30.0, -42.0), soul=3,
                  near_foot=(16.5, -4.5), far_foot=(-12.0, -4.5), tabard=-0.16, flap=-0.12, joint_glow=2, pauldron_lift=1)
    stagger = Pose(lean=0.20, pelvis=(3.0, 1.0), head=0.15, far_hand=(-26.0, -36.0), near_hand=(28.0, -34.0), soul=2,
                   near_foot=(16.0, -5.0), far_foot=(-10.0, -5.0), tabard=-0.12, flap=-0.1, joint_glow=1)
    reel = Pose(lean=0.10, pelvis=(4.0, 3.0), head=0.05, far_hand=(-22.0, -29.0), near_hand=(27.0, -28.0), soul=1,
                near_foot=(17.0, -5.0), far_foot=(-10.0, -5.0), tabard=-0.06, joint_glow=0)
    reel_in = blend(stagger, reel, 0.5, soul=2, joint_glow=1)
    buckle = Pose(lean=0.02, pelvis=(3.0, 7.0), head=-0.02, far_hand=(-20.0, -23.0), near_hand=(22.0, -19.0), soul=1,
                  near_foot=(17.0, -4.5), far_foot=(-11.5, -5.0), near_toe=-0.4, tabard=0.02, flap=0.0, joint_glow=0)
    drop = P(KNEEL, pelvis=(2.0, 10.0), lean=-0.10, head=-0.06, far_hand=(-18.5, -19.0), near_hand=(15.0, -12.0), soul=1,
             joint_glow=0, tabard=0.06, flap=0.03)
    knee = P(KNEEL, lean=-0.18, head=-0.1, far_hand=(-18.0, -17.0), near_hand=(14.0, -9.0), soul=1, joint_glow=0, tabard=0.08)
    slump = P(KNEEL, lean=-0.42, head=-0.3, far_hand=(-19.0, -4.5), near_hand=(10.0, -4.5), soul=1, joint_glow=0, tabard=0.2, flap=0.12)
    sag = blend(knee, slump, 0.5, soul=1, joint_glow=0)
    out_ = P(KNEEL, lean=-0.48, head=-0.18, far_hand=(-19.0, -3.5), near_hand=(10.0, -3.5), soul=0, joint_glow=0, tabard=0.22, flap=0.14)
    gutter = blend(slump, out_, 0.5, soul=1, joint_glow=0)
    fall1 = Pose(pelvis=(1.0, 17.0), far_foot=(-13.5, -4.5), near_foot=(18.0, -2.5), near_toe=-1.3, far_toe=0.3,
                 lean=-0.78, head=-0.06, head_off=(-1.5, 2.0), far_hand=(-22.0, -3.5), near_hand=(2.0, -3.5), soul=0, joint_glow=0,
                 pauldron_off=(4.0, 4.0, 0.35), cog_off=(-3.0, 5.0, -0.5), tabard=0.6, flap=0.4, clamp=True)
    tip = blend(out_, fall1, 0.45, soul=0, joint_glow=0)
    fall2 = Pose(pelvis=(2.0, 20.0), far_foot=(-13.5, -3.5), near_foot=(19.0, -2.5), near_toe=-1.4, far_toe=0.5,
                 lean=-1.04, head=0.12, head_off=(-2.5, 4.5), far_hand=(-24.0, -3.5), near_hand=(-3.0, -3.5), soul=0, joint_glow=0,
                 pauldron_off=(10.0, 17.0, 0.85), cog_off=(-7.0, 15.0, -1.1), tabard=0.95, flap=0.7, clamp=True)
    tumble = blend(fall1, fall2, 0.5, soul=0, joint_glow=0)
    heap = Pose(pelvis=(2.0, 21.0), far_foot=(-13.5, -3.5), near_foot=(19.0, -2.5), near_toe=-1.45, far_toe=0.55,
                lean=-1.14, head=0.20, head_off=(-3.0, 5.5), far_hand=(-25.0, -3.5), near_hand=(-5.0, -3.5), soul=0, joint_glow=0,
                pauldron_off=(13.0, 23.0, 1.15), cog_off=(-8.0, 19.0, -1.35), tabard=1.08, flap=0.8, clamp=True)
    land = Pose(pelvis=(2.0, 21.0), far_foot=(-13.5, -3.5), near_foot=(19.0, -2.5), near_toe=-1.45, far_toe=0.55,
                lean=-1.18, head=0.24, head_off=(-3.0, 6.0), far_hand=(-25.5, -3.5), near_hand=(-6.0, -3.5), soul=0, joint_glow=0,
                pauldron_off=(13.0, 20.5, 1.05), cog_off=(-8.5, 16.5, -1.25), tabard=1.16, flap=0.88, clamp=True)
    settle = blend(land, heap, 0.6, soul=0, joint_glow=0)
    return [recoil, stagger, reel_in, reel, buckle, drop, knee, sag, slump, gutter, out_, tip, fall1, tumble, fall2, land,
            settle, heap]


SEQUENCES = [
    ("Idle", idle_frames),
    ("Walk", walk_frames),
    ("Run", run_frames),
    ("Slam", slam_frames),
    ("Leap", leap_frames),
    ("Grab", grab_frames),
    ("Summon", summon_frames),
    ("Hadouken", hadouken_frames),
    ("DashPunch", dash_punch_frames),
    ("Flurry", flurry_frames),
    ("Burst", burst_frames),
    ("Intro", intro_frames),
    ("Death", death_frames),
]


def all_frames():
    frames, seqs = [], []
    for name, fn in SEQUENCES:
        poses = fn()
        seqs.append((name, len(frames), len(poses)))
        frames.extend(poses)
    return frames, seqs


def sheet(frames, path, scale=3, bg=(30, 30, 36), cols=8, label=True):
    from PIL import ImageDraw
    w, h = CELL * scale, CELL * scale
    rows = (len(frames) + cols - 1) // cols
    img = Image.new("RGBA", (cols * w, rows * h), bg + (255,))
    d = ImageDraw.Draw(img)
    for i, (planes, glow, pts) in enumerate(frames):
        cx, cy = (i % cols) * w, (i // cols) * h
        img.alpha_composite(to_image(composite(planes), scale), (cx, cy))
        if label:
            d.text((cx + 4, cy + 2), str(i), fill=(255, 220, 120, 255))
    img.save(path)


# =============================================================================================================================
# Export: grid sheets (2x, equal square cells) and HoracioRigData.cs
# =============================================================================================================================

VERSION = "0.61.0"


def export_sheets(rendered):
    """The four layers' grid sheets (2x): EXPORT_CELL art px cells, COLUMNS a row, PAD game px apart, the origin of each pose at
    (EXPORT_OX, EXPORT_OY) of its cell. A pixel that would fall outside its cell is an error, never a silent crop."""
    n = len(rendered)
    cg = EXPORT_CELL * 2
    rows = (n + COLUMNS - 1) // COLUMNS
    W = COLUMNS * cg + (COLUMNS - 1) * PAD
    H = rows * cg + (rows - 1) * PAD
    assert W <= 2048 and H <= 2048, "sheet %dx%d is over the 2048 px texture limit" % (W, H)
    dx, dy = EXPORT_OX - OX, EXPORT_OY - OY
    layers = {k: Image.new("RGBA", (W, H), (0, 0, 0, 0)) for k in ("far", "mid", "near", "glow")}
    for i, (planes, glow, pts) in enumerate(rendered):
        ox, oy = (i % COLUMNS) * (cg + PAD), (i // COLUMNS) * (cg + PAD)
        for k, src in (("far", planes["far"]), ("mid", planes["mid"]), ("near", planes["near"]), ("glow", glow)):
            im = layers[k]
            for (x, y), c in src.items():
                ex, ey = x + dx, y + dy
                if not (0 <= ex < EXPORT_CELL and 0 <= ey < EXPORT_CELL):
                    raise SystemExit("frame %d, %s layer: pixel (%d, %d) from the origin falls outside the %d px cell"
                                     % (i, k, x - OX, y - OY, EXPORT_CELL))
                im.paste(tuple(c) + (255,), (ox + ex * 2, oy + ey * 2, ox + ex * 2 + 2, oy + ey * 2 + 2))
    names = {"far": "Horacio_Far.png", "mid": "Horacio.png", "near": "Horacio_Near.png", "glow": "Horacio_Glow.png"}
    os.makedirs(OUT, exist_ok=True)
    for k, nm in names.items():
        layers[k].save(os.path.join(OUT, nm))
    return W, H


def body_box(rendered):
    xs, ys = [], []
    for i in range(IDLE_F):
        for (x, y) in rendered[i][0]["mid"]:
            xs.append(x - OX)
            ys.append(y - OY)
    half = max(abs(min(xs)), abs(max(xs) + 1))
    width = int(round(min(half, 16) * 2 * 2))
    height = int(round((-min(ys)) * 2)) - 6
    return width + width % 2, height + height % 2


def write_rig(rendered, seqs):
    def arr(name, vals, kind="short"):
        return "\t\tpublic static readonly %s[] %s = { %s };" % (kind, name, ", ".join(str(v) for v in vals))

    def pt(key, i):
        x, y = rendered[i][2][key]
        return int(round((x - OX) * 2)), int(round((y - OY) * 2))

    n = len(rendered)
    fx, fy, nx_, ny_, vx, vy, hx, hy = ([] for _ in range(8))
    for i in range(n):
        a = pt("far_fist", i)
        b = pt("near_fist", i)
        c = pt("grille", i)
        d = pt("face", i)
        fx.append(a[0]); fy.append(a[1]); nx_.append(b[0]); ny_.append(b[1])
        vx.append(c[0]); vy.append(c[1]); hx.append(d[0]); hy.append(d[1])
    bw, bh = body_box(rendered)
    lines = [
        "// Generated by art/bosses/horacio/make_horacio_art.py: do not edit (%s)." % VERSION,
        "namespace Cogpunk.Content.Bosses.Horacio",
        "{",
        "\t/// <summary>Horacio's grid sheets (game px, facing left): far (the far arm and the cog pauldron), middle (legs, cuirass,",
        "\t/// tabard, hood), near (the near arm under the spiked pauldron, the smears) and glow (the soul fire); equal square cells",
        "\t/// in <see cref=\"Columns\"/> columns, <see cref=\"Padding\"/> px apart; the origin is the ground under the body's middle.",
        "\t/// Points are from the origin, facing left.</summary>",
        "\tpublic static class HoracioRigData",
        "\t{",
        "\t\tpublic const int Cell = %d, CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d, Padding = %d;"
        % (EXPORT_CELL * 2, EXPORT_CELL * 2, EXPORT_CELL * 2, EXPORT_OX * 2, EXPORT_OY * 2, n, COLUMNS, PAD),
    ]
    for (name, start, count) in seqs:
        lines.append("\t\tpublic const int %s = %d, %sFrames = %d;" % (name, start, name, count))
    lines += [
        "\t\t/// <summary>Game px the body moves a walk frame (the planted foot slides back exactly that much), and a run frame.</summary>",
        "\t\tpublic const int WalkStep = %d, RunStep = %d;" % (WALK_STEP * 2, RUN_STEP * 2),
        "\t\t/// <summary>Key frames, sequence-relative: the slam's apex (the carry), wind-up, two swing frames, impact, rebound and hold;",
        "\t\t/// the leap's launch and fall; the grab's reach and clutch; the summon's raised hand and its sweep; the fel blast's charge",
        "\t\t/// and thrust; the dash punches' lunges; the flurry's far and near punches; the cog burst's thrust; the intro's roar;",
        "\t\t/// the death's buckle (where leaving starts), kneel and heap; the run's two footfalls.</summary>",
        "\t\tpublic const int SlamApex = 2, SlamWindup = 3, SlamSwing = 4, SlamSwing2 = 5, SlamImpact = 6, SlamRebound = 7, SlamHold = 8;",
        "\t\tpublic const int LeapLaunch = 1, LeapFall = 3, GrabReach = 0, GrabClutch = 1;",
        "\t\tpublic const int SummonHigh = 2, SummonHold = 3, SummonSweep = 4, HadoukenCharge = 1, HadoukenThrust = 4;",
        "\t\tpublic const int DashCoilFar = 0, DashLungeFar = 1, DashCoilNear = 2, DashLungeNear = 3, DashRecover = 4;",
        "\t\tpublic const int FlurryGuard = 0, FlurryFar = 1, FlurryMid = 2, FlurryNear = 3, FlurryMid2 = 4, FlurryEnd = 5;",
        "\t\tpublic const int BurstThrust = 2, IntroRoar = 6, DeathBuckleAt = 4, DeathKneelAt = 6, DeathHeapAt = 15;",
        "\t\tpublic const int RunFootfallA = 0, RunFootfallB = %d;" % (RUN_F // 2),
        "\t\t/// <summary>The body's hurtbox (game px): the torso, hood and legs of the standing frames.</summary>",
        "\t\tpublic const int BodyWidth = %d, BodyHeight = %d;" % (bw, bh),
        "\t\t/// <summary>Each frame's fists, the belly's vent and the soul's face (game px from the origin, facing left).</summary>",
        arr("FarFistX", fx), arr("FarFistY", fy), arr("NearFistX", nx_), arr("NearFistY", ny_),
        arr("VentX", vx), arr("VentY", vy), arr("FaceX", hx), arr("FaceY", hy),
        "\t}",
        "}",
        "",
    ]
    with open(os.path.join(OUT, "HoracioRigData.cs"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    return bw, bh


def deflicker(rendered, start, count, loop):
    if count < 3:
        return 0
    near9 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    orth5 = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
    fixed = 0
    for key in ("far", "mid", "near", "glow"):
        for _ in range(3):
            seq = [rendered[start + i][1] if key == "glow" else rendered[start + i][0][key] for i in range(count)]
            for i in (range(count) if loop else range(1, count - 1)):
                prv, cur, nxt = seq[(i - 1) % count], seq[i], seq[(i + 1) % count]
                flashes = []
                for (x, y), cb in cur.items():
                    if not all((x + dx, y + dy) in m for m in (prv, cur, nxt) for dx, dy in orth5):
                        continue
                    ca, cc = prv[(x, y)], nxt[(x, y)]
                    if ca != cc or cb == ca:
                        continue
                    if any(m.get((x + dx, y + dy)) == cb for m in (prv, nxt) for dx, dy in near9):
                        continue
                    flashes.append(((x, y), ca))
                for q, ca in flashes:
                    cur[q] = ca
                fixed += len(flashes)
    return fixed


LOOPS = ("Idle", "Walk", "Run")


def export_all(preview=None):
    frames, seqs = all_frames()
    rendered = [render_pose(p) for p in frames]
    for (name, start, count) in seqs:
        deflicker(rendered, start, count, name in LOOPS)
    W, H = export_sheets(rendered)
    bw, bh = write_rig(rendered, seqs)
    print("sheets %dx%d, %d frames; hurtbox %dx%d" % (W, H, len(rendered), bw, bh))
    print(seqs)
    if preview:
        os.makedirs(preview, exist_ok=True)
        sheet(rendered, os.path.join(preview, "frames_dark.png"))
        sheet(rendered, os.path.join(preview, "frames_light.png"), bg=(176, 196, 212))
    return rendered, seqs


# =============================================================================================================================
# Companion sprites
# =============================================================================================================================

IVORY = [(52, 38, 30), (104, 84, 64), (152, 132, 104), (196, 180, 150), (228, 218, 192), (250, 246, 230)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]

GHOST_COG_CELL, GHOST_COG_FRAMES = 21, 16                 # 0.63.0: three quarters of its old size (27 px, k 1.4)
GHOST_COG_K = 1.05
ORB_CELL, ORB_FRAMES = 48, 4
ORB_SIZES = (12, 14, 16, 18, 21, 24, 27, 30, 34, 38, 42, 46)
RUST_COG_CELL, RUST_COG_FRAMES = 12, 8
WAVE_W, WAVE_H = 24, 56


def _noise(x, y, seed):
    def h(ix, iy):
        n = (ix * 374761393 + iy * 668265263 + seed * 2246822519) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    def v(px, py):
        ix, iy = math.floor(px), math.floor(py)
        fx, fy = px - ix, py - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a, b, c, d = h(ix, iy), h(ix + 1, iy), h(ix, iy + 1), h(ix + 1, iy + 1)
        return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy
    return 0.6 * v(x / 3.0, y / 3.0) + 0.4 * v(x / 1.6, y / 1.6)


def _bands(field, cuts, ramp_idx, outline=1):
    px = {}
    for q, v in field.items():
        for c, k in zip(cuts, ramp_idx):
            if v >= c:
                px[q] = k
                break
    seen = set()
    for q in list(px):
        if q in seen:
            continue
        comp, stack = [], [q]
        seen.add(q)
        while stack:
            c = stack.pop()
            comp.append(c)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    n = (c[0] + dx, c[1] + dy)
                    if n in px and n not in seen:
                        seen.add(n)
                        stack.append(n)
        if len(comp) < 6:
            for c in comp:
                del px[c]
    for q in list(px):
        nb = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (q[0] + dx, q[1] + dy) in px)
        if nb <= 1:
            del px[q]
    out = {}
    for (x, y), k in px.items():
        edge = any((x + dx, y + dy) not in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        out[(x, y)] = FEL[outline] if edge else FEL[k]
    return out


def _strip(frames, w, h, path):
    img = Image.new("RGBA", (w * 2, len(frames) * (h + 1) * 2 - 2), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        for (x, y), c in f.items():
            if 0 <= x < w and 0 <= y < h:
                X, Y = x * 2, (i * (h + 1) + y) * 2
                img.paste(tuple(c) + (255,), (X, Y, X + 2, Y + 2))
    img.save(path)


def ghost_cog_frame(angle_deg, cell=GHOST_COG_CELL, k=GHOST_COG_K):
    """One frame of the ghost cog turned angle_deg; cell and k (the radii's scale) also draw the Cog Cultist set's smaller one
    (0.64.1: art/cogcultists/make_cog_cultist_armor.py)."""
    c = (cell - 1) * 0.5
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    px = {}
    for y in range(cell):
        for x in range(cell):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            if r > 9.1 * k:
                continue
            lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
            theta = math.atan2(ly, lx)
            light = (-0.55 * dx - 0.65 * dy) / max(1.5, r)
            zone = None
            if r <= 2.3 * k:
                zone = "hub"
            elif 4.4 * k <= r <= 6.5 * k:
                zone = "ring"
            elif 6.5 * k < r <= 8.9 * k:
                if math.cos(8.0 * theta) >= 0.15 + 0.30 * ((r - 6.5 * k) / (2.4 * k)):
                    zone = "tooth"
            elif min(abs(lx), abs(ly)) <= 0.92 * k:
                zone = "spoke"
            if zone is None:
                continue
            if zone == "hub":
                col = FEL[7] if r <= 1.3 else (FEL[6] if r <= 2.4 else FEL[5])
            elif zone == "spoke":
                col = FEL[5] if light > 0.1 else FEL[4]
            elif zone == "tooth":
                col = FEL[6] if light > 0.35 else (FEL[5] if light > -0.1 else FEL[4])
            elif r >= 6.0 * k or r <= 4.8 * k:
                col = FEL[6] if light > 0.25 else (FEL[5] if light > -0.2 else FEL[3])
            else:
                col = FEL[5] if light > 0.2 else (FEL[4] if light > -0.25 else FEL[3])
            px[(x, y)] = col
    out = dict(px)
    for (x, y) in px:
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + ddx, y + ddy)
            if q not in px and 0 <= q[0] < cell and 0 <= q[1] < cell and math.hypot(q[0] - c, q[1] - c) > 6.5 * k:
                out[q] = FEL[2]
    return out


def ghost_cog_frames():
    return [ghost_cog_frame(i * 90.0 / GHOST_COG_FRAMES) for i in range(GHOST_COG_FRAMES)]


def orb_frame(size, f):
    R = size * 0.5
    c = ORB_CELL * 0.5
    field = {}
    for y in range(ORB_CELL):
        for x in range(ORB_CELL):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            r = math.hypot(dx, dy)
            if r > R + 2.0:
                continue
            a = math.atan2(dy, dx)
            u = r / max(1.0, R)
            edge = 1.0 - u + 0.09 * max(0.0, math.cos(7.0 * a + f * 1.9 + size)) + (_noise(x + f * 4.0, y, 71) - 0.5) * 0.08
            if edge <= 0.0:
                continue
            swirl = math.cos(3.0 * a - u * 3.6 + f * math.pi / 2.0)
            inner = max(0.0, 1.0 - u * 1.15)
            v = 0.16 + 0.55 * max(0.0, 1.0 - u) ** 1.25 + 0.3 * swirl * inner * (1.0 - inner * 0.5)
            v += (_noise(x * 1.3 - f * 2.0, y * 1.3 + f * 3.0, 59 + size) - 0.5) * 0.12
            if u < 0.28:
                v = max(v, 0.78)
            field[(x, y)] = v
    return _bands(field, (0.74, 0.56, 0.4, 0.26, 0.0), (7, 6, 5, 4, 3), outline=2)


def orb_frames():
    return [[orb_frame(s, f) for f in range(ORB_FRAMES)] for s in ORB_SIZES]


def rust_cog_frame(angle_deg, cell=RUST_COG_CELL):
    c = (cell - 1) * 0.5
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    px = {}
    for y in range(cell):
        for x in range(cell):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            if r > 5.7:
                continue
            lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
            theta = math.atan2(ly, lx)
            light = (-0.55 * dx - 0.65 * dy) / max(1.2, r)
            if r <= 1.3:
                col = FEL[6] if r <= 0.8 else FEL[4]
            elif r <= 2.0:
                col = COPPER[1]
            elif r <= 3.9:
                col = COPPER[4] if light > 0.45 else (COPPER[3] if light > -0.15 else COPPER[2])
            elif math.cos(8.0 * theta) >= 0.05 + 0.35 * ((r - 3.9) / 1.8):
                col = COPPER[3] if light > 0.2 else COPPER[2]
            else:
                continue
            px[(x, y)] = col
    out = dict(px)
    for (x, y) in px:
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + ddx, y + ddy)
            if q not in px and 0 <= q[0] < cell and 0 <= q[1] < cell:
                out[q] = COPPER[0]
    return out


def rust_cog_frames():
    return [rust_cog_frame(i * 45.0 / RUST_COG_FRAMES) for i in range(RUST_COG_FRAMES)]


def shockwave_frames():
    out = []
    W, H = WAVE_W, WAVE_H
    peak = H - 4
    for f in range(4):
        field = {}
        for x in range(1, W - 1):
            if x < 5:
                h = peak * (0.62 + 0.38 * (x - 1) / 4.0)
            else:
                h = peak * math.exp(-(x - 5) / 10.5)
            h += 2.2 * (_noise(x * 1.7, f * 3.0, 67) - 0.5) * (h / peak)
            h = max(3.0, h)
            top = (H - 1) - h
            for y in range(int(math.floor(top)), H):
                depth = (y - top) / max(1.0, h)
                v = 0.22 + 0.5 * (1.0 - depth) * (1.0 - (x - 1) / (W - 2)) + 0.28 * max(0.0, 1.0 - abs(x - 4) / 7.0) * depth
                v += (_noise(x * 1.3 + f * 2.7, y * 0.55 - f * 5.0, 61) - 0.5) * 0.32
                field[(x, y)] = v
        px = _bands(field, (0.74, 0.56, 0.38, 0.2, -1.0), (7, 6, 5, 4, 3))
        for x in range(1, W - 1):
            for y in (H - 4, H - 3, H - 2):
                if (x * 7 + y * 3 + f) % 5 != 0 and (x, y) in px:
                    px[(x, y)] = STEEL[2 + ((x + y + f) % 3)]
            px[(x, H - 1)] = STEEL[1]
        out.append(px)
    return out


def soul_frames():
    out = []
    for f in range(6):
        field = {}
        for y in range(24):
            for x in range(16):
                head = 1.0 - math.hypot((x + 0.5 - 8.0) / 5.6, (y + 0.5 - 8.0) / 6.0)
                t = (y - 8.0) / 15.0
                tail = 0.0
                if t > 0:
                    sway = 2.2 * math.sin(t * 4.0 + f * 1.05) * t
                    tail = (1.0 - abs(x + 0.5 - 8.0 - sway) / (5.0 * (1.0 - t) + 0.6)) * (1.0 - t)
                v = max(head, tail) + (_noise(x, y + f * 4.0, 31) - 0.5) * 0.3
                if v > 0.0:
                    field[(x, y)] = v
        px = _bands(field, (0.62, 0.42, 0.22, 0.05), (6, 5, 4, 3))
        for (x, y, c) in ((5, 7, FEL[1]), (6, 7, FEL[1]), (9, 7, FEL[1]), (10, 7, FEL[1]), (5, 8, FEL[2]), (10, 8, FEL[2]),
                          (6, 6, FEL[7]), (9, 6, FEL[7]), (7, 10, FEL[2]), (8, 10, FEL[2])):
            if (x, y) in px:
                px[(x, y)] = c
        out.append(px)
    return out


def mark_frames():
    out = []
    for f in range(4):
        field = {}
        for y in range(10):
            for x in range(32):
                e = math.hypot((x + 0.5 - 16.0) / 14.5, (y + 0.5 - 7.2) / 2.5)
                v = 1.0 - e
                if y < 6:
                    lick = _noise(x * 1.4 + f * 7.0, f * 2.0, 41)
                    v = max(v, (lick - 0.45) * 1.6 - (6 - y) * 0.16) if abs(x + 0.5 - 16.0) < 14.0 else v
                if v > 0.0:
                    field[(x, y)] = v
        out.append(_bands(field, (0.6, 0.35, 0.15, 0.02), (6, 5, 4, 3)))
    return out


def head_icon():
    p = Pose()
    parts, pts = model(p)
    head_parts = [q for q in parts if q.name in ("hood_left", "hood_right", "hood_void", "hood_collar")]
    px, gl, _ = render(head_parts, CELL, CELL, OX, OY)
    planes = {"far": {}, "mid": dict(px), "near": {}}
    cpts = {k: (v[0] + OX, v[1] + OY) if len(v) == 2 else v for k, v in pts.items()}
    stamp(planes, dict(gl), p, cpts)
    m = planes["mid"]
    xs = [x for (x, _) in m]
    ys = [y for (_, y) in m]
    x0, y0 = min(xs) - 1, min(ys) - 1
    w, h = max(xs) - x0 + 2, max(ys) - y0 + 2
    out = {(x - x0, y - y0): c for (x, y), c in m.items()}
    return out, w, h


def flyer_icon():
    paper = (
        "..............",
        "..mmmmmmmm....",
        ".mfhhhhhhhmm..",
        ".mhhaaahhhsmm.",
        ".mhhfhhhhhhsm.",
        ".mhhhhhhhhpsm.",
        ".mhhhhhhhhpsm.",
        ".mhhhhhhhhpsm.",
        ".mhhhhhhhhpsm.",
        ".mhhhhhhhhpsm.",
        ".mhhhhhhhhpsm.",
        ".mhhhaaahppsm.",
        ".mhhpspppppsm.",
        "..mpsssssmmm..",
        "...mm.mmm.....",
    )
    stamp_rows = (
        "..dRd..",
        ".dRRRd.",
        "dRd.dRd",
        "RR.g.RR",
        "dRd.dRd",
        ".dRRRd.",
        "..dRd..",
    )
    palette = {"m": IVORY[1], "s": IVORY[2], "p": IVORY[3], "h": IVORY[4], "f": IVORY[5],
               "a": CLOTH[3], "d": CLOTH[2], "R": CLOTH[5], "g": FEL[2]}
    px = {(x, y): palette[shade] for y, row in enumerate(paper) for x, shade in enumerate(row) if shade != "."}
    for y, row in enumerate(stamp_rows, start=4):
        for x, shade in enumerate(row, start=3):
            if shade != ".":
                px[x, y] = palette[shade]
    return px, len(paper[0]), len(paper)


def _grid(rows, w, h, path):
    cols = len(rows[0])
    img = Image.new("RGBA", (cols * (w + 1) * 2 - 2, len(rows) * (h + 1) * 2 - 2), (0, 0, 0, 0))
    for r, row in enumerate(rows):
        for c, f in enumerate(row):
            for (x, y), col in f.items():
                if 0 <= x < w and 0 <= y < h:
                    X, Y = (c * (w + 1) + x) * 2, (r * (h + 1) + y) * 2
                    img.paste(tuple(col) + (255,), (X, Y, X + 2, Y + 2))
    img.save(path)


def _single(px, w, h, path):
    img = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            img.paste(tuple(c) + (255,), (x * 2, y * 2, x * 2 + 2, y * 2 + 2))
    img.save(path)


def export_extras():
    proj = os.path.join(OUT, "Projectiles")
    items = os.path.join(OUT, "Items")
    os.makedirs(proj, exist_ok=True)
    os.makedirs(items, exist_ok=True)
    _strip(ghost_cog_frames(), GHOST_COG_CELL, GHOST_COG_CELL, os.path.join(proj, "HoracioGhostCog.png"))
    _grid(orb_frames(), ORB_CELL, ORB_CELL, os.path.join(proj, "HoracioFelOrb.png"))
    _strip(rust_cog_frames(), RUST_COG_CELL, RUST_COG_CELL, os.path.join(proj, "HoracioRustedCog.png"))
    _strip(shockwave_frames(), WAVE_W, WAVE_H, os.path.join(proj, "HoracioShockwave.png"))
    _strip(soul_frames(), 16, 24, os.path.join(OUT, "HoracioSoul.png"))
    _strip(mark_frames(), 32, 10, os.path.join(OUT, "HoracioMark.png"))
    px, w, h = head_icon()
    _single(px, w, h, os.path.join(OUT, "Horacio_Head_Boss.png"))
    px, w, h = flyer_icon()
    _single(px, w, h, os.path.join(items, "CultistFlyer.png"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    if not a.no_export:
        export_all(a.preview)
        export_extras()
