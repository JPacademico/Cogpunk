"""Source for the Jade Cursed Glaives' 0.36.0 art (D4), 2026-12-10. Run from the repo root:

    python -P art/bosses/jadey/make_glaive_forms_art.py [--preview FILE]

User, 2026-12-10: the glaives' last research nodes transform them ("1a - jade demon glaive ... 1b - fellflame glaive ...
sprites for both transformations are on this prompt image (use it almost identical), follow the base jade cursed glaive
weapon design for clue and keep "3d" effect attack animation for both versions"); the infused swings' slash projectiles
smaller and "cooler ... to match the phanton slash effect that the weapon already has"; better "slash fan aura visuals" on
the infused throw; the Fellflame Glaive's "quick jade energy laser beam".

The forms are the user's own pixel-art references (reference/jade_demon_glaive_user_2026-12-10.webp and
reference/fellflame_glaive_user_2026-12-10.webp; the folder is gitignored, so their trace is cached in
glaive_forms_trace.txt and a machine without them still runs this):
  1. every opaque pixel of the reference to the nearest colour (CIELAB) of the form's ramps (its big pieces only);
  2. down to the reference's own block size (BLOCK px: an AI-drawn grid drifts, so each block takes its commonest colour);
  3. down to WIDTH px by material (outline, steel, lime, olive, gilt, plum, fire): each pixel takes the material with the most
     area (lime and gilt weighted up, so thin lines survive), and its ramp step from that material's mean lightness;
  4. lone specks merged, the left half mirrored (the design is symmetric), each outline pixel the darkest shade of the
     material it bounds, the lit side's outline a step lighter (selout).
Each form is then posed through make_jadey_loot_art.py's own 3D swing and spin (GlaiveArt), so its attack animation is the
base glaive's, frame for frame (the phantom slash, JadeGlaiveSlash_Trail.png, is shared). The traced 88 px forms are 176 game
px across, a step up from the base glaive's 140.

The effects (all opaque pixels, added in game: alpha-0 colours in vanilla's premultiplied batch):
  * JadeFellSlash.png: the infused swing's flying crescent in the phantom slash's own style (the fel ramp in bands, one bright
    cutting edge, thinning to its tips) and two thirds the size of 0.35.0's, HEADINGS headings (rows) x FELL_FRAMES frames
    (columns: forming, full, full with its streaks moved on, breaking). Rendered per heading, never turned in game.
  * JadeFellThrowAura.png: the infused throw's fan: three crescents chasing round the spin plane (tipped back SPIN_TILT
    degrees, as the thrown glaive's), AURA_FRAMES phases of its 120-degree cycle (turning clockwise; mirrored in game).
  * JadeFellBeam.png / JadeFellBeamSpark.png: the Fellflame Glaive's jade beam (tiling segments: full, thinning, sparks) and
    the star at its muzzle and where it stops.
  * JadeDemonGlaive_Node.png / FellflameGlaive_Node.png: the forms at research-icon size.
Outputs (Content/Bosses/Jadey/Weapons/): JadeDemonGlaive.png, JadeDemonGlaive_Slash.png, JadeDemonGlaive_Thrown.png,
JadeDemonGlaive_Node.png, FellflameGlaive.png, FellflameGlaive_Slash.png, FellflameGlaive_Thrown.png,
FellflameGlaive_Node.png, JadeFellSlash.png, JadeFellThrowAura.png, JadeFellBeam.png, JadeFellBeamSpark.png,
JadeGlaiveFormRigData.cs.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_jadey_loot_art as L  # noqa: E402
import user_art  # noqa: E402
from rig import RAMP, COLOR_INDEX, Canvas, selout, soften_orphans  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/Bosses/Jadey/Weapons/"
CACHE = os.path.join(HERE, "glaive_forms_trace.txt")
ST, FEL, PLUM, G, OLIVE, FIRE, ROGUE = (RAMP[k] for k in ("steel", "fel", "plum", "gilt", "olive", "fellfire", "rogue"))

WIDTH = 88                                         # 1x px across (176 in game; the base glaive is 70, 140)
FORMS = {
    # name: reference, block size (px), the hub's row (the hand's grip, the emblem's middle), materials, weights
    "JadeDemonGlaive": dict(
        ref="art/bosses/jadey/reference/jade_demon_glaive_user_2026-12-10.webp", block=14.77, hub_row=21, icon_crop=18,
        materials={"dark": [ST[0], PLUM[0], G[0], OLIVE[0], FEL[0], FIRE[0]], "steel": ST[1:], "lime": FEL[1:] + FIRE[1:],
                   "olive": OLIVE[1:], "gilt": G[1:], "plum": PLUM[1:]},
        weights={"lime": 1.5, "dark": 0.9, "gilt": 1.2},
        outline={"steel": ST[0], "lime": FIRE[0], "olive": OLIVE[0], "gilt": G[0], "plum": PLUM[0]}),
    "FellflameGlaive": dict(
        ref="art/bosses/jadey/reference/fellflame_glaive_user_2026-12-10.webp", block=13.31, hub_row=24, icon_crop=24,
        materials={"dark": [PLUM[0], G[0], FEL[0], FIRE[0], ROGUE[0]], "fire": FIRE[1:] + FEL[1:], "plum": PLUM[1:] + ROGUE[1:],
                   "gilt": G[1:]},
        weights={"dark": 0.9, "gilt": 1.35},
        outline={"fire": FIRE[0], "plum": PLUM[0], "gilt": G[0]}),
}


def L_of(c):
    return user_art.lab(c)[0]


# ================================================================================================
# Tracing the references
# ================================================================================================
def opaque_pieces(im, keep=0.02):
    """The reference's opaque pixels in its big pieces (a piece under `keep` of the biggest is a stray speck)."""
    w, h = im.size
    px = im.load()
    seen = bytearray(w * h)
    pieces = []
    for y in range(h):
        for x in range(w):
            if seen[y * w + x] or px[x, y][3] < 128:
                continue
            stack, pts = [(x, y)], []
            seen[y * w + x] = 1
            while stack:
                cx, cy = stack.pop()
                pts.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and px[nx, ny][3] >= 128:
                        seen[ny * w + nx] = 1
                        stack.append((nx, ny))
            pieces.append(pts)
    pieces.sort(key=len, reverse=True)
    return [p for p in pieces if len(p) >= len(pieces[0]) * keep]


def posterize(path, colours):
    """{(x, y): palette colour} for the reference's opaque pixels (nearest in CIELAB, cached per 6-bit colour)."""
    im = Image.open(os.path.join(ROOT, path)).convert("RGBA")
    px = im.load()
    labs = [(user_art.lab(c), c) for c in colours]
    cache, out = {}, {}
    for piece in opaque_pieces(im):
        for (x, y) in piece:
            r, g, b, _ = px[x, y]
            key = (r >> 2, g >> 2, b >> 2)
            c = cache.get(key)
            if c is None:
                lc = user_art.lab((r, g, b))
                c = min(labs, key=lambda t: (t[0][0] - lc[0]) ** 2 + (t[0][1] - lc[1]) ** 2 + (t[0][2] - lc[2]) ** 2)[1]
                cache[key] = c
            out[(x, y)] = c
    return out


def block_mode(post, size, fill=0.5):
    """Down to the reference's own blocks: each block's commonest colour (filled when `fill` of it is)."""
    xs, ys = [x for x, _ in post], [y for _, y in post]
    x0, y0 = min(xs), min(ys)
    tw, th = int(math.ceil((max(xs) - x0 + 1) / size)), int(math.ceil((max(ys) - y0 + 1) / size))
    out = {}
    for ty in range(th):
        for tx in range(tw):
            votes, area = {}, 0
            for y in range(int(ty * size), int(math.ceil((ty + 1) * size))):
                for x in range(int(tx * size), int(math.ceil((tx + 1) * size))):
                    c = post.get((x + x0, y + y0))
                    if c is not None:
                        area += 1
                        votes[c] = votes.get(c, 0) + 1
            if votes and area >= fill * size * size:
                out[(tx, ty)] = max(votes.items(), key=lambda kv: (kv[1], -sum(kv[0])))[0]
    return out


def by_material(native, materials, scale, weights, fill=0.45):
    """{(x, y): (material, colour)}: each pixel's material by area (weighted), its shade by that material's mean L*."""
    owner = {}
    for name, ramp in materials.items():
        for c in ramp:
            owner.setdefault(c, name)
    xs, ys = [x for x, _ in native], [y for _, y in native]
    x0, y0 = min(xs), min(ys)
    tw = int(math.ceil((max(xs) - x0 + 1) / scale))
    th = int(math.ceil((max(ys) - y0 + 1) / scale))
    out = {}
    for ty in range(th):
        for tx in range(tw):
            fx0, fx1, fy0, fy1 = tx * scale, (tx + 1) * scale, ty * scale, (ty + 1) * scale
            area, votes, lsum = 0.0, {}, {}
            for y in range(int(math.floor(fy0)), int(math.ceil(fy1))):
                oy = min(fy1, y + 1) - max(fy0, y)
                for x in range(int(math.floor(fx0)), int(math.ceil(fx1))):
                    ox = min(fx1, x + 1) - max(fx0, x)
                    c = native.get((x + x0, y + y0))
                    if c is None or ox <= 0 or oy <= 0:
                        continue
                    a = ox * oy
                    m = owner.get(c, "dark")
                    area += a
                    votes[m] = votes.get(m, 0.0) + a * weights.get(m, 1.0)
                    s = lsum.setdefault(m, [0.0, 0.0])
                    s[0] += a * L_of(c)
                    s[1] += a
            if area < fill * scale * scale or not votes:
                continue
            m = max(votes.items(), key=lambda kv: kv[1])[0]
            lm = lsum[m][0] / max(1e-6, lsum[m][1])
            out[(tx, ty)] = (m, min(materials[m], key=lambda c: abs(L_of(c) - lm)))
    return out


def despeckle(pix):
    """A pixel none of whose 4 filled neighbours (3+) shares its material takes their commonest material (lime accents stay)."""
    changes = {}
    for (x, y), (m, c) in pix.items():
        if m == "lime":
            continue
        nb = [pix.get((x + dx, y + dy)) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        filled = [n for n in nb if n is not None]
        if len(filled) < 3 or any(n[0] == m for n in filled):
            continue
        mats = [n[0] for n in filled]
        major = max(set(mats), key=mats.count)
        shades = [n[1] for n in filled if n[0] == major]
        changes[(x, y)] = (major, max(set(shades), key=shades.count))
    pix.update(changes)
    return pix


def trace(name):
    """The form at WIDTH px as {(x, y): (material, colour)} (from the reference, else the cache)."""
    spec = FORMS[name]
    if not os.path.exists(os.path.join(ROOT, spec["ref"])):
        return read_cache()[name]
    allowed = [c for ramp in spec["materials"].values() for c in ramp]
    native = block_mode(posterize(spec["ref"], allowed), spec["block"])
    xs = [x for x, _ in native]
    out = despeckle(by_material(native, spec["materials"], (max(xs) - min(xs) + 1) / float(WIDTH), spec["weights"]))
    return out


def write_cache(traces):
    lines = ["# The Jade Cursed Glaives' transformations traced from the user's references (make_glaive_forms_art.py).",
             "# form, then 'material r g b' entries keyed by a character, then the rows ('.' clear). Generated: don't edit."]
    for name, pix in traces.items():
        keys, legend = {}, []
        for v in sorted(set(pix.values())):
            ch = chr(ord("A") + len(keys)) if len(keys) < 26 else chr(ord("a") + len(keys) - 26)
            keys[v] = ch
            legend.append("%s %s %d %d %d" % (ch, v[0], v[1][0], v[1][1], v[1][2]))
        w = max(x for x, _ in pix) + 1
        h = max(y for _, y in pix) + 1
        lines.append("form %s %d %d %d" % (name, w, h, len(legend)))
        lines.extend(legend)
        for y in range(h):
            lines.append("".join(keys.get(pix.get((x, y)), ".") for x in range(w)))
    with open(CACHE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", os.path.relpath(CACHE, ROOT))


def read_cache():
    out = {}
    with open(CACHE, encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
    k = 0
    while k < len(lines):
        _, name, w, h, n = lines[k].split()
        w, h, n = int(w), int(h), int(n)
        keys = {}
        for ln in lines[k + 1:k + 1 + n]:
            ch, mat, r, g, b = ln.split()
            keys[ch] = (mat, (int(r), int(g), int(b)))
        pix = {}
        for y, row in enumerate(lines[k + 1 + n:k + 1 + n + h]):
            for x, ch in enumerate(row):
                if ch != ".":
                    pix[(x, y)] = keys[ch]
        out[name] = pix
        k += 1 + n + h
    return out


# ================================================================================================
# Finishing a form
# ================================================================================================
def symmetric(pix):
    """The left half mirrored onto the right, about the line between the two middle columns."""
    w = max(x for x, _ in pix) + 1
    w += w % 2
    half = w // 2
    out = {(x, y): v for (x, y), v in pix.items() if x < half}
    for (x, y), v in list(out.items()):
        out[(w - 1 - x, y)] = v
    return out, w


def outlined(pix, outline):
    """Each outline ('dark') pixel takes the darkest shade of the material it bounds most (8 neighbours); flat colours out."""
    cols = {}
    for (x, y), (m, c) in pix.items():
        if m != "dark":
            cols[(x, y)] = c
            continue
        votes = {}
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                n = pix.get((x + dx, y + dy))
                if n is not None and n[0] != "dark":
                    votes[n[0]] = votes.get(n[0], 0) + (2 if dx == 0 or dy == 0 else 1)
        mat = max(votes.items(), key=lambda kv: kv[1])[0] if votes else next(iter(outline))
        cols[(x, y)] = outline[mat]
    return cols


def finished(name, traced):
    spec = FORMS[name]
    pix, w = symmetric(traced)
    cols = outlined(pix, spec["outline"])
    cv = Canvas()
    for (x, y), c in cols.items():
        cv.put(x, y, c)
    soften_orphans(cv, 14.0)
    selout(cv)
    hub = (w // 2, spec["hub_row"])
    return {(x - hub[0], y - hub[1]): c for (x, y), c in cv.px.items()}


# ================================================================================================
# The flying crescent (JadeFellSlash.png)
# ================================================================================================
HEADINGS, FELL_FRAMES = 32, 4
FELL_R = 12.0              # the cutting edge's radius (1x px) about the outer circle's centre
FELL_R_IN = 18.0           # the cut-out circle's radius: bigger, so both edges curve forward and the tips taper to points
FELL_AHEAD = 2.5           # the cutting edge's middle this far ahead of the projectile's centre
FELL_THICK = 5.5           # the body's depth behind the edge at its middle
FELL_CELL = 30


def fell_tip(thick):
    """The angle (from the outer circle's centre) where the cut-out circle meets the outer one: the tips."""
    d = FELL_R_IN - FELL_R + thick
    return math.acos(max(-1.0, min(1.0, (FELL_R_IN ** 2 - FELL_R ** 2 - d ** 2) / (2.0 * d * FELL_R))))


FELL_HALF = fell_tip(FELL_THICK)


def fell_frame(k, f):
    """Heading k (0 = +x, clockwise in 360 / HEADINGS steps), frame f: 0 forming, 1-2 full (the streaks moved on), 3 breaking.
    The crescent is the outer circle (radius FELL_R) less a bigger circle behind it (FELL_R_IN), FELL_THICK deep in the
    middle: both edges curve forward like the phantom slash's, and its tips are points."""
    a = 2.0 * math.pi * k / HEADINGS
    ca, sa = math.cos(a), math.sin(a)
    thick = FELL_THICK * (0.7 if f == 0 else 0.6 if f == 3 else 1.0)
    d = FELL_R_IN - FELL_R + thick                           # the cut-out circle's centre, this far behind the outer one's
    span = fell_tip(thick) * (0.8 if f == 0 else 1.0)
    cx = FELL_AHEAD - FELL_R
    cv = Canvas()
    half = FELL_CELL // 2
    for py in range(-half, half):
        for px in range(-half, half):
            x, y = px + 0.5, py + 0.5
            lx, ly = x * ca + y * sa - cx, -x * sa + y * ca      # back into the heading-0 frame, from the outer centre
            r = math.hypot(lx, ly)
            phi = math.atan2(ly, lx)
            if r > FELL_R or abs(phi) > span or math.hypot(lx + d, ly) < FELL_R_IN:
                continue
            cphi = math.cos(phi)
            r_in = -d * cphi + math.sqrt(max(0.0, d * d * cphi * cphi - d * d + FELL_R_IN ** 2))
            t = max(0.5, FELL_R - r_in)
            depth = max(0.0, min(1.0, (r - r_in) / t))           # 0 the inner edge .. 1 the cutting edge
            u = abs(phi) / max(1e-6, span)                       # 0 the middle .. 1 a tip
            inten = (0.3 + 0.7 * depth ** 1.5) * (1.0 - 0.5 * u ** 2)
            if r > FELL_R - 1.15 and u < 0.82:
                inten = max(inten, 0.9)                          # the cutting edge: one bright line
            streak = (phi * 7.0 + (0.9 if f == 2 else 0.0)) % 2.2
            if 0.3 < depth < 0.62 and streak < 0.5 and u < 0.72:
                inten += 0.2                                     # speed streaks along the body
            if f == 3 and u > 0.45 and int((phi + 2.0) * 9.0) % 3 == 0:
                continue                                         # breaking up at the tips
            col = (FEL[7] if inten > 0.86 else FEL[6] if inten > 0.66 else FEL[5] if inten > 0.48 else FEL[4] if inten > 0.33
                   else FEL[3] if inten > 0.2 else None)
            if col is not None:
                cv.put(px, py, col)
    soften_orphans(cv, 30.0)
    return cv


# ================================================================================================
# The throw's fan (JadeFellThrowAura.png)
# ================================================================================================
AURA_FRAMES = 12           # 120 degrees in 10-degree phases (three blades)
AURA_R = 26.0              # the blades' cutting edge (1x px): the aura's 54 px reach in game
AURA_THICK = 5.0
AURA_SWEEP = math.radians(96.0)
AURA_SQUASH = math.cos(math.radians(L.SPIN_TILT))


def aura_frame(k):
    """Three blades at phase k * 10 degrees, turning clockwise (screen y down); each a crescent whose leading end is thick and
    bright and whose tail thins and darkens behind it; the near half (below) a little brighter than the far."""
    phase = math.radians(k * 120.0 / AURA_FRAMES)
    cv = Canvas()
    reach = int(AURA_R) + 3
    for py in range(-reach, reach):
        for px in range(-reach, reach):
            x, y = px + 0.5, (py + 0.5) / AURA_SQUASH                # back into the spin plane
            r = math.hypot(x, y)
            if r > AURA_R + 0.5 or r < AURA_R - AURA_THICK - 1.0:
                continue
            ang = math.atan2(y, x)
            best = None
            for blade in range(3):
                lead = phase + blade * 2.0 * math.pi / 3.0
                behind = (lead - ang) % (2.0 * math.pi)              # how far behind this blade's leading end
                if behind <= AURA_SWEEP and (best is None or behind < best):
                    best = behind
            if best is None:
                continue
            u = best / AURA_SWEEP                                    # 0 the leading end .. 1 the tail
            t = AURA_THICK * (1.0 - u) ** 0.7 + 0.6
            if r < AURA_R - t:
                continue
            depth = (r - (AURA_R - t)) / t
            near = 0.86 + 0.14 * math.sin(ang)
            inten = (0.3 + 0.7 * depth ** 1.5) * (1.0 - u) ** 0.55 * near
            if r > AURA_R - 1.1 and u < 0.55:
                inten = max(inten, 0.88 * near)
            col = (FEL[7] if inten > 0.84 else FEL[6] if inten > 0.64 else FEL[5] if inten > 0.46 else FEL[4] if inten > 0.31
                   else FEL[3] if inten > 0.18 else FEL[2] if inten > 0.1 else None)
            if col is not None:
                cv.put(px, py, col)
    soften_orphans(cv, 30.0)
    return cv


# ================================================================================================
# The jade beam (JadeFellBeam.png, JadeFellBeamSpark.png)
# ================================================================================================
BEAM_SEG, BEAM_ROWS, BEAM_FRAMES = 8, 5, 3     # 1x px: a tiling segment 16 x 10 in game
SPARK, SPARK_FRAMES = 11, 4


def beam_frame(f):
    """A tiling segment: f 0 full (lime core, fel edges, a ripple every 4 px), 1 thinning, 2 broken into sparks."""
    cv = Canvas()
    for x in range(BEAM_SEG):
        ripple = x % 4 == 0
        if f == 0:
            rows = (FEL[5] if ripple else FEL[4], FEL[6], FEL[7], FEL[6], FEL[5] if ripple else FEL[4])
        elif f == 1:
            rows = (None, FEL[5], FEL[7] if not ripple else FEL[6], FEL[5], None)
        else:
            rows = (None, None, FEL[6] if x % 4 in (0, 1) else None, None, None)
        for y, c in enumerate(rows):
            if c is not None:
                cv.put(x, y, c)
    return cv


def spark_frame(f):
    """The star at the muzzle and where the beam stops: four long rays and four short, shrinking frame by frame."""
    cv = Canvas()
    c0 = SPARK // 2
    long_r = (5, 4, 3, 2)[f]
    short_r = (3, 2, 1, 1)[f]
    for d in range(-long_r, long_r + 1):
        col = FEL[7] if abs(d) <= 1 else FEL[6] if abs(d) <= long_r - 2 else FEL[4]
        cv.put(c0 + d, c0, col)
        cv.put(c0, c0 + d, col)
    for d in range(1, short_r + 1):
        col = FEL[6] if d == 1 else FEL[4]
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            cv.put(c0 + sx * d, c0 + sy * d, col)
    if f == 3:
        for d in (-1, 1):
            cv.put(c0 + d, c0, FEL[5])
            cv.put(c0, c0 + d, FEL[5])
        cv.put(c0, c0, FEL[6])
    return cv


# ================================================================================================
# Output
# ================================================================================================
def node_icon(bitmap, half_crop, width=22):
    """The form's research icon (the node square is 56 game px): its middle (horns and emblem, `half_crop` px each side of the
    hub) sampled by majority down to `width` px across, the lime, gilt and fire weighted up so they still read."""
    part = {(x, y): c for (x, y), c in bitmap.items() if -half_crop <= x < half_crop}
    xs, ys = [x for x, _ in part], [y for _, y in part]
    x0, y0 = min(xs), min(ys)
    scale = (max(xs) - x0 + 1) / float(width)
    keep = {c: 1.5 for c in FIRE[4:] + FEL[5:] + G[5:]}
    for c in (ST[0], PLUM[0], G[0], OLIVE[0], FEL[0], FIRE[0]):
        keep[c] = 0.8
    small = user_art.shrink({(x - x0, y - y0): c for (x, y), c in part.items()}, scale, keep=keep, fill=0.42)
    cv = Canvas()
    for (x, y), c in small.items():
        cv.put(x, y, c)
    soften_orphans(cv, 14.0)
    return cv


def cs_shorts(name, values):
    return "\t\tpublic static readonly short[] %s = { %s };\n" % (name, ", ".join(str(int(v)) for v in values))


def render():
    traces = {}
    out, rig = {}, {"CellWidth": [], "CellHeight": [], "OriginX": [], "OriginY": [], "SpinCell": [], "ReachScale": [], "ThrowHitSize": []}
    base_cell = None
    for name in FORMS:
        traces[name] = trace(name)
    for name in FORMS:
        bitmap = finished(name, traces[name])
        art = L.GlaiveArt(bitmap)
        # 0.36.1 (user: "verify if you increased the range since you increased the size for the transformations"): the
        # base glaive's reach runs REACH_RADIUS - TIP_RADIUS past its tip; a longer form keeps that margin, so its hits and its
        # phantom slash grow with its blades
        reach = L.REACH_RADIUS + (art.half_span - L.BASE.half_span)
        slashes, trails = [], []
        saved = L.REACH_RADIUS
        L.REACH_RADIUS = reach
        try:
            for kind in (0, 1):
                for f in range(L.FRAMES):
                    cv, tr, _ = L.slash_frame(kind, f, art)
                    slashes.append(cv)
                    trails.append(tr)
        finally:
            L.REACH_RADIUS = saved
        if base_cell is None:
            base_cell = L.render()["cell"]
        bw, bh, box, boy = base_cell
        x0, y0, x1, y1 = L.bounds(slashes + trails, glow_too=False)
        ox, oy = max(box, -x0 + 1), max(boy, -y0 + 1)
        w, h = max(bw - box + ox, x1 + ox + 2), max(bh - boy + oy, y1 + oy + 2)
        w += w % 2
        h += h % 2
        spins = [L.spin_frame(k, art) for k in range(L.SPIN_FRAMES)]
        sx0, sy0, sx1, sy1 = L.bounds(spins)
        half = max(-sx0, sx1 + 1, -sy0, sy1 + 1) + 1
        icon = Canvas()
        for (i, j), c in bitmap.items():
            icon.put(i, j, c)
        out[OUT + name + "_Slash.png"] = L.columns(slashes, L.FRAMES, w, h, ox, oy)
        out[OUT + name + "_Trail.png"] = L.columns(trails, L.FRAMES, w, h, ox, oy)
        out[OUT + name + "_Thrown.png"] = L.columns(spins, L.SPIN_ROWS, 2 * half, 2 * half, half, half)
        out[OUT + name + ".png"] = L.flat_image(icon, art.u_max - art.u_min, art.v_max - art.v_min)
        out[OUT + name + "_Node.png"] = L.flat_image(node_icon(bitmap, FORMS[name]["icon_crop"]), 22, 22)
        for key, v in (("CellWidth", w), ("CellHeight", h), ("OriginX", ox), ("OriginY", oy), ("SpinCell", 2 * half)):
            rig[key].append(2 * v)
        rig["ReachScale"].append((reach - L.HUB_RADIUS) / (L.REACH_RADIUS - L.HUB_RADIUS))
        rig["ThrowHitSize"].append(int(round(96 * (art.u_max - art.u_min) / float(L.U_MAX - L.U_MIN) / 2.0)) * 2)
        print("%s: %dx%d px, slash cell %dx%d at (%d, %d), spin cell %d" % (name, art.u_max - art.u_min, art.v_max - art.v_min,
                                                                         w, h, ox, oy, 2 * half))
    fells = [fell_frame(k, f) for k in range(HEADINGS) for f in range(FELL_FRAMES)]
    half = FELL_CELL // 2
    out[OUT + "JadeFellSlash.png"] = rows_of(fells, FELL_FRAMES, FELL_CELL, FELL_CELL, half, half)
    auras = [aura_frame(k) for k in range(AURA_FRAMES)]
    ax0, ay0, ax1, ay1 = L.bounds(auras, glow_too=False)
    aw, ah = 2 * max(-ax0, ax1 + 1) + 2, 2 * max(-ay0, ay1 + 1) + 2
    out[OUT + "JadeFellThrowAura.png"] = L.cells(auras, aw, ah, aw // 2, ah // 2)
    out[OUT + "JadeFellBeam.png"] = L.cells([beam_frame(f) for f in range(BEAM_FRAMES)], BEAM_SEG, BEAM_ROWS, 0, 0)
    out[OUT + "JadeFellBeamSpark.png"] = L.cells([spark_frame(f) for f in range(SPARK_FRAMES)], SPARK, SPARK, 0, 0)
    rig["Aura"] = (aw, ah)
    return traces, out, rig


def rows_of(canvases, per_row, w, h, ox, oy, pad=1):
    """Cells in rows of `per_row` (a heading a row, its frames across), `pad` px (2 in game) between them."""
    n_rows = (len(canvases) + per_row - 1) // per_row
    im = Image.new("RGBA", ((w + pad) * per_row - pad, (h + pad) * n_rows - pad), (0, 0, 0, 0))
    for k, cv in enumerate(canvases):
        bx, by = (k % per_row) * (w + pad), (k // per_row) * (h + pad)
        for (x, y), col in cv.px.items():
            cx, cy = x + ox, y + oy
            if not (0 <= cx < w and 0 <= cy < h):
                raise SystemExit("pixel (%d, %d) of cell %d is outside its %dx%d cell" % (x, y, k, w, h))
            im.putpixel((bx + cx, by + cy), col + (255,))
    return im


def write_rig(rig, path):
    aw, ah = rig["Aura"]
    src = ["// Generated by art/bosses/jadey/make_glaive_forms_art.py: do not edit (0.36.0, 2026-12-10).\n",
           "namespace Cogpunk.Content.Bosses.Jadey.Weapons\n{\n",
           "\t/// <summary>The Jade Cursed Glaives' transformations (index 0 the Jade Demon Glaive, 1 the Fellflame Glaive): their\n",
           "\t/// slash sheets' cells and the wielder's centre in them, and their spin cells (2x px). The swing itself (hub, reach,\n",
           "\t/// which frames pass in front) is the base glaive's, <see cref=\"JadeGlaiveRigData\"/>. Also the 0.36.0 effects' cells.</summary>\n",
           "\tpublic static class JadeGlaiveFormRigData\n\t{\n",
           cs_shorts("CellWidth", rig["CellWidth"]),
           cs_shorts("CellHeight", rig["CellHeight"]),
           cs_shorts("OriginX", rig["OriginX"]),
           cs_shorts("OriginY", rig["OriginY"]),
           cs_shorts("SpinCell", rig["SpinCell"]),
           "\t\t/// <summary>The slash's hit reach (hub to the cut's edge) against the base glaive's: longer blades, longer reach.</summary>\n",
           "\t\tpublic static readonly float[] ReachScale = { %s };\n" % ", ".join("%.4ff" % v for v in rig["ReachScale"]),
           "\t\t/// <summary>The thrown glaive's box against enemies (2x px): the base's 96, scaled with the sprite's width.</summary>\n",
           cs_shorts("ThrowHitSize", rig["ThrowHitSize"]),
           "\t\tpublic const int FellHeadings = %d, FellFrames = %d, FellCell = %d;\n" % (HEADINGS, FELL_FRAMES, 2 * FELL_CELL),
           "\t\tpublic const float FellRadius = %.1ff, FellAhead = %.1ff, FellHalfSweep = %.4ff, FellThickness = %.1ff;\n" % (
               2 * FELL_R, 2 * FELL_AHEAD, FELL_HALF, 2 * FELL_THICK),
           "\t\tpublic const int AuraFrames = %d, AuraWidth = %d, AuraHeight = %d;\n" % (AURA_FRAMES, 2 * aw, 2 * ah),
           "\t\tpublic const int BeamSegment = %d, BeamHeight = %d, BeamFrames = %d, SparkSize = %d, SparkFrames = %d;\n" % (
               2 * BEAM_SEG, 2 * BEAM_ROWS, BEAM_FRAMES, 2 * SPARK, SPARK_FRAMES),
           "\t}\n}\n"]
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(src))
    print("wrote", path)


def preview(path, out, scale=3, bgs=((30, 30, 36), (196, 214, 232))):
    keys = [k for k in out if not k.endswith("_Slash.png") and not k.endswith("_Thrown.png") and "FellSlash" not in k]
    ims = [out[k] for k in keys]
    width = sum(im.width // 2 + 4 for im in ims) + 4
    height = max(im.height // 2 for im in ims) + 8
    sheet = Image.new("RGBA", (width * scale, height * scale * len(bgs)), (0, 0, 0, 255))
    for row, bg in enumerate(bgs):
        band = Image.new("RGBA", (width, height), bg + (255,))
        x = 4
        for im in ims:
            band.alpha_composite(im, (x, 4))
            x += im.width // 2 + 4
        sheet.paste(band.resize((width * scale, height * scale), Image.NEAREST), (0, row * height * scale))
    sheet.save(path)
    print("preview", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    traces, out, rig = render()
    if any(os.path.exists(os.path.join(ROOT, spec["ref"])) for spec in FORMS.values()):
        write_cache(traces)
    for rel, im in out.items():
        export(im, rel)
    write_rig(rig, OUT + "JadeGlaiveFormRigData.cs")
    if args.preview:
        preview(args.preview, out)


if __name__ == "__main__":
    main()
