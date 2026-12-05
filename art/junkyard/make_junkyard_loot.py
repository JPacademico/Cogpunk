"""Source for the Junkyard's creatures and finds of 2026-10-26 (D4). Run from the repo root:

    python -P art/junkyard/make_junkyard_loot.py

Drawn at 1x and exported at 2x nearest-neighbour, Cogpunk palette only, lit from the top-left, ramp-0 outlines (the
rig.py parts and the rod / pixel-map helpers of art/bosses/trashtr0m/make_trashtr0m_loot.py). Enemies face left and
use hostile Ember for their lamps; the Mysterious Map's arrow uses friendly Brass and Aether. Outputs:

    Content/Junkyard/NPCs/RustCollector.png            40x440  11 frames of 40x40 (20x20 art; 2026-10-27: 0.8x a
                                                               player, redrawn): roll x4, fast roll x4 (leaning in,
                                                               motion streaks, the beacon flashing, the stack puffing),
                                                               skid, stunned x2. Wheels touch row 17: NPC frames are drawn
                                                               4 px low (decompiled Main.DrawNPCDirect: + 4f), so they
                                                               meet the hitbox bottom.
    Content/Junkyard/Gores/RustCollector_GoreWheel.png  a roller;  RustCollector_GorePanel.png  a bent side panel
    Content/Junkyard/NPCs/LivingTar.png                32x48   2 frames of 32x24 (squashed, stretched), slime layout
    Content/Junkyard/Projectiles/TarGlob.png           28x960  32 frames (stride 30): 16 headings (0 = flying right,
                                                               clockwise) x 2 wobbles, a teardrop of tar with a tail of
                                                               drips trailing behind (2026-10-27: it must read as a
                                                               projectile)
    Content/Junkyard/Items/TarDrop.png                 20x24   a glossy drop of tar
    Content/Junkyard/Items/CondensedTar.png            28x22   (2026-10-30) four drops boiled down at a Solidifier: a hard
                                                               brick of tar, glossy on top, a bubble caught in its face
    Content/Junkyard/Items/PolisherSchematic.png       32x28   a grease-stained blueprint of the polisher
    Content/Junkyard/Items/RustPolisher.png            48x50   item: the polisher
    Content/Junkyard/Tiles/RustPolisherTile.png        54x336  6 frames of a 3x3 tile (18 px stride, rows 16/16/18,
                                                               56 px per frame): the buffing wheel turns, sparks fly,
                                                               the gauge needle trembles (2026-10-27: the steam stack
                                                               and its puff on the top right are gone)
    Content/Junkyard/Map/MysteriousMap.png             32x28   item: an old, torn map with an X
    Content/Junkyard/Map/MysteriousMapArrow.png        40x670  16 headings (stride 42), heading 0 = right, clockwise:
                                                               a brass compass needle with a cog hub
    Content/Junkyard/Map/MysteriousMapArrow_Glow.png   40x670  its aether tip and hub gem
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP, WHITE, Xf, Poly, Ellipse, Capsule, Union, box, Canvas, flat, face, dome, cyl, line, stripes, seam, rivet  # noqa: E402
import make_trashtr0m_art as boss  # noqa: E402
from make_trashtr0m_loot import blit, img, img_fit, rod, boxed, hcyl, _h  # noqa: E402

I, B, C, V, E, S, LE, A = (RAMP[k] for k in ("iron", "brass", "copper", "verd", "ember", "steam", "leather", "aether"))


def export(im, rel):
    boss.export(im, rel)


def vertical(frames, pad=1):
    return boss.vertical(frames, pad)


# ================================================================================================
# Rust Collector: a compact steampunk scrap-hopper cart robot (facing left, 3/4 view, 24x21 at 1x)
# ================================================================================================
RC_W, RC_H = 24, 21   # 48x42 game px; wheels touch row 18 (H-3) so vanilla's +4 px NPC offset lands flush on the ground


def roller(cv, cx, cy, r, phase, blur=False, owner=None):
    """A spoked iron-and-brass cart wheel with soft steel/rubber shading (no heavy black ring inside the chassis)."""
    pts = set()
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r:
                pts.add((x, y, d))
    for (x, y, d) in pts:
        lit = -((x + 0.5 - cx) * 0.65 + (y + 0.5 - cy) * 0.75) / max(1.0, r)
        if d >= r - 0.95:
            # Outer tread: lit slate-steel on upper-left, deeper iron on lower-right (no full black ring)
            col = I[3] if lit > 0.35 else I[2] if lit > -0.25 else I[1]
        else:
            col = I[4] if lit > 0.42 else I[3] if lit > -0.15 else I[2]
        cv.put(x, y, col)
        if owner is not None:
            owner[(x, y)] = I[1] if lit > 0.25 else I[0]
    # Turning spokes (3-spoke wheel)
    for k in range(3):
        a = math.radians(phase * 120.0 + k * 120.0)
        for d in (1.0, 1.8):
            sx, sy = int(math.floor(cx + math.cos(a) * d)), int(math.floor(cy + math.sin(a) * d))
            if any(px == sx and py == sy for (px, py, _) in pts):
                cv.put(sx, sy, I[1] if not blur else I[2])
    # Warm brass hubcap
    hx, hy = int(math.floor(cx)), int(math.floor(cy))
    for (ox, oy, hc) in ((-1, -1, B[5]), (0, -1, B[4]), (-1, 0, B[4]), (0, 0, B[2])):
        cv.put(hx + ox, hy + oy, hc)
        if owner is not None:
            owner[(hx + ox, hy + oy)] = B[0]


def rust_collector(phase, lean=0.0, lamp=True, streaks=False, sparks=False, dizzy=-1, rattle=0, beacon=0, puff=0):
    """Redesigned 24x21 (48x42 game px) Rust Collector:
    - Sloped weathered-copper & tarnished-brass scrap hopper overflowing with collected rusted plates & a brass cog
    - Brushed steel & brass front cab hood with a warm glowing amber mono-optic headlamp
    - Articulated front toothed scraper scoop skimming the ground to gather rust
    - Two spoked iron/brass rollers linked by a cranking locomotive coupling rod + rear copper exhaust stack
    - Soft material-matched selective outlines (zero thick internal or outer black borders)."""
    px = {}
    glow = {}
    owner = {}

    def sh_x(x, y):
        return int(round(x + lean * (y - 14.0)))

    def put(x, y, col, out_col, is_glow=False):
        if 0 <= x < RC_W and 0 <= y < RC_H:
            px[(x, y)] = col
            owner[(x, y)] = out_col
            if is_glow:
                glow[(x, y)] = col
            else:
                glow.pop((x, y), None)

    # 1. Rear copper exhaust stack (x ~ 19..20, y = 2..7)
    for y in range(2, 8):
        yy = y - rattle
        sx = sh_x(19, y)
        if y == 2:
            put(sx, yy, B[5], B[0])
            put(sx + 1, yy, B[3], B[0])
        else:
            put(sx, yy, C[3], C[0])
            put(sx + 1, yy, C[1], C[0])

    # 2. Heaped collected rust, scrap shards, and gleaming brass cog inside the open hopper (x = 9..18, y = 1..5)
    jostle = int(phase * 4) % 2
    heap_cols = (
        (9, 3, C[4]), (10, 2 + jostle, C[4]), (11, 2, C[3]), (12, 2, C[4]), (13, 1 + jostle, B[5]),
        (14, 1 + jostle, B[4]), (15, 2, C[3]), (16, 2 + (1 - jostle), I[3]), (17, 3, C[2]), (18, 3, C[2]),
    )
    for (hx, top_y, top_c) in heap_cols:
        for y in range(top_y, 6):
            yy = y - rattle
            sx = sh_x(hx, y)
            col = top_c if y == top_y else (C[3] if (hx + y) % 2 == 0 else C[2])
            put(sx, yy, col, C[0] if col in C else B[0])
    # Collected brass cog teeth poking out of the rust heap (x = 12..15, y = 1..4)
    cog_dy = -1 if dizzy == 0 else 0
    for (cx, cy, cc) in ((12, 2, B[4]), (13, 1, B[5]), (14, 1, B[4]), (15, 2, B[3]),
                         (12, 3, B[3]), (13, 2, C[1]), (14, 2, B[2]), (15, 3, B[2]), (11, 3, I[4]), (16, 3, I[3])):
        yy = cy - rattle + cog_dy
        put(sh_x(cx, cy), yy, cc, B[0])

    # 3. Sloped trapezoidal copper-and-brass hopper bin (flared wider at top x = 8..20, tapering to x = 9..19 at bottom)
    for y in range(5, 14):
        yy = y - rattle
        t = (y - 5) / 8.0
        x_left = int(round(8.0 + t * 0.8))
        x_right = int(round(20.2 - t * 1.4))
        for x in range(x_left, x_right + 1):
            sx = sh_x(x, y)
            if y == 5:
                # Beveled brass hopper lip (bright top rim, no black bar!)
                col = B[5] if x < 14 else B[4] if x < 18 else B[3]
                put(sx, yy, col, B[0])
            elif y == 13:
                # Sturdy iron undercarriage rail
                put(sx, yy, I[2] if x < 14 else I[1], I[0])
            else:
                # Warm weathered copper hopper plates with vertical structural rib at x == 14
                if x == 14:
                    col = B[4] if y < 9 else B[3]
                    out_c = B[0]
                elif x <= x_left + 1:
                    col = C[4] if y < 9 else C[3]
                    out_c = C[0]
                elif x >= x_right - 1:
                    col = C[1] if y > 9 else C[2]
                    out_c = C[0]
                else:
                    # Subtle riveted rust texture
                    col = C[3] if (y < 8 or (x + y) % 5 == 0) else C[2]
                    if (x, y) in ((11, 7), (11, 11), (17, 7), (17, 11)):
                        col = B[4]
                    out_c = C[0]
                put(sx, yy, col, out_c)

    # 4. Rounded steel-and-brass front cab nose (x = 4..9, y = 5..13)
    for y in range(5, 14):
        yy = y - rattle
        x0 = 5 if y in (5, 13) else 4
        for x in range(x0, 10):
            sx = sh_x(x, y)
            if y == 5:
                col = B[5] if x <= 7 else B[4]
                put(sx, yy, col, B[0])
            elif x == 9:
                # Clean 1 px brass seam joining cab nose to copper hopper (replaces the old thick black wall!)
                put(sx, yy, B[3] if y < 10 else B[2], B[0])
            else:
                lit = (7.5 - x) * 0.35 + (9.0 - y) * 0.18
                col = I[4] if lit > 0.95 else I[3] if lit > 0.15 else I[2]
                put(sx, yy, col, I[1] if y <= 7 else I[0])

    # Expressive amber mono-optic headlamp in a brass bezel on the front cab (x = 4..7, y = 7..9)
    for (ox, oy, oc) in ((4, 6, B[4]), (5, 6, B[5]), (6, 6, B[4]), (7, 7, B[3]), (7, 8, B[2]), (5, 9, B[2]), (6, 9, B[1])):
        put(sh_x(ox, oy), oy - rattle, oc, B[0])
    for (lx, ly, lc, lg) in (
        (4, 7, WHITE if beacon else E[3], True),
        (5, 7, E[3], True),
        (6, 7, E[2], True),
        (4, 8, E[3] if beacon else E[2], True),
        (5, 8, E[2], True),
        (6, 8, E[1], False),
    ):
        if lamp:
            put(sh_x(lx, ly), ly - rattle, lc, B[0], is_glow=lg)
        else:
            # Stunned: dazed flickering dim ember eye
            dim_c = E[2] if (dizzy == 0 and lx == 5 and ly == 7) else E[0]
            put(sh_x(lx, ly), ly - rattle, dim_c, B[0], is_glow=(dim_c == E[2]))

    # Warm furnace louver grille below optic (x = 5..7, y = 11)
    for gx in (5, 6, 7):
        put(sh_x(gx, 11), 11 - rattle, E[2] if (lamp and gx == 5) else I[1], I[0], is_glow=(lamp and gx == 5))

    # Top warning beacon dome on cab roof (x = 6..7, y = 3..4)
    bx, by = sh_x(6, 4), 4 - rattle
    if beacon:
        put(bx, by - 1, WHITE if beacon == 1 else E[3], E[0], is_glow=True)
        put(bx, by, E[3] if beacon == 1 else E[2], B[0], is_glow=True)
        put(bx + 1, by, E[2] if beacon == 1 else E[1], B[0], is_glow=True)
    else:
        put(bx, by, E[2] if lamp else E[0], B[0], is_glow=lamp)
        put(bx + 1, by, E[1] if lamp else I[1], B[0])

    # 5. Articulated front toothed rust-collector scoop / shovel jaw (x = 1..5, y = 10..16)
    scoop_drop = 1 if streaks else (-1 if sparks else 0)
    # Brass hydraulic arm linking cab to scoop
    put(sh_x(4, 11), 11 - rattle, B[4], B[0])
    put(3, 12 + scoop_drop, B[3], B[0])
    scoop_pixels = (
        (3, 11, B[4], B[0]), (4, 12, B[3], B[0]),
        (2, 12, I[4], I[1]), (3, 13, B[4], B[0]), (4, 13, B[2], B[0]),
        (1, 13, I[4], I[1]), (2, 13, I[3], I[0]), (2, 14, C[3], C[0]), (3, 14, C[2], C[0]), (4, 14, B[2], B[0]),
        (1, 14, I[4], I[1]), (1, 15, I[4], I[0]), (2, 15, I[3], I[0]), (3, 15, C[2], C[0]),
        (0, 15, WHITE if sparks else I[4], I[1]), (1, 16, B[4], B[0]), (2, 16, I[2], I[0]),
    )
    for (sx, sy, sc, sout) in scoop_pixels:
        put(sx, min(17, sy + scoop_drop), sc, sout)

    # 6. Spoked rollers (wheels touch row 17 inside fill so selective outline touches row 18 = ground!)
    w_cv = Canvas()
    w_owner = {}
    roller(w_cv, 8.0, 15.0, 3.0, phase, blur=streaks, owner=w_owner)
    roller(w_cv, 16.5, 15.0, 3.0, phase + 0.5, blur=streaks, owner=w_owner)
    for (wx, wy), wc in w_cv.px.items():
        if 0 <= wx < RC_W and 0 <= wy < RC_H:
            px[(wx, wy)] = wc
            owner[(wx, wy)] = w_owner.get((wx, wy), I[0])
            glow.pop((wx, wy), None)

    # Locomotive brass coupling rod cranking between the two wheel hubs!
    crank_ang = phase * math.tau
    rod_dx = int(round(math.cos(crank_ang) * 1.1))
    rod_dy = int(round(math.sin(crank_ang) * 0.9))
    ry_rod = max(13, min(16, 15 + rod_dy))
    for rx in range(8 + rod_dx, 17 + rod_dx):
        if 0 <= rx < RC_W:
            px[(rx, ry_rod)] = B[5] if rx < 13 else B[4]
            owner[(rx, ry_rod)] = B[0]

    # 7. Unified material-matched selective outline (soft lit top-left rim, warm bronze/rust/slate outer shadow; zero thick black!)
    solid = set(px.keys())
    edge = {}
    for (x, y) in solid:
        base_out = owner.get((x, y), C[0])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            qx, qy = x + dx, y + dy
            if (qx, qy) not in solid and 0 <= qx < RC_W and 0 <= qy < RC_H - 2:
                # Top-left exterior edges get a softer tone so the silhouette never looks harsh or heavy
                if dy == -1 and qy <= 11:
                    soft = B[1] if base_out == B[0] else C[1] if base_out == C[0] else I[1]
                    edge.setdefault((qx, qy), soft)
                else:
                    edge[(qx, qy)] = base_out
    for q, c in edge.items():
        px[q] = c

    # 8. Secondary VFX overlays (exhaust puffs, speed streaks, skid sparks, stunned stars)
    if puff:
        for k in range(puff):
            cx_p, cy_p = 20.5 + k * 1.3, 1.2 - k * 0.7
            for y in range(0, 4):
                for x in range(19, RC_W):
                    if math.hypot(x + 0.5 - cx_p, y + 0.5 - cy_p) <= 1.1 + k * 0.4:
                        px[(x, y)] = S[2] if (x + y) % 2 == 0 else S[1]
    if streaks:
        for (x0, y, ln) in ((21, 7, 2), (21, 10, 2), (20, 15, 3)):
            for k in range(ln):
                if x0 + k < RC_W:
                    px[(x0 + k, y)] = S[2] if k == 0 else S[1]
    if sparks:
        for (x, y, col) in ((1, 18, E[3]), (0, 17, WHITE), (2, 17, E[3]), (0, 16, E[2]), (3, 18, E[2])):
            if 0 <= x < RC_W and 0 <= y < RC_H:
                px[(x, y)] = col
                glow[(x, y)] = col
    if dizzy >= 0:
        stars = (((6, 1), (13, 0), (17, 1)), ((9, 0), (15, 1), (5, 2)))[dizzy]
        for idx_s, (sx, sy) in enumerate(stars):
            sc = B[5] if idx_s % 2 == 0 else WHITE
            px[(sx, sy)] = sc
            glow[(sx, sy)] = sc

    cv_out = Canvas()
    cv_out.px.update(px)
    cv_glow = Canvas()
    cv_glow.px.update(glow)
    return cv_out, cv_glow


def rust_collector_frames():
    frames, glows = [], []
    specs = (
        [(k / 4.0, dict(rattle=k % 2)) for k in range(4)]
        + [(k / 4.0 + 0.125, dict(lean=-0.12, streaks=True, rattle=k % 2, beacon=1 + k % 2, puff=1 + k % 2)) for k in range(4)]
        + [(0.1, dict(lean=0.14, sparks=True, beacon=1))]
        + [(0.0, dict(lean=0.06, lamp=False, dizzy=0)), (0.0, dict(lean=-0.06, lamp=False, dizzy=1))]
    )
    for ph, kw in specs:
        cv, gl = rust_collector(ph, **kw)
        frames.append(img(cv, RC_W, RC_H))
        glows.append(img(gl, RC_W, RC_H))
    return frames, glows


def rust_collector_gores():
    wheel = Canvas()
    w_own = {}
    roller(wheel, 4.0, 4.0, 3.0, 0.2, owner=w_own)
    for (x, y) in list(wheel.px.keys()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in wheel.px and 0 <= q[0] < 9 and 0 <= q[1] < 9:
                wheel.put(q[0], q[1], w_own.get((x, y), I[0]))
    panel = Canvas()
    for y in range(1, 7):
        for x in range(1, 9):
            if (x == 1 and y == 6) or (x == 8 and y == 1):
                continue
            col = B[5] if y == 1 else (B[4] if x == 4 else C[3] if y <= 3 else C[2])
            panel.put(x, y, col)
    for (x, y) in list(panel.px.keys()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in panel.px and 0 <= q[0] < 10 and 0 <= q[1] < 8:
                panel.put(q[0], q[1], B[0] if y <= 2 else C[0])
    return img(wheel, 9, 9), img(panel, 10, 8)


# ================================================================================================
# Living Tar: a slime of steaming tar (2 frames, slime layout), its glob and its drop
# ================================================================================================
TAR = LE[0]


def tar_body(cv, cx, bottom, w, h, seed, eyes=True):
    """A tar mound: I0 outline, L0 body with I0 swirls, cold gloss (I2/I3) on the top-left, a warm brass sheen, bubbles,
    a cog half-swallowed, two ember eyes."""
    rx, ry = w / 2.0, h
    cy = bottom
    mask = set()
    for y in range(int(bottom - h) - 1, int(bottom) + 1):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            dx = (x + 0.5 - cx) / rx
            dy = (y + 0.5 - cy) / ry
            if dx * dx + dy * dy <= 1.0 and y < bottom:
                mask.add((x, y))
    edge = {p for p in mask if any((p[0] + ox, p[1] + oy) not in mask for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    rng = random.Random(seed)
    for p in mask:
        if p in edge:
            cv.put(p[0], p[1], I[0])
            continue
        x, y = p
        n = _h(x, y, seed)
        cv.put(x, y, I[0] if n > 0.86 else TAR)
    # gloss: a crescent of cold highlight on the upper left, a warm sheen below it
    for p in mask - edge:
        x, y = p
        dx = (x + 0.5 - (cx - rx * 0.35)) / (rx * 0.55)
        dy = (y + 0.5 - (cy - ry * 0.68)) / (ry * 0.28)
        if dx * dx + dy * dy <= 1.0:
            cv.put(x, y, I[3] if dy < -0.2 and dx < 0.2 else I[2])
        elif (x + 0.5 - cx) > rx * 0.35 and (y + 0.5 - cy) > -ry * 0.45 and _h(x, y, seed + 3) > 0.6:
            cv.put(x, y, B[1])
    # bubbles on the skin
    for k in range(2):
        bx = int(cx + rng.uniform(-rx * 0.5, rx * 0.6))
        by = int(cy - ry * rng.uniform(0.25, 0.6))
        if (bx, by) in mask - edge and (bx + 1, by) in mask - edge:
            cv.put(bx, by, I[2])
            cv.put(bx + 1, by, I[0])
    # a cog stuck in the tar near the back
    gx, gy = int(cx + rx * 0.45), int(cy - 2)
    for (x, y, col) in ((gx, gy, B[3]), (gx + 1, gy, B[2]), (gx, gy + 1, B[2]), (gx + 1, gy + 1, B[1]), (gx - 1, gy, B[1]), (gx + 2, gy + 1, B[1])):
        if (x, y) in mask - edge:
            cv.put(x, y, col)
    if eyes:                                                # two ember eyes, low on the front (facing left)
        ey = int(cy - ry * 0.45)
        ex = int(cx - rx * 0.5)
        for (x, col) in ((ex, E[3]), (ex + 3, E[2])):
            if (x, ey) in mask - edge:
                cv.put_glow(x, ey, col)


def living_tar_frames():
    frames = []
    for k, (w, h) in enumerate(((15.0, 8.0), (13.0, 10.0))):
        cv = Canvas()
        tar_body(cv, 8.0, 10.0, w, h, 11)
        if k == 1:                                          # a wisp of steam off the top
            cv.put(9, 0, S[1])
            cv.put(10, 1, S[0])
        frames.append(img(cv, 16, 12))
    return frames


def tar_glob(heading_deg, wobble):
    """A flying glob of tar, 14x14, pointing along heading_deg (0 = right, clockwise): a fat head in front, a tapering
    tail of tar behind it and two drips breaking off the tail. The shape is built pointing right and placed by a
    transform (rasterised, never rotated as a bitmap); the gloss is lit in screen space from the top-left whatever the
    heading. wobble 0/1 squashes the head and flicks the tail."""
    cv = Canvas()
    xf = Xf.pose(heading_deg, (0.0, 0.0), (7.0, 7.0))
    hr, vr = (3.3, 2.8) if wobble == 0 else (3.0, 3.1)
    flick = 0.6 if wobble == 0 else -0.6
    shape = Ellipse(1.6, 0.0, hr, vr) | Poly([(1.4, -2.4), (1.4, 2.4), (-3.5, 1.2 + flick * 0.5), (-6.4, flick), (-3.5, -1.0 + flick * 0.5)])
    mask = cv.raster(xf, shape)
    drips = set()
    for (lx, ly, r) in ((-6.8, flick * 1.6 + 1.6, 0.8), (-5.2, -1.9 + flick, 0.6)) if wobble == 0 else ((-7.2, flick * 1.4 - 1.4, 0.8), (-5.0, 2.0 + flick, 0.6)):
        q = xf.fwd((lx, ly))
        x, y = int(math.floor(q[0])), int(math.floor(q[1]))
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1)):
            if (x + dx, y + dy) not in mask:
                drips.add((x + dx, y + dy))
    edge = {p for p in mask if any((p[0] + ox, p[1] + oy) not in mask for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    for p in mask:
        cv.put(p[0], p[1], I[0] if p in edge else TAR)
    head = xf.fwd((1.6, 0.0))
    for p in mask - edge:                                   # gloss: cold on the head's top-left, warm sheen below-right
        dx, dy = p[0] + 0.5 - (head[0] - 1.2), p[1] + 0.5 - (head[1] - 1.2)
        if dx * dx + dy * dy <= 1.3:
            cv.put(p[0], p[1], I[3] if dx + dy < 0 else I[2])
        elif 0.9 < (p[0] + 0.5 - head[0]) + (p[1] + 0.5 - head[1]) < 3.0:
            cv.put(p[0], p[1], B[1])
    for p in drips:                                         # 2x2 drips: outline-dark tar
        cv.put(p[0], p[1], I[0] if (p[0] + p[1]) % 2 else TAR)
    return cv


def tar_glob_frames():
    out = []
    for k in range(16):
        for w in range(2):
            out.append(img(tar_glob(k * 22.5, w), 14, 14))
    return out


def tar_drop():
    cv = Canvas()
    mask = set()
    for y in range(0, 12):
        for x in range(0, 10):
            px, py = x + 0.5 - 5.0, y + 0.5
            r = 0.0 if py < 2 else min(3.8, (py - 1.5) * 0.9) if py < 7 else math.sqrt(max(0.0, 3.9 ** 2 - (py - 7.6) ** 2))
            if abs(px) <= r:
                mask.add((x, y))
    edge = {p for p in mask if any((p[0] + ox, p[1] + oy) not in mask for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}
    for p in mask:
        cv.put(p[0], p[1], I[0] if p in edge else TAR)
    for (x, y, col) in ((3, 6, I[3]), (3, 7, I[2]), (4, 5, I[2]), (3, 8, I[2]), (6, 9, B[1]), (7, 8, B[1]), (5, 3, I[2])):
        if (x, y) in mask - edge:
            cv.put(x, y, col)
    cv.put(4, 6, WHITE)
    return img(cv, 10, 12)


CONDENSED_TAR = (        # 14x11: a brick of hardened tar in 3/4 view; its top catches the light, a bubble is trapped in its face
    "...oooooooo...",
    "..ommhhgmmmo..",
    ".omhgmmmmmmmo.",
    ".ommmmmgmmmdo.",
    "oommmmmmmmddoo",
    "odmmmddddddddo",
    "oddddddddddddo",
    "oddddddwgddddo",
    "oddddddgoddddo",
    ".oddddddddddo.",
    "..oooooooooo..",
)
CONDENSED_COLOURS = {"o": I[0], "d": TAR, "m": LE[1], "g": I[2], "h": I[3], "w": WHITE}


def condensed_tar():
    """Condensed Tar (2026-10-30): the pixel map above (tar's own colours: Iron 0 outline, Leather 0/1, the Iron 2/3 gloss)."""
    cv = Canvas()
    for y, row in enumerate(CONDENSED_TAR):
        for x, ch in enumerate(row):
            if ch in CONDENSED_COLOURS:
                cv.put(x, y, CONDENSED_COLOURS[ch])
    return img(cv, 14, 11)


# ================================================================================================
# Polisher Schematic, Mysterious Map
# ================================================================================================
def polisher_schematic():
    """A blueprint (aether paper, steam linework) of the polisher's wheel and motor, rolled on a brass rod at the top,
    a grease stain and a torn corner."""
    cv = Canvas()
    for y in range(2, 14):
        for x in range(1, 15):
            if (x, y) == (14, 13) or (x, y) == (13, 13) or (x, y) == (14, 12):
                continue                                    # torn corner
            edge = x in (1, 14) or y == 13
            cv.put(x, y, A[0] if edge else A[1])
    for y in range(3, 13, 3):                               # the grid
        for x in range(2, 14):
            if cv.get(x, y) == A[1]:
                cv.put(x, y, A[2] if x % 2 else A[1])
    for p in cv.raster(Xf(), Ellipse(5.5, 8.0, 3.2, 3.2)) - cv.raster(Xf(), Ellipse(5.5, 8.0, 2.2, 2.2)):
        cv.put(p[0], p[1], S[2])                            # the buffing wheel
    cv.put(5, 8, S[2])
    for x in range(9, 13):                                  # the motor
        cv.put(x, 6, S[2])
        cv.put(x, 9, S[2])
    for y in range(6, 10):
        cv.put(9, y, S[2])
        cv.put(12, y, S[2])
    line(cv, Xf(), (6.0, 5.0), (10.0, 6.0), lambda n: S[1])  # the belt
    for (x, y) in ((11, 11), (12, 11), (11, 12), (10, 12), (12, 10)):
        cv.put(x, y, LE[1])                                 # grease
    hcyl(cv, 0, 15, 0, 2, "brass")                          # the roller rod
    cv.put(0, 1, B[0])
    cv.put(15, 1, B[0])
    return img(cv, 16, 14)


def mysterious_map():
    """Old parchment (Brass 5/4) torn at the edges, a dotted route in leather, an ember X, a compass rose."""
    cv = Canvas()
    rng = random.Random(4)
    for y in range(1, 13):
        for x in range(1, 15):
            if (x in (1, 14) or y in (1, 12)) and rng.random() < 0.3:
                continue                                    # ragged edges
            cv.put(x, y, B[5] if (x + y * 2) % 7 else B[4])
    pts = {p for p in cv.px}
    for p in list(pts):
        if any((p[0] + ox, p[1] + oy) not in pts for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            cv.put(p[0], p[1], B[2])
    for (x, y) in ((3, 10), (4, 9), (5, 9), (6, 8), (7, 7), (8, 7), (9, 6)):
        if (x + y) % 2 == 0:
            cv.put(x, y, LE[1])                             # the dotted route
    for (x, y) in ((10, 4), (12, 4), (11, 5), (10, 6), (12, 6)):
        cv.put(x, y, E[1])                                  # X marks the spot
    for (x, y, col) in ((3, 3, LE[1]), (3, 2, LE[0]), (2, 3, LE[2]), (4, 3, LE[2]), (3, 4, LE[2])):
        cv.put(x, y, col)                                   # compass rose
    for (x, y) in ((8, 11), (9, 11), (12, 9)):
        cv.put(x, y, B[3])                                  # stains
    return img(cv, 16, 14)


def map_arrow(heading_deg):
    """A bold brass arrow pointing along heading_deg (screen space, clockwise from right): an arrowhead and shaft lit on
    their upper half and shaded on the lower half (local space, so every heading keeps the same read), a cog at the tail
    and an aether gem set in the head. 20x20, centred; rendered per heading, never rotated at runtime."""
    cv = Canvas()
    xf = Xf.pose(heading_deg, (0.0, 0.0), (10.0, 10.0))
    head = Poly([(1.5, -4.6), (9.4, 0.0), (1.5, 4.6), (3.0, 0.0)])
    shaft = box(-5.5, -1.7, 3.5, 1.7)
    two_tone = lambda i: 5 if i.ly < -0.6 else (4 if i.ly < 0.6 else 2)   # noqa: E731
    cv.part(xf, shaft | head, "brass", two_tone, rust=0.0)
    teeth = Union(*[Capsule((-6.0, 0.0), (-6.0 + math.cos(math.radians(a)) * 3.3, math.sin(math.radians(a)) * 3.3), 0.9) for a in range(0, 360, 60)])
    cv.part(xf, Ellipse(-6.0, 0.0, 2.3, 2.3) | teeth, "iron", dome(-7.0, -1.0, 3.4, lo=1, hi=4), rust=0.0)
    hub = xf.fwd((-6.0, 0.0))
    cv.put(int(math.floor(hub[0])), int(math.floor(hub[1])), B[4])
    for (lx, ly, col) in ((4.6, 0.0, A[3]), (3.6, 0.0, A[2]), (5.6, 0.0, A[2]), (4.6, -0.9, A[2]), (4.6, 0.9, A[1])):
        q = xf.fwd((lx, ly))
        cv.put_glow(int(math.floor(q[0])), int(math.floor(q[1])), col)
    tip = xf.fwd((8.6, 0.0))
    cv.put_glow(int(math.floor(tip[0])), int(math.floor(tip[1])), WHITE)
    return cv


def map_arrow_frames():
    frames, glows = [], []
    for k in range(16):
        cv = map_arrow(k * 22.5)
        frames.append(img(cv, 20, 20))
        glows.append(img(cv, 20, 20, glow=True))
    return frames, glows


# ================================================================================================
# Rust Polisher: a 3x3 bench grinder (24x25 art, sliced into tile cells)
# ================================================================================================
def polisher_picture(f):
    """Frame f (0..5) of the polisher, 24 wide and 25 tall; row 24 is the one that sinks into the floor."""
    cv = Canvas()
    # the bench: cast-iron top, legs, a drawer of rusted plates
    boxed(cv, 1, 22, 14, 17, "iron", 3, 2, 1)
    for x in range(2, 22, 4):
        cv.put(x, 15, I[4])
    for (x0, x1) in ((2, 4), (19, 21)):
        for x in range(x0, x1 + 1):
            for y in range(18, 25):
                cv.put(x, y, I[0] if x in (x0, x1) else (I[2] if x == x0 + 1 else I[1]))
    boxed(cv, 6, 17, 18, 22, "copper", 3, 2, 1)             # the drawer of rusted metal
    for x in range(8, 16, 3):
        cv.put(x, 19, C[4])
        cv.put(x + 1, 20, C[1])
    cv.put(11, 21, B[4])                                    # its handle
    cv.put(12, 21, B[3])
    for x in range(1, 23):
        cv.put(x, 24, I[0])                                 # the foot rail, into the floor
        if 2 <= x <= 21:
            cv.put(x, 23, I[1] if x % 3 else I[2])
    # the motor: a brass drum lying on the bench, with a riveted band
    hcyl(cv, 9, 18, 7, 13, "brass")
    for x in (11, 15):
        cv.put(x, 9, B[5])
        cv.put(x + 1, 10, B[1])
    for y in range(8, 13):
        cv.put(13, y, B[1] if y % 2 else B[4])
    # the pressure gauge on the motor's end, its needle trembling
    cv.part(Xf(), Ellipse(18.5, 10.0, 2.2, 2.2), "brass", flat(3), rust=0.0)
    cv.put(18, 10, S[2])
    cv.put(19, 9, S[2])
    nd = [(19, 9), (19, 10), (19, 9), (18, 9), (19, 9), (19, 10)][f]
    cv.put(nd[0], nd[1], E[1])
    # the belt from the motor's pulley to the wheel
    line(cv, Xf(), (9.0, 8.0), (5.0, 5.0), lambda n: LE[0])
    line(cv, Xf(), (9.0, 12.0), (5.0, 12.0), lambda n: LE[0])
    # the buffing wheel: a cloth disc (steam rim) on an iron hub, marks turning with f
    for p in cv.raster(Xf(), Ellipse(5.0, 9.0, 4.4, 4.6)):
        rx, ry = p[0] + 0.5 - 5.0, p[1] + 0.5 - 9.0
        d = math.hypot(rx / 4.4, ry / 4.6)
        if d > 0.86:
            col = S[0]
        elif rx + ry < -1.5:
            col = S[2]
        else:
            col = S[1]
        cv.put(p[0], p[1], col)
    for k in range(3):                                      # the cloth's stitched marks rotate
        a = math.radians(f * 20.0 + k * 120.0)
        cv.put(int(math.floor(5.0 + math.cos(a) * 3.0)), int(math.floor(9.0 + math.sin(a) * 3.2)), S[0])
    cv.part(Xf(), Ellipse(5.0, 9.0, 1.5, 1.5), "iron", flat(3), rust=0.0)
    # the plate held to the wheel, rusty on one side and polished bright where it touches
    for x in range(0, 3):
        for y in range(12, 15):
            cv.put(x, y, C[2] if x == 0 else (I[4] if y == 12 else I[3]))
    sparks = [((1, 11), (0, 10)), ((2, 10), (0, 9)), ((1, 10), (0, 11)), ((2, 11), (1, 9)), ((0, 10), (2, 9)), ((1, 9), (0, 11))][f]
    for k, (x, y) in enumerate(sparks):
        cv.put(x, y, B[5] if k == 0 else B[4])
    return cv


def polisher_tile_frames():
    """Slices each picture into the 3x3 tile layout: cells 8 wide (+1 gap), rows 8, 8 and 9 tall (+1 gap each)."""
    frames = []
    for f in range(6):
        pic = img(polisher_picture(f), 24, 25)
        from PIL import Image
        out = Image.new("RGBA", (27, 28), (0, 0, 0, 0))
        for cx in range(3):
            for (cy, y0, h) in ((0, 0, 8), (1, 8, 8), (2, 16, 9)):
                cell = pic.crop((cx * 8, y0, cx * 8 + 8, y0 + h))
                out.alpha_composite(cell, (cx * 9, cy * 9))
        frames.append(out)
    return frames


def export_all():
    rc, rc_glow = rust_collector_frames()
    export(vertical(rc, pad=0), "Content/Junkyard/NPCs/RustCollector.png")
    export(vertical(rc_glow, pad=0), "Content/Junkyard/NPCs/RustCollector_Glow.png")
    wheel, panel = rust_collector_gores()
    export(wheel, "Content/Junkyard/Gores/RustCollector_GoreWheel.png")
    export(panel, "Content/Junkyard/Gores/RustCollector_GorePanel.png")
    export(vertical(living_tar_frames(), pad=0), "Content/Junkyard/NPCs/LivingTar.png")
    export(vertical(tar_glob_frames()), "Content/Junkyard/Projectiles/TarGlob.png")
    export(tar_drop(), "Content/Junkyard/Items/TarDrop.png")
    export(condensed_tar(), "Content/Junkyard/Items/CondensedTar.png")
    export(polisher_schematic(), "Content/Junkyard/Items/PolisherSchematic.png")
    export(img(polisher_picture(0), 24, 25), "Content/Junkyard/Items/RustPolisher.png")
    export(vertical(polisher_tile_frames(), pad=0), "Content/Junkyard/Tiles/RustPolisherTile.png")
    export(mysterious_map(), "Content/Junkyard/Map/MysteriousMap.png")
    frames, glows = map_arrow_frames()
    export(vertical(frames), "Content/Junkyard/Map/MysteriousMapArrow.png")
    export(vertical(glows), "Content/Junkyard/Map/MysteriousMapArrow_Glow.png")


if __name__ == "__main__":
    export_all()
