"""Art generator for Horacio, Co'ghuun Prelate.

The user's own design (art/bosses/horacio/reference/horacio_user_sheet.png, three poses: standing, a walking step, a running
stride): a hollow suit of rose-grey plate walked by a green soul flame, a crimson hood over the flame's face, a breastplate
with a face of its own (two green eye-slits on a mask plate and a glowing grille), a domed near pauldron with two spikes and
a spiked vambrace, a cog-toothed far pauldron, a leather belt with a brass buckle, and a crimson tabard: a long front strip
with a forked hem and a flap over the near hip.

The reference is a soft downscale (no crisp pixel grid: a plain trace comes out as noise, as the Bundle of Wands' photo did),
so the model is rebuilt on the reference's own layout and colours (measured on a 64 px trace of the standing pose,
mirrored to face left, D4 rule 8) the way art/templates/sculpt.py builds a model: every part a shape with a surface normal
sampled 4 x 4 per art pixel and pixelated per part (the mode: colours never mix across a part boundary), shaded in bands of
the user's own colours (the new HoracioSteel and HoracioCloth ramps; the soul fire in Fel) with a metal model (a dark body,
a specular sheen and the sky on surfaces that face up: the reference's dark plate with bright rims), a checker dither only
where two bands meet (counted in the part's own space), a selective outline, a rim light and cast shadows. Poses move the
model's own parts on a skeleton (two-bone IK arms and legs), so the same pixels ride every frame (stable pixels, D4 rule 17).

Planes (equal square grid cells, D4 rule 14):
  Horacio_Far.png  : the far arm and the cog pauldron behind the hood
  Horacio.png      : legs, faulds, cuirass, belt, tabard and the hood
  Horacio_Near.png : the near arm under the spiked pauldron, and the punches' smears
  Horacio_Glow.png : the soul fire (the face in the hood, the breastplate's eyes and grille), drawn full-bright

Run from the repo root:
    python -P art/bosses/horacio/make_horacio_art.py [--preview FOLDER] [--compare PNG]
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
REF = os.path.join(HERE, "reference", "horacio_user_sheet.png")

# --- the user's colours (art/palettes/cogpunk.gpl: HoracioSteel, HoracioCloth; the soul fire is Fel) -----------------
STEEL = [(32, 20, 28), (48, 32, 38), (64, 45, 50), (82, 60, 64), (101, 77, 79), (122, 96, 96), (146, 118, 115),
         (172, 146, 139), (203, 178, 167), (232, 214, 200)]
CLOTH = [(32, 6, 22), (52, 8, 30), (70, 11, 38), (92, 14, 46), (116, 18, 56), (140, 28, 66), (166, 44, 78),
         (196, 72, 94)]
FEL = [(12, 40, 22), (16, 76, 33), (30, 120, 40), (40, 168, 52), (72, 204, 62), (140, 228, 88), (196, 246, 48),
       (226, 252, 150)]
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42), (180, 116, 60), (212, 154, 90)]
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
VOID = (26, 14, 26)                                         # Plum 0: the dark inside the hood
VOIDS = [VOID, VOID, VOID]

# --- the cell (art px): the rig origin is the ground under the body's middle -----------------------------------------------
CELL = 104
OX, OY = 52, 96
COLUMNS = 9
PAD = 2                                                       # game px between cells

LIGHT = (-0.55, -0.70, 0.46)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)
_h = (LIGHT[0], LIGHT[1], LIGHT[2] + 1.0)
_hl = math.sqrt(sum(c * c for c in _h))
HALF = tuple(c / _hl for c in _h)                              # the half vector to a viewer straight out of the screen

# the metal's calibration against the reference's steel (k-means of its pixels: the ramp's steps 1-4 hold 70% of them,
# 7-9 under 10%): a dark body, the sheen narrowed, the sky dimmed
METAL_DIM, METAL_SPEC, METAL_SKY = 0.64, 0.85, 0.55


# =============================================================================================================================
# shapes the sculpt template lacks
# =============================================================================================================================

class Union:
    """Several shapes as one part (one outline round all of them): the first shape that covers a point gives its normal."""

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
    """A flat plate with a bevelled rim: the normal leans out over the last `bevel` px of every edge, so a plate catches the
    light on its top-left lip and darkens on its bottom-right one (the reference's plate edges)."""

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
            if Poly.sample(self, mx, my) is not None:          # that side is inside: flip to the outside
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


class Cog:
    """A cog-toothed plate seen from the front (the far pauldron): a flat face with a raised hub, the rim and the teeth
    bevelled outwards."""

    def __init__(self, cx, cy, r_root, r_tip, teeth, hub=0.0, phase=0.0):
        self.cx, self.cy, self.r0, self.r1, self.n, self.hub, self.phase = cx, cy, r_root, r_tip, teeth, hub, phase

    def bbox(self):
        return self.cx - self.r1, self.cy - self.r1, self.cx + self.r1, self.cy + self.r1

    def sample(self, lx, ly):
        dx, dy = lx - self.cx, ly - self.cy
        r = math.hypot(dx, dy)
        if r > self.r1:
            return None
        if r > self.r0:
            frac = ((math.atan2(dy, dx) + self.phase) / (2 * math.pi) * self.n) % 1.0
            half = 0.25 - 0.09 * (r - self.r0) / max(1e-6, self.r1 - self.r0)
            if abs(frac - 0.5) > half:
                return None
        if self.hub and r < self.hub:
            u = r / self.hub
            nz = math.sqrt(max(0.0, 1.0 - u * u))
            return dx / self.hub * 0.8, dy / self.hub * 0.8, nz + 0.2
        if r > self.r0 - 1.4:
            ux, uy = dx / (r or 1.0), dy / (r or 1.0)
            return ux * 0.62, uy * 0.62, 0.78
        if r > self.hub + 0.6 and r < self.hub + 1.6:          # a groove round the hub
            ux, uy = dx / (r or 1.0), dy / (r or 1.0)
            return -ux * 0.5, -uy * 0.5, 0.86
        return 0.0, 0.0, 1.0


class Spike(Tube):
    """A cone from a base (radius rb) to a sharp tip: a tube that tapers to nothing."""

    def __init__(self, base, tip, rb):
        super().__init__([base, tip], [rb, 0.3])


FIXED_LIGHT = {"body", "faulds", "belly", "mask", "gorget", "belt", "hood", "hood_brim", "hood_open", "tabard", "flap",
               "far_pauldron", "near_pauldron", "near_rim", "spike_top", "spike_back", "smear"}


def light_mode(name):
    """D4 rule 17 (stable pixels): rigid masses are lit in their own space (a lean or a sway moves their shading with them),
    limbs take the light's turn in 45-degree steps (a swing doesn't make their bands swim)."""
    return "fixed" if name in FIXED_LIGHT else "snap"


class Part:
    """A part: a shape in its frame, a ramp (darkest first), a depth (higher is in front), a plane, a material and its
    shading (metal: a dark body, a specular sheen and the sky on up-facing surfaces; cloth: soft diffuse), a ramp range
    [lo, hi], spots (x, y, rx, ry, steps) and fold lines [(x, y)...] one step darker, in the part's own space."""

    def __init__(self, name, shape, ramp, z, frame=None, plane="mid", mat="metal", lo=1, hi=None, ambient=0.06, kd=0.5,
                 ks=0.55, shin=7.0, sky=0.22, bias=0.0, dither=0.14, spots=(), lines=(), outline=True, glow_from=None,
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
        if mode == "snap":                                     # limbs: the light turns with them only in 45-degree steps
            a = round(self.frame.a / (math.pi / 4)) * (math.pi / 4)
            c, s_ = math.cos(a), math.sin(a)
            nx, ny = nx * c - ny * s_, nx * s_ + ny * c
        elif mode == "world":
            nx, ny = self.frame.rot(nx, ny)
        m = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0     # "fixed": lit in its own space, the shading rides it
        return nx / m, ny / m, nz / m

    def value(self, n):
        lit = n[0] * LIGHT[0] + n[1] * LIGHT[1] + n[2] * LIGHT[2]
        v = self.ambient + self.kd * max(0.0, lit) + self.bias
        if self.mat == "metal":
            sp = max(0.0, n[0] * HALF[0] + n[1] * HALF[1] + n[2] * HALF[2])
            v = v * METAL_DIM + self.ks * METAL_SPEC * sp ** (self.shin * 1.4) + self.sky * METAL_SKY * max(0.0, -n[1])
            if self.horizon:                                    # the horizon reflected: a dark band just under the middle
                hb = n[1] - 0.12
                v -= self.horizon * math.exp(-(hb * hb) / 0.02)
        return max(0.0, min(0.999, v))


def render(parts, w, h, ox, oy, ss=4):
    """The parts into a w x h cell (art px), the rig origin at (ox, oy): (pixels, glow, owner names), keyed (x, y)."""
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
    for (sx, sy) in list(top.keys()):
        pass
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
        covered = sum(e[0] for e in c.values())
        if covered < half:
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
    for idx, part in enumerate(parts):                         # fold lines: pixel-perfect, one step darker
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
    for (x, y), idx in owner.items():                          # outline: dark side and against parts behind
        part = parts[idx]
        k = index[(x, y)]
        if part.outline:
            behind = False
            edge_lit = edge_dark = False
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                o = owner.get((x + dx, y + dy))
                if o is None or (o != idx and parts[o].z < part.z):
                    lit_side = (dx * LIGHT[0] + dy * LIGHT[1]) > 0.1
                    if o is None:
                        if lit_side:
                            edge_lit = True
                        else:
                            edge_dark = True
                    else:
                        behind = True
                        edge_dark = edge_dark or not lit_side
            if edge_dark and not behind:
                k = 0
            elif edge_dark:                                     # against a part behind: a dark crease, not the outline
                k = max(1, min(k - 2, 2))
            elif edge_lit:
                k = max(1, min(k, (part.lo + part.hi) // 2))
            elif behind:
                k = max(1, k - 2)
        out[(x, y)] = k
    for (x, y), idx in owner.items():                          # rim light just inside a lit outline
        part = parts[idx]
        if out[(x, y)] == 0 or not part.outline:
            continue
        for dx, dy in ((-1, 0), (0, -1)):
            q = (x + dx, y + dy)
            if owner.get(q) == idx and out[q] != index[q]:
                out[(x, y)] = min(part.hi - 1, out[(x, y)] + 1) if out[(x, y)] < part.hi - 1 else out[(x, y)]
                break
    for (x, y), idx in owner.items():                          # a cast shadow on parts behind, under and right of a part
        part = parts[idx]
        for dx, dy in ((1, 1), (0, 1)):
            q = (x + dx, y + dy)
            o = owner.get(q)
            if o is not None and parts[o].z < part.z and out[q] > 1:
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
        if v > 0.55:
            out[q] = len(parts[idx].ramp) - 1
    px, glow = {}, {}
    for (x, y), idx in owner.items():
        part = parts[idx]
        c = part.ramp[out[(x, y)]]
        px[(x, y)] = c
        if part.glow_from is not None and out[(x, y)] >= part.glow_from:
            glow[(x, y)] = c
    return px, glow, {q: parts[i].name for q, i in owner.items()}


# =============================================================================================================================
# the rest pose (art px, y down, the origin on the ground under the body's middle, facing left), measured on the
# user's standing pose
# =============================================================================================================================

WAIST = (-4.0, -28.5)          # the torso turns about the waist
NECK = (-7.0, -46.0)           # the hood about the neck
SH_FAR, SH_NEAR = (-15.0, -43.0), (11.0, -44.0)
HIP_FAR, HIP_NEAR = (-8.5, -23.5), (4.5, -23.5)
UPPER_ARM, FORE_ARM = 9.6, 11.6       # shoulder -> elbow -> the fist's middle
THIGH, SHIN = 10.4, 10.2              # hip -> knee -> ankle

# measured on the user's standing pose (64 px, mirrored): fists, ankles; the soul's face (-8.9, -52.4), the chest's eyes
# (-12.9, -43.9) and (-4.7, -44.0), the grille (-8.1, -36.6), the buckle (-5.2, -28.9)
REST = {
    "far_hand": (-19.5, -24.5), "near_hand": (17.0, -24.0),
    "far_foot": (-11.5, -5.0), "near_foot": (11.0, -5.0),
}


class Pose:
    """One frame's pose: the body's offset, the torso's lean (radians, negative = forward, to the left), the hood's turn, the
    fists and ankles (IK targets, model space), the boots' tilts, the tabard's sway, and the soul fire's strength."""

    def __init__(self, **kw):
        self.root = (0.0, 0.0)          # the whole body (whole px for subtle loops)
        self.pelvis = (0.0, 0.0)        # the hips on top of root (a bob)
        self.lean = 0.0
        self.head = 0.0
        self.head_off = (0.0, 0.0)
        self.far_hand = REST["far_hand"]
        self.near_hand = REST["near_hand"]
        self.far_bend, self.near_bend = -1, -1
        self.far_foot = REST["far_foot"]
        self.near_foot = REST["near_foot"]
        self.far_toe, self.near_toe = 0.0, 0.0        # boot tilt (radians, clockwise)
        self.tabard = 0.0                              # the strip's swing (radians, + hem to the right / back)
        self.flap = 0.0
        self.pauldron_lift = 0.0                       # px the pauldrons ride up (breathing, shrugs)
        self.far_hip = (0.0, 0.0)                      # the hips' turn in a stride (each hip's offset)
        self.near_hip = (0.0, 0.0)
        self.joint_glow = 0                            # soul light leaking from the elbows (0 none, 1, 2)
        self.pauldron_off = (0.0, 0.0, 0.0)            # the near pauldron knocked off (dx, dy, turn): the collapse
        self.cog_off = (0.0, 0.0, 0.0)
        self.clamp = False                             # lift the whole frame so nothing sinks under the ground line
        self.torso_off = (0.0, 0.0)                    # the torso pushed by whole px (a small lean without turning it)
        self.soul = 2                                  # 0 out, 1 low, 2 lit, 3 blazing
        self.smear = None                              # (plane, kind, frac) a strike's smear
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
    """Two-bone IK: the elbow (or knee) for a root-target pair; bend +1 puts the joint clockwise of the line."""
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
    """The frame that carries a part drawn between rest_a and rest_b onto a -> b (translation + rotation, no stretch)."""
    ra = math.atan2(rest_b[1] - rest_a[1], rest_b[0] - rest_a[0])
    na = math.atan2(b[1] - a[1], b[0] - a[0])
    return Frame(a[0], a[1], na - ra), rest_a


def local(pts, origin):
    return [(x - origin[0], y - origin[1]) for (x, y) in pts]


# =============================================================================================================================
# the model: a dark under-suit (the reference's near-black gaps between plates) with the plates over it
# =============================================================================================================================

def S(lo, hi):
    return dict(lo=lo, hi=hi)


# the whole body a touch lighter than the fit (D4 rule 18: a body's interior at L* 30 or more; the reference sits at ~27)
GLOBAL_LIFT = 0.15

# each part's brightness fitted to the reference (calibrate(fit=True): its mean ramp step against the reference's on the
# pixels it covers in the standing pose)
PART_BIAS = {
    "belly": -0.33, "body": -0.60, "far_boot": -0.42, "far_cuisse": -0.60, "far_fist": -0.60, "far_knee": -0.40,
    "far_pauldron": -0.17, "far_shin": -0.60, "far_upper": -0.60, "far_vambrace": -0.60, "faulds": +0.03, "flap": -0.29,
    "hood": -0.43, "mask": +0.06, "near_boot": -0.08, "near_cuisse": +0.14, "near_elbow": +0.00, "near_fist": -0.44,
    "near_knee": -0.09, "near_pauldron": -0.16, "near_shin": -0.05, "near_thigh": +0.60, "near_upper": -0.29,
    "near_vambrace": +0.50, "spike_arm": +0.24, "spike_back": +0.30, "spike_top": +0.32, "tabard": -0.30,
}

DARK = dict(ambient=0.03, kd=0.34, ks=0.25, sky=0.12, lo=2, hi=4, dither=0.0)          # the under-suit: mail and padding in shadow
PLATE = dict(ambient=0.08, kd=0.55, ks=0.62, sky=0.3)                     # bright plate


def model(p):
    """The parts for pose p (Parts, each with its plane), and the points the stamps need (model space)."""
    parts = []
    pts = {}
    rx, ry = p.root
    pv = (p.pelvis[0] + rx, p.pelvis[1] + ry)
    waist = add(WAIST, pv)

    to = p.torso_off

    def T(q):                                                   # a rest-space torso point -> this pose
        return add(rot(add(q, pv), waist, p.lean), to)

    torso_frame = Frame(waist[0] + to[0], waist[1] + to[1], p.lean)

    def TP(name, shape, ramp, z, plane="mid", **kw):
        parts.append(Part(name, shape, ramp, z, frame=torso_frame, plane=plane, **kw))

    def tl(q):                                                  # rest point -> the torso frame's local space
        return q[0] - WAIST[0], q[1] - WAIST[1]

    def tls(points):
        return [tl(q) for q in points]

    # --- the torso: the dark body, the cuirass (a mask plate with the eye-slits over a dark belly with the grille), faulds
    TP("body", Ell(*tl((-4.5, -35.0)), 9.0, 11.5, flat=0.2), STEEL, 30, **DARK)
    TP("faulds", Union(Bevel(tls([(-14.0, -29.0), (-6.0, -29.5), (-6.5, -21.5), (-13.5, -22.5)]), bevel=1.5),
                       Bevel(tls([(-2.5, -30.5), (7.5, -32.0), (8.0, -23.0), (-2.0, -21.8)]), bevel=1.5)),
       STEEL, 36, ambient=0.05, kd=0.45, ks=0.45, sky=0.3, **S(1, 6),
       lines=(tls([(-10.0, -28.0), (-10.0, -23.0)]), tls([(3.0, -30.0), (3.0, -22.5)])))
    TP("belly", Bevel(tls([(-13.0, -39.5), (2.0, -40.0), (2.5, -31.5), (-5.0, -29.6), (-12.5, -30.5)]), bevel=1.8,
                      tilt=(0.05, 0.1)), STEEL, 38, ambient=0.07, kd=0.42, ks=0.32, sky=0.18, **S(1, 5))
    TP("mask", Bevel(tls([(-16.4, -47.0), (-12.0, -48.0), (-4.0, -48.2), (0.4, -47.0), (0.6, -43.0), (-2.6, -40.4),
                          (-6.4, -39.2), (-10.4, -39.6), (-14.0, -41.0), (-16.2, -43.4)]), bevel=1.8, tilt=(-0.08, -0.22)),
       STEEL, 42, **PLATE, **S(1, 8), lines=(tls([(-8.8, -47.6), (-8.8, -40.0)]),),
       spots=((tl((-15.0, -46.4))[0], tl((-15.0, -46.4))[1], 0.75, 0.75, 2), (tl((-0.8, -46.2))[0], tl((-0.8, -46.2))[1], 0.75, 0.75, 2)))
    TP("gorget", Ell(*tl((-7.5, -47.2)), 6.2, 2.2, flat=0.5), STEEL, 41, **DARK)
    TP("belt", Tube(tls([(-14.5, -28.4), (-5.2, -29.4), (8.5, -33.0)]), [1.25, 1.25, 1.25]), OAK, 44, mat="cloth",
       ambient=0.14, kd=0.6, **S(1, 3))
    pts["buckle"] = T((-5.2, -29.2))
    pts["eye_far"] = T((-13.0, -43.6))
    pts["eye_near"] = T((-4.6, -43.8))
    pts["grille"] = T((-8.1, -37.0))

    # --- the tabard: a long strip under the buckle and a flap over the near hip; each swings from its top
    top = T((-5.5, -28.0))
    strip = [(-8.8, -28.0), (-2.6, -28.0), (-2.4, -16), (-2.5, -6.5), (-3.9, -8.6), (-5.4, -6.0), (-6.9, -8.4), (-8.6, -6.4),
             (-9.0, -16)]
    sf = Frame(top[0], top[1], p.tabard)                     # cloth hangs by gravity: its angle is absolute
    parts.append(Part("tabard", Bevel(local(strip, (-5.5, -28.0)), bevel=1.2, strength=0.5), CLOTH, 45, frame=sf,
                      mat="cloth", ambient=0.26, kd=0.78, dither=0.06, **S(2, 6),
                      lines=([(-1.4, 3.0), (-1.7, 15.0)], [(1.6, 5.0), (1.5, 19.5)])))
    ftop = T((0.5, -30.5))
    flap = [(-2.4, -29.5), (4.0, -31.4), (9.0, -32.6), (11.6, -28.0), (11.2, -21.0), (9.0, -22.2), (7.0, -20.4),
            (4.8, -21.8), (2.4, -20.8), (0.0, -23.4), (-2.0, -25.5)]
    ff = Frame(ftop[0], ftop[1], p.flap)
    parts.append(Part("flap", Bevel(local(flap, (0.5, -30.5)), bevel=1.2, strength=0.5), CLOTH, 43.5, frame=ff,
                      mat="cloth", ambient=0.26, kd=0.78, dither=0.06, **S(2, 6), lines=([(3.5, 0.5), (7.5, 7.5)], [(9.0, 0.0), (12.0, 5.5)])))

    # --- the hood: about the neck, carried by the torso: a cowl with a peak, its hem wrapping the neck
    neck = T(NECK)
    hf = Frame(neck[0] + p.head_off[0], neck[1] + p.head_off[1], p.lean + p.head)

    def hl(q):
        return q[0] - NECK[0], q[1] - NECK[1]
    hood = Union(Ell(*hl((-7.5, -54.0)), 7.8, 8.0, flat=0.1),
                 Bevel([hl(q) for q in ((-12.0, -58.5), (-8.6, -63.6), (-7.0, -63.4), (-1.6, -58.0))], bevel=1.4,
                       tilt=(-0.1, -0.4)),
                 Bevel([hl(q) for q in ((-15.6, -49.4), (-14.0, -46.6), (-2.0, -46.4), (0.8, -49.8))], bevel=1.3,
                       tilt=(0.0, 0.35)))
    parts.append(Part("hood", hood, CLOTH, 50, frame=hf, mat="cloth", ambient=0.24, kd=0.85, **S(2, 7),
                      lines=([hl((-2.5, -61.5)), hl((0.5, -55.0))], [hl((-6.6, -63.0)), hl((-5.2, -58.5))])))
    o = hl((-9.4, -52.6))
    parts.append(Part("hood_brim", Ell(o[0] - 0.3, o[1] - 0.2, 5.9, 7.1, flat=0.0), CLOTH, 50.5, frame=hf, mat="cloth",
                      outline=False, ambient=0.3, kd=0.9, **S(3, 7)))
    parts.append(Part("hood_open", Ell(o[0], o[1], 4.8, 6.0, flat=1.0), VOIDS, 51, frame=hf, outline=False, mat="cloth",
                      ambient=0.999, kd=0.0, **S(1, 1)))
    pts["face"] = hf.to_world(*hl((-9.2, -52.6)))

    # --- the cog pauldron (far plane, on the torso)
    def piece(rest_centre, off):
        """A frame for a piece riding the torso at rest_centre, knocked off by off = (dx, dy, turn) (the death's collapse)."""
        c = T(rest_centre)
        return Frame(c[0] + off[0], c[1] + off[1], p.lean + off[2])

    cf = piece((-17.0, -48.0 - p.pauldron_lift), p.cog_off)
    parts.append(Part("far_pauldron", Cog(0.0, 0.0, 5.6, 7.6, 10, hub=2.2, phase=0.25), STEEL, 12, frame=cf, plane="far",
                      ambient=0.1, kd=0.6, ks=0.6, sky=0.3, **S(1, 8)))

    nf = piece((7.5, -50.5 - p.pauldron_lift), p.pauldron_off)
    dome = Ell(0.0, 0.0, 9.2, 6.6, flat=0.2)
    rim = Tube([(-9.2, 3.8), (-0.5, 6.8), (9.4, 3.6)], [1.9, 2.1, 1.9])
    parts.append(Part("near_pauldron", dome, STEEL, 62, frame=nf, plane="near", ambient=0.08, kd=0.5, ks=0.65, sky=0.3,
                      **S(1, 9), horizon=0.18, lines=([(-7.6, -1.0), (-3.0, -3.4), (3.0, -3.6), (8.2, -1.4)],)))
    parts.append(Part("near_rim", rim, STEEL, 62.5, frame=nf, plane="near", ambient=0.12, kd=0.6, ks=0.7, sky=0.45,
                      **S(2, 9), spots=tuple((dx, 4.2 + 2.6 * (1 - (dx / 9.0) ** 2), 0.75, 0.75, 2) for dx in (-6.0, -1.0, 4.0))))
    parts.append(Part("spike_top", Spike((-1.6, -4.6), (-0.6, -11.8), 3.0), STEEL, 61, frame=nf, plane="near",
                      ambient=0.12, kd=0.62, ks=0.7, **S(1, 9)))
    parts.append(Part("spike_back", Spike((5.4, -3.4), (10.2, -8.2), 2.8), STEEL, 61, frame=nf, plane="near",
                      ambient=0.12, kd=0.62, ks=0.7, **S(1, 9)))
    pts["slit"] = nf.to_world(-4.5, -0.5)
    pts["near_pauldron"] = nf.to_world(0.0, 0.0)
    pts["cog"] = cf.to_world(0.0, 0.0)

    # --- arms: shoulders on the torso, two-bone IK to the fists (dark mail upper arm, plate elbow, vambrace, gauntlet)
    def arm(side, shoulder_rest, hand, bend, plane, zb, dim):
        sh = T(shoulder_rest)
        elbow, fist = ik(sh, hand, UPPER_ARM, FORE_ARM, bend)
        rest_el, rest_fist = ik(shoulder_rest, REST[side + "_hand"], UPPER_ARM, FORE_ARM, bend)
        uf, uo = bone_frame(sh, elbow, shoulder_rest, rest_el)
        ff, fo = bone_frame(elbow, fist, rest_el, rest_fist)
        hi = 8 - dim
        near = side == "near"
        parts.append(Part(side + "_upper", Tube(local([shoulder_rest, rest_el], uo), [3.4, 3.1]), STEEL, zb, frame=uf,
                          plane=plane, **dict(DARK, hi=5, kd=0.42)))               # mail: a step lighter than the padding
        r_v = 4.9 if near else 4.0
        v0 = lerp(rest_el, rest_fist, 0.16)
        v1 = lerp(rest_el, rest_fist, 0.62)
        zf = 63.0 if near else zb                              # the near forearm is in front of the spiked pauldron
        parts.append(Part(side + "_vambrace", Tube(local([v0, v1], fo), [r_v * 0.92, r_v]), STEEL, zf + 1, frame=ff,
                          plane=plane, **PLATE, **S(1, hi),
                          lines=([local([lerp(rest_el, rest_fist, 0.42)], fo)[0], local([lerp(rest_el, rest_fist, 0.43)], fo)[0]],)))
        el = local([rest_el], uo)[0]
        parts.append(Part(side + "_elbow", Ell(el[0], el[1], 3.2 if near else 2.7, 3.0 if near else 2.5, flat=0.2),
                          STEEL, zb + 2, frame=uf, plane=plane, **PLATE, **S(1, hi)))
        fr = local([rest_fist], fo)[0]
        hw, hh = (4.8, 4.9) if near else (4.0, 4.3)
        fx_, fy_ = fr
        box = [(fx_ - hw + 1.2, fy_ - hh), (fx_ + hw - 1.0, fy_ - hh), (fx_ + hw, fy_ - hh + 1.4), (fx_ + hw, fy_ + hh - 1.6),
               (fx_ + hw - 1.4, fy_ + hh), (fx_ - hw + 1.0, fy_ + hh), (fx_ - hw, fy_ + hh - 1.4), (fx_ - hw, fy_ - hh + 1.6)]
        knuckle = fy_ - hh * 0.15
        fingers = [[(fx_ + dx, knuckle + 1.0), (fx_ + dx, fy_ + hh - 0.6)] for dx in (-hw * 0.5, 0.0, hw * 0.5)]
        parts.append(Part(side + "_fist", Bevel(box, bevel=1.6, strength=0.8), STEEL, zf + 3, frame=ff, plane=plane,
                          **PLATE, **S(1, hi), lines=[[(fx_ - hw + 0.6, knuckle), (fx_ + hw - 0.6, knuckle)]] + fingers,
                          spots=((fx_ - hw * 0.45, fy_ - hh * 0.6, 0.8, 0.8, 2),)))
        c0, c1 = lerp(rest_el, rest_fist, 0.56), lerp(rest_el, rest_fist, 0.66)
        parts.append(Part(side + "_cuff", Tube(local([c0, c1], fo), [r_v + 0.7, r_v + 0.7]), STEEL, zf + 2.5, frame=ff,
                          plane=plane, **PLATE, **S(2, hi),
                          spots=((local([lerp(rest_el, rest_fist, 0.61)], fo)[0][0] - r_v * 0.5,
                                  local([lerp(rest_el, rest_fist, 0.61)], fo)[0][1], 0.75, 0.75, 2),)))
        if near:                                              # the vambrace's spike, out of its back
            sp = local([lerp(rest_el, rest_fist, 0.3)], fo)[0]
            parts.append(Part("spike_arm", Spike((sp[0] + 2.6, sp[1]), (sp[0] + 7.0, sp[1] - 7.2), 2.4), STEEL, zf + 0.5,
                              frame=ff, plane=plane, ambient=0.12, kd=0.62, ks=0.7, **S(1, hi)))
        pts[side + "_fist"] = fist
        pts[side + "_elbow"] = elbow
        return fist

    arm("far", SH_FAR, p.far_hand, p.far_bend, "far", 14, 1)
    arm("near", SH_NEAR, p.near_hand, p.near_bend, "near", 56, 0)

    # --- legs: hips on the pelvis, two-bone IK to the ankles (knees forward): dark thigh, plate cuisse, knee cop, greave, sabaton
    def leg(side, hip_rest, foot, toe, zb, r_thigh, r_shin, shift):
        hip = add(add(hip_rest, pv), shift)
        knee, ankle = ik(hip, foot, THIGH, SHIN, 1)
        rest_knee, rest_ankle = ik(hip_rest, REST[side + "_foot"], THIGH, SHIN, 1)
        tf, to_ = bone_frame(hip, knee, hip_rest, rest_knee)
        sf_, so = bone_frame(knee, ankle, rest_knee, rest_ankle)
        parts.append(Part(side + "_thigh", Tube(local([hip_rest, rest_knee], to_), [r_thigh, r_thigh * 0.9]), STEEL,
                          zb, frame=tf, **DARK))
        c0, c1 = lerp(hip_rest, rest_knee, 0.2), lerp(hip_rest, rest_knee, 0.7)
        parts.append(Part(side + "_cuisse", Tube(local([c0, c1], to_), [r_thigh * 0.8, r_thigh * 0.72]), STEEL, zb + 0.5,
                          frame=tf, ambient=0.05, kd=0.45, ks=0.45, sky=0.25, **S(1, 6)))
        g0, g1 = lerp(rest_knee, rest_ankle, 0.25), lerp(rest_knee, rest_ankle, 0.95)
        parts.append(Part(side + "_shin", Tube(local([g0, g1], so), [r_shin * 0.85, r_shin]), STEEL, zb + 1, frame=sf_,
                          **PLATE, **S(1, 8), lines=([local([g0], so)[0], local([g1], so)[0]],)))
        kn = local([rest_knee], to_)[0]
        parts.append(Part(side + "_knee", Ell(kn[0], kn[1], r_thigh * 0.92, r_thigh * 0.88, flat=0.15), STEEL, zb + 2,
                          frame=tf, ambient=0.12, kd=0.6, ks=0.75, sky=0.3, **S(1, 9), horizon=0.15))
        ax, ay = rest_ankle
        boot = [(ax - 5.6, ay + 2.2), (ax - 4.6, ay - 0.6), (ax - 1.4, ay - 2.2), (ax + 3.4, ay - 1.8),
                (ax + 4.8, ay + 1.0), (ax + 4.6, ay + 4.6), (ax - 6.0, ay + 4.6)]
        bf = Frame(ankle[0], ankle[1], toe)
        parts.append(Part(side + "_boot", Bevel(local(boot, rest_ankle), bevel=1.5), STEEL, zb + 3, frame=bf,
                          **PLATE, **S(1, 8), lines=([(-4.0, 2.4), (3.6, 2.4)],)))
        pts[side + "_ankle"] = ankle
        pts[side + "_knee"] = knee

    leg("far", HIP_FAR, add(p.far_foot, (rx, ry)), p.far_toe, 20, 4.0, 3.5, p.far_hip)
    leg("near", HIP_NEAR, add(p.near_foot, (rx, ry)), p.near_toe, 26, 4.4, 3.8, p.near_hip)
    return parts, pts

# =============================================================================================================================
# stamps: the soul fire's features, the buckle, the slit (hand-placed at the target size, D4 / the pixel-art skill)
# =============================================================================================================================

def stamp(planes, glow, p, pts):
    mid, near = planes["mid"], planes["near"]

    def put(cv, x, y, c, g=False):
        q = (int(math.floor(x)), int(math.floor(y)))
        if q in cv:
            cv[q] = c
            if g:
                glow[q] = c

    s = p.soul
    # the soul's face in the hood: a flame skull in the void, the hood's brim shadowing its brow (rows top to bottom,
    # digits are Fel steps, '.' leaves the void; facing left, so the features sit a pixel to the front)
    FACE = ("..1221..",
            ".123321.",
            "1W4113W1",
            "13511351",
            "12355321",
            ".123521.",
            ".141412.",
            "..1221..")
    fx, fy = pts["face"]
    if s > 0:
        lift = {1: -2, 2: 0, 3: 1}[min(3, s)]
        for r, row in enumerate(FACE):
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                q = (int(math.floor(fx + c - 4.5)), int(math.floor(fy + r - 4.0)))
                if q not in mid or mid[q] != VOID:
                    continue
                k = 7 if ch == "W" else int(ch)
                k = max(1, min(7, k + lift + (1 if ch == "W" and s >= 3 else 0)))
                if ch == "W" and s == 1:
                    k = 4
                mid[q] = FEL[k]
                glow[q] = FEL[k]
    # the breastplate's face: two round eyes of soul light on the mask plate (the user's design: 3 x 3 orbs)
    for key in ("eye_far", "eye_near"):
        ex, ey = pts[key]
        for (dx, dy, k) in ((-1, -1, 3), (0, -1, 5), (1, -1, 3), (-1, 0, 5), (0, 0, 7), (1, 0, 5), (-1, 1, 3), (0, 1, 4),
                            (1, 1, 2)):
            if s > 0:
                kk = max(1, min(7, k + {1: -2, 2: 0, 3: 0}[min(3, s)]))
                put(mid, ex + dx, ey + dy, FEL[kk], True)
            else:
                put(mid, ex + dx, ey + dy, STEEL[0] if (dx, dy) == (0, 0) else STEEL[1])
    # the grille: a rounded vent in the belly, three slits of soul light between dark bars
    gx, gy = pts["grille"]
    VENT = (".0000.",
            "0aaaa0",
            "011110",
            "0bbbb0",
            ".0000.")
    for r, row in enumerate(VENT):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = gx + c - 3, gy + r - 2
            if ch == "0":
                put(mid, x, y, STEEL[0])
            elif ch == "1":
                put(mid, x, y, STEEL[2])
            elif s > 0:
                k = (6 if ch == "b" else 4) + {1: -2, 2: 0, 3: 1}[min(3, s)]
                put(mid, x, y, FEL[max(1, min(7, k))], True)
            else:
                put(mid, x, y, STEEL[1])
    # the brass buckle
    bx, by = pts["buckle"]
    for (dx, dy, col) in ((-1, -1, BRASS[4]), (0, -1, BRASS[5]), (1, -1, BRASS[3]), (-1, 0, BRASS[3]), (0, 0, OAK[1]),
                          (1, 0, BRASS[2]), (-1, 1, BRASS[2]), (0, 1, BRASS[2]), (1, 1, BRASS[1])):
        put(mid, bx + dx, by + dy, col)
    # the near pauldron's slit
    sx, sy = pts["slit"]
    for dx in range(0, 7):
        put(near, sx + dx, sy, STEEL[0] if dx not in (0, 6) else STEEL[2])
        if dx in (1, 2, 3, 4, 5):
            put(near, sx + dx, sy + 1, STEEL[3])


# =============================================================================================================================
# rendering
# =============================================================================================================================

def render_pose(p):
    """Planes for pose p: {plane: {(x, y): rgb}} in cell coordinates (origin at OX, OY), and the glow layer."""
    parts, pts = model(p)
    for (plane, a, b, r, z) in (p.smear or ()):
        # a strike's smear: the fist's sweep as a bright streak behind it (D4 rule 10), no outline (it is motion, not a body)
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
    cpts = {k: (v[0] + OX, v[1] + OY) for k, v in pts.items()}
    stamp(planes, glow, p, cpts)
    if p.clamp:                                                 # a heap or a kneel: nothing below the ground line (the
        low = max((y for pl in planes.values() for (_, y) in pl), default=OY)     # draw clips one art px under it)
        if low > OY:
            d = low - OY
            planes = {k: {(x, y - d): c for (x, y), c in v.items()} for k, v in planes.items()}
            glow = {(x, y - d): c for (x, y), c in glow.items()}
            cpts = {k: (v[0], v[1] - d) for k, v in cpts.items()}
    if p.joint_glow:                                            # soul light through the elbow joints when the arm opens
        for key, plane in (("far_elbow", "far"), ("near_elbow", "near")):
            ex, ey = cpts[key]
            cells = ((0, 0, 6), (1, 0, 4), (0, 1, 4), (-1, 0, 3), (0, -1, 3)) if p.joint_glow >= 2 else ((0, 0, 5), (1, 0, 3))
            for (dx, dy, k) in cells:
                q = (int(math.floor(ex + dx)), int(math.floor(ey + dy)))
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


def compare(path, pose=None, fig=0):
    """The user's pose (mirrored to face left) beside the model, both at 6x."""
    boxes = [(8, 4, 88, 108), (131, 4, 222, 108), (245, 4, 342, 108)]
    ref = Image.open(REF).convert("RGBA").crop(boxes[fig]).transpose(Image.FLIP_LEFT_RIGHT)
    k = 64 / 99 * 6
    ref = ref.resize((int(ref.width * k), int(ref.height * k)), Image.LANCZOS)
    planes, glow, _ = render_pose(pose or Pose())
    crop = 12
    model_img = to_image(composite(planes), 6, (19, 14, 18, 255)).crop((crop * 6, (OY - 70) * 6, (CELL - crop) * 6, (OY + 2) * 6))
    w = ref.width + model_img.width + 30
    h = max(ref.height, model_img.height) + 20
    sheet = Image.new("RGBA", (w, h), (19, 14, 18, 255))
    sheet.alpha_composite(ref, (10, 10 + 6 * 6))
    sheet.alpha_composite(model_img, (ref.width + 20, 10))
    sheet.save(path)




# =============================================================================================================================
# calibration against the user's standing pose (dev tool: --calibrate): each part's mean ramp step in the model and in the
# reference, on the pixels the part covers in the model (the reference traced at 64 px, mirrored, aligned by silhouette)
# =============================================================================================================================

def reference_trace(fig=0, art_h=64):
    """The user's pose as (material, rgb) per art pixel at art_h px tall, mirrored to face left: per-material area votes, so
    colours never mix across materials."""
    import colorsys
    boxes = [(8, 88), (131, 222), (245, 342)]
    top, bot = 5, 104
    src = Image.open(REF).convert("RGB")
    W, H = src.size
    px = src.load()

    def classify(c):
        r, g, b = (v / 255.0 for v in c)
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        h *= 360
        if abs(c[0] - 19) + abs(c[1] - 14) + abs(c[2] - 18) < 22 and v < 0.11:
            return "bg"
        if v < 0.06:
            return "void"
        if 60 < h < 170 and s > 0.28 and v > 0.1:
            return "glow"
        if h > 295 and s > 0.55 and v > 0.12:
            return "cloth"
        if 12 < h < 55 and s > 0.42 and v > 0.15:
            return "leather"
        return "steel"
    x0, x1 = boxes[fig]
    scale = (bot - top) / art_h
    w = int((x1 - x0) / scale)
    out = {}
    for r in range(art_h):
        for c in range(w):
            votes, sums = {}, {}
            sx0, sx1 = x0 + c * scale, x0 + (c + 1) * scale
            sy0, sy1 = top + r * scale, top + (r + 1) * scale
            for yy in range(int(sy0), int(math.ceil(sy1))):
                for xx in range(int(sx0), int(math.ceil(sx1))):
                    if not (0 <= xx < W and 0 <= yy < H):
                        continue
                    wgt = (min(xx + 1, sx1) - max(xx, sx0)) * (min(yy + 1, sy1) - max(yy, sy0))
                    if wgt <= 0:
                        continue
                    m = classify(px[xx, yy])
                    votes[m] = votes.get(m, 0.0) + wgt
                    s = sums.setdefault(m, [0.0, 0.0, 0.0])
                    for i in range(3):
                        s[i] += px[xx, yy][i] * wgt
            m = max(votes, key=votes.get)
            if m == "bg" and votes["bg"] < 0.6 * sum(votes.values()):
                m = max((k for k in votes if k != "bg"), key=votes.get)
            if m == "bg":
                continue
            col = tuple(int(sums[m][i] / votes[m]) for i in range(3))
            out[(w - 1 - c, r)] = (m, col)
    return out, w


def nearest_index(col, ramp):
    return min(range(len(ramp)), key=lambda k: sum((col[i] - ramp[k][i]) ** 2 for i in range(3)))


def calibrate():
    ref, w = reference_trace(0)
    parts, pts = model(Pose())
    owners = {}
    model_px = {}
    for plane in ("far", "mid", "near"):
        sel = [q for q in parts if q.plane == plane]
        px, gl, own = render(sel, CELL, CELL, OX, OY)
        owners.update(own)
        model_px.update(px)
    mset = set(model_px)
    rset = set(ref)
    best = None
    for dx in range(-40, 0):
        for dy in range(-40, 0):
            sh = {(x + dx, y + dy) for (x, y) in mset}
            inter = len(sh & rset)
            iou = inter / (len(sh) + len(rset) - inter)
            if best is None or iou > best[0]:
                best = (iou, dx, dy)
    iou, dx, dy = best
    print("silhouette IoU %.3f at offset (%d, %d): model cell (x, y) -> reference (x %+d, y %+d)" % (iou, dx, dy, dx, dy))
    stats = {}
    for q, name in owners.items():
        rq = (q[0] + dx, q[1] + dy)
        col = model_px[q]
        ramp = STEEL if col in STEEL else CLOTH if col in CLOTH else None
        if ramp is None or rq not in ref:
            continue
        m, rc = ref[rq]
        if (ramp is STEEL and m != "steel" and m != "void") or (ramp is CLOTH and m != "cloth"):
            continue
        ri = 0 if m == "void" else nearest_index(rc, ramp)
        s = stats.setdefault(name, [0, 0.0, 0.0])
        s[0] += 1
        s[1] += ramp.index(col)
        s[2] += ri
    print("%-16s %5s %7s %7s %6s" % ("part", "px", "model", "ref", "diff"))
    for name, (n, a, b) in sorted(stats.items(), key=lambda t: -t[1][0]):
        print("%-16s %5d %7.2f %7.2f %+6.2f" % (name, n, a / n, b / n, a / n - b / n))
    missing = len(rset - {(x + dx, y + dy) for (x, y) in mset})
    extra = len({(x + dx, y + dy) for (x, y) in mset} - rset)
    print("reference pixels the model misses: %d, model pixels outside the reference: %d" % (missing, extra))
    return dx, dy


def overlay(path, dx, dy):
    """The model's silhouette edges drawn over the reference trace (8x), to see where shapes differ."""
    ref, w = reference_trace(0)
    planes, glow, _ = render_pose(Pose())
    comp = composite(planes)
    z = 8
    img = Image.new("RGB", (w * z, 64 * z), (19, 14, 18))
    for (x, y), (m, col) in ref.items():
        img.paste(col, (x * z, y * z, x * z + z, y * z + z))
    mset = {(x + dx, y + dy) for (x, y) in comp}
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    for (x, y) in mset:
        for (ex, ey) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + ex, y + ey) not in mset:
                x0, y0 = x * z, y * z
                if ex == 1:
                    d.line([(x0 + z - 1, y0), (x0 + z - 1, y0 + z - 1)], fill=(0, 255, 255))
                elif ex == -1:
                    d.line([(x0, y0), (x0, y0 + z - 1)], fill=(0, 255, 255))
                elif ey == 1:
                    d.line([(x0, y0 + z - 1), (x0 + z - 1, y0 + z - 1)], fill=(0, 255, 255))
                else:
                    d.line([(x0, y0), (x0 + z - 1, y0)], fill=(0, 255, 255))
    img.save(path)


# =============================================================================================================================
# the animations (D4 rules 10 and 22: eased, anticipation and follow-through, in-betweens where a pose moves far; loops
# move by whole pixels; planted feet slide back by exactly the root motion)
# =============================================================================================================================

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


def blend(pa, pb, t, **over):
    """An in-between of two poses (eased by the caller); the soul fire and smears come from `over` or the nearer pose."""
    q = Pose()
    for k in ("root", "pelvis", "lean", "head", "head_off", "far_hand", "near_hand", "far_foot", "near_foot", "far_toe",
              "near_toe", "tabard", "flap", "pauldron_lift", "far_hip", "near_hip", "pauldron_off", "cog_off", "torso_off"):
        setattr(q, k, mix(getattr(pa, k), getattr(pb, k), t))
    q.clamp = pa.clamp or pb.clamp
    q.soul = pa.soul if t < 0.5 else pb.soul
    q.joint_glow = pa.joint_glow if t < 0.5 else pb.joint_glow
    for k, v in over.items():
        setattr(q, k, v)
    return q


def whole(p):
    """Rounds the body's moves to whole pixels (subtle loops: no sub-pixel shimmer, D4 rule 17)."""
    p.pelvis = (round(p.pelvis[0]), round(p.pelvis[1]))
    p.torso_off = (round(p.torso_off[0]), round(p.torso_off[1]))
    p.root = (round(p.root[0]), round(p.root[1]))
    return p


IDLE_F, WALK_F, RUN_F = 6, 8, 6
WALK_STEP = 4                    # art px the planted foot slides a walk frame (= the body's move: 8 game px)
RUN_STEP = 6                     # a run frame (12 game px)


def idle_frames():
    """Breathing: the torso rises a pixel and settles, the fists ride with it, the tabard sways a pixel at its hem."""
    out = []
    rise = [0, 0, 1, 1, 1, 0]
    sway = [0.0, 0.025, 0.045, 0.025, 0.0, -0.02]
    for i in range(IDLE_F):
        r = rise[i]
        out.append(Pose(pelvis=(0, -r), far_hand=add(REST["far_hand"], (0, -r)), near_hand=add(REST["near_hand"], (0, -r)),
                        tabard=sway[i], flap=sway[(i + 5) % IDLE_F] * 0.8))
    return out


def walk_frames():
    """A heavy stomp (the user's walking step: the near leg forward, the near arm swung back, the tabard trailing): each
    foot planted five frames, sliding back WALK_STEP a frame, and swung forward in three with a lift; the body sinks at
    each heel strike."""
    near_x = [-6, -2, 2, 6, 10, 7, 2, -3]
    near_lift = [0, 0, 0, 0, 0, 3, 5, 3]
    far_x = [2, -1, -6, -11, -14, -10, -6, -2]
    far_lift = [0, 3, 5, 3, 0, 0, 0, 0]
    bob = [2, 1, -1, 0, 2, 1, -1, 0]
    out = []
    for i in range(WALK_F):
        t = i / WALK_F
        c = math.cos(2 * math.pi * t)
        sw = math.sin(2 * math.pi * t)
        b = bob[i]
        p = Pose(pelvis=(-1, b),
                 near_foot=(near_x[i], -5 - near_lift[i]), far_foot=(far_x[i], -5 - far_lift[i]),
                 near_toe=(-0.3 if i == 5 else 0.15 if i == 7 else 0.0), far_toe=(-0.3 if i == 1 else 0.15 if i == 3 else 0.0),
                 near_hip=(-1.5 * c, 0.0), far_hip=(1.5 * c, 0.0),
                 near_hand=(17 + 6 * c, -25 - 1.5 * c * c + b), far_hand=(-19 - 5 * c, -25.5 - 1.5 * c * c + b),
                 tabard=-0.04 * sw - 0.03, flap=-0.03 * math.sin(2 * math.pi * t - 0.9) - 0.02)
        out.append(whole(p))
    return out


def run_frames():
    """The charge's run (the user's running stride: a hard forward lean, the far leg thrown back, the near arm pumping back
    with its fist high, the tabard streaming behind)."""
    near_ft = [(-10, -5), (-4, -5), (3, -8), (11, -13), (5, -16), (-6, -11)]
    far_ft = [(10, -13), (3, -16), (-8, -11), (-14, -5), (-8, -5), (-1, -8)]
    near_toe = [0.0, 0.0, -0.4, -0.6, -0.2, 0.25]
    far_toe = [-0.6, -0.2, 0.25, 0.0, 0.0, -0.4]
    bob = [1, 0, -1, 1, 0, -1]                     # a pixel a frame: the checker (and the eye) reads bigger jumps as flicker
    out = []
    for i in range(RUN_F):
        t = i / RUN_F
        c = math.cos(2 * math.pi * t)
        p = Pose(lean=-0.30, pelvis=(-2, bob[i] + 1), head=0.12,
                 near_foot=near_ft[i], far_foot=far_ft[i], near_toe=near_toe[i], far_toe=far_toe[i],
                 near_hip=(-2.0 * c, 0.0), far_hip=(2.5 * c, 0.0),
                 near_hand=(8 + 14 * c, -36 - 3 * c + bob[i]), far_hand=(-12 - 6 * c, -31 + 2 * c + bob[i]),
                 tabard=-1.05, flap=-0.75,
                 joint_glow=1)
        out.append(whole(p))
    return out


STANCE = dict(far_foot=(-16.0, -5.0), near_foot=(12.0, -5.0), pelvis=(0.0, 1.0))


def P(base, **kw):
    """A pose on a base dict (a stance), the keywords winning."""
    d = dict(base)
    d.update(kw)
    return Pose(**d)


WIDE = dict(far_foot=(-19.0, -5.0), near_foot=(14.0, -5.0), pelvis=(0.0, 2.0))     # a fighting stance, feet wide


def grab_frames():
    """The leap's grab (0.58.0, user: "jumps to grab them in the air"): both arms flung forward and up at the target with
    the hands open, then the catch, fists together in front of the chest round whoever he caught. In the air: the legs trail."""
    reach = Pose(pelvis=(-1.0, -4.0), lean=-0.22, head=0.05, far_hand=(-33.0, -57.0), near_hand=(-18.0, -45.0),
                 far_foot=(-9.0, -11.0), near_foot=(10.0, -9.0), far_toe=0.3, near_toe=-0.4, soul=3, joint_glow=2,
                 tabard=0.45, flap=0.35, pauldron_lift=1)
    clutch = Pose(pelvis=(0.0, -4.0), lean=-0.1, far_hand=(-25.0, -47.0), near_hand=(-14.0, -49.0),
                  far_foot=(-10.0, -10.0), near_foot=(9.0, -10.0), far_toe=0.2, near_toe=-0.2, soul=3, joint_glow=1,
                  tabard=0.2, flap=0.15)
    return [whole(reach), whole(clutch)]


def summon_frames():
    """The ghost cog's summoning (0.58.0, user: "first he must allways start by summoning a ghost cog"): the near hand rises
    overhead, palm up, the soul fire blazing as the cog takes shape above it; then the hand sweeps forward at the target."""
    lift = P(WIDE, torso_off=(1, 0), far_hand=(-18.0, -29.0), near_hand=(15.0, -36.0), soul=2)
    rise = P(WIDE, lean=0.06, far_hand=(-17.0, -30.0), near_hand=(10.0, -57.0), soul=3, pauldron_lift=1, joint_glow=1)
    high = P(WIDE, lean=0.1, head=0.12, far_hand=(-16.0, -31.0), near_hand=(7.0, -64.0), soul=3, pauldron_lift=1,
             joint_glow=2, tabard=-0.04)
    hold = P(WIDE, lean=0.1, head=0.12, far_hand=(-16.0, -32.0), near_hand=(7.0, -65.0), soul=3, pauldron_lift=1,
             joint_glow=2, tabard=-0.06, flap=-0.04)
    sweep = P(WIDE, lean=-0.08, torso_off=(-2, 0), far_hand=(-19.0, -29.0), near_hand=(-11.0, -40.0), soul=3, joint_glow=1,
              tabard=0.06)
    sweep.smear = (("near", (8.0, -58.0), (-5.0, -44.0), 3.6, 63),)
    hold.pelvis = (0.0, 1.0)                                      # a pixel up as the cog takes shape
    settle = blend(sweep, P(WIDE), 0.6)
    return [whole(lift), whole(rise), whole(high), whole(hold), whole(sweep), whole(settle)]


def hadouken_frames():
    """The fel blast (0.58.0, user: "briefly charges and shoots a homming fell energy" ball): both hands drawn back to the near
    hip and cupped while the fel energy gathers between them (an effect in code), then both arms thrust forward, palms out."""
    draw = P(WIDE, torso_off=(2, 0), pelvis=(2.0, 2.0), lean=0.05, far_hand=(1.0, -31.0), near_hand=(11.0, -30.0), soul=3,
             near_bend=-1, far_bend=-1, tabard=0.04)
    charge = P(WIDE, torso_off=(2, 1), pelvis=(3.0, 4.0), lean=0.08, far_hand=(2.0, -28.0), near_hand=(11.0, -27.0), soul=3,
               joint_glow=1, tabard=0.06)
    charge2 = P(WIDE, torso_off=(2, 1), pelvis=(3.0, 4.0), lean=0.08, far_hand=(2.0, -28.0), near_hand=(11.0, -27.0), soul=3,
                joint_glow=2, pauldron_lift=1, tabard=0.06)
    push = P(WIDE, torso_off=(-1, 1), pelvis=(0.0, 3.0), lean=-0.04, far_hand=(-24.0, -36.0), near_hand=(-8.0, -38.0), soul=3,
             joint_glow=2, tabard=-0.02)
    thrust = P(WIDE, torso_off=(-4, 1), pelvis=(-3.0, 3.0), lean=-0.14, far_hand=(-37.0, -40.0), near_hand=(-26.0, -42.0),
               far_foot=(-21.0, -5.0), soul=3, joint_glow=2, tabard=0.12, flap=0.08)
    push.smear = (("far", (-6.0, -33.0), (-20.0, -36.0), 3.4, 13), ("near", (6.0, -32.0), (-5.0, -37.0), 3.8, 63))
    hold = P(WIDE, torso_off=(-4, 1), pelvis=(-3.0, 3.0), lean=-0.14, far_hand=(-36.0, -40.0), near_hand=(-25.0, -42.0),
             far_foot=(-21.0, -5.0), soul=2, joint_glow=1, tabard=0.08, flap=0.05)
    recover = blend(hold, P(WIDE), 0.6)
    return [whole(q) for q in (draw, charge, charge2, push, thrust, hold, recover)]


def dash_punch_frames():
    """The fel dash punches (0.58.0, user: "a sequence of 3 fell dash punches"): coiled low with a fist drawn back, then a
    flying lunge with the fist thrown out ahead of him (the far fist, then the near one), and the recovery."""
    def coil(fist_back):
        far = (-5.0, -33.0) if fist_back == "far" else (-23.0, -35.0)
        near = (6.0, -37.0) if fist_back == "far" else (19.0, -40.0)
        return P(WIDE, pelvis=(3.0, 5.0), lean=-0.32, head=0.08, far_hand=far, near_hand=near, far_foot=(-20.0, -5.0),
                 near_foot=(16.0, -5.0), soul=3, joint_glow=1, tabard=0.12, flap=0.08, pauldron_lift=1 if fist_back == "near" else 0)

    def lunge(fist):
        if fist == "far":
            far, near = (-44.0, -36.0), (12.0, -32.0)
            smear = (("far", (-14.0, -36.0), (-38.0, -36.0), 4.2, 13),)
            lean = -0.48
        else:
            far, near = (-10.0, -30.0), (-30.0, -35.0)
            smear = (("near", (-6.0, -44.0), (-24.0, -37.0), 4.6, 63),)
            lean = -0.5
        q = Pose(pelvis=(-3.0, 3.0), lean=lean, head=0.14, torso_off=(-4, 1), far_hand=far, near_hand=near,
                 far_foot=(-12.0, -8.0), near_foot=(19.0, -9.0), far_toe=-0.3, near_toe=-0.7, soul=3, joint_glow=2,
                 tabard=0.85, flap=0.6)
        q.smear = smear
        return q

    recover = P(WIDE, pelvis=(1.0, 3.0), lean=-0.16, far_hand=(-22.0, -33.0), near_hand=(8.0, -34.0), soul=2, tabard=0.2,
                flap=0.12)
    return [whole(q) for q in (coil("far"), lunge("far"), coil("near"), lunge("near"), recover)]


def flurry_frames():
    """The punch flurry (0.58.0, user: "stands still and perform a flurry of punches shooting rusted cog on every punch"):
    planted wide, straight punches by turns, each fist snapping out (smeared) and back past the other; a rusted cog leaves the
    fist with each punch (in code)."""
    guard = P(WIDE, torso_off=(-1, 0), lean=-0.08, far_hand=(-23.0, -39.0), near_hand=(3.0, -42.0), soul=3)
    far_out = P(WIDE, torso_off=(-3, 1), lean=-0.12, far_hand=(-39.0, -40.0), near_hand=(6.0, -39.0), soul=3, joint_glow=2,
                far_hip=(-1.0, 0.0))
    far_out.smear = (("far", (-21.0, -40.0), (-35.0, -40.0), 3.6, 13),)
    mid = P(WIDE, torso_off=(-2, 0), lean=-0.1, far_hand=(-27.0, -39.0), near_hand=(-4.0, -42.0), soul=3, joint_glow=1)
    near_out = P(WIDE, torso_off=(-4, 1), lean=-0.2, far_hand=(-18.0, -33.0), near_hand=(-26.0, -39.0), soul=3, joint_glow=2,
                 near_hip=(-1.0, 0.0), pauldron_lift=1)
    near_out.smear = (("near", (-6.0, -42.0), (-21.0, -39.5), 4.2, 63),)
    mid2 = P(WIDE, torso_off=(-2, 0), lean=-0.12, far_hand=(-26.0, -38.0), near_hand=(-6.0, -42.0), soul=3, joint_glow=1)
    end = blend(guard, P(WIDE), 0.6)
    return [whole(q) for q in (guard, far_out, mid, near_out, mid2, end)]


def slam_frames():
    """Both fists overhead and down: the anticipation crouch, the raise, the apex (the telegraph), the swing (smeared),
    the impact on the ground in front, the hold while the wave leaves, the rise, the recover."""
    crouch = Pose(pelvis=(1.0, 3.0), lean=-0.1, far_hand=(-15.0, -32.0), near_hand=(9.0, -33.0), far_foot=(-14.0, -5.0),
                  near_foot=(12.0, -5.0))
    raise_ = Pose(pelvis=(0.0, -1.0), lean=0.06, far_hand=(-11.0, -60.0), near_hand=(1.0, -62.0), far_foot=(-14.0, -5.0),
                  near_foot=(12.0, -5.0), pauldron_lift=1, soul=3, joint_glow=1)
    apex = Pose(pelvis=(1.0, -2.0), lean=0.12, far_hand=(-8.0, -66.0), near_hand=(3.0, -67.0), far_foot=(-14.0, -5.0),
                near_foot=(12.0, -5.0), pauldron_lift=1, soul=3, joint_glow=2, far_toe=0.0)
    swing = Pose(pelvis=(-2.0, 2.0), lean=-0.28, far_hand=(-26.0, -44.0), near_hand=(-18.0, -46.0), far_foot=(-15.0, -5.0),
                 near_foot=(12.0, -5.0), soul=3, joint_glow=1, tabard=0.1)
    impact = Pose(pelvis=(-3.0, 6.0), lean=-0.55, head=0.1, far_hand=(-27.0, -6.0), near_hand=(-19.0, -6.0),
                  far_foot=(-15.0, -5.0), near_foot=(12.0, -5.0), soul=3, tabard=0.2, flap=0.15)
    swing.smear = (("far", (-14.0, -62.0), (-24.0, -46.0), 3.8, 13), ("near", (-2.0, -64.0), (-16.0, -48.0), 4.4, 63))
    hold = Pose(pelvis=(-3.0, 6.0), lean=-0.55, head=0.1, far_hand=(-27.0, -6.0), near_hand=(-19.0, -6.0),
                far_foot=(-15.0, -5.0), near_foot=(12.0, -5.0), soul=2, tabard=0.12, flap=0.1)
    rise = Pose(pelvis=(-1.0, 3.0), lean=-0.25, far_hand=(-22.0, -20.0), near_hand=(-10.0, -22.0), far_foot=(-15.0, -5.0),
                near_foot=(12.0, -5.0))
    return [crouch, raise_, apex, swing, impact, hold, rise, blend(rise, Pose(), 0.6)]


def leap_frames():
    """The leaping slam's take-off and flight (it lands on the slam's impact): a deep crouch, the launch, the tuck at the
    top with both fists overhead, the fall with the fists coming down."""
    crouch = Pose(pelvis=(1.0, 7.0), lean=-0.3, far_hand=(-12.0, -16.0), near_hand=(16.0, -18.0), far_foot=(-14.0, -5.0),
                  near_foot=(12.0, -5.0), tabard=0.05)
    launch = Pose(pelvis=(0.0, -3.0), lean=0.02, far_hand=(-13.0, -54.0), near_hand=(2.0, -57.0), far_foot=(-11.0, -6.0),
                  near_foot=(9.0, -8.0), far_toe=-0.5, near_toe=-0.6, soul=3, tabard=-0.15, flap=-0.1)
    tuck = Pose(pelvis=(0.0, -4.0), lean=0.1, far_hand=(-9.0, -62.0), near_hand=(4.0, -63.0), far_foot=(-12.0, -11.0),
                near_foot=(8.0, -10.0), far_toe=0.2, near_toe=0.1, soul=3, joint_glow=2, tabard=-0.35, flap=-0.3)
    fall = Pose(pelvis=(-1.0, -2.0), lean=-0.2, far_hand=(-24.0, -46.0), near_hand=(-16.0, -48.0), far_foot=(-13.0, -6.0),
                near_foot=(10.0, -7.0), far_toe=0.1, soul=3, joint_glow=1, tabard=0.35, flap=0.3)
    fall.smear = (("far", (-12.0, -62.0), (-22.0, -48.0), 3.6, 13), ("near", (0.0, -64.0), (-14.0, -50.0), 4.2, 63))
    return [crouch, launch, tuck, fall]


def burst_frames():
    """The cog burst (0.58.0, user: "he shoots a shotgun burst of 6 rusted cogs"; the soul breath's frames of 0.55.0): he
    rears back while the grille in his belly blazes, then throws his chest out and the cogs blast from it."""
    rear = Pose(torso_off=(2, -1), pelvis=(1.0, 0.0), far_hand=(-14.0, -30.0), near_hand=(22.0, -32.0), pauldron_lift=1, soul=3)
    deeper = Pose(torso_off=(3, -1), pelvis=(2.0, 0.0), far_hand=(-12.0, -32.0), near_hand=(24.0, -35.0), pauldron_lift=1,
                  soul=3, joint_glow=1)
    thrust = Pose(torso_off=(-3, 1), pelvis=(-2.0, 1.0), far_hand=(-8.0, -22.0), near_hand=(25.0, -24.0), soul=3,
                  joint_glow=2, far_foot=(-14.0, -5.0), near_foot=(12.0, -5.0))
    hold = Pose(torso_off=(-3, 1), pelvis=(-2.0, 1.0), far_hand=(-8.0, -22.0), near_hand=(25.0, -24.0), soul=3,
                joint_glow=2, far_foot=(-14.0, -5.0), near_foot=(12.0, -5.0))
    back1 = Pose(torso_off=(-2, 1), pelvis=(-1.0, 1.0), far_hand=(-12.0, -23.0), near_hand=(22.0, -24.0), soul=2,
                 far_foot=(-13.0, -5.0), near_foot=(11.5, -5.0))
    back2 = Pose(torso_off=(-1, 0), far_hand=(-17.0, -24.0), near_hand=(19.0, -24.0))
    return [whole(q) for q in (rear, deeper, thrust, hold, back1, back2)]


KNEEL = dict(pelvis=(1.0, 11.0), far_foot=(-12.0, -5.0), near_foot=(15.0, -2.0), near_toe=-1.25, near_hip=(1.0, 0.0),
             clamp=True)


def intro_frames():
    """The awakening: the armour kneels dark, the soul fire catches in the hood and the breastplate, it rises and roars."""
    dark = P(KNEEL, lean=-0.32, head=-0.25, far_hand=(-15.0, -14.0), near_hand=(9.0, -6.0), soul=0, tabard=0.15, flap=0.1)
    spark = P(KNEEL, lean=-0.32, head=-0.25, far_hand=(-15.0, -14.0), near_hand=(9.0, -6.0), soul=1, tabard=0.15, flap=0.1)
    lift = P(KNEEL, lean=-0.22, head=-0.05, far_hand=(-15.0, -15.0), near_hand=(9.0, -7.0), soul=2, tabard=0.12, flap=0.08)
    rising = Pose(pelvis=(0.0, 6.0), lean=-0.16, far_hand=(-17.0, -18.0), near_hand=(13.0, -16.0), far_foot=(-12.0, -5.0),
                  near_foot=(13.0, -4.0), near_toe=-0.4, soul=2, tabard=0.06)
    up = Pose(pelvis=(0.0, 2.0), lean=-0.06, far_hand=(-18.0, -22.0), near_hand=(16.0, -21.0), soul=2)
    gather = Pose(pelvis=(0.0, 1.0), lean=0.06, far_hand=(-15.0, -32.0), near_hand=(13.0, -33.0), soul=3, pauldron_lift=1)
    roar = Pose(pelvis=(0.0, -1.0), lean=0.14, head=0.12, far_hand=(-30.0, -46.0), near_hand=(30.0, -48.0), soul=3,
                pauldron_lift=1, joint_glow=2, far_foot=(-14.0, -5.0), near_foot=(13.0, -5.0), tabard=-0.08, flap=-0.06)
    return [dark, spark, lift, rising, up, gather, roar, blend(roar, Pose(), 0.6)]


def death_frames():
    """The collapse: it staggers back, drops to a knee, slumps, its soul fire gutters out and the empty armour falls apart
    (the pauldrons slide off, the hood folds onto the heap); the soul wisp that leaves is an effect drawn in code."""
    stagger = Pose(lean=0.2, pelvis=(3.0, 1.0), head=0.15, far_hand=(-24.0, -32.0), near_hand=(25.0, -30.0), soul=2,
                   near_foot=(14.0, -5.0), far_foot=(-9.0, -5.0), tabard=-0.12, flap=-0.1, joint_glow=1)
    reel = Pose(lean=0.1, pelvis=(4.0, 3.0), head=0.05, far_hand=(-20.0, -26.0), near_hand=(24.0, -25.0), soul=1,
                near_foot=(15.0, -5.0), far_foot=(-9.0, -5.0), tabard=-0.06)
    knee = P(KNEEL, lean=-0.18, head=-0.1, far_hand=(-16.0, -15.0), near_hand=(12.0, -8.0), soul=1, tabard=0.08)
    slump = P(KNEEL, lean=-0.42, head=-0.3, far_hand=(-17.0, -4.0), near_hand=(8.0, -4.0), soul=1, tabard=0.2, flap=0.12)
    out_ = P(KNEEL, lean=-0.48, head=-0.4, far_hand=(-17.0, -3.0), near_hand=(8.0, -3.0), soul=0, tabard=0.22, flap=0.14)
    fall1 = Pose(pelvis=(1.0, 15.0), far_foot=(-12.0, -4.0), near_foot=(16.0, -2.0), near_toe=-1.3, far_toe=0.3,
                 lean=-0.8, head=-0.6, head_off=(-2.0, 3.0), far_hand=(-22.0, -3.0), near_hand=(2.0, -3.0), soul=0,
                 pauldron_off=(4.0, 4.0, 0.35), cog_off=(-3.0, 5.0, -0.5), tabard=0.6, flap=0.4, clamp=True)
    fall2 = Pose(pelvis=(2.0, 18.0), far_foot=(-12.0, -3.0), near_foot=(17.0, -2.0), near_toe=-1.4, far_toe=0.5,
                 lean=-1.15, head=-0.9, head_off=(-4.0, 8.0), far_hand=(-26.0, -3.0), near_hand=(-4.0, -3.0), soul=0,
                 pauldron_off=(9.0, 16.0, 0.9), cog_off=(-6.0, 14.0, -1.2), tabard=1.0, flap=0.7, clamp=True)
    heap = Pose(pelvis=(2.0, 19.0), far_foot=(-12.0, -3.0), near_foot=(17.0, -2.0), near_toe=-1.45, far_toe=0.55,
                lean=-1.25, head=-1.0, head_off=(-5.0, 10.0), far_hand=(-28.0, -3.0), near_hand=(-6.0, -3.0), soul=0,
                pauldron_off=(12.0, 22.0, 1.3), cog_off=(-7.0, 19.0, -1.5), tabard=1.15, flap=0.8, clamp=True)
    return [stagger, reel, knee, slump, out_, fall1, fall2, heap]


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
    """A contact sheet of rendered frames (composite + glow), numbered."""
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


def strip(poses, path, scale=4, crop=(14, 22, 90, 100), bg=(30, 30, 36), extra_first=True):
    """One sequence in a row (the first frame repeated at the end: the loop's seam), cropped round the body."""
    from PIL import ImageDraw
    x0, y0, x1, y1 = crop
    imgs = []
    for p in poses + ([poses[0]] if extra_first else []):
        planes, glow, _ = render_pose(p)
        im = to_image(composite(planes), scale, bg + (255,)).crop((x0 * scale, y0 * scale, x1 * scale, y1 * scale))
        imgs.append(im)
    w = sum(i.width for i in imgs) + 4 * (len(imgs) + 1)
    out = Image.new("RGBA", (w, imgs[0].height + 8), (16, 16, 20, 255))
    x = 4
    d = ImageDraw.Draw(out)
    for k, im in enumerate(imgs):
        out.alpha_composite(im, (x, 4))
        d.text((x + 3, 6), str(k), fill=(255, 220, 120, 255))
        x += im.width + 4
    out.save(path)


def stack(rows, path, scale=3, crop=(4, 14, 100, 100), bg=(30, 30, 36)):
    """Several sequences, one per row, labelled."""
    from PIL import ImageDraw
    x0, y0, x1, y1 = crop
    cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
    cols = max(len(r[1]) for r in rows)
    out = Image.new("RGBA", (cols * (cw + 3) + 3, len(rows) * (ch + 14) + 3), (16, 16, 20, 255))
    d = ImageDraw.Draw(out)
    for ri, (name, poses) in enumerate(rows):
        y = 3 + ri * (ch + 14)
        d.text((4, y), name, fill=(255, 220, 120, 255))
        for k, p in enumerate(poses):
            planes, glow, _ = render_pose(p)
            im = to_image(composite(planes), scale, bg + (255,)).crop((x0 * scale, y0 * scale, x1 * scale, y1 * scale))
            out.alpha_composite(im, (3 + k * (cw + 3), y + 12))
            d.text((6 + k * (cw + 3), y + 13), str(k), fill=(200, 200, 200, 255))
    out.save(path)


# =============================================================================================================================
# export: grid sheets (2x, equal square cells, COLUMNS a row, PAD game px apart) and the rig data the C# reads
# =============================================================================================================================

VERSION = "0.58.0"


def export_sheets(rendered):
    n = len(rendered)
    cg = CELL * 2
    rows = (n + COLUMNS - 1) // COLUMNS
    W = COLUMNS * cg + (COLUMNS - 1) * PAD
    H = rows * cg + (rows - 1) * PAD
    layers = {k: Image.new("RGBA", (W, H), (0, 0, 0, 0)) for k in ("far", "mid", "near", "glow")}
    for i, (planes, glow, pts) in enumerate(rendered):
        ox, oy = (i % COLUMNS) * (cg + PAD), (i // COLUMNS) * (cg + PAD)
        for k in ("far", "mid", "near"):
            im = layers[k]
            for (x, y), c in planes[k].items():
                if 0 <= x < CELL and 0 <= y < CELL:
                    im.paste(tuple(c) + (255,), (ox + x * 2, oy + y * 2, ox + x * 2 + 2, oy + y * 2 + 2))
        for (x, y), c in glow.items():
            if 0 <= x < CELL and 0 <= y < CELL:
                layers["glow"].paste(tuple(c) + (255,), (ox + x * 2, oy + y * 2, ox + x * 2 + 2, oy + y * 2 + 2))
    names = {"far": "Horacio_Far.png", "mid": "Horacio.png", "near": "Horacio_Near.png", "glow": "Horacio_Glow.png"}
    os.makedirs(OUT, exist_ok=True)
    for k, nm in names.items():
        layers[k].save(os.path.join(OUT, nm))
    return W, H


def body_box(rendered):
    """The hurtbox from the standing frames: the torso, hood and legs (the mid plane) without the spikes and fists, centred on
    the origin as the game centres the hitbox (game px)."""
    xs, ys = [], []
    for i in range(IDLE_F):
        for (x, y) in rendered[i][0]["mid"]:
            xs.append(x - OX)
            ys.append(y - OY)
    half = max(abs(min(xs)), abs(max(xs) + 1))
    width = int(round(min(half, 15) * 2 * 2))           # the body, not the flowing cloth: at most 30 art px wide
    height = int(round((-min(ys)) * 2)) - 4             # the hood's peak is cloth: a little off the top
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
        % (CELL * 2, CELL * 2, CELL * 2, OX * 2, OY * 2, n, COLUMNS, PAD),
    ]
    for (name, start, count) in seqs:
        lines.append("\t\tpublic const int %s = %d, %sFrames = %d;" % (name, start, name, count))
    lines += [
        "\t\t/// <summary>Game px the body moves a walk frame (the planted foot slides back exactly that much), and a run frame.</summary>",
        "\t\tpublic const int WalkStep = %d, RunStep = %d;" % (WALK_STEP * 2, RUN_STEP * 2),
        "\t\t/// <summary>Key frames, sequence-relative: the slam's apex (the carry), swing and impact; the leap's launch and fall; the",
        "\t\t/// grab's reach and clutch; the summon's raised hand and its sweep; the fel blast's charge and thrust; the dash",
        "\t\t/// punches' lunges; the flurry's far and near punches; the cog burst's thrust; the intro's roar.</summary>",
        "\t\tpublic const int SlamApex = 2, SlamSwing = 3, SlamImpact = 4, LeapLaunch = 1, LeapFall = 3, GrabReach = 0, GrabClutch = 1;",
        "\t\tpublic const int SummonHigh = 2, SummonHold = 3, SummonSweep = 4, HadoukenCharge = 1, HadoukenThrust = 4;",
        "\t\tpublic const int DashCoilFar = 0, DashLungeFar = 1, DashCoilNear = 2, DashLungeNear = 3, DashRecover = 4;",
        "\t\tpublic const int FlurryGuard = 0, FlurryFar = 1, FlurryMid = 2, FlurryNear = 3, FlurryMid2 = 4, FlurryEnd = 5;",
        "\t\tpublic const int BurstThrust = 2, IntroRoar = 6;",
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
    """One-frame colour pops (a shading band or a fold line flipping in place: A, B, A on an interior pixel where B is
    nowhere round it in the frames before and after) go back to A, plane by plane: the inverse of tools/check_flicker.py's
    flash test (as art/secrets/naga/make_naga_art.deflicker_plane). Silhouettes and moving parts are never touched."""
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
# the small sprites: the ghost cog, the fel orb, the rusted cog, the high shockwave, the soul that leaves, the leap's mark, the head icon and the
# Cultist Flyer (opaque pixel art from the same ramps; flames use a value field cut into bands)
# =============================================================================================================================

IVORY = [(52, 38, 30), (104, 84, 64), (152, 132, 104), (196, 180, 150), (228, 218, 192), (250, 246, 230)]


def _noise(x, y, seed):
    """A smooth 0..1 value noise (a few octaves of hashed lattice values, bilinear)."""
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
    """A value field {(x, y): v} cut into colour bands: cuts descending, ramp_idx the Fel step for each band; a band below the
    last cut is empty. Silhouette pixels take Fel[outline] (a dark green rim, never black); lone pixels are smoothed away."""
    px = {}
    for q, v in field.items():
        for c, k in zip(cuts, ramp_idx):
            if v >= c:
                px[q] = k
                break
    seen = set()                                            # no specks: drop pieces under 6 px (8-connected)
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
    for q in list(px):                                      # and no one-pixel spurs
        nb = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (q[0] + dx, q[1] + dy) in px)
        if nb <= 1:
            del px[q]
    out = {}
    for (x, y), k in px.items():
        edge = any((x + dx, y + dy) not in px for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        out[(x, y)] = FEL[outline] if edge else FEL[k]
    return out


def _strip(frames, w, h, path):
    """Frames (dicts of 1x pixels) stacked vertically, 1 art px (2 game px) apart, exported 2x."""
    img = Image.new("RGBA", (w * 2, len(frames) * (h + 1) * 2 - 2), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        for (x, y), c in f.items():
            if 0 <= x < w and 0 <= y < h:
                X, Y = x * 2, (i * (h + 1) + y) * 2
                img.paste(tuple(c) + (255,), (X, Y, X + 2, Y + 2))
    img.save(path)


COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]

GHOST_COG_CELL, GHOST_COG_FRAMES = 27, 16       # 54 game px; 16 frames across 90 degrees (4 spokes, 8 teeth: it repeats)
ORB_CELL, ORB_FRAMES = 48, 4                    # each fel orb size centred in a 96 game px cell, 4 swirl frames
ORB_SIZES = (12, 14, 16, 18, 21, 24, 27, 30, 34, 38, 42, 46)      # art px across, smallest (just thrown) to largest
RUST_COG_CELL, RUST_COG_FRAMES = 12, 8          # 24 game px; 8 frames across 45 degrees (8 teeth)
WAVE_W, WAVE_H = 24, 56                         # the high shockwave (48 x 112 game px)


def ghost_cog_frame(angle_deg, cell=GHOST_COG_CELL):
    """The ghost cog (0.58.0, user: "summoning a ghost cog (like the cultists cog that appears when they worship)"): the
    cultists' ritual cog (art/cogcultists/make_cog_cultist_art.ritual_cog_frame: 8 teeth, 4 spokes, a hub) at 1.4 times its
    size, burning in his ghostly soul fire instead of gilt (drawn translucent in code, as the ritual cog is). Lit from the top
    left; a dark green rim, never black."""
    c = (cell - 1) * 0.5
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    k = 1.4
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
    for (x, y) in px:                                       # a dark green rim on the outer silhouette
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + ddx, y + ddy)
            if q not in px and 0 <= q[0] < cell and 0 <= q[1] < cell and math.hypot(q[0] - c, q[1] - c) > 6.5 * k:
                out[q] = FEL[2]
    return out


def ghost_cog_frames():
    return [ghost_cog_frame(i * 90.0 / GHOST_COG_FRAMES) for i in range(GHOST_COG_FRAMES)]


def orb_frame(size, f):
    """One fel orb (0.58.0, user: "a homming fell energy hadouken that increases in size while it travels"): a round ball of
    fel energy with a white-hot heart; inside it three arms of fire swirl round the heart (turning a quarter a frame) and its
    rim licks out in small tongues. A value field cut into bands (the pixel-art skill's fire), centred in an ORB_CELL square."""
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
            u = r / max(1.0, R)                                     # 0 at the heart, 1 at the rim
            edge = 1.0 - u + 0.09 * max(0.0, math.cos(7.0 * a + f * 1.9 + size)) + (_noise(x + f * 4.0, y, 71) - 0.5) * 0.08
            if edge <= 0.0:
                continue
            swirl = math.cos(3.0 * a - u * 3.6 + f * math.pi / 2.0)
            inner = max(0.0, 1.0 - u * 1.15)                        # the swirl and the heart live inside the rim
            v = 0.16 + 0.55 * max(0.0, 1.0 - u) ** 1.25 + 0.3 * swirl * inner * (1.0 - inner * 0.5)
            v += (_noise(x * 1.3 - f * 2.0, y * 1.3 + f * 3.0, 59 + size) - 0.5) * 0.12
            if u < 0.28:
                v = max(v, 0.78)                                    # the white-hot heart
            field[(x, y)] = v
    return _bands(field, (0.74, 0.56, 0.4, 0.26, 0.0), (7, 6, 5, 4, 3), outline=2)


def orb_frames():
    return [[orb_frame(s, f) for f in range(ORB_FRAMES)] for s in ORB_SIZES]


def rust_cog_frame(angle_deg, cell=RUST_COG_CELL):
    """One of his rusted cogs (0.58.0, user: "a shotgun burst of 6 rusted cogs"): an 8-tooth cog in rusted copper with his
    soul fire smouldering in its hub, lit from the top left, outlined in the darkest copper."""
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
    """The landing's high shockwave running left (0.58.0, user: "every time he lands from a jump he sends a high shockwave
    both directions"; 24 x 56): a tall crest of soul fire rising steeply at its front, highest just behind it and falling
    away in a long tail, its top licking in tongues that change frame to frame, over the rubble it throws up."""
    out = []
    W, H = WAVE_W, WAVE_H
    peak = H - 4                                                               # the crest's height above the ground
    for f in range(4):
        field = {}
        for x in range(1, W - 1):
            if x < 5:
                h = peak * (0.62 + 0.38 * (x - 1) / 4.0)                       # the steep front
            else:
                h = peak * math.exp(-(x - 5) / 10.5)                           # the long tail behind it
            h += 2.2 * (_noise(x * 1.7, f * 3.0, 67) - 0.5) * (h / peak)       # tongues along the top
            h = max(3.0, h)
            top = (H - 1) - h
            for y in range(int(math.floor(top)), H):
                depth = (y - top) / max(1.0, h)                                # 0 at the top, 1 at the ground
                v = 0.22 + 0.5 * (1.0 - depth) * (1.0 - (x - 1) / (W - 2)) + 0.28 * max(0.0, 1.0 - abs(x - 4) / 7.0) * depth
                v += (_noise(x * 1.3 + f * 2.7, y * 0.55 - f * 5.0, 61) - 0.5) * 0.32
                field[(x, y)] = v
        px = _bands(field, (0.74, 0.56, 0.38, 0.2, -1.0), (7, 6, 5, 4, 3))
        for x in range(1, W - 1):                                              # the broken stone at its foot
            for y in (H - 4, H - 3, H - 2):
                if (x * 7 + y * 3 + f) % 5 != 0 and (x, y) in px:
                    px[(x, y)] = STEEL[2 + ((x + y + f) % 3)]
            px[(x, H - 1)] = STEEL[1]
        out.append(px)
    return out


def soul_frames():
    """The soul leaving the armour (16 x 24): a ghost-flame with the face that burned in the hood, its tail flickering."""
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
    """The leap's landing mark (32 x 10): a flat ellipse of soul fire on the ground, brightest in its middle, its rim licking
    up in tongues that flicker frame to frame."""
    out = []
    for f in range(4):
        field = {}
        for y in range(10):
            for x in range(32):
                e = math.hypot((x + 0.5 - 16.0) / 14.5, (y + 0.5 - 7.2) / 2.5)
                v = 1.0 - e
                if y < 6:                                                    # tongues over the rim
                    lick = _noise(x * 1.4 + f * 7.0, f * 2.0, 41)
                    v = max(v, (lick - 0.45) * 1.6 - (6 - y) * 0.16) if abs(x + 0.5 - 16.0) < 14.0 else v
                if v > 0.0:
                    field[(x, y)] = v
        out.append(_bands(field, (0.6, 0.35, 0.15, 0.02), (6, 5, 4, 3)))
    return out


def head_icon():
    """The boss head icon: the crimson hood with the soul's face, cut from the standing frame (1x), exported 2x."""
    planes, glow, _ = render_pose(Pose())
    comp = composite(planes)
    x0, y0 = OX - 16, OY - 65
    px = {}
    for (x, y), c in comp.items():
        if x0 <= x < x0 + 18 and y0 <= y < y0 + 18 and planes["mid"].get((x, y)) == c:
            px[(x - x0, y - y0)] = c
    return px, 18, 18


def flyer_icon():
    """A creased handbill stamped with the cult's crimson cog and a green hub."""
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
    stamp = (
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
    for y, row in enumerate(stamp, start=4):
        for x, shade in enumerate(row, start=3):
            if shade != ".":
                px[x, y] = palette[shade]
    return px, len(paper[0]), len(paper)


def _grid(rows, w, h, path):
    """Rows of frames (dicts of 1x pixels): a row a size, a column a frame, 1 art px (2 game px) apart, exported 2x."""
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
    ap.add_argument("--compare")
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    if a.compare:
        compare(a.compare)
    if not a.no_export:
        export_all(a.preview)
        export_extras()
