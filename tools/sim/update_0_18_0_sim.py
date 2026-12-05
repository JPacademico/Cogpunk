"""D5 proofs for the 0.18.0 batch (2026-12-04), from the real sprites and the constants parsed out of the C# files. Pure PIL.
Run from the repo root:

    python -P tools/sim/update_0_18_0_sim.py [--only kick,shield,marker,aura,coghaven,research] [--vanilla FOLDER]

FOLDER holds decompressed vanilla textures (*.bin, the format tools/sim/elite_powers.py reads: Tiles_518, Tiles_61, Tiles_74,
Tiles_60, Liquid_3, Item_182, Item_256, Item_29); nothing in the repo holds them. Without it the pond and the research icons use
flat stand-ins.

Writes to docs/media/:
    2026-12-04_weapon-scrap-launcher-run.gif   the ball's kick on a runner with boots (6 px/tick): running at the aim it throws
              them back (as before); running away from it, 0.17.1 cut the run to the kick's 3.2 (vanilla then rebuilds the boots'
              speed at runAcceleration x 0.2 a tick, decompiled Player.HorizontalMovement) and 0.18.0 keeps it.
    2026-12-04_secrets-stone-bubble-shield.gif  a Fundamental Stone's shield: BEFORE the lattice dome (git HEAD's sprite, added
              at 55%), AFTER the bubble (BubbleShield.fx re-evaluated: what's behind shimmering, the world round it mirrored
              through its centre, the film's rim and the light's highlights) and its fallback sprite (Retro lighting).
    2026-12-04_secrets-wanted-marker.gif  a poster under a low ceiling: BEFORE the brass marker drawn with the non-solid tiles
              (the ceiling hides it as it bobs), AFTER the oxidised copper one drawn after the solid tiles.
    2026-12-04_enemies-elite-aura.gif   a Guard aura: BEFORE the dashed ring sprite scaled to 20 tiles, AFTER EliteAura.fx
              re-evaluated (the rim and its sweeping arcs, the inner glow, the faint field and its pulses).
    2026-12-04_coghaven-gate-pagoda-pond.png  the gate and the pagoda's top from the blueprints (git HEAD's and the new ones),
              and the koi pond before and after (jungle water, a jungle grass floor, jungle plants and lily pads).
    2026-12-04_research-glaive-chain.png  the Artifacts tab with the Jade Cursed Glaives picked: its record and its chain.

A simulation: no lighting, stand-in worlds, no netcode; shaders re-evaluated in Python.
"""
import argparse
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_16_0_sim as U  # noqa: E402  (the 0.16 sim's readers and drawing helpers)

OUT = "docs/media/"
TPF = 3
VANILLA = None


def git_source(path):
    return subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, check=True).stdout.decode("utf-8")


def vanilla(name):
    """A decompressed vanilla texture (see the module doc), or None."""
    if not VANILLA:
        return None
    path = os.path.join(VANILLA, name + ".bin")
    if not os.path.exists(path):
        return None
    import struct
    from io import BytesIO
    reader = BytesIO(open(path, "rb").read())

    def seven():
        value = 0
        for shift in range(0, 35, 7):
            byte = reader.read(1)[0]
            value |= (byte & 127) << shift
            if not (byte & 128):
                return value
        raise ValueError("bad texture header")

    for _ in range(seven()):
        reader.read(seven() + 4)
    assert seven() == 0 and seven() == 1
    surface, width, height, levels, size = struct.unpack("<5I", reader.read(20))
    return Image.frombytes("RGBa", (width, height), reader.read(size)).convert("RGBA")


def add(img, x, y, rgb, a):
    """Additive light onto one pixel."""
    px = img.load()
    if 0 <= x < img.width and 0 <= y < img.height:
        c = px[x, y]
        px[x, y] = tuple(min(255, int(c[k] + rgb[k] * a)) for k in range(3)) + (255,)


# ---------------------------------------------------------------------------------------------------------------------
# The Scrap Launcher's kick on a runner
# ---------------------------------------------------------------------------------------------------------------------
def scene_kick(font, small):
    kick = U.consts("Content/Bosses/TrashTr0m/Weapons/ScrapLauncher.cs")["BallKickback"]
    launcher = U.load("Content/Bosses/TrashTr0m/Weapons/ScrapLauncher.png")
    run, walk, slow, acc = 6.0, 3.0, 0.2, 0.08               # boots' top speed, maxRunSpeed, runSlowdown, runAcceleration
    lanes = [("running AT the aim: thrown back (as before)", 1.0, "new"),
             ("running AWAY, BEFORE (0.17.1): the run cut to %.1f" % kick, -1.0, "old"),
             ("running AWAY, AFTER (0.18.0): the run kept", -1.0, "new")]
    W, LH = 460, 92
    state = [{"v": run * d, "x": 0.0} for _, d, _ in lanes]
    frames = []
    for tick in range(150):
        for (label, d, mode), st in zip(lanes, state):
            if tick == 40:                                       # the ball, fired to the right
                away = -1.0
                if mode == "new" and st["v"] * away > 0:
                    st["v"] = away * max(abs(st["v"]), kick)
                else:
                    st["v"] = away * kick
            else:                                                # vanilla's HorizontalMovement, holding the run's way
                v = st["v"] * d                                  # speed along the held direction
                if v < -slow:
                    v += slow
                if v < walk:
                    v += acc
                elif v < run:
                    v += acc * 0.2
                st["v"] = min(v, run) * d
            st["x"] += st["v"]
        if tick % TPF:
            continue
        img = Image.new("RGBA", (W, LH * 3), (96, 140, 190, 255))
        d = ImageDraw.Draw(img)
        for k, ((label, dd, mode), st) in enumerate(zip(lanes, state)):
            top, floor = k * LH, k * LH + LH - 14
            d.rectangle([0, floor, W, top + LH - 1], fill=(120, 84, 52, 255))
            d.rectangle([0, floor, W, floor + 3], fill=(84, 150, 60, 255))
            off = -int(st["x"]) % 32
            for x in range(off - 32, W + 32, 32):                # the ground scrolls by the runner's speed
                d.line([x, floor + 6, x, floor + 12], fill=(70, 50, 32, 255))
            facing = True                                        # aiming right
            U.put_player(img, W // 2, floor, facing)
            U.blit(img, launcher, W // 2 - 4, floor - 34)
            U.text(img, (8, top + 6), label, small, (255, 214, 92) if mode == "old" else (238, 241, 243))
            U.text(img, (8, top + 22), "speed %4.1f px/tick %s" % (abs(st["v"]), "(right)" if st["v"] > 0 else "(left)"), small, (190, 200, 214))
            if 40 <= tick < 52:
                U.text(img, (W // 2 + 30, floor - 54), "BALL!", small, (255, 150, 90))
        frames.append(img)
    U.save_gif(frames, OUT + "2026-12-04_weapon-scrap-launcher-run.gif", ms=50, scale=1)


# ---------------------------------------------------------------------------------------------------------------------
# The Fundamental Stones' bubble
# ---------------------------------------------------------------------------------------------------------------------
def stone_scene():
    W, H, floor = 300, 200, 176
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(18 + 10 * t), int(30 + 14 * t), int(38 + 16 * t), 255))
    bricks = U.load("Content/Secrets/Ruins/Tiles/FundamentalBrickTile.png")
    top_frame = bricks.crop((18, 0, 34, 16))
    inner = bricks.crop((18, 18, 34, 34))
    for x in range(0, W, 16):
        img.alpha_composite(top_frame, (x, floor))
        img.alpha_composite(inner, (x, floor + 16))
    for cx in (24, 264):                                          # two ruined columns either side
        for y in range(floor - 112, floor, 16):
            img.alpha_composite(inner, (cx, y))
    stone = U.load("Content/Secrets/FundamentalStoneTile.png")
    sx, sy = W // 2 - 32, floor - 96
    for ty in range(6):
        for tx in range(4):
            img.alpha_composite(stone.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + 16)), (sx + tx * 16, sy + ty * 16))
    U.put_player(img, 70, floor, True)
    d.ellipse([200, 40, 216, 56], fill=(255, 196, 120, 255))      # a lamp's glow to see mirrored
    return img, (W // 2, floor), (sx, sy)


def bubble(base, centre_x, floor, time, strength, rx=66.0, ry=74.0, sink=0.84):
    """BubbleShield.fx per 2 px cell."""
    film, film2 = (198 / 255, 189 / 255, 1.0), (0.55, 0.9, 1.0)
    cx, cy = centre_x, floor - sink * ry
    W, H = base.size
    sp = base.load()
    img = base.copy()
    dp = img.load()

    def at(x, y):
        return sp[max(0, min(W - 1, int(x))), max(0, min(H - 1, int(y)))]

    for gy in range(int(cy - ry) // 2 * 2, int(floor) + 2, 2):
        for gx in range(int(cx - rx) // 2 * 2, int(cx + rx) + 2, 2):
            wx, wy = gx + 1.0, gy + 1.0
            if wy > cy + sink * ry:
                continue
            qx, qy = (wx - cx) / rx, (wy - cy) / ry
            r2 = qx * qx + qy * qy
            if r2 >= 1:
                continue
            r = math.sqrt(r2)
            nz = math.sqrt(1 - r2)
            fres = (1 - nz) ** 2
            wob = math.sin(wy * 0.21 + time * 1.7) * math.sin(wx * 0.13 - time * 1.1)
            bx = math.floor((wx + wob * (0.5 + 2 * fres)) / 2) * 2 + 1
            by = math.floor((wy - wob * (0.5 + 2 * fres)) / 2) * 2 + 1
            col = [c / 255 for c in at(bx, by)[:3]]
            mx = math.floor((cx - qx * rx * (1.25 + fres)) / 2) * 2 + 1
            my = math.floor((cy - qy * ry * (1.25 + fres)) / 2) * 2 + 1
            refl = at(mx, my)
            refl = (refl[0] / 255 * 0.86, refl[1] / 255 * 0.9, refl[2] / 255)
            a = strength * (0.10 + 0.32 * fres)
            col = [col[k] + (refl[k] - col[k]) * a for k in range(3)]
            col = [col[k] + film[k] * 0.05 * strength for k in range(3)]
            rim = math.floor(max(0.0, min(1.0, (r - 0.82) / 0.18)) * 4 + 0.5) / 4
            ang = math.atan2(qy, qx)
            hue = 0.5 + 0.5 * math.sin(ang * 2 + time * 0.6 + r * 5)
            fc = [film[k] + (film2[k] - film[k]) * hue * 0.6 for k in range(3)]
            col = [col[k] + fc[k] * rim * 0.55 * strength for k in range(3)]
            spec = 0.0
            if 0.68 < r < 0.79 and -2.79 < ang < -1.88:
                spec = 0.55
            if math.hypot(qx + 0.34, qy + 0.38) < 0.06:
                spec = 0.8
            if math.hypot(qx - 0.44, qy - 0.36) < 0.07:
                spec = max(spec, 0.25)
            col = [min(1.0, c + spec * strength) for c in col]
            out = tuple(int(c * 255) for c in col) + (255,)
            for X, Y in ((gx, gy), (gx + 1, gy), (gx, gy + 1), (gx + 1, gy + 1)):
                if 0 <= X < W and 0 <= Y < H:
                    dp[X, Y] = out
    return img


def added(img, sprite, x, y, alpha):
    """A sprite added onto img (alpha 0 colour, as the game draws the shield)."""
    sp = sprite.load()
    for yy in range(sprite.height):
        for xx in range(sprite.width):
            c = sp[xx, yy]
            if c[3]:
                add(img, x + xx, y + yy, c, alpha)


def scene_shield(font, small):
    k = U.consts("Content/Secrets/FundamentalStoneTile.cs")
    kf = U.consts("Content/Secrets/FundamentalShieldFilter.cs")
    base, (mid, floor), (sx, sy) = stone_scene()
    import io
    old_sheet = Image.open(io.BytesIO(subprocess.run(["git", "show", "HEAD:Content/Secrets/FundamentalShield.png"], capture_output=True,
                                                     check=True).stdout)).convert("RGBA")
    old_w, old_h, old_x, old_y = 104, 128, 20, 32                 # git HEAD's ShieldW, ShieldH, ShieldStoneX, ShieldStoneY
    new_sheet = U.load("Content/Secrets/FundamentalShield.png")
    nw, nh = int(k["ShieldW"]), int(k["ShieldH"])
    frames = []
    tick = 0
    for phase in ("before", "after", "fallback"):
        for n in range(24 if phase != "before" else 16):
            time = tick / 60.0
            pulse = 0.8 + 0.2 * math.sin(time * 2.4)
            if phase == "before":
                img = base.copy()
                f = (tick // 6) % 6
                added(img, old_sheet.crop((0, f * (old_h + 2), old_w, f * (old_h + 2) + old_h)), sx - old_x, sy - old_y, 0.55 * pulse)
                label, colour = "BEFORE: the lattice dome", (255, 214, 92)
            elif phase == "after":
                img = bubble(base, mid, floor, time, 0.85 + 0.15 * math.sin(time * 2.4), kf["RadiusX"], kf["RadiusY"], kf["Sink"])
                label, colour = "AFTER: a lit bubble, mirroring the world round it", (150, 236, 160)
            else:
                img = base.copy()
                f = (tick // 6) % 6
                added(img, new_sheet.crop((0, f * (nh + 2), nw, f * (nh + 2) + nh)), sx - int(k["ShieldStoneX"]), sy - int(k["ShieldStoneY"]),
                      0.55 * pulse)
                label, colour = "AFTER, Retro lighting: its sprite", (150, 236, 160)
            U.text(img, (6, 4), "FUNDAMENTAL STONE SHIELD", small, (238, 241, 243))
            U.text(img, (6, 18), label, small, colour)
            frames.append(img)
            tick += TPF
    U.save_gif(frames, OUT + "2026-12-04_secrets-stone-bubble-shield.gif", ms=50, scale=2)


# ---------------------------------------------------------------------------------------------------------------------
# The wanted poster's marker under a low ceiling
# ---------------------------------------------------------------------------------------------------------------------
def scene_marker(font, small):
    k = U.consts("Content/Secrets/Wanted/WantedPosterTile.cs")
    import io
    old_sheet = Image.open(io.BytesIO(subprocess.run(["git", "show", "HEAD:Content/Secrets/Wanted/QuestMarker.png"], capture_output=True,
                                                     check=True).stdout)).convert("RGBA")
    new_sheet = U.load("Content/Secrets/Wanted/QuestMarker.png")
    poster = U.load("Content/Secrets/Wanted/WantedPosterTile.png")
    W, H = 120, 96
    frames = []
    for tick in range(0, 192, TPF):
        row = []
        for phase in ("before", "after"):
            img = Image.new("RGBA", (W, H), (110, 76, 46, 255))   # a wooden wall
            d = ImageDraw.Draw(img)
            for x in range(0, W, 16):
                d.line([x, 0, x, H], fill=(92, 62, 38, 255))
            ceiling = 22
            px, py = W // 2 - 16, 50                              # the poster's top-left
            for ty in range(2):
                for tx in range(2):
                    img.alpha_composite(poster.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + 16)), (px + tx * 16, py + ty * 16))
            if phase == "before":
                mw, mh, frames_n, sheet = 20, 34, 4, old_sheet
            else:
                mw, mh, frames_n, sheet = int(k["MarkerW"]), int(k["MarkerH"]), int(k["MarkerFrames"]), new_sheet
            f = (tick // int(k["MarkerFrameTicks"])) % (frames_n * 3)
            f = f if f < frames_n else 0
            wave = math.sin(tick * math.tau / k["BobTicks"])
            bob = round(wave * k["BobPixels"] * 0.5) * 2
            mx, my = px + 16 - mw // 2, py - int(k["MarkerGap"]) - mh + bob
            marker = sheet.crop((0, f * (mh + 2), mw, f * (mh + 2) + mh))

            def ceiling_blocks():
                d2 = ImageDraw.Draw(img)
                d2.rectangle([0, 0, W, ceiling], fill=(150, 104, 62, 255))
                for x in range(0, W, 16):
                    d2.rectangle([x, ceiling - 2, x + 15, ceiling], fill=(96, 62, 36, 255))
                    d2.line([x, 0, x, ceiling], fill=(120, 82, 48, 255))

            if phase == "before":                                 # drawn with the non-solid tiles: the blocks come after it
                img.alpha_composite(marker, (mx, my))
                ceiling_blocks()
            else:                                                 # drawn after the solid tiles
                ceiling_blocks()
                img.alpha_composite(marker, (mx, my))
            U.text(img, (4, H - 15), "BEFORE" if phase == "before" else "AFTER", small, (255, 214, 92) if phase == "before" else (150, 236, 160))
            row.append(img)
        canvas = Image.new("RGBA", (W * 2 + 6, H), (20, 20, 26, 255))
        canvas.alpha_composite(row[0], (0, 0))
        canvas.alpha_composite(row[1], (W + 6, 0))
        frames.append(canvas)
    U.save_gif(frames, OUT + "2026-12-04_secrets-wanted-marker.gif", ms=50, scale=3)


# ---------------------------------------------------------------------------------------------------------------------
# The elites' aura
# ---------------------------------------------------------------------------------------------------------------------
def aura_layer(img, cx, cy, radius, colour, time, seed, strength=1.0, calm=False):
    """EliteAura.fx per 2 px cell, added."""
    W, H = img.size
    px = img.load()
    r_out = radius + 1.5
    for gy in range(max(0, int(cy - r_out)) // 2 * 2, min(H, int(cy + r_out) + 2), 2):
        for gx in range(max(0, int(cx - r_out)) // 2 * 2, min(W, int(cx + r_out) + 2), 2):
            x, y = gx + 1.0 - cx, gy + 1.0 - cy
            r = math.hypot(x, y)
            if r > r_out:
                continue
            t = r / radius
            ang = math.atan2(y, x)
            sweep = 0.0 if calm else max(0.0, math.cos(2 * (ang - time * 0.35 - seed))) ** 6
            rim = abs(r - radius)
            if rim < 1.5:
                glow = 0.32 + 0.38 * sweep
            elif r > radius - 10:
                dd = radius - r
                glow = (0.14 if dd < 4 else 0.08 if dd < 7 else 0.04) * (1 + 0.8 * sweep)
            elif t > 0.22:
                glow = 0.022 * min(1.0, (t - 0.22) / 0.2)
                wave = (t - time * 0.22 + seed * 0.1) % 1.0
                if not calm and wave < 0.025:
                    glow += 0.05 * t
            else:
                continue
            glow = math.floor(glow * 64 + 0.5) / 64 * strength
            if glow <= 0:
                continue
            for X, Y in ((gx, gy), (gx + 1, gy), (gx, gy + 1), (gx + 1, gy + 1)):
                if 0 <= X < W and 0 <= Y < H:
                    c = px[X, Y]
                    px[X, Y] = tuple(min(255, int(c[k] + colour[k] * glow)) for k in range(3)) + (255,)


def scene_aura(font, small):
    radius = U.consts("Content/Elites/EliteEffects.cs")["AuraRadius"]
    gold = (223, 185, 78)
    bandit = U.load("Content/OldBrassTown/NPCs/BrassBandit.png")
    px_ = bandit.load()
    rows = [y for y in range(bandit.height) if any(px_[x, y][3] for x in range(bandit.width))]
    top = rows[0]
    end = top
    while end + 1 < bandit.height and any(px_[x, end + 1][3] for x in range(bandit.width)):
        end += 1
    bandit = bandit.crop((0, top, bandit.width, end + 1)).transpose(Image.FLIP_LEFT_RIGHT)
    crown = U.load("Content/Elites/EliteCrowns.png").crop((0, 40, 26, 60))
    ring = U.load("Content/Elites/EliteRings.png").crop((128, 0, 256, 128))   # the dashed ring
    scale = radius / 60.0
    big = ring.resize((round(128 * scale), round(128 * scale)), Image.NEAREST)
    W, H, ground = 700, 400, 380
    base = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(40 + 30 * t), int(48 + 30 * t), int(80 + 20 * t), 255))
    d.rectangle([0, ground, W, H], fill=(196, 160, 98, 255))
    cx, cy = W // 2, ground - bandit.height // 2
    frames = []
    for n, phase in enumerate(["before"] * 8 + ["after"] * 28):
        time = n * TPF / 60.0 * 2.0
        img = base.copy()
        if phase == "before":
            added(img, big, cx - big.width // 2, cy - big.height // 2, 0.24 * 1.0) if False else None
            bp = big.load()
            for yy in range(big.height):
                for xx in range(big.width):
                    c = bp[xx, yy]
                    if c[3]:
                        add(img, cx - big.width // 2 + xx, cy - big.height // 2 + yy, gold, 0.24 * c[0] / 255)
        else:
            aura_layer(img, cx, cy, radius, gold, time, 0.7)
        U.blit(img, bandit, cx - bandit.width // 2, ground - bandit.height)
        U.blit(img, crown, cx - 13, ground - bandit.height - 12 - 20)
        U.text(img, (8, 6), "ELITE GUARD AURA (20 tiles)", small, (238, 241, 243))
        U.text(img, (8, 22), "BEFORE: a dashed ring sprite scaled 5x" if phase == "before" else
               "AFTER: a thin rim, two arcs sweeping round it, a faint field, pulses running out", small,
               (255, 214, 92) if phase == "before" else (150, 236, 160))
        frames.append(img)
    U.save_gif(frames, OUT + "2026-12-04_enemies-elite-aura.gif", ms=60, scale=1)


# ---------------------------------------------------------------------------------------------------------------------
# Coghaven: the gate, the pagoda's top, the pond
# ---------------------------------------------------------------------------------------------------------------------
def blueprint_rows(src, name):
    import ast
    m = re.search(r"public static readonly string\[\] " + name + r" = \{(.*?)\};", src, re.S)
    return [ast.literal_eval(lit) for lit in re.findall(r'"(?:[^"\\]|\\.)*"', m.group(1))]


def draw_rows(rows, scale=6):
    sys.path.insert(0, os.path.join("art", "coghaven"))
    import make_coghaven_blueprints as bp
    w, h = len(rows[0]), len(rows)
    img = Image.new("RGBA", (w * scale, h * scale), (150, 190, 230, 255))
    d = ImageDraw.Draw(img)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == " ":
                continue
            X, Y, S = x * scale, y * scale, scale
            col = bp.KEY.get(ch, (255, 255, 255))
            if ch in "/(":
                d.polygon([(X, Y + S), (X + S, Y), (X + S, Y + S)], fill=col)
            elif ch in "\\)":
                d.polygon([(X, Y), (X + S, Y + S), (X, Y + S)], fill=col)
            elif ch == "-":
                d.rectangle([X, Y + S // 2, X + S - 1, Y + S - 1], fill=col)
            elif ch in "=+%$":
                d.rectangle([X, Y, X + S - 1, Y + 1], fill=col)
            elif ch == "Z":                                       # the 6x6 cog, drawn whole from its top-left
                d.ellipse([X, Y, X + 6 * S - 1, Y + 6 * S - 1], outline=(196, 150, 60), width=2)
                d.ellipse([X + 2 * S, Y + 2 * S, X + 4 * S - 1, Y + 4 * S - 1], fill=(96, 214, 150))
            elif ch in bp.KEY:
                d.rectangle([X, Y, X + S - 1, Y + S - 1], fill=col)
    # the centre line
    mid = w * scale / 2
    for y in range(0, h * scale, 6):
        d.line([mid, y, mid, y + 2], fill=(255, 60, 60, 255))
    return img


def pond_panel(after, scale=2):
    """The koi pond, 14 wide x 6 deep, with a tile of garden either side."""
    flag = U.load("Content/Coghaven/Tiles/PalaceFlagstoneTile.png")
    top_f, inner_f = flag.crop((18, 0, 34, 16)), flag.crop((18, 18, 34, 34))
    cols, rows = 18, 8                                            # 2 garden + 14 pond + 2 garden; 1 row of air, 6 of water, 1 floor
    W, H = cols * 16, (rows + 1) * 16
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(110 + 50 * t), int(160 + 40 * t), int(230 + 10 * t), 255))
    surface = 16                                                  # the water's top row (y px)
    for c in range(cols):
        pond = 2 <= c <= 15
        x = c * 16
        if not pond:
            img.alpha_composite(top_f, (x, surface))
            for r in range(1, rows):
                img.alpha_composite(inner_f, (x, surface + r * 16))
    for c in (1, 16):                                             # the lining's walls (already garden: inner)
        pass
    jungle_water = (40, 128, 96) if after else (40, 92, 204)
    if after:
        tex = vanilla("Liquid_3")
        if tex is not None:                                       # the jungle water's own colour, averaged
            px = tex.load()
            cs = [px[x, y] for x in range(tex.width) for y in range(tex.height) if px[x, y][3] > 200]
            if cs:
                jungle_water = tuple(sum(c[k] for c in cs) // len(cs) for k in range(3))
    floor_y = surface + 6 * 16
    rnd = random.Random(4)
    grass = vanilla("Tiles_60")
    for c in range(2, 16):
        x = c * 16
        if after and grass is not None:
            img.alpha_composite(grass.crop((18, 0, 34, 16)), (x, floor_y))
        elif after:
            d.rectangle([x, floor_y, x + 15, floor_y + 15], fill=(60, 150, 60, 255))
        else:
            img.alpha_composite(top_f, (x, floor_y))
        img.alpha_composite(inner_f, (x, floor_y + 16))
    plants, tall, pads = vanilla("Tiles_61"), vanilla("Tiles_74"), vanilla("Tiles_518")
    if after:
        for c in range(2, 16):                                    # CoghavenPond.Decorate's odds, a fixed seed
            x = c * 16
            if rnd.random() < 0.5:
                if rnd.random() < 1 / 3 and tall is not None:
                    f = rnd.randrange(tall.width // 18)
                    img.alpha_composite(tall.crop((f * 18, 0, f * 18 + 16, 34)), (x, floor_y - 32))
                elif plants is not None:
                    f = rnd.randrange(plants.width // 18)
                    img.alpha_composite(plants.crop((f * 18, 0, f * 18 + 16, 22)), (x, floor_y - 20))
    water = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wd = ImageDraw.Draw(water)
    wd.rectangle([32, surface + 3, 16 * 16 - 1, floor_y - 1], fill=jungle_water + (150,))
    wd.rectangle([32, surface + 3, 16 * 16 - 1, surface + 4], fill=tuple(min(255, v + 60) for v in jungle_water) + (200,))
    img.alpha_composite(water)
    if after and pads is not None:
        placed = []
        for c in range(2, 16):
            if rnd.random() < 0.5 and sum(1 for p in placed if abs(p - c) <= 5) <= 3:
                f = rnd.randrange(3) if rnd.random() < 0.5 else 3 + rnd.randrange(12)
                img.alpha_composite(pads.crop((f * 18, 36, f * 18 + 16, 52)), (c * 16, surface - 13))
                placed.append(c)
    return img.resize((W * scale, H * scale), Image.NEAREST)


def scene_coghaven(font, small):
    old = git_source("Content/Coghaven/Generation/CoghavenBlueprints.cs")
    new = U.source("Content/Coghaven/Generation/CoghavenBlueprints.cs")
    gate_old, gate_new = draw_rows(blueprint_rows(old, "Gate")), draw_rows(blueprint_rows(new, "Gate"))
    top_old = draw_rows(blueprint_rows(old, "Pagoda5")[:20])
    top_new = draw_rows(blueprint_rows(new, "Pagoda5")[:20])
    pond_old, pond_new = pond_panel(False), pond_panel(True)
    pad = 16
    W = max(gate_old.width * 2, top_old.width * 2, pond_old.width * 2) + pad * 3
    H = 40 + gate_old.height + 40 + top_old.height + 40 + pond_old.height + pad
    img = Image.new("RGBA", (W, H), (24, 26, 34, 255))
    y = 8
    sections = (("The gate: the sloped plinths under its pillars (the bumps) are gone", gate_old, gate_new),
                ("The pagoda's top: even-width, the mast and the cog on its middle (red line)", top_old, top_new),
                ("The koi pond: jungle water, a jungle grass floor, jungle plants and lily pads", pond_old, pond_new))
    for title, a, b in sections:
        U.text(img, (pad, y), title, font, (238, 241, 243))
        U.text(img, (pad, y + 18), "BEFORE", small, (255, 214, 92))
        U.text(img, (pad * 2 + a.width, y + 18), "AFTER (0.18.0)", small, (150, 236, 160))
        img.alpha_composite(a, (pad, y + 34))
        img.alpha_composite(b, (pad * 2 + a.width, y + 34))
        y += 34 + a.height + 12
    img.save(OUT + "2026-12-04_coghaven-gate-pagoda-pond.png")
    print("wrote", OUT + "2026-12-04_coghaven-gate-pagoda-pond.png", img.size)


# ---------------------------------------------------------------------------------------------------------------------
# The research window's Artifacts tab
# ---------------------------------------------------------------------------------------------------------------------
def scene_research(font, small):
    frames = U.load("Content/Research/UI/ResearchNode.png")
    node = [frames.crop((0, s * 58, 56, s * 58 + 56)) for s in range(3)]   # locked, available, researched
    glaives = U.load("Content/Bosses/Jadey/Weapons/JadeCursedGlaives.png")
    star = U.load("Content/OldBrassTown/Accessories/StarOfHonor.png")
    icons = {"Lapidate": vanilla("Item_182"), "ThrowProficiency": vanilla("Item_256"), "JadeTreatment": vanilla("Item_29")}
    W, H = 640, 560
    img = Image.new("RGBA", (W, H), (12, 12, 20, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([10, 10, W - 10, H - 10], fill=(24, 20, 40, 255), outline=(201, 160, 64, 255), width=3)
    U.text(img, (W // 2 - 70, 18), "Ancient Research", font, (223, 185, 78))
    tabs = ("Ancient Research", "Mechanist", "Secrets", "Artifacts")
    x = 22
    for name in tabs:
        tw = 10 + int(d.textlength(name, font=small))
        sel = name == "Artifacts"
        d.rectangle([x, 44, x + tw, 60], fill=(48, 40, 64, 255), outline=(223, 185, 78, 255) if sel else (90, 84, 110, 255))
        U.text(img, (x + 5, 46), name, small, (223, 185, 78) if sel else (190, 190, 200))
        x += tw + 6
    field = (20, 66, W - 20 - 88, H - 20)
    rnd = random.Random(3)
    for _ in range(90):
        sx, sy = rnd.randrange(field[0], field[2]), rnd.randrange(field[1], field[3])
        d.point((sx, sy), fill=(200, 200, 230, 255))
    # the selector panel: the artifacts in the inventory
    px0 = W - 20 - 88
    d.rectangle([px0, field[1], W - 20, field[3]], fill=(21, 34, 30, 255))
    d.line([px0, field[1], px0, field[3]], fill=(62, 97, 79, 255), width=2)
    for k, (icon, picked) in enumerate(((glaives, True), (star, False))):
        y0 = field[1] + 10 + k * 62
        d.rectangle([px0 + 17, y0, px0 + 17 + 54, y0 + 54], fill=(126, 230, 160, 255) if picked else (62, 97, 79, 255))
        d.rectangle([px0 + 19, y0 + 2, px0 + 17 + 52, y0 + 52], fill=(15, 25, 22, 255))
        ic = icon.copy()
        ic.thumbnail((32, 32), Image.NEAREST)
        img.alpha_composite(ic, (px0 + 17 + 27 - ic.width // 2, y0 + 27 - ic.height // 2))
    # the tree: the record at the bottom, the chain above (ResearchUIState: SpacingY 116, BottomMargin 64; rows go up)
    cx = (field[0] + field[2]) // 2
    origin = field[3] - 64
    chain = [("JadeCursedGlaives record", 2, glaives), ("Lapidate", 2, icons["Lapidate"]),
             ("ThrowProficiency", 1, icons["ThrowProficiency"]), ("JadeTreatment", 0, icons["JadeTreatment"])]
    step = 108
    centres = []
    for row, (name, state, icon) in enumerate(chain):
        y = origin - row * step
        centres.append((cx, y))
    for a, b in zip(centres, centres[1:]):                        # the links, a hand-drawn look: a dark under-stroke, then the ink
        d.line([a[0], a[1] - 30, b[0], b[1] + 30], fill=(21, 22, 28, 255), width=5)
        d.line([a[0], a[1] - 30, b[0], b[1] + 30], fill=(223, 185, 78, 255) if b != centres[-1] else (127, 135, 148, 255), width=2)
        d.line([b[0], b[1] + 30, b[0] - 6, b[1] + 40], fill=(223, 185, 78, 255), width=2)
        d.line([b[0], b[1] + 30, b[0] + 6, b[1] + 40], fill=(223, 185, 78, 255), width=2)
    names = {"JadeCursedGlaives record": "Jade Cursed Glaives", "Lapidate": "Lapidate (1 knowledge point)",
             "ThrowProficiency": "Throw Proficiency (a Ninja armor set)", "JadeTreatment": "Jade Treatment (1 knowledge point)"}
    for (name, state, icon), (x0, y0) in zip(chain, centres):
        img.alpha_composite(node[state], (x0 - 28, y0 - 28))
        if icon is not None:
            ic = icon.copy()
            ic.thumbnail((32, 32), Image.NEAREST)
            img.alpha_composite(ic, (x0 - ic.width // 2, y0 - ic.height // 2))
        U.text(img, (x0 + 36, y0 - 8), names[name], small, (238, 241, 243))
    # a tooltip over Throw Proficiency
    tx, ty = field[0] + 8, centres[2][1] + 34
    lines = ["Throw Proficiency", "The thrown glaive deals 20% more damage", "Takes: Ninja Hood, Shirt and Pants",
             "Needs: Lapidate"]
    d.rectangle([tx, ty, tx + 226, ty + 64], fill=(18, 16, 30, 240), outline=(90, 84, 110, 255))
    for k, line in enumerate(lines):
        U.text(img, (tx + 6, ty + 4 + k * 15), line, small, (223, 185, 78) if k == 0 else (220, 220, 230))
    U.text(img, (22, H - 32), "the Artifacts tab with the Jade Cursed Glaives picked in its side panel: its record and its chain", small,
           (160, 160, 180))
    img.save(OUT + "2026-12-04_research-glaive-chain.png")
    print("wrote", OUT + "2026-12-04_research-glaive-chain.png")


SCENES = {"kick": scene_kick, "shield": scene_shield, "marker": scene_marker, "aura": scene_aura, "coghaven": scene_coghaven,
          "research": scene_research}


def main():
    global VANILLA
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(SCENES))
    ap.add_argument("--vanilla")
    a = ap.parse_args()
    VANILLA = a.vanilla
    font = ImageFont.truetype(U.FONT, 14)
    small = ImageFont.truetype(U.FONT, 11)
    for name in a.only.split(","):
        SCENES[name.strip()](font, small)


if __name__ == "__main__":
    main()
