"""NOTE (0.70.0): reads Bezorro's sheets as they were until then (git show b4ede66:Content/Bosses/Bezorro/...); his new ones: update_0_70_0_sim.py.
D5 proofs for 0.44.0 (2026-12-15): Bezorro, the Fundamental Ruins' guardian. Offline simulations from the real sheets
(Content/Bosses/Bezorro/*.png, art/bosses/bezorro/make_bezorro_art.py) and the constants parsed out of the C# files,
replayed tick by tick (60 ticks = 1 s), in the ruins' own hall (its brick tile and wall). Run from the repo root:

    python -P tools/sim/update_0_43_0_sim.py [--only sprite,intro,moves,attacks,shield,death]

Writes to docs/media/:
    2026-12-15_boss-bezorro-sprite.png    the user's reference beside the in-game sprite (2x), every frame of the boss over
                                          dark and light, the planes apart, the effects, and the hitboxes (the body's 30 x 64,
                                          the slash wave's edge, the cut's width).
    2026-12-15_boss-bezorro-intro.gif     a touch on the sealed stone: the rift tears open, a Naga Raider and a Naga Mage come
                                          through it at the player, the rift flares, Bezorro cuts through both in one stroke
                                          (the world slows), sheathes, they fall apart, the rift closes, his name.
    2026-12-15_boss-bezorro-moves.gif     the downtime: he walks in, the player shoots: a dodge (the afterimages) and a shot
                                          turned back off his blade (1 in 5 while idle); the player climbs a ledge: he takes to
                                          the air on his hind wings and hovers; then the parry: a hit on the guard, the slow
                                          motion, the counter slash.
    2026-12-15_boss-bezorro-attacks.gif   the Z (0.6 s of its path in ember, the blink, the cut), three dashes, the flurry's nine.
    2026-12-15_boss-bezorro-shield.gif    the shielded charge with two players: 4 s of the haze closing in (the shader's maths in
                                          numpy), the path through both, the dash; then the players break the shield: the stun.
    2026-12-15_boss-bezorro-death.gif     the stagger, the kneel on the planted sword, the dissolve; the stone's shield breaks.

A simulation: no lighting, no netcode, a flat hall (a ledge in scene 3), the player is the sims' mannequin; the slow motions
are drawn as the world slowed; the numbers are the Expert values before defense.
"""
import argparse
import math
import os
import random
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as N  # noqa: E402
from update_2026_10_27_sim import Gif  # noqa: E402

OUT = "docs/media/2026-12-16_"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
B = "Content/Bosses/Bezorro/"
K = {}
for f in ("Bezorro.cs", "Bezorro.Fight.cs", "Bezorro.Visuals.cs"):
    K.update(N.consts(B + f))
R = N.consts(B + "BezorroRigData.cs")
SLASH = N.consts(B + "Projectiles/BezorroSlash.cs")
SRC = open(B + "BezorroRigData.cs", encoding="utf-8").read()
BODY_X = [int(v) for v in re.search(r"BodyX = \{([^}]*)\}", SRC).group(1).split(",")]
BODY_Y = [int(v) for v in re.search(r"BodyY = \{([^}]*)\}", SRC).group(1).split(",")]
W, H = 900, 420
N.SW, N.SH = W, H
N.GROUND = 388
N.CEIL = N.GROUND - 20 * 16
G = N.GROUND
CEIL = N.CEIL
BW, BH = int(R["BodyWidth"]), int(R["BodyHeight"])
RIFT_W, RIFT_H = int(K["RiftW"]), int(K["RiftH"])
SHIELD_W, SHIELD_H = int(K["ShieldW"]), int(K["ShieldH"])
WING_OPACITY = K["WingOpacity"]
EMBER, ASH = (255, 199, 90), (236, 113, 40)
VIOLET, LILAC, WHITE = (124, 107, 224), (198, 189, 255), (255, 255, 255)


# ---------------------------------------------------------------------------------------------------------------------
# the boss's sheets, drawn as Bezorro.PreDraw does
# ---------------------------------------------------------------------------------------------------------------------
class Sprite:
    LAYERS = (("far", "_Far"), ("wings", "_Wings"), ("shell", "_Shell"), ("mid", ""), ("near", "_Near"), ("glow", "_Glow"))

    def __init__(self):
        self.sheets = {k: N.load(B + "Bezorro" + s + ".png") for k, s in self.LAYERS}
        self.cache = {}

    def cell(self, layer, frame, flip):
        key = (layer, frame, flip)
        if key not in self.cache:
            c, cols = int(R["Cell"]), int(R["Columns"])
            col, row = frame % cols, frame // cols
            vis = min(c, int(R["OriginY"]) + 2)
            im = self.sheets[layer].crop((col * (c + 2), row * (c + 2), col * (c + 2) + c, row * (c + 2) + vis))
            if layer in ("far", "wings"):
                im = N.scale_rgb(im, 0.88)
            if flip:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            self.cache[key] = im
        return self.cache[key]

    def draw(self, img, frame, bx, bottom, face_right, airborne=False, clock=0, dodging=False, alpha=1.0, tint=None, only=None):
        c, ox, oy = int(R["Cell"]), int(R["OriginX"]), int(R["OriginY"])
        flip = face_right
        left = bx - (c - ox) if flip else bx - ox
        top = bottom - oy
        layers = []
        if airborne:
            div = 1 if dodging else max(1, int(K.get("WingFlapTicks", 2)))
            wf = frame if R["Hover"] <= frame < R["Hover"] + R["HoverFrames"] + 2 else int(R["Hover"] + clock // div % R["HoverFrames"])
            dx = (BODY_X[frame] - BODY_X[wf]) * (-1 if flip else 1)
            dy = BODY_Y[frame] - BODY_Y[wf]
            layers += [("far", wf, dx, dy, 1.0), ("wings", wf, dx, dy, WING_OPACITY)]
        else:
            layers.append(("shell", frame, 0, 0, 1.0))
        layers += [("mid", frame, 0, 0, 1.0), ("glow", frame, 0, 0, 1.0), ("near", frame, 0, 0, 1.0)]
        for name, f, dx, dy, a in layers:
            if only and name not in only:
                continue
            im = self.cell(name, f, flip)
            if tint:
                im = N.tint_rgb(im, *tint)
            N.blit(img, im, left + dx, top + dy, alpha * a)


def strip_cell(path, k, w, h):
    sheet = N.load(path)
    return sheet.crop((0, k * (h + 2), w, k * (h + 2) + h))


RIFT = [strip_cell(B + "BezorroRift.png", k, RIFT_W, RIFT_H) for k in range(11)]
SHIELD = [strip_cell(B + "BezorroShield.png", k, SHIELD_W, SHIELD_H) for k in range(6)]
GLEAM = [strip_cell(B + "BezorroGleam.png", k, 22, 22) for k in range(4)]
WAVE = [strip_cell(B + "Projectiles/BezorroSlash.png", k, 40, 72) for k in range(3)]
NAGA_GORES = {
    kind: [N.load(f"Content/Secrets/Nagas/Gores/Naga{kind.capitalize()}_Gore{p}.png") for p in ("Head", "Arm", "Tail")]
    for kind in ("raider", "mage")
}
PLAYER = N.mannequin()
ARROW = None


def draw_player(img, x, bottom, face_right=True, hurt=False):
    im = PLAYER if face_right else PLAYER.transpose(Image.FLIP_LEFT_RIGHT)
    if hurt:
        im = N.tint_rgb(im, 1.0, 0.45, 0.45)
    N.blit(img, im, x - im.width / 2, bottom - im.height + 2)


def line(img, a, b, width, rgb, k):
    """Added like the game's alpha-0 colours (the telegraphs and trails are drawn additively there)."""
    k = max(0.0, min(1.0, k))
    if k <= 0.0:
        return
    pad = int(width) + 2
    x0, y0 = int(min(a[0], b[0])) - pad, int(min(a[1], b[1])) - pad
    x1, y1 = int(max(a[0], b[0])) + pad, int(max(a[1], b[1])) + pad
    layer = Image.new("RGBA", (max(1, x1 - x0), max(1, y1 - y0)), (0, 0, 0, 0))
    ImageDraw.Draw(layer).line([(a[0] - x0, a[1] - y0), (b[0] - x0, b[1] - y0)], fill=rgb + (255,), width=max(1, int(width)))
    N.blit_add(img, layer, x0, y0, k)


def polyline(img, pts, share, width, rgb, k):
    total = sum(math.dist(pts[i - 1], pts[i]) for i in range(1, len(pts))) * share
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        seg = math.dist(a, b)
        if total <= 0 or seg < 1:
            continue
        take = min(seg, total)
        total -= take
        end = (a[0] + (b[0] - a[0]) * take / seg, a[1] + (b[1] - a[1]) * take / seg)
        line(img, a, end, width, rgb, k)


def trail(img, pts, age):
    if age >= K["TrailTicks"]:
        return
    k = 1.0 - age / K["TrailTicks"]
    polyline(img, pts, 1.0, 10 * k + 2, VIOLET, 0.6 * k)
    polyline(img, pts, 1.0, 2 + 2 * k, WHITE, k)


def gleam(img, cx, cy, frame):
    N.blit_add(img, GLEAM[max(0, min(3, frame))], cx - 11, cy - 11)


def wave_sprite(frame, vx, vy):
    im = WAVE[frame % 3]
    return im.rotate(-math.degrees(math.atan2(vy, vx)), resample=Image.NEAREST, expand=True)


def text(gif, img, xy, s, fill=(238, 241, 243), big=False):
    gif.text(img, xy, s, fill=fill, big=big)


def ghost_draw(spr, img, ghosts):
    for (gx, gb, gf, gr, age) in ghosts:
        if age >= 14:
            continue
        fade = (1.0 - age / 14.0) * 0.45
        spr.draw(img, gf, gx, gb, gr, alpha=fade, tint=(0.62, 0.55, 1.0), only=("mid", "near"))


def tip_world(name, bx, bottom, face_right):
    tx, ty = R[name + "TipX"], R[name + "TipY"]
    return (bx - tx if face_right else bx + tx, bottom + ty)


# ---------------------------------------------------------------------------------------------------------------------
# the sprite sheet
# ---------------------------------------------------------------------------------------------------------------------
def sprite_png(out):
    spr = Sprite()
    font_gif = Gif(FONT)
    ref = N.load("art/bosses/bezorro/reference/bezorro_user_2026-12-15.png")
    ref = ref.resize((ref.width * 340 // ref.height, 340), Image.LANCZOS)
    n = int(R["Frames"])
    cols = 8
    c = int(R["Cell"])
    rows = (n + cols - 1) // cols
    top_h = max(c * 2 + 40, 420)
    sheet_w = max(cols * (c + 4) + 12, 1720)
    sheet = Image.new("RGBA", (sheet_w, top_h + rows * (c + 18) * 2 + 300), (30, 30, 38, 255))
    d = ImageDraw.Draw(sheet)
    sheet.alpha_composite(ref, (16, 48))
    idle = Image.new("RGBA", (c, c), (0, 0, 0, 0))
    spr.draw(idle, int(R["Idle"]), int(R["OriginX"]), int(R["OriginY"]), False)
    big = idle.resize((c * 2, c * 2), Image.NEAREST)
    bg = Image.new("RGBA", big.size, (70, 74, 96, 255))
    bg.alpha_composite(big)
    x_spr = ref.width + 36
    sheet.alpha_composite(bg, (x_spr, 28))
    # the player's size beside him, and his hitbox
    hb = Image.new("RGBA", (c * 2, c * 2), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hb)
    ox, oy = int(R["OriginX"]) * 2, int(R["OriginY"]) * 2
    hd.rectangle([ox - BW, oy - BH * 2, ox + BW - 1, oy - 1], outline=(255, 60, 60, 255), width=2)
    sheet.alpha_composite(hb, (x_spr, 28))
    pl = PLAYER.resize((PLAYER.width * 2, PLAYER.height * 2), Image.NEAREST)
    sheet.alpha_composite(pl, (x_spr + c * 2 + 16, 28 + oy - pl.height + 4))
    font_gif.text(sheet, (10, 8), "the user's base model (left) and the 1:1 in-game sprite (shown 2x beside it; red: the %dx%d body hurtbox); a player beside him" % (BW, BH))
    y0 = top_h
    for k, bgc in enumerate(((44, 46, 60, 255), (176, 190, 206, 255))):
        for i in range(n):
            x = 8 + (i % cols) * (c + 4)
            y = y0 + k * rows * (c + 18) + (i // cols) * (c + 18)
            cell = Image.new("RGBA", (c, c), bgc)
            air = R["Hover"] <= i < R["Hover"] + R["HoverFrames"] + 2
            spr.draw(cell, i, int(R["OriginX"]), int(R["OriginY"]), False, airborne=air)
            sheet.alpha_composite(cell, (x, y + 14))
            d.text((x + 2, y), str(i), fill=(255, 230, 120, 255))
    y1 = y0 + 2 * rows * (c + 18) + 14
    x = 12
    for k, im in enumerate(RIFT[::2]):
        sheet.alpha_composite(im, (x + k * (RIFT_W + 6), y1 + 10))
    x += 6 * (RIFT_W + 6) + 20
    for k, im in enumerate(SHIELD):
        sheet.alpha_composite(im, (x + k * (SHIELD_W + 6), y1))
    x += 6 * (SHIELD_W + 6) + 20
    for k, im in enumerate(WAVE):
        sheet.alpha_composite(im, (x + k * 48, y1 + 56))
        cx, cy = x + k * 48 + 20 + SLASH["EdgeForward"], y1 + 56 + 36
        d.rectangle([cx - SLASH["EdgeRadius"], cy - SLASH["EdgeHalf"] - SLASH["EdgeRadius"], cx + SLASH["EdgeRadius"],
                     cy + SLASH["EdgeHalf"] + SLASH["EdgeRadius"]], outline=(255, 60, 60, 255))
    for k, im in enumerate(GLEAM):
        sheet.alpha_composite(im, (x + 160 + k * 28, y1 + 78))
    font_gif.text(sheet, (10, y1 + SHIELD_H + 14), "effects: the rift (opening, shimmer, closing), the shield (shimmer, cracked under 2/3 and 1/3), the slash wave"
                  " (red: its hit edge), the gleam; the cuts hit %d px either side of their path" % K["ZHalfWidth"])
    sheet = sheet.crop((0, 0, sheet.width, y1 + SHIELD_H + 46))
    sheet.convert("RGB").save(out)
    print(out, sheet.size)


# ---------------------------------------------------------------------------------------------------------------------
# the intro
# ---------------------------------------------------------------------------------------------------------------------
def stone_sprite():
    t = N.load("Content/Secrets/FundamentalStoneTile.png")
    style = 2
    img = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
    for dx in range(4):
        for dy in range(6):
            img.alpha_composite(t.crop((style * 72 + dx * 18, dy * 18, style * 72 + dx * 18 + 16, dy * 18 + 16)), (dx * 16, dy * 16))
    return img


def scene_intro(out):
    gif = Gif(FONT)
    spr = Sprite()
    raider, mage = N.Naga("NagaRaider"), N.Naga("NagaMage")
    bg = N.backdrop(None)
    stone = stone_sprite()
    shield = N.load("Content/Secrets/FundamentalShield.png").crop((0, 0, 132, 136))
    stone_x = 150
    px = 240.0
    rift_x = 700.0
    nagas = []                                     # [kind, x, born, frame clock, dead age]
    gores = []                                     # [img, x, y, vx, vy, rot, vrot, age]
    blood = []                                     # [x, y, vx, vy, col, age]
    rng_g = random.Random(44)
    slow = 0.0
    world = 0.0                                    # the world's clock (slowed in the stroke's slow motion)
    total = int(K["IntroTicks"]) + 30
    end = None
    cut = None
    for tick in range(total):
        t = tick
        speed = 1.0
        if K["IntroSlash"] <= t < K["IntroSlash"] + K["IntroSlowTicks"]:
            speed = 0.2
        world += speed
        if t == K["IntroNaga1"]:
            nagas.append(["raider", rift_x, t, 0.0, -1])
        if t == K["IntroNaga2"]:
            nagas.append(["mage", rift_x - 12, t, 0.0, -1])
        for nga in nagas:
            if nga[4] >= 0:
                nga[4] += 1
                continue
            spd = 2.9 if nga[0] == "raider" else 1.2
            if nga[0] == "mage" and nga[1] < rift_x - 120:
                spd = 0.0
            nga[1] -= spd * speed
            nga[3] += spd * speed
        if t == K["IntroSlash"]:
            pts = [(rift_x, G - BH / 2 - 8)]
            for nga in sorted(nagas, key=lambda q: abs(q[1] - rift_x)):
                pts.append((nga[1], G - 42))
            last = pts[-1]
            reach = max(2 * 16, min(7 * 16, abs(px - last[0]) - 4 * 16))
            end = (last[0] - reach, G - BH / 2)
            pts.append(end)
            cut = pts
        if t == K["IntroKill"]:
            for nga in nagas:
                nga[4] = 0
                pieces = NAGA_GORES[nga[0]]
                # Head, Arm, Tail dismemberment matching NagaBase.HitEffect!
                specs = [
                    (pieces[0], nga[1] - 4, G - 90, -2.9 + rng_g.uniform(-0.7, 0.7), -4.2 + rng_g.uniform(-0.5, 0.5), -7.5),
                    (pieces[1], nga[1] - 10, G - 56, 2.3 + rng_g.uniform(-0.7, 0.7), -3.0 + rng_g.uniform(-0.5, 0.5), 9.0),
                    (pieces[2], nga[1] + 14, G - 26, -1.7 + rng_g.uniform(-0.6, 0.6), -1.8 + rng_g.uniform(-0.4, 0.4), -5.0),
                ]
                for g_im, gx, gy, gvx, gvy, gvr in specs:
                    gores.append([g_im, gx, gy, gvx, gvy, 0.0, gvr, 0])
                for b_i in range(18):
                    ang = rng_g.uniform(0, math.tau)
                    sp = rng_g.uniform(1.2, 3.8)
                    col = (255, 210, 80, 255) if b_i % 3 == 0 else (185, 28, 38, 255)
                    blood.append([nga[1] + rng_g.uniform(-16, 16), G - rng_g.uniform(18, 86),
                                  math.cos(ang) * sp, math.sin(ang) * sp - 1.4, col, 0])
        for gr in gores:
            gr[1] += gr[3]
            gr[2] += gr[4]
            gr[4] = min(9.0, gr[4] + 0.28)
            gr[5] += gr[6]
            gr[7] += 1
            ground_y = G - gr[0].height * 0.38
            if gr[2] >= ground_y and gr[4] > 0:
                gr[2] = ground_y
                gr[4] = -gr[4] * 0.32 if abs(gr[4]) > 1.2 else 0.0
                gr[3] *= 0.70
                gr[6] *= 0.60
        for bl in blood:
            bl[0] += bl[2]
            bl[1] += bl[3]
            if bl[4][0] < 220:
                bl[3] += 0.22
            bl[5] += 1
        blood = [bl for bl in blood if bl[5] < 34 and bl[1] < G]
        if tick % TPF:
            continue
        fr = bg.copy()
        N.blit(fr, stone, stone_x, G - 96)
        N.blit_add(fr, shield, stone_x - 34, G - 96 - 40, 0.55)
        # the rift
        if t < K["IntroRiftOpen"]:
            rf = t * 4 // int(K["IntroRiftOpen"])
        elif t < K["IntroRiftClose"]:
            rf = 4 + t // 5 % 4
        elif t < K["IntroRiftClose"] + 15:
            rf = 8 + (t - int(K["IntroRiftClose"])) // 5
        else:
            rf = -1
        if rf >= 0:
            N.blit(fr, RIFT[min(10, rf)], rift_x - RIFT_W // 2, G - (RIFT_H - 4))
            N.blit_add(fr, RIFT[min(10, rf)], rift_x - RIFT_W // 2, G - (RIFT_H - 4), 0.35, LILAC)
        for nga in nagas:
            if nga[4] >= 0:
                continue
            frame = int(N.RIG["Walk"] + int(nga[3] / N.RIG["WalkStep"]) % N.RIG["WalkFrames"]) if (nga[0] == "raider" or nga[1] > rift_x - 120) else \
                int(N.RIG["Idle"] + (t // 10) % N.RIG["IdleFrames"])
            arrive = min(1.0, (t - nga[2]) / N.BASE["ArrivalTicks"])
            (raider if nga[0] == "raider" else mage).draw(fr, frame, nga[1], G, False, alpha=arrive)
        for gr in gores:
            fade_g = 1.0 if gr[7] < 65 else max(0.0, 1.0 - (gr[7] - 65) / 30.0)
            rot_im = gr[0].rotate(gr[5], resample=Image.NEAREST, expand=True)
            N.blit(fr, rot_im, gr[1] - rot_im.width / 2, gr[2] - rot_im.height / 2, alpha=fade_g)
        for bl in blood:
            ImageDraw.Draw(fr).rectangle([bl[0], bl[1], bl[0] + 2, bl[1] + 2], fill=bl[4])
        draw_player(fr, px, G, face_right=True)
        if t >= K["IntroGleam"] and t < K["IntroGleam"] + 12:
            gleam(fr, rift_x, G - 64, (t - int(K["IntroGleam"])) // 3)
        if end is not None:
            age = t - int(K["IntroSlash"])
            if age < K["IntroKill"] - K["IntroSlash"] + 14:
                trail(fr, cut, max(0, age - (K["IntroSlowTicks"] if age > K["IntroSlowTicks"] else 0)) * 0.6)
            if t < K["IntroSlash"] + 14:
                f = R["PostSlash"]
            elif t < K["IntroSheathe"]:
                f = R["PostSlash"] + 1
            elif t < K["IntroSheathe"] + 8:
                f = R["Sheathe"]
            elif t < K["IntroSheathe"] + 16:
                f = R["Sheathe"] + 1
            else:
                f = R["Idle"] + t // 8 % 6
            spr.draw(fr, int(f), end[0], G, False)
        if slow > 0 or (K["IntroSlash"] <= t < K["IntroSlash"] + K["IntroSlowTicks"]):
            text(gif, fr, (W // 2 - 120, 40), "slow motion (the stroke)", fill=LILAC, big=True)
        if t >= K["IntroTitle"]:
            a = min(1.0, (t - K["IntroTitle"]) / 14.0)
            text(gif, fr, (W // 2 - 70, 200), "BEZORRO", fill=(255, 199, 90), big=True)
            text(gif, fr, (W // 2 - 110, 180), "Guardian of the Fundamental Stone", fill=(195, 200, 205))
        text(gif, fr, (10, 8), "Intro (%.1f s): a touch on the sealed stone; the rift opens (%d ticks), a Naga Raider (%d) and a Mage (%d) come through"
             % (K["IntroTicks"] / 60, K["IntroRiftOpen"], K["IntroNaga1"], K["IntroNaga2"]), big=False)
        text(gif, fr, (10, 26), "at %d the gleam, at %d his stroke through both (the world at 0.2 speed for %d ticks), at %d he sheathes and they fall;"
             " nobody can be hurt meanwhile" % (K["IntroGleam"], K["IntroSlash"], K["IntroSlowTicks"], K["IntroKill"]))
        gif.push(fr)
    gif.save(out)


# ---------------------------------------------------------------------------------------------------------------------
# the downtime: walk, dodge, reflect, take off, hover, land; the parry
# ---------------------------------------------------------------------------------------------------------------------
class Shot:
    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy, self.dead, self.hostile = x, y, vx, vy, False, False


def arrow_img(vx, vy, hostile):
    im = Image.new("RGBA", (14, 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 1, 11, 2], fill=(150, 100, 60, 255) if not hostile else (220, 90, 60, 255))
    d.rectangle([11, 0, 13, 3], fill=(200, 205, 215, 255))
    return im.rotate(-math.degrees(math.atan2(vy, vx)), resample=Image.NEAREST, expand=True)


def scene_moves(out):
    gif = Gif(FONT)
    spr = Sprite()
    bg = N.backdrop(None)
    ledge = (620, 880, G - 9 * 16)                 # a ledge 9 tiles up on the right (over his 7-tile take-off)
    dd = ImageDraw.Draw(bg)
    t_tiles = N.tile_frames()
    for x in range(ledge[0], ledge[1], 16):
        bg.paste(t_tiles["top"][x // 16 % 3], (x, ledge[2]))
    bx, by, vx, vy = 180.0, float(G), 0.0, 0.0
    flying = False
    px, ppy = 520.0, float(G)
    shots, ghosts, notes = [], [], []
    dodge, dodge_v, dodge_cd = 0, (0.0, 0.0), 0
    walk_clock = 0.0
    phase, ptime = "idle", 0
    counter_target = None
    waves = []
    flash = 99
    slow_until = -1
    total = 560
    shoot_ticks = {40: "dodge", 74: "reflect"}
    for tick in range(total):
        ptime += 1
        if phase == "idle":
            # the player shoots twice, climbs to the ledge at 120, comes back down at 260, strikes the guard at 360
            if tick in shoot_ticks:
                aim_dx = bx - (px - 12)
                aim_dy = (by - BH * 0.5) - (G - 26)
                aim_n = math.hypot(aim_dx, aim_dy) or 1.0
                svx, svy = (-10.0, 0.0) if shoot_ticks[tick] == "dodge" else (aim_dx / aim_n * 10.0, aim_dy / aim_n * 10.0)
                sh = Shot(px - 12, G - 26, svx, svy)
                sh.kind = shoot_ticks[tick]
                shots.append(sh)
            if 100 <= tick < 140:                        # up onto the ledge (a jump and a climb)
                k = (tick - 100 + 1) / 40.0
                px = 520.0 + 180.0 * k
                ppy = G - (G - ledge[2]) * min(1.0, k * 1.25)
            if 250 <= tick < 280:                        # and back down
                k = (tick - 250 + 1) / 30.0
                px = 700.0 - 270.0 * k
                ppy = ledge[2] + (G - ledge[2]) * k
            if tick == 330:
                phase, ptime = "parry", 0
        # the boss
        target_x, target_bottom = px, ppy
        if phase == "idle":
            if dodge > 0:
                flying = True
                k_d = max(0.38, dodge / K["DodgeTicks"])
                vx = dodge_v[0] * k_d
                vy = dodge_v[1] * k_d
                dodge -= 1
            elif flying:
                spot = (target_x - K["KeepDistance"], target_bottom - 21 - 8 + math.sin(tick * 0.023) * 10)
                to = (spot[0] - bx, spot[1] - (by - BH / 2))
                dist = math.hypot(*to)
                want = (to[0] / dist * min(K["HoverSpeed"], dist * 0.06), to[1] / dist * min(K["HoverSpeed"], dist * 0.06)) if dist > 1 else (0, 0)
                vx += (want[0] - vx) * K["HoverAccel"]
                vy += (want[1] - vy) * K["HoverAccel"]
            else:
                dx = target_x - bx
                want = 0.0 if abs(dx) < K["KeepDistance"] else math.copysign(K["WalkSpeed"], dx)
                vx += max(-K["WalkAccel"], min(K["WalkAccel"], want - vx))
                if by >= G and target_bottom < by - K["TakeoffRise"] and not flying:
                    flying, vy = True, -K["TakeoffSpeed"]
                    notes.append([tick, "the target is up high: he takes off"])
            # dodge (the server's look-ahead: launches into a winged flying dash!)
            if dodge_cd > 0:
                dodge_cd -= 1
            for sh in shots:
                if sh.dead or sh.hostile or getattr(sh, "kind", "") != "dodge" or dodge > 0 or dodge_cd > 0:
                    continue
                rel = (sh.x - bx, sh.y - (by - BH / 2))
                v = (sh.vx - vx, sh.vy - vy)
                vv = v[0] ** 2 + v[1] ** 2
                tc = -(rel[0] * v[0] + rel[1] * v[1]) / vv
                if 0 <= tc <= K["DodgeLookAhead"]:
                    cl = (rel[0] + v[0] * tc, rel[1] + v[1] * tc)
                    if cl[0] ** 2 + cl[1] ** 2 <= K["DodgeRadius"] ** 2:
                        flying = True
                        dodge, dodge_cd = int(K["DodgeTicks"]), int(K["DodgeCooldown"])
                        dodge_v = (-0.82 * K["DodgeSpeed"], -0.57 * K["DodgeSpeed"])
                        notes.append([tick, "flying-dash dodge: wings snap open, evading a shot in under %d ticks" % K["DodgeLookAhead"]])
        else:
            vx *= 0.8
            if flying:
                vy *= 0.86
        if not flying:
            vy = min(10.0, vy + 0.3)
        bx += vx
        by += vy
        floor = ledge[2] if ledge[0] <= bx <= ledge[1] and by <= ledge[2] + 4 else G
        if by >= floor and vy >= 0:
            by, vy = float(floor), 0.0
            if flying and phase == "idle" and dodge == 0 and target_bottom >= by - 48:
                flying = False
                notes.append([tick, "his feet touch the floor: he walks"])
        if not flying and by >= G and abs(vx) > 0.3:
            walk_clock += abs(vx)
        # shots
        for sh in shots:
            if sh.dead:
                continue
            sh.x += sh.vx
            sh.y += sh.vy
            box = (bx - BW / 2, by - BH, bx + BW / 2, by)
            if not sh.hostile and box[0] <= sh.x <= box[2] and box[1] <= sh.y <= box[3]:
                if getattr(sh, "kind", "") == "reflect" and phase == "idle":
                    sh.hostile = True
                    sh.vx, sh.vy = -sh.vx * K["ReflectKeep"], 0.0
                    notes.append([tick, "1 in 5 while idle: turned back at %d%% speed and damage, he takes %d%%" % (
                        K["ReflectKeep"] * 100, K["ReflectedTaken"] * 100)])
                else:
                    sh.dead = True
            if sh.x < 0 or sh.x > W:
                sh.dead = True
        shots = [s for s in shots if not s.dead]
        # the parry and the counter
        if phase == "parry":
            if ptime == int(K["ParryRaise"]) + 20:
                phase, ptime = "counter", 0
                flash = 0
                slow_until = tick + int(K["CounterSlowTicks"])
                notes.append([tick, "struck in the guard: the hit deals nothing; slow motion, the counter"])
        if phase == "counter":
            if ptime == int(K["CounterWindup"]):
                ox, oy = tip_world("Strike", bx, by, px > bx)
                v = (px - ox, (ppy - 21) - oy)
                n = math.hypot(*v)
                waves.append([ox, oy, v[0] / n * K["CounterSlashSpeed"], v[1] / n * K["CounterSlashSpeed"], 0])
            if ptime > K["CounterWindup"] + K["CounterRecover"]:
                phase, ptime = "idle", 0
                shoot_ticks = {}
        slowk = 0.25 if tick < slow_until else 1.0
        for wv in waves:
            wv[0] += wv[2] * slowk
            wv[1] += wv[3] * slowk
            wv[4] += 1
        flash += 1
        face_now = (dodge_v[0] > 0) if (phase == "idle" and dodge > 0) else (px > bx)
        if dodge > 0 or phase == "counter":
            if tick % 2 == 0:
                ghosts.append([bx, by, frame_of(phase, ptime, flying, dodge, walk_clock, vx, tick), face_now, 0])
        for gh in ghosts:
            gh[4] += 1
        ghosts = [gh for gh in ghosts if gh[4] < 14]
        if tick % TPF:
            continue
        fr = bg.copy()
        f = frame_of(phase, ptime, flying, dodge, walk_clock, vx, tick)
        ghost_draw(spr, fr, ghosts)
        face = face_now
        spr.draw(fr, f, bx, by, face, airborne=flying, clock=tick, dodging=dodge > 0)
        if flash < 8:
            spr.draw(fr, f, bx, by, face, alpha=(1 - flash / 8.0) * 0.8, tint=(3.0, 3.0, 3.0), only=("mid", "near"))
        if phase == "parry" and 2 <= ptime < 14:
            gx, gy = tip_world("Guard", bx, by, px > bx)
            gleam(fr, gx, gy, (ptime - 2) // 3)
        for sh in shots:
            N.blit(fr, arrow_img(sh.vx, sh.vy, sh.hostile), sh.x - 7, sh.y - 2)
        for wv in waves:
            im = wave_sprite(wv[4] // 3, wv[2], wv[3])
            N.blit(fr, im, wv[0] - im.width / 2, wv[1] - im.height / 2)
            N.blit_add(fr, im, wv[0] - im.width / 2, wv[1] - im.height / 2, 0.5, LILAC)
        draw_player(fr, px, ppy, face_right=px < bx)
        if tick < slow_until:
            text(gif, fr, (W // 2 - 60, 60), "slow motion", fill=LILAC, big=True)
        text(gif, fr, (10, 8), "Downtime (%.1f s between attacks): he walks to %d tiles, hovers on his hind wings if left in the air, dodges, turns shots back"
             % (K["DowntimeTicks"] / 60, K["KeepDistance"] // 16))
        recent = [s for tk, s in notes if tick - tk < 70]
        if recent:
            text(gif, fr, (10, 28), recent[-1], fill=EMBER, big=True)
        if phase in ("parry", "counter"):
            text(gif, fr, (10, 52), "Parry: a %d-tick guard; struck: %d ticks of slow motion, a counter slash (%d, Expert)" % (
                K["ParryWindow"], K["CounterSlowTicks"], K["CounterDamage"]))
        gif.push(fr)
    gif.save(out)


def frame_of(phase, t, flying, dodge, walk_clock, vx, tick):
    if phase == "idle":
        if dodge > 0:
            return int(R["FlyDodge"] + dodge // 5 % 2)
        if flying:
            if abs(vx) > 3.6:
                return int(R["FlyDodge"] + tick // 6 % 2)
            return int(R["Hover"] + tick // max(1, int(K.get("WingFlapTicks", 2))) % R["HoverFrames"])
        if abs(vx) > 0.3:
            return int(R["Walk"] + int(walk_clock / R["WalkStep"]) % R["WalkFrames"])
        return int(R["Idle"] + tick // 8 % R["IdleFrames"])
    if phase == "parry":
        if t < 4:
            return int(R["Windup"] + 1)
        if t < K["ParryRaise"]:
            return int(R["ParrySweep"])
        return int(R["Guard"] + t // 7 % 2)
    if phase == "counter":
        if t < K["CounterWindup"]:
            return int(R["Windup"] if t < K["CounterWindup"] / 2 else R["Windup"] + 1)
        if t < K["CounterWindup"] + 5:
            return int(R["Strike"])
        if t < K["CounterWindup"] + 10:
            return int(R["Strike"] + 1)
        if t < K["CounterWindup"] + K["CounterRecover"] - 8:
            return int(R["Follow"])
        return int(R["Sheathe"] if t < K["CounterWindup"] + K["CounterRecover"] - 4 else R["Sheathe"] + 1)
    return int(R["Idle"])


# ---------------------------------------------------------------------------------------------------------------------
# the attacks: the Z, three dashes, the flurry
# ---------------------------------------------------------------------------------------------------------------------
def clip(a, b):
    """Bezorro.Clip in the hall: the farthest point towards b where his body (BW x BH) stays between the floor and ceiling."""
    steps = int(math.dist(a, b) / 4)
    last = a
    for k in range(1, steps + 1):
        p = (a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps)
        if p[1] + BH / 2 > G or p[1] - BH / 2 < CEIL or p[0] < 20 or p[0] > W - 20:
            return last
        last = p
    return b if steps else a


def z_path(b, t):
    dx = t[0] - b[0]
    direction = 1 if dx >= 0 else -1
    w = max(K["ZWidthMin"], min(K["ZWidthMax"], abs(dx) * 2))
    dy = t[1] - b[1]
    if abs(dy) > 48:
        h = math.copysign(max(K["ZHeightMin"], min(K["ZHeightMax"], abs(dy) * 2)), dy)
    else:
        down = math.dist(b, clip(b, (b[0], b[1] + K["ZHeightMin"])))
        h = K["ZHeightMin"] if down >= K["ZHeightMin"] - 8 else -K["ZHeightMin"]
    p1 = clip(b, (b[0] + direction * w, b[1]))
    p2 = clip(p1, (b[0], b[1] + h))
    p3 = clip(p2, (p2[0] + direction * w, p2[1]))
    return [b, p1, p2, p3]


def scene_attacks(out):
    gif = Gif(FONT)
    spr = Sprite()
    bg = N.backdrop(None)
    rng = random.Random(3)
    bx, by = 160.0, float(G)
    face = True
    px = 470.0
    ghosts, waves, numbers = [], [], []
    hurt_until = -1
    t_all = 0
    # 1. the Z
    path = z_path((bx, by - BH / 2), (px, G - 21))
    seq = []
    zt = int(K["ZChargeTicks"] + K["ZHoldTicks"] + K["ZSheatheTicks"])
    for t in range(zt + 10):
        seq.append(("z", t))
    # 2. three dashes
    for k in range(int(K["Dashes"])):
        wu = int(K["DashFirstWindup"] if k == 0 else K["DashWindup"])
        for t in range(wu + int(K["DashTicks"]) + int(K["DashRecover"])):
            seq.append(("dash%d" % k, t))
    for t in range(20):
        seq.append(("rest", t))
    # 3. the flurry
    ft = int(K["FlurryDraw"] + K["FlurryShots"] * K["FlurryEvery"] + K["FlurryEnd"])
    for t in range(ft):
        seq.append(("flurry", t))
    trail_age, blink_done = 99, False
    dash_dir, vx, vy = (0, 0), 0.0, 0.0
    player_dodge = 0
    for tick, (ph, t) in enumerate(seq):
        f = int(R["Idle"])
        if ph == "z":
            if t < K["ZChargeTicks"]:
                f = int(R["Crouch"] + t // 6 % 2)
            else:
                if not blink_done:
                    blink_done = True
                    bx, by = path[-1][0], path[-1][1] + BH / 2
                    face = path[-1][0] >= path[-2][0]
                    face = not face if False else face
                    trail_age = 0
                    if dist_to_path(path, (px, G - 21)) <= K["ZHalfWidth"] + 10:
                        numbers.append([px, G - 70, 0, str(int(K["ZDamage"]))])
                        hurt_until = tick + 30
                tt = t - K["ZChargeTicks"]
                if tt < 6:
                    f = int(R["PostSlash"])
                elif tt < K["ZHoldTicks"]:
                    f = int(R["PostSlash"] + 1)
                else:
                    f = int(R["Sheathe"] if tt < K["ZHoldTicks"] + K["ZSheatheTicks"] / 2 else R["Sheathe"] + 1)
                face = px > bx
        elif ph.startswith("dash"):
            k = int(ph[4])
            wu = K["DashFirstWindup"] if k == 0 else K["DashWindup"]
            face = px > bx
            if t < wu:
                f = int(R["Windup"] if t < wu - 6 else R["Windup"] + 1)
                if t == int(wu) - 6:
                    v = (px - bx, (G - 21) - (by - BH / 2))
                    n = math.hypot(*v) or 1
                    dash_dir = (v[0] / n, v[1] / n)
                vx *= 0.8
                vy *= 0.8
            elif t < wu + K["DashTicks"]:
                f = int(R["Dash"] if t < wu + 4 else R["Dash"] + 1)
                if t == int(wu):
                    vx, vy = dash_dir[0] * K["DashSpeed"], dash_dir[1] * K["DashSpeed"]
                face = vx > 0
                if t % 2 == 0:
                    ghosts.append([bx, by, f, face, 0])
            else:
                f = int(R["Strike"] if t < wu + K["DashTicks"] + 4 else (R["Strike"] + 1 if t < wu + K["DashTicks"] + 8 else R["Follow"]))
                vx *= 0.8
                vy *= 0.8
            bx += vx
            by = min(float(G), by + vy)
            if by - BH < CEIL:
                by = CEIL + BH
            if abs(bx - px) < 24 and t >= wu and t < wu + K["DashTicks"] and tick > hurt_until:
                numbers.append([px, G - 70, 0, str(int(K["DashDamage"]))])
                hurt_until = tick + 40
        elif ph == "flurry":
            face = px > bx
            vy = 0.0
            by = min(float(G), by + 4)
            if t < K["FlurryDraw"]:
                f = int(R["Windup"] if t < K["FlurryDraw"] / 2 else R["Windup"] + 1)
            else:
                local = t - int(K["FlurryDraw"])
                shot, p = local // int(K["FlurryEvery"]), local % int(K["FlurryEvery"])
                if shot < K["FlurryShots"]:
                    rising = shot % 2 == 1
                    if p < K["FlurryWindup"]:
                        f = int(R["Windup"] + 1 if rising else (R["Windup"] if p < K["FlurryWindup"] / 2 else R["Windup"] + 1))
                    elif p < K["FlurryWindup"] + 4:
                        f = int(R["Rising"] if rising else R["Strike"])
                    elif p < K["FlurryWindup"] + 8:
                        f = int(R["Rising"] + 1 if rising else R["Strike"] + 1)
                    else:
                        f = int(R["Rising"] + 1 if rising else R["Follow"])
                    if p == K["FlurryWindup"]:
                        name = "Rising" if rising else "Strike"
                        ox, oy = tip_world(name, bx, by, face)
                        aim = (px, G - 21)
                        v = (aim[0] - ox, aim[1] - oy)
                        n = math.hypot(*v)
                        waves.append([ox, oy, v[0] / n * K["FlurrySlashSpeed"], v[1] / n * K["FlurrySlashSpeed"], 0])
                else:
                    if local < K["FlurryShots"] * K["FlurryEvery"] + K["FlurryEnd"] / 3:
                        f = int(R["Follow"])
                    else:
                        f = int(R["Sheathe"] if local < K["FlurryShots"] * K["FlurryEvery"] + K["FlurryEnd"] * 2 / 3 else R["Sheathe"] + 1)
            # the player hops the waves
            if any(abs(wv[0] - px) < 90 and wv[2] != 0 for wv in waves) and player_dodge == 0:
                player_dodge = 30
        else:
            f = int(R["Idle"] + t // 8 % 6)
        if player_dodge > 0:
            player_dodge -= 1
        py = G - (math.sin(min(1.0, (30 - player_dodge) / 30.0) * math.pi) * 64 if player_dodge > 0 else 0)
        for wv in waves:
            wv[0] += wv[2]
            wv[1] += wv[3]
            wv[4] += 1
            if abs(wv[0] - px) < 12 and abs(wv[1] - (py - 21)) < 40 and tick > hurt_until:
                numbers.append([px, py - 70, 0, str(int(K["SlashDamage"]))])
                hurt_until = tick + 40
        waves = [wv for wv in waves if 0 < wv[0] < W and wv[4] < 120]
        for gh in ghosts:
            gh[4] += 1
        ghosts = [gh for gh in ghosts if gh[4] < 14]
        trail_age += 1
        numbers = [[a, b - 0.6, c + 1, s] for a, b, c, s in numbers if c < 45]
        if tick % TPF:
            continue
        fr = bg.copy()
        if ph == "z" and t < K["ZChargeTicks"]:
            grow = min(1.0, t / 12.0)
            hot = max(0.0, min(1.0, (t - 12) / (K["ZChargeTicks"] - 12)))
            pulse = 0.6 + 0.4 * math.sin(t * (0.3 + hot * 0.6))
            polyline(fr, path, grow, K["ZHalfWidth"] * 2, (163, 48, 26), 0.08 + 0.14 * hot)
            polyline(fr, path, grow, 2 + hot * 2, ASH, (0.5 + 0.5 * hot) * pulse)
            if 2 <= t < 14:
                ex, ey = bx + (-R["EyeX"] if face else R["EyeX"]), by + R["EyeY"] + 4
                gleam(fr, ex, ey, (t - 2) // 3)
        trail(fr, path, trail_age)
        ghost_draw(spr, fr, ghosts)
        spr.draw(fr, f, bx, by, face)
        for wv in waves:
            im = wave_sprite(wv[4] // 3, wv[2], wv[3])
            N.blit(fr, im, wv[0] - im.width / 2, wv[1] - im.height / 2)
            N.blit_add(fr, im, wv[0] - im.width / 2, wv[1] - im.height / 2, 0.3, LILAC)
        draw_player(fr, px, py, face_right=False, hurt=tick <= hurt_until)
        for a, b2, c, s in numbers:
            text(gif, fr, (int(a) - 14, int(b2)), s, fill=(255, 90, 100), big=True)
        if ph == "z":
            text(gif, fr, (10, 8), "2. The Z: he crouches, sheathed, %d ticks while its path burns ember (through the target), then he is at its end:"
                 " everything within %d px of it is cut (%d, Expert)" % (K["ZChargeTicks"], K["ZHalfWidth"], K["ZDamage"]))
        elif ph.startswith("dash"):
            text(gif, fr, (10, 8), "3. Three dashes (the Eye of Cthulhu's): a %d-tick wind-up (then %d), aimed 6 ticks before, %d px a tick for %d ticks"
                 " (%d, Expert)" % (K["DashFirstWindup"], K["DashWindup"], K["DashSpeed"], K["DashTicks"], K["DashDamage"]))
        elif ph == "flurry":
            text(gif, fr, (10, 8), "4. The flurry: %d slash waves in %.0f s, one every %d ticks, each at another player when there are more"
                 " (%d, Expert; %.1f px a tick)" % (K["FlurryShots"], K["FlurryShots"] * K["FlurryEvery"] / 60, K["FlurryEvery"], K["SlashDamage"],
                                                    K["FlurrySlashSpeed"]))
        gif.push(fr)
        t_all += 1
    gif.save(out)


def dist_to_path(pts, p):
    best = 1e9
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        ab = (b[0] - a[0], b[1] - a[1])
        L = ab[0] ** 2 + ab[1] ** 2
        t = 0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / L))
        q = (a[0] + ab[0] * t, a[1] + ab[1] * t)
        best = min(best, math.dist(p, q))
    return best


# ---------------------------------------------------------------------------------------------------------------------
# the shielded charge, the final dash, the break and the stun
# ---------------------------------------------------------------------------------------------------------------------
def haze(img, centre, charge, time):
    """BezorroHaze.fx in numpy: rings running inwards, a noise shimmer, the colours parting, a violet ring closing in."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (np.floor(xx * 0.5) + 0.5) * 2.0, (np.floor(yy * 0.5) + 0.5) * 2.0
    dx, dy = cx - centre[0], cy - centre[1]
    r = np.sqrt(dx * dx + dy * dy)
    t = r / (15 * 16.0)
    s = charge
    dirx, diry = dx / np.maximum(r, 1e-3), dy / np.maximum(r, 1e-3)
    inside = 1.0 - np.clip((t - 0.82) / 0.18, 0, 1)
    fall = inside * np.clip((t - 0.04) / 0.18, 0, 1)
    rings = np.sin(t * 24.0 + time * 9.0)
    n = np.sin(cx * 0.055 + time * 1.7) * np.cos(cy * 0.05 - time * 1.3) * 0.5
    amount = s * s * fall
    ox = dirx * rings * (2.0 + 9.0 * s) * amount + (-diry) * n * 16.0 * amount
    oy = diry * rings * (2.0 + 9.0 * s) * amount + dirx * n * 16.0 * amount
    ox, oy = np.round(ox * 0.5) * 2.0, np.round(oy * 0.5) * 2.0
    sx = np.clip(xx + ox, 0, w - 1).astype(np.int32)
    sy = np.clip(yy + oy, 0, h - 1).astype(np.int32)
    sx2 = np.clip(xx + ox * 1.6, 0, w - 1).astype(np.int32)
    sx3 = np.clip(xx + ox * 0.4, 0, w - 1).astype(np.int32)
    out = np.empty_like(a)
    out[..., 0] = a[sy, sx2, 0]
    out[..., 1] = a[sy, sx, 1]
    out[..., 2] = a[sy, sx3, 2]
    q = (t - (1.0 - s) * 0.85 - 0.08) * 11.0
    ring = np.exp(-q * q) * s * inside
    tint = np.array(VIOLET, dtype=np.float32) / 255.0 * 255.0
    out += (ring * 0.38 + amount * 0.07)[..., None] * tint[None, None, :]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def scene_shield(out):
    gif = Gif(FONT)
    spr = Sprite()
    bg = N.backdrop(None)
    players = [[300.0, float(G)], [720.0, float(G)]]
    bx, by = 520.0, float(G)
    shield_max = int(K["ExpertLife"] * K["ShieldFraction"])
    numbers = []
    # run 1: the charge goes through: the telegraph, the dash through both
    run = []
    charge_len = int(K["ShieldDraw"] + K["ShieldChargeTicks"])
    shown = list(range(0, 40)) + list(range(charge_len - 60, charge_len))          # the charge shortened (4 s -> 1.7 s shown)
    for t in shown:
        run.append(("shield", t))
    for t in range(int(K["PathTelegraph"] + K["FinalDashTicks"] + K["FinalHold"] + K["FinalSheathe"])):
        run.append(("final", t))
    for t in range(20):
        run.append(("rest", t))
    # run 2: the players break the shield
    for t in range(0, 110):
        run.append(("shield2", t))
    for t in range(int(K["StunTicks"])):
        run.append(("stun", t))
    path = None
    trail_age = 99
    shield_life = 0
    stun_shatter = -1
    hurt = [-1, -1]
    for tick, (ph, t) in enumerate(run):
        f = int(R["Idle"])
        face = True
        charge = 0.0
        if ph in ("shield", "shield2"):
            f = int(R["Windup"] + 1 if t < K["ShieldDraw"] / 2 else (R["Charge"] if t < K["ShieldDraw"] else R["Charge"] + t // 10 % 2))
            if t == int(K["ShieldDraw"]):
                shield_life = shield_max
            if t >= K["ShieldDraw"]:
                charge = min(1.0, (t - K["ShieldDraw"]) / K["ShieldChargeTicks"])
            if ph == "shield2" and t >= K["ShieldDraw"] and shield_life > 0:
                shield_life -= int(shield_max / 70)                 # both players pour it on (~1.6 s to break)
                if t % 6 == 0:
                    numbers.append([bx + random.Random(t).randint(-20, 20), by - 80, 0, str(int(shield_max / 70 * 6))])
                if shield_life <= 0:
                    shield_life = 0
                    stun_shatter = tick
        elif ph == "final":
            shield_life = 0
            if path is None:
                pts = [(bx, by - BH / 2)]
                cur = pts[0]
                left = [0, 1]
                while left:
                    j = min(left, key=lambda q: math.dist(cur, (players[q][0], players[q][1] - BH / 2)))
                    left.remove(j)
                    nxt = clip(cur, (players[j][0], players[j][1] - BH / 2))   # his feet level with theirs
                    pts.append(nxt)
                    cur = nxt
                d = (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
                n = math.hypot(*d) or 1
                pts.append(clip(cur, (cur[0] + d[0] / n * K["PathOvershoot"], cur[1] + d[1] / n * K["PathOvershoot"])))
                path = pts
            if t < K["PathTelegraph"]:
                f = int(R["Charge"] + 1)
            elif t < K["PathTelegraph"] + K["FinalDashTicks"]:
                f = int(R["Dash"] if t < K["PathTelegraph"] + 3 else R["Dash"] + 1)
                total_len = sum(math.dist(path[i - 1], path[i]) for i in range(1, len(path)))
                along = total_len * (t - K["PathTelegraph"] + 1) / K["FinalDashTicks"]
                p = point_along(path, along)
                face = p[0] >= bx
                bx, by = p[0], p[1] + BH / 2
                if t == int(K["PathTelegraph"]):
                    trail_age = 0
                    for j, pl in enumerate(players):
                        if dist_to_path(path, (pl[0], pl[1] - 21)) <= K["ZHalfWidth"] + 10:
                            numbers.append([pl[0], pl[1] - 70, 0, str(int(K["FinalDamage"]))])
                            hurt[j] = tick + 40
            else:
                if t < K["PathTelegraph"] + K["FinalDashTicks"] + 7:
                    f = int(R["PostSlash"])
                elif t < K["PathTelegraph"] + K["FinalDashTicks"] + K["FinalHold"]:
                    f = int(R["PostSlash"] + 1)
                else:
                    f = int(R["Sheathe"] if t < K["PathTelegraph"] + K["FinalDashTicks"] + K["FinalHold"] + K["FinalSheathe"] / 2 else R["Sheathe"] + 1)
                by = min(float(G), by + 3)
        elif ph == "stun":
            f = int(R["Stun"] + t // 12 % 2)
            by = min(float(G), by + 3)
        elif ph == "rest":
            f = int(R["Idle"] + t // 8 % 6)
            by = min(float(G), by + 3)
            path = None if t == 19 else path
        trail_age += 1
        numbers = [[a, b - 0.6, c + 1, s] for a, b, c, s in numbers if c < 45]
        if tick % TPF:
            continue
        fr = bg.copy()
        for j, pl in enumerate(players):
            draw_player(fr, pl[0], pl[1], face_right=pl[0] < bx, hurt=tick <= hurt[j])
        if ph == "final" and path is not None:
            if t < K["PathTelegraph"]:
                pulse = 0.55 + 0.45 * math.sin(t * 0.9)
                polyline(fr, path, 1.0, 40, (163, 48, 26), 0.16 * pulse)
                polyline(fr, path, 1.0, 4, EMBER, pulse)
            else:
                trail(fr, path, trail_age)
        spr.draw(fr, f, bx, by, face)
        if shield_life > 0:
            left = shield_life / shield_max
            k = 5 if left < 0.34 else (4 if left < 0.67 else t // 6 % 4)
            N.blit_add(fr, SHIELD[k], bx - SHIELD_W // 2, by - 84 - SHIELD_H // 2, 0.85)
        if ph == "stun" and t < 20:
            for q in range(14):
                ang = q * 0.45
                rr = t * 4
                ImageDraw.Draw(fr).rectangle([bx + math.cos(ang) * rr, by - 32 + math.sin(ang) * rr, bx + math.cos(ang) * rr + 3,
                                              by - 32 + math.sin(ang) * rr + 3], fill=LILAC + (255,))
        if ph == "stun":
            for q in range(3):
                ang = t * 0.3 + q * 2.1
                ImageDraw.Draw(fr).rectangle([bx + math.cos(ang) * 14 - 2, by - BH - 10 + math.sin(ang) * 4 - 2,
                                              bx + math.cos(ang) * 14 + 2, by - BH - 10 + math.sin(ang) * 4 + 2], fill=(255, 220, 90, 255))
        if charge > 0:
            fr = haze(fr, (bx, by - BH / 2), charge, tick / 60.0)
        for a, b2, c, s in numbers:
            text(gif, fr, (int(a) - 14, int(b2)), s, fill=(255, 90, 100), big=True)
        if ph in ("shield", "final", "rest"):
            text(gif, fr, (10, 8), "6. The shield (%d life: %d%% of his) and %.0f s of charge (shortened here; the haze grows), then the path through"
                 " every player (%d ticks in ember)" % (shield_max, K["ShieldFraction"] * 100, K["ShieldChargeTicks"] / 60, K["PathTelegraph"]))
            text(gif, fr, (10, 26), "and the dash along it in %d ticks: %d (Expert) within %d px of it" % (K["FinalDashTicks"], K["FinalDamage"], K["ZHalfWidth"]))
        else:
            text(gif, fr, (10, 8), "...or break the shield first: he drops out of the charge, stunned %.0f s" % (K["StunTicks"] / 60), big=True)
        gif.push(fr)
    gif.save(out)


def point_along(pts, d):
    for i in range(1, len(pts)):
        seg = math.dist(pts[i - 1], pts[i])
        if d <= seg and seg > 0:
            k = d / seg
            return (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * k, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * k)
        d -= seg
    return pts[-1]


# ---------------------------------------------------------------------------------------------------------------------
# the death
# ---------------------------------------------------------------------------------------------------------------------
def scene_death(out):
    gif = Gif(FONT)
    spr = Sprite()
    bg = N.backdrop(None)
    stone = stone_sprite()
    shield = N.load("Content/Secrets/FundamentalShield.png")
    bx = 420.0
    motes = []
    rng = random.Random(5)
    total = int(K["DeathTicks"]) + 40
    for t in range(total):
        if t < K["DeathKneelTick"]:
            f = int(R["Stun"] + t // 10 % 2)
        elif t < K["DeathDissolveTick"]:
            f = int(R["Kneel"])
        elif t < K["DeathTicks"]:
            f = int(R["Dissolve"] + min(R["DissolveFrames"] - 1, (t - K["DeathDissolveTick"]) // 12))
        else:
            f = -1
        if K["DeathDissolveTick"] <= t < K["DeathDissolveTick"] + 72:
            for _ in range(2):
                motes.append([bx + rng.uniform(-15, 15), G - rng.uniform(0, 60), rng.uniform(-0.4, 0.4), -rng.uniform(0.8, 2.2), 0])
        for m in motes:
            m[0] += m[2]
            m[1] += m[3]
            m[4] += 1
        motes = [m for m in motes if m[4] < 60]
        if t % TPF:
            continue
        fr = bg.copy()
        N.blit(fr, stone, 120, G - 96)
        sealed = t < K["DeathTicks"]
        if sealed:
            N.blit_add(fr, shield.crop((0, 0, 132, 136)), 120 - 34, G - 96 - 40, 0.55)
        elif t < K["DeathTicks"] + 20:
            for q in range(20):
                ang = q * 0.314
                rr = (t - K["DeathTicks"]) * 5
                ImageDraw.Draw(fr).rectangle([152 + math.cos(ang) * rr, G - 48 + math.sin(ang) * rr, 152 + math.cos(ang) * rr + 3,
                                              G - 48 + math.sin(ang) * rr + 3], fill=LILAC + (255,))
            text(gif, fr, (80, G - 150), "the stone's shield breaks", fill=LILAC, big=True)
        if f >= 0:
            spr.draw(fr, f, bx, G, False)
        for m in motes:
            ImageDraw.Draw(fr).rectangle([m[0], m[1], m[0] + 2, m[1] + 2], fill=(LILAC if m[4] % 7 else WHITE) + (255,))
        text(gif, fr, (10, 8), "Death (%.1f s, the camera held): he staggers, kneels on his planted sword at %d, bows, and comes apart into the"
             " ruins' light from %d" % (K["DeathTicks"] / 60, K["DeathKneelTick"], K["DeathDissolveTick"]))
        gif.push(fr)
    gif.save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None
    jobs = [("sprite", lambda: sprite_png(OUT + "boss-bezorro-sprite.png")),
            ("intro", lambda: scene_intro(OUT + "boss-bezorro-intro.gif")),
            ("moves", lambda: scene_moves(OUT + "boss-bezorro-moves.gif")),
            ("attacks", lambda: scene_attacks(OUT + "boss-bezorro-attacks.gif")),
            ("shield", lambda: scene_shield(OUT + "boss-bezorro-shield.gif")),
            ("death", lambda: scene_death(OUT + "boss-bezorro-death.gif"))]
    for name, job in jobs:
        if only is None or name in only:
            job()


if __name__ == "__main__":
    main()
