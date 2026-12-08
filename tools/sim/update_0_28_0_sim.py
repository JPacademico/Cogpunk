"""D5 proof for Cogpunk 0.28.0: the Fundamental Ruins' entrance ward. Run from the repo root:

    python -P tools/sim/update_0_28_0_sim.py [--out FILE]

An entrance of the ruins (the real Fundamental Brick and its wall, vanilla's 18 px tile frames), the ward on the ruins'
boundary drawn by a pixel-exact port of art/effects/RuinsWard.fx (the shader itself was checked through tModLoader's FNA:
MojoShader renders it the same), added over the scene as the game adds it. A player walks in from the tunnel and is thrown
back (FundamentalRuinsWards.TryRepel: RepelSpeed out, RepelLift up, the ripple's rings where they touched), twice; then a
Hardmode guardian falls and the ward shatters (ShatterTicks, the shader's uFade 1 -> 0) and the player walks in. Every
constant comes from the C#. It leaves out lighting (the ward's own light), dust and sound.

Writes docs/media/2026-12-08_ruins-ward.gif.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif as BaseGif, polished_player, TPF  # noqa: E402


class Gif(BaseGif):
    def save(self, path):
        pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in self.frames]
        pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
        print("%s: %d frames, %.1f s, %.2f MB" % (path, len(self.frames), len(self.frames) * TPF / 60, os.path.getsize(path) / 1e6))


KW = consts("Content/Secrets/FundamentalRuinsWards.cs")
FONT = "C:/Windows/Fonts/consolab.ttf" if os.path.exists("C:/Windows/Fonts/consolab.ttf") else "C:/Windows/Fonts/arial.ttf"
BRICK = Image.open("Content/Secrets/Ruins/Tiles/FundamentalBrickTile.png").convert("RGBA")
WALL = Image.open("Content/Secrets/Ruins/Walls/FundamentalBrickWallTile.png").convert("RGBA")
PLAYER = polished_player(flip=False)
TINT = (198 / 255, 189 / 255, 1.0)


def frac(v):
    return v - math.floor(v)


def h2(a, b):
    return frac(math.sin(a * 12.9898 + b * 78.233) * 43758.5453)


def ward_pixel(px, py, qw, qh, half_open, t, ripple, fade, calm=0.0):
    """RuinsWard.fx's MainPS at the pixel centre (px, py) of a qw x qh quad: the added colour (0..1)."""
    x = (px + 0.5) / qw - 0.5
    y = (py + 0.5) / qh - 0.5
    p = [x * qw, y * qh]
    p = [math.floor(v / 2.0) * 2.0 + 1.0 for v in p]
    ax = abs(p[0])
    ends = half_open - abs(p[1])
    inside = min(1.0, max(0.0, ends / 8.0 + 1.0))
    core = 1.0 if ax <= 2.5 else 0.0
    glow = min(1.0, max(0.0, 1.0 - ax / 22.0))
    glow = glow * glow * 0.5
    rise = p[1] + t * 16.0
    d1 = abs(frac((rise + p[0] * 0.6) / 12.0) - 0.5)
    d2 = abs(frac((rise - p[0] * 0.6) / 12.0) - 0.5)
    lattice = max(1.0 if d1 <= 0.07 else 0.0, 1.0 if d2 <= 0.07 else 0.0) * min(1.0, max(0.0, 1.0 - ax / 14.0))
    spark = (1.0 if h2(math.floor((p[1] + t * 70.0) / 10.0), math.floor(p[0] / 4.0)) >= 0.92 else 0.0) * (1.0 if ax <= 5.0 else 0.0)
    node_r = math.hypot(p[0], abs(p[1]) - half_open)
    node = (0.9 if node_r <= 4.5 else 0.0) + (1.0 if node_r <= 8.5 else 0.0) * (0.25 + 0.15 * math.sin(t * 5.0) * (1.0 - calm))
    shimmer = 0.82 + 0.18 * math.sin(t * 4.0 + p[1] * 0.15) * (1.0 - calm)
    rx, ry, rz = ripple
    rd = math.hypot(p[0] - rx, p[1] - ry)
    ring_r = (1.0 - rz) * 44.0
    ring = (1.0 if abs(rd - ring_r) <= 2.0 else 0.0) * rz * min(1.0, max(0.0, 1.0 - ax / 26.0))
    flash = rz * min(1.0, max(0.0, 1.0 - rd / 26.0)) * 0.5
    v = (core * 0.9 + glow + lattice * 0.45 + spark * 0.7) * shimmer * inside + node + ring * 0.9 + flash * inside
    shard = h2(math.floor(p[0] / 6.0) + 3.7, math.floor(p[1] / 6.0) + 3.7)
    keep = 1.0 if shard <= fade else 0.0
    flicker_on = 1.0 if frac(t * 12.0 + shard * 3.0) >= 0.5 else 0.0
    flicker = 1.0 + (flicker_on - 1.0) * (1.0 - fade) * (1.0 - calm)
    v *= keep * flicker
    v = math.floor(min(1.0, max(0.0, v)) * 8.0 + 0.5) / 8.0
    deep = (0.27, 0.23, 0.58)
    film = (0.55, 0.90, 1.00)
    k = min(1.0, max(0.0, v * 1.4))
    col = [deep[i] + (TINT[i] - deep[i]) * k for i in range(3)]
    m = min(1.0, max(0.0, ring + flash)) * 0.6
    col = [col[i] + (film[i] - col[i]) * m for i in range(3)]
    w = core * (1.0 if v >= 0.75 else 0.0) * 0.35
    col = [col[i] + (1.0 - col[i]) * w for i in range(3)]
    return tuple(c * v for c in col)


def tile_frame(sheet, fx, fy):
    return sheet.crop((fx * 18, fy * 18, fx * 18 + 16, fy * 18 + 16))


def scene_background(w, h, edge, floor_y, ceil_y, tunnel_top):
    """The ruins (right of the edge) in brick with their wall behind the entrance, the tunnel (left) cut in plain rock."""
    img = Image.new("RGBA", (w, h), (14, 12, 18, 255))
    wall = WALL.crop((36, 36, 36 + 32, 36 + 32))
    shade = Image.new("RGBA", wall.size, (0, 0, 0, 255))
    wall = Image.blend(shade, wall, 0.5)                      # a background wall: darker than the blocks, as the game lights it
    full = tile_frame(BRICK, 1, 1)
    rock = Image.new("RGBA", (16, 16), (92, 92, 100, 255))
    for ty in range(0, h // 16 + 1):
        for tx in range(0, w // 16 + 1):
            x, y = tx * 16, ty * 16
            ruins = x >= edge
            open_ = (tunnel_top <= y < floor_y) if not ruins else (ceil_y <= y < floor_y)
            if open_:
                if ruins:
                    img.alpha_composite(wall.crop((0, 0, 16, 16)) if (tx + ty) % 2 else wall.crop((16, 16, 32, 32)), (x, y))
                continue
            img.alpha_composite(full if ruins else rock, (x, y))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media/2026-12-08_ruins-ward.gif")
    a = ap.parse_args()
    gif = Gif(FONT)
    W, H = 320, 176
    edge = 176                                                # the ruins' boundary (the ward's plane), game px
    floor_y = 144
    opening = 6 * 16                                          # the map's three E cells: six tiles tall
    ceil_y = floor_y - opening
    tunnel_top = floor_y - 4 * 16                             # the pass's tunnel: four tiles tall
    bg = scene_background(W, H, edge, floor_y, ceil_y, tunnel_top)
    qw, qh = int(KW["QuadHalfWidth"] * 2), int(opening + KW["QuadMargin"] * 2)
    half_open = opening / 2
    q_left, q_top = edge - qw // 2, ceil_y - int(KW["QuadMargin"])
    px_, vx, py_, vy = 40.0, 0.0, floor_y - 42.0, 0.0          # the player's box: 20 x 42, its top-left
    ripple_age, ripple_y = 99, 0.0
    fall_at, total = 300, 420
    shatter = int(KW["ShatterTicks"])
    for t in range(total):
        up = t < fall_at
        fade = 1.0 if up else max(0.0, 1.0 - (t - fall_at) / shatter)
        # the player: walks right, gravity, the floor
        if vx < 3.0:
            vx = min(3.0, vx + 0.25)
        vy = min(10.0, vy + 0.4)
        old_centre = px_ + 10
        px_ += vx
        py_ += vy
        if py_ > floor_y - 42:
            py_, vy = floor_y - 42, 0.0
        if up:                                                # TryRepel (the left entrance: inward is +1)
            front = px_ + 20
            if (old_centre - edge) < 0 and (front - edge) > -1:
                px_ = edge - 20 - 2
                vx = -KW["RepelSpeed"]
                vy = min(vy, -KW["RepelLift"])
                ripple_age, ripple_y = 0, min(max(py_ + 21, ceil_y), floor_y)
        ripple_age += 1
        if t % TPF:
            continue
        frame = bg.copy()
        frame.alpha_composite(PLAYER, (int(px_) - 10, int(py_) - 14))
        if fade > 0:
            rz = max(0.0, 1.0 - ripple_age / KW["RippleTicks"]) if ripple_age < KW["RippleTicks"] else 0.0
            secs = t / 60.0
            fp = frame.load()
            ripple = (edge - (q_left + qw / 2), ripple_y - (q_top + qh / 2), rz)
            for yy in range(qh):
                for xx in range(qw):
                    c = ward_pixel(xx, yy, qw, qh, half_open, secs, ripple, fade)
                    if c[0] + c[1] + c[2] <= 0:
                        continue
                    X, Y = q_left + xx, q_top + yy
                    if 0 <= X < W and 0 <= Y < H:
                        r, g, b, _ = fp[X, Y]
                        fp[X, Y] = (min(255, r + int(c[0] * 255)), min(255, g + int(c[1] * 255)), min(255, b + int(c[2] * 255)), 255)
        caption = "Ward up: thrown back out" if up else "A Hardmode boss fell: it shatters"
        gif.text(frame, (6, 4), caption)
        gif.push(frame, 2.0)
    gif.save(a.out)


if __name__ == "__main__":
    main()
