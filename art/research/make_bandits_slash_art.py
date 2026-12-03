"""Source for the Bandit's Dream's phantom slash (D4), 2026-12-02. Run from the repo root:

    python -P art/research/make_bandits_slash_art.py [--preview FILE]

User, 2026-12-02: "increase the speed (motion speed, not use time) of the bandit's dream weapon right click slash and
add a slash phanton trail effect to it". The Cogspring Sword's crescents (make_cogspring_art.py, after the Firesaw's):
frame k spans (k + 1) * TRAIL_STEP degrees behind a blade lying along +x from the pivot (the hand, where BanditsSlash
turns the weapon), from where the sabre's blade starts (TRAIL_IN) out to its tip's track (TRAIL_OUT). Bright at the
blade and along the rim the tip draws, thinning from the inside and fading along the tail; in the gold of the slash's
sparks (GoldFlame dust), every pixel a gilt step, drawn added in game (so a darker step is a fainter one).

The sabre's tip (Content/Research/Weapons/BanditsDream.png, 2x): 73.4 px from the grip (8, 17), 13 degrees above the
grip's line, which BanditsSlash.TipTilt turns onto the cutting line; the blade starts about 26 px out, under the barrel.

Output (2x): Content/Research/Weapons/BanditsSlashTrail.png, TRAIL_FRAMES crescents, 2 px under each. The game's
constants (BanditsSlash.TrailW/H/PivotX/PivotY) are printed.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export, vertical  # noqa: E402

OUT = "Content/Research/Weapons/"
G = RAMP["gilt"]

TRAIL_FRAMES = 8
TRAIL_STEP = 12                    # degrees: frame k spans (k + 1) * TRAIL_STEP (BanditsSlash.TrailStep)
TRAIL_PAD = 2
TRAIL_IN = 13.0                    # 1x: where the sabre's blade starts
TRAIL_OUT = 37.0                   # 1x: the tip's track (73.4 px at 2x)
BAND_IN = 25.0                     # 1x: the band's inside at the blade (its outer part, the sabre's curve to the tip)
PHANTOM = [G[5], G[6], G[7], G[8]]          # dark to bright: the gold of the slash's sparks (the ramp's bright half: added, a
                                            # darker step reads brown, not gold)
RIM = G[9]


def trail_geometry():
    """(width, height, pivot x, pivot y) of a crescent frame, in 1x pixels: the longest tail reaches back past the pivot."""
    span = math.radians(TRAIL_FRAMES * TRAIL_STEP)
    left = int(math.ceil(max(0.0, -TRAIL_OUT * math.cos(span)))) + TRAIL_PAD
    w = left + int(math.ceil(TRAIL_OUT)) + TRAIL_PAD
    top = int(math.ceil(TRAIL_OUT)) + TRAIL_PAD
    h = top + TRAIL_PAD
    return w, h, left, top


def crescent(k):
    """Frame k: the crescent spanning (k + 1) * TRAIL_STEP degrees behind a blade lying along +x from the pivot (a
    clockwise sweep on screen leaves it counter-clockwise behind the blade). Only the blade's outer part leaves light
    (the tip moves fastest): a band from BAND_IN to the tip's track at the blade, narrowing to the rim along the tail."""
    w, h, px0, py0 = trail_geometry()
    span = math.radians((k + 1) * TRAIL_STEP)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = img.load()
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - px0, y + 0.5 - py0
            r = math.hypot(dx, dy)
            ang = math.atan2(-dy, dx)                    # counter-clockwise from the blade (screen y is down)
            if ang < -0.02 or ang > span or r > TRAIL_OUT:
                continue
            u = max(0.0, ang) / span                     # 0 at the blade, 1 at the tail's end
            inner = BAND_IN + (TRAIL_OUT - BAND_IN) * 0.86 * u ** 0.8
            if r < inner:
                continue
            depth = (r - inner) / max(1.0, TRAIL_OUT - inner)      # 0 on the band's inside, 1 on the rim
            level = (1.0 - u) ** 1.15 * (0.2 + 0.8 * depth ** 1.4)
            if r > TRAIL_OUT - 1.3:                      # the rim the tip draws: a bright line, fading along the tail
                if u < 0.25:
                    p[x, y] = RIM + (255,)
                    continue
                level = max(level, 1.0 - u * 0.85)
            if ang * r < 1.2 and u < 0.2:                # the blade's own edge
                level = max(level, 0.5 * depth + 0.45)
            n = len(PHANTOM)
            idx = int(level * n + 0.1)
            if idx <= 0:
                continue
            p[x, y] = PHANTOM[min(n, idx) - 1] + (255,)
    return img


def export_all():
    export(vertical([crescent(k) for k in range(TRAIL_FRAMES)]), OUT + "BanditsSlashTrail.png")
    w, h, tx, ty = trail_geometry()
    print("trail: frame %dx%d 1x = TrailW %d, TrailH %d (game px); pivot (%d, %d) 1x = TrailPivotX %d, TrailPivotY %d"
          % (w, h, 2 * w, 2 * h, tx, ty, 2 * tx, 2 * ty))


def preview(path):
    """The crescents over a dark backdrop, and three moments of a clockwise slash: the weapon turned as BanditsSlash
    draws it (grip at the hand, TipTilt) over its crescent, added; 3x."""
    weapon = Image.open(OUT + "BanditsDream.png").convert("RGBA")
    w, h, tx, ty = trail_geometry()
    frames = [crescent(k).resize((w * 2, h * 2), Image.NEAREST) for k in range(TRAIL_FRAMES)]
    W, H = 900, 420
    sheet = Image.new("RGBA", (W, H), (24, 26, 32, 255))
    for k, fr in enumerate(frames[::2]):
        sheet.alpha_composite(fr, (10 + k * 120, 10))
    for n, (angle, k) in enumerate(((-1.1, 2), (-0.2, 6), (0.7, 4))):
        cx, cy = 140 + n * 280, 300
        # the crescent's pivot and the weapon's grip both put at the hand (cx, cy), then turned about it
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        big = Image.new("RGBA", (w * 6, h * 6), (0, 0, 0, 0))
        big.paste(frames[k], (w * 3 - tx * 2, h * 3 - ty * 2))
        big = big.rotate(-math.degrees(angle), resample=Image.NEAREST, center=(w * 3, h * 3))
        layer.alpha_composite(big, (cx - w * 3, cy - h * 3))
        bp, lp = sheet.load(), layer.load()
        for y in range(H):
            for x in range(W):
                r, g, b, a = lp[x, y]
                if a:
                    q = bp[x, y]
                    bp[x, y] = (min(255, q[0] + int(r * 0.6)), min(255, q[1] + int(g * 0.6)), min(255, q[2] + int(b * 0.6)), 255)
        wp = Image.new("RGBA", (weapon.width * 4, weapon.height * 4), (0, 0, 0, 0))
        wp.paste(weapon, (weapon.width * 2 - 8, weapon.height * 2 - 17))
        wp = wp.rotate(-math.degrees(angle + 0.22), resample=Image.NEAREST, center=(weapon.width * 2, weapon.height * 2))
        sheet.alpha_composite(wp, (cx - weapon.width * 2, cy - weapon.height * 2))
    sheet.resize((W * 2, H * 2), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
