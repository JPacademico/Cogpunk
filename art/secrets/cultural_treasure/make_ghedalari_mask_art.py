"""Export the Ghedalari mask's 2x pet atlas, glow, buff, murmur audio, and visual proofs (0.58.1 rework, 2026-12-18).

The golden T-crown mask preserves the user's front and right-facing 3/4 designs across 5 yaw steps, while the static
cyan flame above/around the crown is replaced by a 4x-supersampled procedural flowing blue spirit fire (modeled after
the Jade Spirit body in `art/coghaven/make_jade_fox_art.py`, strictly quantized to `ghedalar_spirit` in `cogpunk.gpl`
with 100% opaque pixels):
  - 0..5   Idle (6 frames): upward-billowing S-wave crown & temple flames with rising detaching cyan wisps
  - 6..11  Glide (6 frames): flames lean and flow diagonally backward with movement
  - 12..17 Float / Catch-up (6 frames): blazing horizontal spirit comet-plume streaming behind fast flight
  - 18..21 Settle (4 frames): flames gutter down and draw into the golden crown; eyes & brow gem dim and close
  - 22..23 Sleep (2 frames): fire completely put out (zero flame, zero glow, eyes shut, dark brow gem, gentle hover)
  - 24..27 Wake (4 frames): eyes & brow gem spark cyan, pilot flames ignite along the crown, full flame vortex flares up
  - 28..31 Vertical (28..29 rising: compact pressed flame; 30..31 descending: tall upward-stretched flame)

Atlas packing: 32 animation frames x 5 yaws packed 2 frames per row (10 columns x 16 rows of 60x56 art px -> 1200x1792 at 2x).
"""

import argparse
from math import cos, exp, hypot, pi, sin, tau
from pathlib import Path
import random
import re
import struct
import sys
import wave

from PIL import Image, ImageChops, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "art/bosses/trashtr0m"))
from rig import RAMP  # noqa: E402


OUT = ROOT / "Content/Secrets/CulturalTreasure"
MEDIA = ROOT / "docs/media/2026-12-18_pet-ghedalari-mask"
PET_CODE = (OUT / "GhedalariMaskPet.cs").read_text(encoding="utf-8")
FOLLOW_CODE = (ROOT / "Core/Templates/FloatingVanityPet.cs").read_text(encoding="utf-8")


def runtime_value(name, source=PET_CODE):
    value = re.search(rf"\b{name} = (\d+)[,;]", source)
    if not value:
        raise ValueError(f"Expected a literal runtime constant for {name}")
    return int(value[1])

SRC_WIDTH, HEIGHT = 48, 56
PAD_X = 6
WIDTH = SRC_WIDTH + PAD_X * 2  # 60 art px -> 120 game px at 2x (symmetric around mask center x=30)
YAWS = (0.0, 0.17, 0.45, 0.72, 1.0)
FRAMES_PER_ROW = runtime_value("FramesPerRow")

FRAME_IDLE, IDLE_FRAMES, IDLE_TICKS = map(runtime_value, ("FrameIdle", "IdleFrames", "IdleTicksPerFrame"))
FRAME_GLIDE, GLIDE_FRAMES, GLIDE_TICKS = map(runtime_value, ("FrameGlide", "GlideFrames", "GlideTicksPerFrame"))
FRAME_FLOAT, FLOAT_FRAMES, FLOAT_TICKS = map(runtime_value, ("FrameFloat", "FloatFrames", "FloatTicksPerFrame"))
FRAME_SETTLE, SETTLE_FRAMES, SETTLE_TICKS = map(runtime_value, ("FrameSettle", "SettleFrames", "SettleTicksPerFrame"))
FRAME_SLEEP, SLEEP_FRAMES, SLEEP_TICKS = map(runtime_value, ("FrameSleep", "SleepFrames", "SleepTicksPerFrame"))
FRAME_WAKE, WAKE_FRAMES, WAKE_TICKS = map(runtime_value, ("FrameWake", "WakeFrames", "WakeTicksPerFrame"))
FRAME_VERTICAL, VERTICAL_FRAMES, VERTICAL_TICKS = map(runtime_value,
    ("FrameVertical", "VerticalFramesPerDirection", "VerticalTicksPerFrame"))
TOTAL_FRAMES = runtime_value("FrameCount")
TURN_TICKS = runtime_value("TurnTicks")
SLEEP_DELAY = runtime_value("SleepDelay", FOLLOW_CODE)

assert (WIDTH * 2, HEIGHT * 2, len(YAWS)) == tuple(map(runtime_value, ("CellWidth", "CellHeight", "Angles")))

GOLD, SPIRIT = "012345", "abcde"
COLORS = {shade: rgb + (255,) for shades, ramp in ((GOLD, "ghedalar_gold"), (SPIRIT, "ghedalar_spirit"))
          for shade, rgb in zip(shades, RAMP[ramp])}
COLORS["."] = (0, 0, 0, 0)

# The columns follow the silhouette, temple, near eye, central stem, far eye, and far temple (in 48px source space).
LANDMARKS = (
    (0,  (0,  7, 16, 21, 24, 28, 33, 41, 47), (0,  7, 16, 21, 24, 28, 33, 41, 47)),
    (12, (0,  7, 15, 18, 24, 28, 33, 41, 47), (0,  9, 15, 18, 24, 29, 32, 38, 47)),
    (20, (0,  9, 13, 19, 24, 28, 33, 39, 47), (0, 10, 14, 21, 26, 31, 34, 37, 47)),
    (28, (0,  7, 12, 17, 24, 30, 35, 40, 47), (0,  9, 12, 17, 29, 31, 33, 35, 47)),
    (38, (0, 10, 14, 19, 24, 28, 33, 37, 47), (0, 12, 16, 26, 29, 32, 33, 34, 47)),
    (44, (0, 12, 16, 20, 24, 28, 32, 36, 47), (0, 15, 19, 25, 28, 31, 32, 33, 47)),
    (50, (0, 16, 18, 21, 24, 27, 30, 33, 47), (0, 20, 22, 24, 28, 29, 30, 31, 47)),
    (55, (0, 16, 18, 21, 24, 27, 30, 33, 47), (0, 20, 22, 24, 28, 29, 30, 31, 47)),
)


def cel(name):
    rows = (HERE / f"mask_{name}.txt").read_text(encoding="ascii").splitlines()
    if len(rows) != HEIGHT or any(len(row) != SRC_WIDTH or set(row) - COLORS.keys() for row in rows):
        raise ValueError(f"Bad mask source cel: {name}")
    return rows


def lerp(start, end, blend):
    return start + (end - start) * blend


def prepare_mask_cel(rows, is_front, eyes="open", gem="bright"):
    """Strip the static flame tongues above/around the crown (y <= 32) and configure brow gem & eye lids."""
    grid = [list(row) for row in rows]

    # 1. Strip the old outer flame. Gold-enclosed insets belong to the metalwork and dim with the gem.
    for y in range(33):
        for x in range(SRC_WIDTH):
            if grid[y][x] in SPIRIT:
                enclosed = (
                    y >= 26
                    and x > 0 and grid[y][x - 1] in GOLD
                    and x + 1 < SRC_WIDTH and grid[y][x + 1] in GOLD
                    and grid[y - 1][x] in GOLD
                    and grid[y + 1][x] in GOLD
                )
                if not enclosed:
                    grid[y][x] = "."
                elif gem in ("dim", "dark"):
                    grid[y][x] = "a"

    # 2. Brow gem (y = 33..35)
    for y in range(33, 36):
        for x in range(SRC_WIDTH):
            ch = grid[y][x]
            if ch not in SPIRIT:
                continue
            if gem == "spark":
                grid[y][x] = "e" if ch in ("d", "e") else ("d" if ch in ("b", "c") else "b")
            elif gem == "bright":
                pass
            elif gem == "dim":
                grid[y][x] = "c" if ch == "e" else "a"
            else:  # "dark" — completely put out
                grid[y][x] = "a"

    # 3. Eye sockets (y = 37..39)
    sockets = ((16, 22), (25, 31)) if is_front else ((22, 29), (30, 33))
    if eyes == "spark":
        for left, right in sockets:
            for y in range(37, 40):
                for x in range(left, right):
                    ch = grid[y][x]
                    if ch in ("b", "c"):
                        grid[y][x] = "d"
                    elif ch == "d":
                        grid[y][x] = "e"
    elif eyes == "half":
        for left, right in sockets:
            for x in range(left, right):
                if grid[37][x] in SPIRIT:
                    grid[37][x] = "2"
                if grid[38][x] in SPIRIT:
                    grid[38][x] = "d" if grid[38][x] == "e" else ("c" if grid[38][x] in ("b", "c", "d") else "a")
                if grid[39][x] in SPIRIT:
                    grid[39][x] = "a"
    elif eyes == "shut":
        for left, right in sockets:
            for y in range(37, 40):
                for x in range(left, right):
                    if grid[y][x] in SPIRIT:
                        grid[y][x] = "a"
        lids = [(17, 38), (18, 39), (19, 39), (20, 39), (21, 38),
                (26, 38), (27, 39), (28, 39), (29, 39), (30, 38)] if is_front else [
                (23, 38), (24, 39), (25, 39), (26, 39), (27, 38), (30, 38), (31, 38), (32, 37)]
        for x, y in lids:
            grid[y][x] = "2"

    return ["".join(row) for row in grid]


def warp_rows(front, side, turn):
    if turn == 0.0:
        return front
    if turn == 1.0:
        return side

    rows = []
    for y in range(HEIGHT):
        low, high = next((a, b) for a, b in zip(LANDMARKS, LANDMARKS[1:]) if a[0] <= y <= b[0])
        height = (y - low[0]) / (high[0] - low[0])
        f = [lerp(a, b, height) for a, b in zip(low[1], high[1])]
        s = [lerp(a, b, height) for a, b in zip(low[2], high[2])]
        outline = [lerp(a, b, turn) for a, b in zip(f, s)]
        row = []
        for x in range(SRC_WIDTH):
            strip = next(i for i in range(len(outline) - 1) if x <= outline[i + 1])
            fraction = (x - outline[strip]) / (outline[strip + 1] - outline[strip])
            temple_turn = 0.40 if strip < 3 else 0.58
            source, anchors = (front, f) if turn <= temple_turn else (side, s)
            source_x = round(lerp(anchors[strip], anchors[strip + 1], fraction))
            row.append(source[y][source_x])
        rows.append("".join(row))
    return rows


def pad_rows(rows, y_shift=0):
    pad = "." * PAD_X
    empty = "." * WIDTH
    padded = [pad + r + pad for r in rows]
    if y_shift > 0:
        return [empty] * y_shift + padded[:HEIGHT - y_shift]
    if y_shift < 0:
        return padded[-y_shift:] + [empty] * (-y_shift)
    return padded


# ---------------------------------------------------------------------------
# Procedural 4x-Supersampled Flowing Blue Spirit Fire (Jade Spirit architecture)
# ---------------------------------------------------------------------------

def sample_capsule(px, py, ax, ay, bx, by, ra, rb):
    """Smooth cubic Hermite radial density [0..1] inside a tapered capsule segment."""
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy or 1e-9
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    cx = ax + vx * t
    cy = ay + vy * t
    r = ra + (rb - ra) * t
    if r <= 0.05:
        return 0.0
    d = hypot(px - cx, py - cy)
    if d >= r:
        return 0.0
    q = 1.0 - d / r
    return q * q * (3.0 - 2.0 * q)


def build_plume(ax, ay, dx, dy, base_r, phase, wave_amp, wave_freq, n_seg=10):
    """Build an S-curving spirit flame tongue spine with traveling wave crests and rolling flame puffs."""
    nx, ny = -dy, dx
    nl = hypot(nx, ny) or 1.0
    nx, ny = nx / nl, ny / nl
    nodes = []
    for k in range(n_seg + 1):
        u = k / n_seg
        envelope = (u ** 0.78) * (1.0 - 0.12 * u)
        sway = sin(tau * wave_freq * u - phase) * wave_amp * envelope
        # Nonlinear curve so trailing flames rise out of the crown first before streaming back into the slipstream
        px = ax + dx * (u ** 1.16) + nx * sway
        py = ay + dy * (u ** 0.92) + ny * sway * 0.45
        puff = 1.0 + 0.20 * sin(tau * 1.75 * u - phase)
        r = base_r * ((1.0 - u) ** 0.58) * puff + 0.35 * (1.0 - u)
        nodes.append((px, py, max(0.22, r)))
    return nodes


def render_spirit_fire(turn, phase, mode="idle", scale=1.0, heat_boost=0.0):
    """Render 4x-supersampled flowing cyan-blue spirit fire rooted along the Ghedalari mask's crown & temples.
    Returns a 60x56 grid of characters in `.abcde` (strictly `ghedalar_spirit` palette colours, zero alpha blending).
    """
    if scale <= 0.04:
        return ["." * WIDTH for _ in range(HEIGHT)]

    cx = PAD_X + lerp(23.5, 25.2, turn)
    near_dx = lerp(7.8, 8.6, turn)
    far_dx = lerp(7.8, 4.6, turn)
    far_scale = lerp(1.0, 0.78, turn)

    if mode == "idle":
        dx, dy = -0.5 * scale, -16.2 * scale
        wave_amp, wave_freq = 2.25 * scale, 1.35
        r_main, r_side = 6.4 * scale, 4.1 * scale
    elif mode == "glide":
        dx, dy = -10.6 * scale, -13.4 * scale
        wave_amp, wave_freq = 2.55 * scale, 1.45
        r_main, r_side = 6.3 * scale, 3.95 * scale
    elif mode == "stream":
        dx, dy = -18.4 * scale, -8.2 * scale
        wave_amp, wave_freq = 2.45 * scale, 1.55
        r_main, r_side = 6.15 * scale, 3.8 * scale
    elif mode == "rise":
        dx, dy = -2.2 * scale, -10.6 * scale
        wave_amp, wave_freq = 1.95 * scale, 1.35
        r_main, r_side = 6.7 * scale, 4.2 * scale
    elif mode == "descend":
        dx, dy = -1.4 * scale, -18.4 * scale
        wave_amp, wave_freq = 2.05 * scale, 1.50
        r_main, r_side = 5.8 * scale, 3.65 * scale
    elif mode == "settle":
        dx, dy = -0.8 * scale, -13.8 * scale
        wave_amp, wave_freq = 1.75 * scale, 1.30
        r_main, r_side = 6.2 * scale, 3.9 * scale
    else:  # "wake" — surging rekindling flame vortex
        dx, dy = -0.6 * scale, -15.8 * scale
        wave_amp, wave_freq = 2.65 * scale, 1.45
        r_main, r_side = 6.4 * scale, 4.1 * scale

    plumes = [
        # Central T-crown blaze (weight 1.16 so inner core burns white-hot cyan 'e')
        (build_plume(cx, 25.0, dx, dy, r_main, phase, wave_amp, wave_freq, 11), 1.16),
        # Near temple curl flame tongue
        (build_plume(cx - near_dx, 28.8, dx * 0.92 - 1.2 * scale, dy * 0.80, r_side,
                     phase - 1.25, wave_amp * 0.82, wave_freq, 9), 0.98),
        # Far temple curl flame tongue (foreshortens cleanly with 3/4 yaw turn)
        (build_plume(cx + far_dx, 28.6, dx * 0.88 + 0.9 * scale * (1.0 - turn), dy * 0.78 * far_scale,
                     r_side * far_scale, phase + 1.40, wave_amp * 0.78, wave_freq, 9), 0.94),
    ]

    # Small outer temple horn licks matching the original sprite's side embers
    if scale >= 0.42:
        lick_dy = dy * 0.36
        lick_dx = dx * 0.42
        plumes.append((
            build_plume(cx - lerp(11.8, 12.2, turn), 31.6, lick_dx - 1.0 * scale, lick_dy,
                        1.95 * scale, phase - 2.1, wave_amp * 0.45, 1.2, 5), 0.86
        ))
        if turn < 0.85:
            plumes.append((
                build_plume(cx + lerp(11.8, 6.8, turn), 31.4, lick_dx + 0.8 * scale, lick_dy * far_scale,
                            1.80 * scale * far_scale, phase + 2.3, wave_amp * 0.42, 1.2, 5), 0.82
            ))

    # Staggered detaching & vanishing cyan flame wisps pinching off past the plume tips
    wisps = []
    if scale >= 0.48:
        for p_idx, p_offset, r_mult in ((0, 0.0, 1.45), (1, 0.5, 1.15)):
            prog = (phase / tau + p_offset) % 1.0
            spine = plumes[p_idx][0]
            tx, ty, _ = spine[-1]
            px0, py0, _ = spine[-3]
            vx, vy = tx - px0, ty - py0
            vl = hypot(vx, vy) or 1.0
            wx = tx + (vx / vl) * (1.0 + 2.5 * prog) * scale + sin(phase * 2.0 + p_idx) * 0.45
            wy = ty + (vy / vl) * (0.9 + 2.2 * prog) * scale
            wr = r_mult * scale * sin(pi * prog)
            if wr > 0.28:
                wisps.append((wx, wy, wr))

    # Bucket the tapered segments by the art pixels they can touch before taking subpixel samples.
    segments = {}
    for spine, weight in plumes:
        segments_count = len(spine) - 1
        for k, ((ax, ay, ra), (bx, by, rb)) in enumerate(zip(spine, spine[1:])):
            radius = max(ra, rb)
            segment = (ax, ay, bx, by, ra, rb, weight * (1.16 - 0.24 * k / segments_count))
            for y in range(max(1, int(min(ay, by) - radius)), min(35, int(max(ay, by) + radius)) + 1):
                for x in range(max(1, int(min(ax, bx) - radius)), min(WIDTH - 2, int(max(ax, bx) + radius)) + 1):
                    segments.setdefault((x, y), []).append(segment)

    all_x, all_y, max_r = [], [], 1.0
    for spine, _ in plumes:
        for x0, y0, r0 in spine:
            all_x.append(x0)
            all_y.append(y0)
            if r0 > max_r:
                max_r = r0
    for wx, wy, wr in wisps:
        all_x.append(wx)
        all_y.append(wy)
        if wr > max_r:
            max_r = wr

    x_min = max(1, int(min(all_x) - max_r - 2))
    x_max = min(WIDTH - 2, int(max(all_x) + max_r + 2))
    y_min = max(1, int(min(all_y) - max_r - 2))
    y_max = min(35, int(max(all_y) + max_r + 2))

    ss = 4
    dens_grid = {}
    heat_grid = {}

    for y in range(y_min, y_max + 1):
        for x in range(x_min, x_max + 1):
            candidates = segments.get((x, y), ())
            acc_d = 0.0
            acc_h = 0.0
            hits = 0
            for sy_i in range(ss):
                py = y + (sy_i + 0.5) / ss
                for sx_i in range(ss):
                    px = x + (sx_i + 0.5) / ss
                    best_d = 0.0
                    for ax, ay, bx, by, ra, rb, weight in candidates:
                        best_d = max(best_d, sample_capsule(px, py, ax, ay, bx, by, ra, rb) * weight)
                    for wx, wy, wr in wisps:
                        wd = hypot(px - wx, py - wy)
                        if wd < wr:
                            d = ((1.0 - wd / wr) ** 1.45) * 0.80
                            if d > best_d:
                                best_d = d
                    if best_d >= 0.23:
                        hits += 1
                        acc_d += best_d
                        # Hotter near the golden crown roots (y ~ 22..29) and central core
                        root_heat = max(-0.08, min(0.16, (py - 16.0) * 0.012)) - abs(px - cx) * 0.004
                        acc_h += root_heat
            if hits * 2 >= ss * ss:
                dens_grid[(x, y)] = acc_d / hits
                heat_grid[(x, y)] = acc_h / hits + heat_boost

    # Despeckle isolated 1-pixel noise specks while keeping intentional coherent flame wisps
    for _ in range(2):
        drop = [
            (x, y) for (x, y) in dens_grid
            if sum((x + dx_, y + dy_) in dens_grid for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 0
            and sum((x + dx_, y + dy_) in dens_grid for dx_ in (-1, 0, 1) for dy_ in (-1, 0, 1) if (dx_, dy_) != (0, 0)) <= 1
            and dens_grid[(x, y)] < 0.52
        ]
        for pt in drop:
            del dens_grid[pt]

    # Quantize into the 5 crisp Ghedalari Spirit bands ('a'..'e')
    out = [["."] * WIDTH for _ in range(HEIGHT)]
    for (x, y), d in dens_grid.items():
        val = d + heat_grid[(x, y)]
        n_card = sum((x + dx_, y + dy_) in dens_grid for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        is_edge = n_card < 4
        if is_edge:
            # Flame rims use rich dark spirit-blue 'b' (and mid 'c' on blazing inner-core tips), never muddy black outlines!
            if val >= 0.78 and n_card >= 2:
                out[y][x] = "c"
            else:
                out[y][x] = "b"
            continue

        if val >= 0.90:
            out[y][x] = "e"
        elif val >= 0.70:
            out[y][x] = "d"
        elif val >= 0.50:
            out[y][x] = "c"
        else:
            out[y][x] = "b"

    return ["".join(r) for r in out]


def composite_mask_and_fire(mask_rows, fire_rows):
    """Composite flowing blue spirit fire behind the solid golden Ghedalari mask."""
    rows = []
    for y in range(HEIGHT):
        mrow = mask_rows[y]
        frow = fire_rows[y]
        row = []
        for x in range(WIDTH):
            m = mrow[x]
            f = frow[x]
            if m != ".":
                row.append(m)
            else:
                row.append(f)
        rows.append("".join(row))
    return rows


def render(rows):
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("Mask rows must be equal widths")
    image = Image.new("RGBA", (width, len(rows)))
    image.putdata([COLORS[pixel] for row in rows for pixel in row])
    return image


def enlarged(image, scale=2):
    return image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)


def build_frame_specs():
    """Return the 32 animation frame specifications: (mode, phase, scale, heat_boost, eyes, gem, y_bob)."""
    specs = []
    # 0..5: Idle (6 frames) — lush upward-billowing blue spirit fire
    for i in range(IDLE_FRAMES):
        specs.append(("idle", tau * i / IDLE_FRAMES, 1.0, 0.0, "open", "bright", 0))
    # 6..11: Glide (6 frames) — diagonal backward-flowing flame plume
    for i in range(GLIDE_FRAMES):
        specs.append(("glide", tau * i / GLIDE_FRAMES, 1.0, 0.02, "open", "bright", 0))
    # 12..17: Float / Catch-up (6 frames) — horizontal blazing comet-tail flame
    for i in range(FLOAT_FRAMES):
        specs.append(("stream", tau * i / FLOAT_FRAMES, 1.0, 0.04, "open", "bright", 0))
    # 18..21: Settle (4 frames) — fire draws down & extinguishes into the golden crown
    settle_cfg = (
        (0.85, -0.01, "open", "bright"),
        (0.58, -0.03, "half", "bright"),
        (0.32, -0.05, "half", "dim"),
        (0.15, -0.07, "shut", "dim"),
    )
    for i, (sc, hb, ey, gm) in enumerate(settle_cfg):
        specs.append(("settle", tau * i / SETTLE_FRAMES, sc, hb, ey, gm, 0))
    # 22..23: Sleep (2 frames) — fire 100% PUT OUT! Eyes shut, brow gem dark, gentle 1px hover breath
    specs.append(("idle", 0.0, 0.0, 0.0, "shut", "dark", 0))
    specs.append(("idle", 0.0, 0.0, 0.0, "shut", "dark", 1))
    # 24..27: Wake (4 frames) — rekindle spark in eyes/gem -> pilot flame -> surging blue vortex flare!
    wake_cfg = (
        (0.21, +0.14, "half", "spark"),
        (0.52, +0.10, "half", "spark"),
        (0.88, +0.08, "spark", "spark"),
        (1.02, +0.02, "open", "bright"),
    )
    for i, (sc, hb, ey, gm) in enumerate(wake_cfg):
        specs.append(("wake", tau * i / WAKE_FRAMES, sc, hb, ey, gm, 0))
    # 28..29: Vertical Rise (2 frames) — pressed compact flame
    for i in range(VERTICAL_FRAMES):
        specs.append(("rise", tau * i / VERTICAL_FRAMES, 1.0, 0.01, "open", "bright", 0))
    # 30..31: Vertical Descend (2 frames) — tall stretched flame
    for i in range(VERTICAL_FRAMES):
        specs.append(("descend", tau * i / VERTICAL_FRAMES, 1.0, 0.01, "open", "bright", 0))

    assert len(specs) == TOTAL_FRAMES
    return specs


def export_pet():
    raw_front, raw_side = cel("front"), cel("sideways")
    specs = build_frame_specs()

    # Pre-warp golden mask cels for each unique (eyes, gem, y_bob) combination across all 5 yaws
    mask_cache = {}
    for _, _, _, _, eyes, gem, y_bob in specs:
        key = (eyes, gem, y_bob)
        if key not in mask_cache:
            pf = prepare_mask_cel(raw_front, True, eyes=eyes, gem=gem)
            ps = prepare_mask_cel(raw_side, False, eyes=eyes, gem=gem)
            mask_cache[key] = [pad_rows(warp_rows(pf, ps, turn), y_shift=y_bob) for turn in YAWS]

    atlas_cols = len(YAWS) * FRAMES_PER_ROW
    atlas_rows = (TOTAL_FRAMES + FRAMES_PER_ROW - 1) // FRAMES_PER_ROW
    atlas = Image.new("RGBA", (WIDTH * atlas_cols, HEIGHT * atlas_rows))
    glow = Image.new("RGBA", atlas.size)

    frames = []
    for f_idx, (mode, phase, scale, heat_boost, eyes, gem, y_bob) in enumerate(specs):
        poses = mask_cache[(eyes, gem, y_bob)]
        row_imgs = []
        block_col = (f_idx % FRAMES_PER_ROW) * len(YAWS)
        block_row = f_idx // FRAMES_PER_ROW
        for yaw, turn in enumerate(YAWS):
            fire = render_spirit_fire(turn, phase, mode=mode, scale=scale, heat_boost=heat_boost)
            if y_bob != 0 and scale > 0.04:
                fire = pad_rows([r[PAD_X:WIDTH - PAD_X] for r in fire], y_shift=y_bob)
            pixels = composite_mask_and_fire(poses[yaw], fire)
            frame_img = render(pixels)
            row_imgs.append(frame_img)

            pos = ((block_col + yaw) * WIDTH, block_row * HEIGHT)
            atlas.paste(frame_img, pos)
            if scale > 0.0 or gem != "dark":
                glow_pixels = ["".join(p if p in "cde" else "." for p in line) for line in pixels]
                glow.paste(render(glow_pixels), pos)
        frames.append(row_imgs)

    OUT.mkdir(parents=True, exist_ok=True)
    enlarged(atlas).save(OUT / "GhedalariMaskPet.png", optimize=True)
    enlarged(glow).save(OUT / "GhedalariMaskPet_Glow.png", optimize=True)
    return frames, glow


def export_buff():
    # Buff icon with a small lit crest and two distinctly readable eyes on the buff bar.
    buff = render((
        ".......b........",
        "......beb.......",
        "...b..beb..b....",
        "...bebdddbeb....",
        "....bb040bb.....",
        "..bb045540bb....",
        "..b0044300db....",
        ".b0540350450b...",
        ".b04335e53340...",
        "..043deded340...",
        "..035ada3da530..",
        "...035a3a530....",
        "....0353530.....",
        ".....00300......",
        ".......0........",
        "................",
    ))
    enlarged(buff).save(OUT / "GhedalariMaskBuff.png", optimize=True)
    return buff


def export_proof(frames, glow, buff):
    dark, light = (24, 32, 40), (178, 206, 214)
    labels = ("Front", "Turn 1", "Turn 2", "Turn 3", "Right 3/4")
    cell_width, cell_height = 140, 134
    showcase_rows = (
        (FRAME_IDLE, "Idle (Awake)", dark),
        (FRAME_GLIDE + 2, "Glide (Flowing)", light),
        (FRAME_FLOAT + 3, "Fast Stream", dark),
        (FRAME_SLEEP, "Asleep (Put Out)", dark),
        (FRAME_SLEEP, "Asleep (Put Out)", light),
        (FRAME_WAKE + 2, "Wake (Rekindle)", light),
    )
    proof = Image.new("RGB", (cell_width * 5, 40 + cell_height * len(showcase_rows) + 115), dark)
    draw = ImageDraw.Draw(proof)
    draw.text((12, 10), "Ghedalari mask   /   2x exported sprites (flowing, put-out sleep & rekindle)", fill="white")
    for row, (pose, name, bg) in enumerate(showcase_rows):
        y = 40 + cell_height * row
        draw.rectangle((0, y, proof.width, y + cell_height), fill=bg)
        ink = "white" if bg == dark else dark
        for column, label in enumerate(labels):
            x = column * cell_width
            frame = enlarged(frames[pose][column])
            proof.paste(frame, (x + 10, y + 4), frame)
            draw.text((x + 7, y + cell_height - 18), f"{name} / {label}", fill=ink)
    item = Image.open(OUT / "AncientGhedalarGoldBar.png").convert("RGBA")
    for x, icon, label in ((18, enlarged(item, 2), "Inventory"), (138, enlarged(buff, 4), "Buff")):
        proof.paste(icon, (x, proof.height - 108), icon)
        draw.text((x, proof.height - 19), label, fill="white")
    MEDIA.parent.mkdir(parents=True, exist_ok=True)
    proof.save(MEDIA.with_suffix(".png"), optimize=True)

    # Replay representative velocities, turn steps and state timers at 60 Hz. Trim the long still hold from the GIF.
    rest_at = 226
    settle_at = rest_at + SLEEP_DELAY
    sleep_at = settle_at + SETTLE_FRAMES * SETTLE_TICKS
    wake_at = sleep_at + 2 * SLEEP_TICKS
    hover_at = wake_at + WAKE_FRAMES * WAKE_TICKS
    runes = Image.open(ROOT / "Content/Secrets/GhedalariGlyphs.png").convert("RGBA")
    animation = []
    yaw = 0
    for tick in range(hover_at + 36):
        speaking = 6 <= tick < 44
        vx, vy, catch_up = 0.0, 0.0, False
        direction, caption = 1, "Hovering"
        if 54 <= tick < 96:
            vx, caption = 3.5, "Gliding right"
        elif 96 <= tick < 126:
            vx, catch_up, caption = 6.5, True, "Catching up"
        elif 126 <= tick < 170:
            vx, direction, caption = -3.5, -1, "Gliding left"
        elif 170 <= tick < 198:
            vy, direction, caption = -3.0, -1, "Rising"
        elif 198 <= tick < rest_at:
            vy, direction, caption = 3.0, -1, "Descending"
        elif wake_at <= tick < hover_at:
            vx, caption = 2.0, "Waking"

        sleep_state = settle_at <= tick < wake_at
        wanted_yaw = direction * (len(YAWS) - 1) if not sleep_state and (vx or vy or catch_up) else 0
        if (tick + 1) % TURN_TICKS == 0 and yaw != wanted_yaw:
            yaw += 1 if wanted_yaw > yaw else -1

        if tick % 2 or rest_at + 20 <= tick < settle_at - 10:
            continue

        strength = 1.0
        if settle_at <= tick < sleep_at:
            t = tick - settle_at
            f_idx, caption = FRAME_SETTLE + t // SETTLE_TICKS, "Settling"
            progress = t / (sleep_at - settle_at)
            strength = 1.0 - progress * progress * (3.0 - 2.0 * progress)
        elif sleep_at <= tick < wake_at:
            f_idx, caption = FRAME_SLEEP + (tick - sleep_at) // SLEEP_TICKS % SLEEP_FRAMES, "Asleep"
            strength = 0.0
        elif wake_at <= tick < hover_at:
            t = tick - wake_at
            f_idx = FRAME_WAKE + t // WAKE_TICKS
            progress = t / (hover_at - wake_at)
            strength = progress * progress * (3.0 - 2.0 * progress)
        elif (yaw >= 0 and vx < -0.5) or (yaw <= 0 and vx > 0.5):
            f_idx = FRAME_IDLE + (tick // IDLE_TICKS) % IDLE_FRAMES
            caption = "Turning"
        elif catch_up or vx * vx + vy * vy > 30.0:
            f_idx = FRAME_FLOAT + (tick // FLOAT_TICKS) % FLOAT_FRAMES
        elif abs(vy) > 1.25 and abs(vy) > abs(vx):
            offset = 0 if vy < 0.0 else VERTICAL_FRAMES
            f_idx = FRAME_VERTICAL + offset + (tick // VERTICAL_TICKS) % VERTICAL_FRAMES
        elif vx * vx + vy * vy > 1.0:
            f_idx = FRAME_GLIDE + (tick // GLIDE_TICKS) % GLIDE_FRAMES
        else:
            f_idx = FRAME_IDLE + (tick // IDLE_TICKS) % IDLE_FRAMES
            if speaking:
                caption = "Runic speech"

        frame = enlarged(frames[f_idx][abs(yaw)], 4)
        x_src = ((f_idx % FRAMES_PER_ROW) * len(YAWS) + abs(yaw)) * WIDTH
        y_src = (f_idx // FRAMES_PER_ROW) * HEIGHT
        lit = enlarged(glow.crop((x_src, y_src, x_src + WIDTH, y_src + HEIGHT)), 4)
        if yaw < 0:
            frame = frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            lit = lit.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

        panel = Image.new("RGB", (480, 335), dark)
        lettering = ImageDraw.Draw(panel)
        lettering.rectangle((240, 0, 479, 334), fill=light)
        pulse = 0.88 + 0.12 * sin(tick * 2.8 / 60)
        for x in (0, 240):
            panel.paste(frame, (x, 82), frame)
            if strength > 0.01:
                lit_rgb = Image.new("RGB", lit.size)
                lit_rgb.paste(lit, (0, 0), lit)
                additive = lit_rgb.point([round(i * 0.72 * strength * pulse) for i in range(256)] * 3)
                box = (x, 82, x + frame.width, 82 + frame.height)
                panel.paste(ImageChops.add(panel.crop(box), additive), (x, 82))
        for x, ink in ((0, "white"), (240, dark)):
            lettering.text((x + 14, 314), caption, fill=ink)
            if speaking:
                rim, fill = (145, 109, 60), (22, 31, 43)
                lettering.rectangle((x + 30, 6, x + 209, 73), fill=rim)
                lettering.rectangle((x + 34, 10, x + 205, 69), fill=fill)
                lettering.rectangle((x + 112, 70, x + 127, 80), fill=rim)
                lettering.rectangle((x + 116, 68, x + 123, 76), fill=fill)
                for k, word in enumerate((15, 1, 9, 4)):
                    glyph = enlarged(runes.crop((20 * word, 0, 20 * word + 18, 22)))
                    panel.paste(glyph, (x + 42 + 40 * k, 18), glyph)
        animation.append(panel)

    durations = ([30, 30, 40] * ((len(animation) + 2) // 3))[:len(animation)]
    animation[0].save(MEDIA.with_suffix(".gif"), save_all=True, append_images=animation[1:],
                      loop=0, duration=durations, optimize=True)


def export_murmur():
    """Four short voiced syllables with vowel formants and a quiet echo."""
    rate = 22050
    syllables = (
        (0.13, 171, 510, 1170), (0.16, 206, 410, 1810),
        (0.11, 188, 640, 1420), (0.18, 144, 500, 940),
    )
    samples = []
    noise = random.Random(731)
    for duration, pitch, first_formant, second_formant in syllables:
        harmonics = []
        for n in range(1, 19):
            frequency = n * pitch
            first = exp(-((frequency - first_formant) / 150) ** 2)
            second = exp(-((frequency - second_formant) / 240) ** 2)
            harmonics.append((n, (0.12 + 0.95 * first + 0.55 * second) / n ** 0.7))
        for i in range(round(rate * duration)):
            t = i / rate
            envelope = min(1, t / 0.022, (duration - t) / 0.035)
            phase = tau * pitch * (t - 0.16 * t * t / duration) + 0.12 * sin(tau * 6 * t)
            voice = sum(weight * sin(n * phase) for n, weight in harmonics)
            breath = noise.uniform(-0.16, 0.16) * max(0, 1 - 24 * t)
            samples.append(envelope * (voice + breath))
        samples.extend([0] * round(rate * 0.045))
    delay = round(rate * 0.09)
    dry = samples + [0] * (delay * 2)
    echoed = [v + (0.26 * dry[i - delay] if i >= delay else 0)
              + (0.11 * dry[i - 2 * delay] if i >= 2 * delay else 0) for i, v in enumerate(dry)]
    scale = 14000 / max(map(abs, echoed))
    path = ROOT / "Assets/Sounds/GhedalariMaskMurmur.wav"
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as sound:
        sound.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        sound.writeframes(b"".join(struct.pack("<h", round(v * scale)) for v in echoed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof", action="store_true", help="also write the PNG and animated GIF proofs")
    parser.add_argument("--audio", action="store_true", help="also regenerate the existing murmur sound")
    args = parser.parse_args()
    frames, glow = export_pet()
    buff = export_buff()
    if args.audio:
        export_murmur()
    if args.proof:
        export_proof(frames, glow, buff)


if __name__ == "__main__":
    main()
