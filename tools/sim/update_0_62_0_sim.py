"""D5 proofs for 0.62.0 (Horacio's intro and cogs: update_0_58_0_sim.py; the grotto: hidden_grotto_sim.py). Run from the repo root:

    python -P tools/sim/update_0_62_0_sim.py --vanilla DIR [--only hammer,hammerpng,amber,stalactites,alarmobo,spring]

DIR holds vanilla textures exported with the FNA harness (Tiles_165, Tiles_1, NPC_488, Item_1). Every scene replays the C# line
for line with its constants read from the source (SlamSwing.cs, AmberHammer.cs, AmberHammerAmber.cs, WellPreservedSystem.cs,
StalactiteTrap.cs, FallingStalactite.cs) and the real sprites; it leaves out lighting, tile collision past a flat floor and the
network. Writes docs/media/2026-12-22_*:

    weapon-amber-hammer.png       the hammer (the user's design brought to size) beside the reference, its headless form, the
                                  thrown amber, the Ancient Amber object and its icon, over dark and light
    weapon-amber-hammer.gif       a tapped slam, a slam held to full charge (x4 since 0.63.0), the amber thrown and coming back
    secrets-well-preserved.gif    the Ancient Amber shining every 3 s (its shortest interval) and three strikes on three shines
    world-falling-stalactites.gif a player running under stalactites and icicles; one breaks off onto them, one shatters behind
    mecharmy-alarmobo-smaller.png the Annoy-o-tron (unchanged) beside the Alarm Head's Alarmobo at 0.8 of its size
    secrets-ruins-spring.png      the Fundamental Spring buff's icon
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update_0_37_0_sim as N  # noqa: E402

OUT = "docs/media/2026-12-22_"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF, SCALE = 3, 2
WP = "Content/Secrets/WellPreserved/"
SLAM = N.consts("Core/Combat/SlamSwing.cs")
HAM = N.consts(WP + "AmberHammer.cs")
AMB = N.consts(WP + "AmberHammerAmber.cs")
QUEST = N.consts(WP + "WellPreservedSystem.cs")
TRAP = N.consts("Content/Underground/StalactiteTrap.cs")
FALL = N.consts("Content/Underground/Projectiles/FallingStalactite.cs")
m = re.search(r"new\(Grip, ([\d.]+)f, ([\d.]+)f, ([\d.]+)f", open(WP + "AmberHammer.cs", encoding="utf-8").read())
HEAD_START, HEAD_END, HEAD_R = (float(v) for v in m.groups())


def save_gif(frames, path):
    pal = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(frames), len(frames) * TPF / 60, os.path.getsize(path) / 1e6))


def cave(w, h, floor):
    img = Image.new("RGBA", (w, h), (22, 20, 28, 255))
    d = ImageDraw.Draw(img)
    for y in range(0, floor, 16):
        for x in range(0 if (y // 16) % 2 == 0 else -8, w, 16):
            d.rectangle([x, y, x + 15, y + 15], fill=(34, 31, 42), outline=(28, 26, 36))
    d.rectangle([0, floor, w, h], fill=(58, 52, 60))
    d.line([0, floor, w, floor], fill=(96, 88, 96))
    return img


def rotated(img, sprite, origin, at, theta, alpha=1.0, add=False, tint=(255, 255, 255)):
    """The sprite turned by theta (radians, clockwise on screen) about its origin, the origin on `at`: as the game draws it."""
    r = int(math.hypot(sprite.width, sprite.height)) + 4
    canvas = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    canvas.alpha_composite(sprite, (r - int(origin[0]), r - int(origin[1])))
    rot = canvas.rotate(-math.degrees(theta), resample=Image.NEAREST, center=(r, r))
    if add:
        N.blit_add(img, rot, at[0] - r, at[1] - r, alpha, tint)
    else:
        N.blit(img, rot, at[0] - r, at[1] - r, alpha)


# ---- SlamSwing, line for line (facing right, upright gravity) ------------------------------------------------------------
def phase(t, a, b):
    return 0.0 if b <= a else min(1.0, max(0.0, (t - a) / (b - a)))


def ease_in(t):
    return t * t * t


def ease_out(t):
    return 1.0 - (1.0 - t) ** 3


def ground_angle():
    reach = 10.0 + (HEAD_END - HAM["Grip"])
    below = 3.0 + HEAD_R
    drop = 21.0 + 2.0                                       # the player's centre over its feet, plus 2
    r = math.hypot(reach, below)
    a = math.asin(max(-1.0, min(1.0, drop / r))) - math.atan2(below, reach)
    return max(SLAM["RestMin"], min(SLAM["RestMax"], a))


def slam_angle(done, ground):
    if done < SLAM["LiftEnd"]:
        return ground + (SLAM["RaisedAngle"] - ground) * ease_out(phase(done, 0.0, SLAM["LiftEnd"]))
    if done < SLAM["HangEnd"]:
        return SLAM["RaisedAngle"] - SLAM["HangDrift"] * phase(done, SLAM["LiftEnd"], SLAM["HangEnd"])
    if done < SLAM["ImpactAt"]:
        a = SLAM["RaisedAngle"] - SLAM["HangDrift"]
        return a + (ground - a) * ease_in(phase(done, SLAM["HangEnd"], SLAM["ImpactAt"]))
    if done < SLAM["BounceEnd"]:
        return ground - SLAM["BounceLift"] * math.sin(math.pi * phase(done, SLAM["ImpactAt"], SLAM["BounceEnd"]))
    return ground


def throw_angle(done):
    rel = HAM["ThrowReleaseAt"]
    if done < rel:
        return -2.3 + (0.35 + 2.3) * ease_in(done / rel)
    return 0.35 + (0.6 - 0.35) * ease_out(min(1.0, max(0.0, (done - rel) / (1.0 - rel))))


class Rig:
    """The player stand-in and where its hand is for an arm along `facing` (GetFrontHandPosition, Full: 10 px out, 2 up)."""

    def __init__(self, x, floor):
        self.x, self.floor = x, floor
        self.man = N.mannequin()

    def shoulder(self):
        return (self.x - 3.0, self.floor - 30.0)

    def hand(self, facing):
        sx, sy = self.shoulder()
        return (sx + 10.0 * math.cos(facing), sy + 10.0 * math.sin(facing) - 2.0)

    def draw(self, img):
        N.blit(img, self.man, self.x - self.man.width / 2, self.floor - self.man.height + 2)


def hammer_scene(v, out):
    font, small = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 12)
    W, H, FLOOR = 520, 230, 190
    # facing right the layer mirrors the sprite (0.63.0: the slab's blunt left end strikes), its origin mirrored with it
    flip = Image.FLIP_LEFT_RIGHT
    full, headless = N.load(WP + "AmberHammer.png").transpose(flip), N.load(WP + "AmberHammer_Headless.png").transpose(flip)
    glow = N.load(WP + "AmberHammer_Glow.png").transpose(flip)
    amber, amber_glow = N.load(WP + "AmberHammerAmber.png"), N.load(WP + "AmberHammerAmber_Glow.png")
    dummy = v["NPC_488"].crop((0, 0, 32, 50))
    rig = Rig(150.0, FLOOR)
    origin = (full.width - HAM["OriginX"], HAM["OriginY"])
    ground = ground_angle()
    frames = []
    numbers, dust = [], []
    state = {"shake": 0}

    def frame(t, facing, hammer, glow_k, note, smear=(), extra=None, dummy_x=290):
        img = cave(W, H, FLOOR)
        N.blit(img, dummy, dummy_x - 16, FLOOR - 50 + 2)
        for (fa, k) in smear:
            hx, hy = rig.hand(fa)
            corner = (hx - math.cos(fa) * HAM["Grip"], hy - math.sin(fa) * HAM["Grip"])
            rotated(img, full, origin, corner, fa + math.pi / 2, alpha=k)
        rig.draw(img)
        if hammer is not None:
            hx, hy = rig.hand(facing)
            corner = (hx - math.cos(facing) * HAM["Grip"], hy - math.sin(facing) * HAM["Grip"])
            rotated(img, hammer, origin, corner, facing + math.pi / 2)
            if hammer is full and glow_k > 0:
                rotated(img, glow, origin, corner, facing + math.pi / 2, alpha=glow_k, add=True, tint=(255, 232, 170))
        if extra:
            extra(img)
        for p in dust:
            ImageDraw.Draw(img).rectangle([int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1], fill=(253, 192, 77, 255))
        for (x, y, s, born, col) in numbers:
            if t - born < 40:
                N.text(img, (int(x) - 10, int(y - (t - born) * 0.6)), s, small, fill=col)
        if state["shake"] > 0:
            k = state["shake"]
            dy = int(round(math.cos(t * 2.1) * k * 0.6))
            shifted = Image.new("RGBA", img.size, (0, 0, 0, 255))
            shifted.alpha_composite(img, (0, dy) if dy >= 0 else (0, 0), (0, 0) if dy >= 0 else (0, -dy))
            img = shifted
            state["shake"] = max(0, k - 1)
        big = img.resize((W * SCALE, H * SCALE), Image.NEAREST)
        N.text(big, (12, 10), "Amber Hammer (0.63.0)", font)
        N.text(big, (12, 32), note, small)
        if t % TPF == 0:
            frames.append(big)

    def step_dust():
        for p in dust:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.25
        dust[:] = [p for p in dust if p[1] < FLOOR + 2]

    def impact(t, mult):
        hx, hy = rig.hand(ground)
        head = (hx + math.cos(ground) * (HAM["AmberAlong"] - HAM["Grip"]), FLOOR - 6)
        for i in range(int(8 + 20 * (mult - 1) / (HAM["MaxDamageMult"] - 1.0))):
            a = -math.pi * (0.15 + 0.7 * ((i * 37) % 100) / 100.0)
            s = 1.5 + 3.0 * ((i * 53) % 100) / 100.0
            dust.append([head[0], head[1], math.cos(a) * s, math.sin(a) * s])
        numbers.append((290, FLOOR - 64, str(int(HAM["Damage"] * mult)), t, (255, 110, 70) if mult > 2 else (255, 200, 120)))
        state["shake"] = int(4 + 6 * (mult - 1) / (HAM["MaxDamageMult"] - 1.0))

    t = 0
    # 1. a tap: the slam at once
    use = int(HAM["UseTime"])
    for i in range(use):
        done = 1.0 - (use - 1 - i) / use
        prev = 1.0 - (use - i) / use
        fa = slam_angle(done, ground)
        smear = [(slam_angle(1.0 - (use - 1 - i + k + 1) / use, ground), (0.4, 0.24, 0.11)[k]) for k in range(3)] \
            if SLAM["HangEnd"] <= done < SLAM["ImpactAt"] + 0.05 else ()
        if prev < SLAM["ImpactAt"] <= done:
            impact(t, 1.0)
        step_dust()
        frame(t, fa, full, 0.3, "a tap: the overhead slam at once (%d damage)" % int(HAM["Damage"]), smear)
        t += 1
    for i in range(18):
        step_dust()
        frame(t, ground, None, 0.0, "")
        t += 1
    # 2. held: the swing waits at the top of its wind-up while the attack is held, charging to MaxDamageMult in ChargeTicks
    hold = math.ceil(use * (1.0 - HAM["HoldAt"]))
    anim, charge = use, 0
    released = False
    sparks = []
    while anim > 0:
        anim -= 1
        if not released and anim <= hold:
            if charge < HAM["ChargeTicks"]:
                anim = hold
                charge += 1
            else:
                released = True
        done = 1.0 - anim / use
        prev = 1.0 - (anim + 1) / use
        fa = slam_angle(done, ground)
        k = min(1.0, charge / HAM["ChargeTicks"])
        smear = [(slam_angle(1.0 - (anim + j + 1) / use, ground), (0.4, 0.24, 0.11)[j]) for j in range(3)] \
            if released and SLAM["HangEnd"] <= done < SLAM["ImpactAt"] + 0.05 else ()
        if released and prev < SLAM["ImpactAt"] <= done:
            impact(t, 1.0 + (HAM["MaxDamageMult"] - 1.0) * k)
        if not released and charge % 6 == 0:
            hx, hy = rig.hand(fa)
            hd = (hx + math.cos(fa) * (HAM["AmberAlong"] - HAM["Grip"]), hy + math.sin(fa) * (HAM["AmberAlong"] - HAM["Grip"]))
            dust.append([hd[0] + (charge * 13 % 40) - 20, hd[1] + (charge * 7 % 20) - 10, 0.0, -0.9])
        step_dust()
        mult = 1.0 + (HAM["MaxDamageMult"] - 1.0) * k
        note = "held: it waits at the top and charges (%d%%)" % int(100 * mult) if not released else \
            "let go: the slam comes down for x%.1f damage and x%.1f knockback" % (mult, 1.0 + (HAM["MaxKnockbackMult"] - 1.0) * k)
        frame(t, fa, full, 0.3 + 0.7 * k, note, smear)
        t += 1
    for i in range(18):
        step_dust()
        frame(t, ground, None, 0.0, "")
        t += 1
    # 3. the throw: the amber flies off at the cursor, strikes and turns back; the hammer is headless till it is caught
    tu = int(HAM["ThrowUseTime"])
    proj = None
    dummy_x = 420
    hit = False
    for i in range(tu + 60):
        done = min(1.0, (i + 1) / tu)
        prev = i / tu
        fa = throw_angle(done)
        if proj is None and prev < HAM["ThrowReleaseAt"] <= done:
            hx, hy = rig.hand(fa)
            hd = (hx + math.cos(fa) * (HAM["AmberAlong"] - HAM["Grip"]), hy + math.sin(fa) * (HAM["AmberAlong"] - HAM["Grip"]))
            aim = (dummy_x - hd[0], (FLOOR - 26) - hd[1])
            n = math.hypot(*aim) or 1.0
            proj = {"x": hd[0], "y": hd[1], "vx": aim[0] / n * HAM["ThrowSpeed"], "vy": aim[1] / n * HAM["ThrowSpeed"], "back": False,
                    "t": 0, "rot": 0.0, "caught": False}
        if proj and not proj["caught"]:
            proj["t"] += 1
            if not proj["back"]:
                if proj["t"] >= AMB["OutTicks"]:
                    proj["back"] = True
                if not hit and abs(proj["x"] - dummy_x) < 30 and abs(proj["y"] - (FLOOR - 26)) < 30:
                    hit = True
                    proj["back"] = True
                    numbers.append((dummy_x, FLOOR - 64, str(int(round(HAM["Damage"] * HAM["ThrowDamageMult"]))), t, (255, 200, 120)))
            else:
                hx, hy = rig.x, FLOOR - 21
                dx, dy = hx - proj["x"], hy - proj["y"]
                n = math.hypot(dx, dy) or 1.0
                proj["vx"] += (dx / n * AMB["ReturnSpeed"] - proj["vx"]) * AMB["ReturnEase"]
                proj["vy"] += (dy / n * AMB["ReturnSpeed"] - proj["vy"]) * AMB["ReturnEase"]
                if n < AMB["CatchRange"]:
                    proj["caught"] = True
            proj["x"] += proj["vx"]
            proj["y"] += proj["vy"]
            proj["rot"] += AMB["Spin"] * (1 if proj["vx"] >= 0 else -1)
        out_now = proj is not None and not proj["caught"]
        in_use = i < tu

        def extra(img, p=proj, o=out_now):
            if p and o:
                rotated(img, amber, (amber.width / 2, amber.height / 2), (p["x"], p["y"]), p["rot"])
                rotated(img, amber_glow, (amber.width / 2, amber.height / 2), (p["x"], p["y"]), p["rot"], alpha=0.7, add=True, tint=(255, 232, 170))
        step_dust()
        note = "right click: the amber flies off, strikes (x1.25) and comes back" if out_now or i < tu // 2 else "caught: the hammer has its head again"
        frame(t, fa, (headless if out_now else full) if in_use else None, 0.3, note, extra=extra, dummy_x=dummy_x)
        t += 1
        if proj and proj["caught"] and i > tu + 6:
            break
    save_gif(frames, out)


def hammer_png(out):
    font = ImageFont.truetype(FONT, 14)
    ref = N.load("art/artifacts/amber_hammer/amber_hammer_reference.png")
    ref = ref.crop(ref.getbbox() if ref.getbbox() else (0, 0, ref.width, ref.height))
    sprite = N.load(WP + "AmberHammer.png")
    parts = [N.load(WP + n) for n in ("AmberHammer_Headless.png", "AmberHammerAmber.png", "AncientAmberIcon.png")]
    tile = N.load(WP + "AncientAmberTile.png")
    obj = Image.new("RGBA", (80, 48), (0, 0, 0, 0))
    for r in range(3):
        for c in range(5):
            obj.alpha_composite(tile.crop((c * 18, r * 18, c * 18 + 16, r * 18 + 16)), (c * 16, r * 16))
    big = sprite.resize((sprite.width * 3, sprite.height * 3), Image.NEAREST)
    ref_h = big.height
    ref_s = ref.resize((int(ref.width * ref_h / ref.height), ref_h), Image.NEAREST)
    W = 20 + ref_s.width + 30 + big.width + 30 + 520
    H = 60 + ref_h + 20
    sheet = Image.new("RGBA", (W, H), (24, 22, 32, 255))
    N.text(sheet, (12, 10), "Amber Hammer: the user's design (left) and the sprite (84 x 146 px, shown 3x), its parts and the Ancient Amber", font)
    x = 20
    sheet.alpha_composite(ref_s, (x, 50))
    x += ref_s.width + 30
    for bg, y in (((40, 42, 56), 50),):
        cell = Image.new("RGBA", big.size, bg + (255,))
        cell.alpha_composite(big)
        sheet.alpha_composite(cell, (x, y))
    x += big.width + 30
    y = 50
    for im, label in ((parts[0], "headless (the amber thrown)"), (parts[1], "the thrown amber"), (obj, "the Ancient Amber (5 x 3 tiles)"),
                      (parts[2], "its research icon")):
        b2 = im.resize((im.width * 2, im.height * 2), Image.NEAREST) if im.height < 100 else im
        for k, bg in enumerate(((40, 42, 56), (176, 196, 212))):
            cell = Image.new("RGBA", b2.size, bg + (255,))
            cell.alpha_composite(b2)
            sheet.alpha_composite(cell, (x + k * (b2.width + 8), y))
        N.text(sheet, (x, y + b2.height + 2), label, ImageFont.truetype(FONT, 12))
        y += b2.height + 24
        if y > H - 60:
            y = 50
            x += 2 * (b2.width + 8) + 20
    sheet.save(out)
    print(out, sheet.size)


def amber_scene(v, out):
    font, small = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 12)
    W, H, FLOOR = 400, 200, 160
    tile, glow_t = N.load(WP + "AncientAmberTile.png"), N.load(WP + "AncientAmberTile_Glow.png")

    def assemble(sheet):
        obj = Image.new("RGBA", (80, 48), (0, 0, 0, 0))
        for r in range(3):
            for c in range(5):
                obj.alpha_composite(sheet.crop((c * 18, r * 18, c * 18 + 16, r * 18 + 16)), (c * 16, r * 16))
        return obj
    obj, glow = assemble(tile), assemble(glow_t)
    hammer = N.load(WP + "AmberHammer.png")
    pick = v["Item_1"]
    man = N.mannequin()
    ax, ay = 220, FLOOR - 48 + 2
    interval, shine = int(QUEST["IntervalMin"]), int(QUEST["ShineTicks"])
    shines = [40 + k * interval for k in range(int(QUEST["Needed"]))]
    strikes = [s + 6 for s in shines]
    count, done_at = 0, None
    frames, dust, numbers = [], [], []
    total = shines[-1] + 110
    for t in range(total):
        last = max([s for s in shines if s <= t], default=-999)
        u = t - last
        strength = 0.0 if u >= shine or u < 0 else (u / 4.0 if u < 4 else 1.0 if u < 12 else 1.0 - (u - 12) / (shine - 12.0))
        if t in strikes and done_at is None:
            count += 1
            if count >= QUEST["Needed"]:
                done_at = t
                for i in range(40):
                    a = -math.pi * ((i * 41) % 100) / 100.0
                    s = 1.0 + 4.0 * ((i * 29) % 100) / 100.0
                    dust.append([ax + 40, ay + 20, math.cos(a) * s, math.sin(a) * s - 1.5])
            numbers.append((ax + 40, ay - 10, "%d / %d" % (count, int(QUEST["Needed"])), t))
        img = cave(W, H, FLOOR)
        if done_at is None:
            N.blit(img, obj, ax, ay)
            N.blit_add(img, glow, ax, ay, 0.22 + 0.78 * strength, (255, 236, 170))
        else:
            bob = math.sin((t - done_at) * 0.08) * 3
            N.blit(img, hammer, ax + 40 - hammer.width / 4, ay - 30 + bob - hammer.height / 4 + 40) if False else None
            hs = hammer.resize((hammer.width // 2 * 1, hammer.height // 2 * 1), Image.NEAREST) if False else hammer
            N.blit(img, hs, ax + 40 - hs.width / 2, FLOOR - hs.height - 6 + bob)
        N.blit(img, man, ax - 34 - man.width / 2, FLOOR - man.height + 2)
        swing = min(strikes, key=lambda s: abs(t - s))
        if 0 <= t - swing + 6 < 12 and done_at is None or (done_at is not None and 0 <= t - done_at + 6 < 12):
            a = -100 + 120 * min(1.0, (t - swing + 6) / 12.0)
            rp = pick.rotate(-a, resample=Image.NEAREST, expand=True)
            N.blit(img, rp, ax - 30 - rp.width / 2 + 8, FLOOR - 42 - rp.height / 2)
        for p in dust:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.2
        dust[:] = [p for p in dust if p[1] < FLOOR + 2]
        for p in dust:
            ImageDraw.Draw(img).rectangle([int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1], fill=(247, 107, 32, 255))
        for (x, y, s, born) in numbers:
            if t - born < 50:
                N.text(img, (int(x) - 14, int(y - (t - born) * 0.4)), s, small, fill=(253, 192, 77))
        big = img.resize((W * SCALE, H * SCALE), Image.NEAREST)
        N.text(big, (12, 10), "Well Preserved: the Ancient Amber shines 0.4 s every 3-6 s (here 3 s, the shortest)", font)
        N.text(big, (12, 32), "one pickaxe strike on each of three shines in a row; off the beat, twice in one shine or a shine let pass resets", small)
        if done_at is not None:
            N.text(big, (12, 52), "the amber shatters: the Amber Hammer falls out (an artifact: once per world)", small, fill=(253, 192, 77))
        if t % TPF == 0:
            frames.append(big)
    save_gif(frames, out)


def stalactite_scene(v, out):
    font, small = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 12)
    W, H, CEIL, FLOOR = 440, 200, 40, 176
    sheet, stone = v["Tiles_165"], v["Tiles_1"]
    man = N.mannequin()

    def bg():
        img = Image.new("RGBA", (W, H), (22, 20, 28, 255))
        for x in range(0, W, 16):
            for y in range(0, CEIL, 16):
                img.alpha_composite(stone.crop((18, 18, 34, 34)), (x, y))
            img.alpha_composite(stone.crop((18, 0, 34, 16)), (x, FLOOR))
            img.alpha_composite(stone.crop((18, 18, 34, 34)), (x, FLOOR + 16))
        return img
    # (column x in px, frameX, height): stone two-tall, an icicle, a small one, a stone two-tall
    hanging = [[112, 54, 2], [208, 0, 2], [288, 72, 1], [352, 72, 2]]
    drops = {1: 62, 3: 118}                                     # which break off and on which tick (the scan's roll, scripted)
    falling = []
    frames, dust, numbers = [], [], []
    px = 40.0
    for t in range(170):
        px = min(W - 30.0, px + 2.4)
        for idx, at in list(drops.items()):
            if t == at:
                x, fx, h = hanging[idx]
                falling.append({"x": x + 8, "y": CEIL + (h - 1) * 16 + 8, "vy": 0.0, "fx": fx, "h": h, "done": False})
                hanging[idx] = None
        for f in falling:
            if f["done"]:
                continue
            f["vy"] = min(FALL["MaxFall"], f["vy"] + FALL["Gravity"])
            f["y"] += f["vy"]
            if abs(f["x"] - px) < 15 and f["y"] + 8 > FLOOR - 42 and f["y"] - 8 < FLOOR:
                f["done"] = True
                numbers.append((px, FLOOR - 56, str(int(TRAP["ExpertDamage"])), t))
            elif f["y"] + 8 >= FLOOR:
                f["done"] = True
            if f["done"]:
                for i in range(8):
                    a = -math.pi * (0.1 + 0.8 * i / 7)
                    dust.append([f["x"], min(f["y"], FLOOR - 2), math.cos(a) * 2.0, math.sin(a) * 2.5, f["fx"] < 54])
        img = bg()
        for s in hanging:
            if s:
                x, fx, h = s
                for k in range(h):
                    fy = (0 if k == 0 else 18) if h == 2 else 72
                    img.alpha_composite(sheet.crop((fx, fy, fx + 16, fy + 16)), (x, CEIL + k * 16))
        for f in falling:
            if f["done"]:
                continue
            top = f["y"] - 8 - (f["h"] - 1) * 16
            for k in range(f["h"]):
                fy = (0 if k == 0 else 18) if f["h"] == 2 else 72
                N.blit(img, sheet.crop((f["fx"], fy, f["fx"] + 16, fy + 16)), f["x"] - 8, top + k * 16)
        N.blit(img, man, px - man.width / 2, FLOOR - man.height + 2)
        for p in dust:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.25
        dust[:] = [p for p in dust if p[1] < FLOOR + 2]
        for p in dust:
            ImageDraw.Draw(img).rectangle([int(p[0]), int(p[1]), int(p[0]) + 1, int(p[1]) + 1], fill=(200, 230, 255, 255) if p[4] else (150, 150, 160, 255))
        for (x, y, s, born) in numbers:
            if t - born < 40:
                N.text(img, (int(x) - 8, int(y - (t - born) * 0.5)), s, small, fill=(255, 90, 70))
        big = img.resize((W * SCALE, H * SCALE), Image.NEAREST)
        N.text(big, (12, 10), "Falling stalactites (0.62.0): a stalactite or icicle over a passing player may break off", font)
        N.text(big, (12, 32), "1 in %d every %d ticks while one hangs over a player (here the rolls are scripted); %d damage in Expert"
               % (int(TRAP["OneIn"]), int(TRAP["ScanEvery"]), int(TRAP["ExpertDamage"])), small)
        if t % TPF == 0:
            frames.append(big)
    save_gif(frames, out)


def alarmobo_png(out):
    font = ImageFont.truetype(FONT, 13)
    import importlib
    R = N.consts("Content/MechArmy/MechArmyRigData.cs")

    def compose(prefix, cw, ch):
        sheets = [N.load(prefix + s + ".png") for s in ("_Far", "", "_Near")]
        beacon = N.load(prefix + "_Beacon.png")
        im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        for s in sheets:
            im.alpha_composite(s.crop((0, 0, cw, ch)))
        im.alpha_composite(beacon.crop((0, 0, cw, ch)))
        return im
    old = compose("Content/MechArmy/NPCs/AnnoyOTron", int(R["AnnoyCellWidth"]), int(R["AnnoyCellHeight"]))
    new = compose("Content/MechArmy/Minions/AlarmoboMinion", int(R["AlarmoboCellWidth"]), int(R["AlarmoboCellHeight"]))
    W = 40 + 4 * (old.width + 20) + 40
    sheet = Image.new("RGBA", (max(W + 200, 760), 260), (24, 22, 32, 255))
    N.text(sheet, (10, 8), "The Annoy-o-tron (unchanged) and the Alarm Head's Alarmobo (0.62.0: redrawn at 0.8 of its size), 3x", font)
    x = 20
    for im, label in ((old, "Annoy-o-tron"), (new, "Alarmobo")):
        big = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
        for k, bg in enumerate(((40, 42, 56), (176, 196, 212))):
            cell = Image.new("RGBA", big.size, bg + (255,))
            cell.alpha_composite(big)
            sheet.alpha_composite(cell, (x, 40 + (200 - big.height) - 10))
            x += big.width + 10
        N.text(sheet, (x - 2 * (big.width + 10), 240), label, font)
        x += 30
    sheet.save(out)
    print(out, sheet.size)


def spring_png(out):
    font = ImageFont.truetype(FONT, 13)
    icon = N.load("Content/Secrets/Water/FundamentalSpringBuff.png")
    big = icon.resize((icon.width * 4, icon.height * 4), Image.NEAREST)
    sheet = Image.new("RGBA", (700, 190), (24, 22, 32, 255))
    N.text(sheet, (10, 8), "Fundamental Spring (0.62.0): the buff the Fundamental Ruins' water gives, 4x (and 1x)", font)
    for k, bg in enumerate(((40, 42, 56), (176, 196, 212))):
        cell = Image.new("RGBA", (big.width + 16, big.height + 16), bg + (255,))
        cell.alpha_composite(big, (8, 8))
        sheet.alpha_composite(cell, (20 + k * 160, 40))
    sheet.alpha_composite(icon, (360, 80))
    N.text(sheet, (400, 80), "mana as the Mana Regeneration Potion,", font)
    N.text(sheet, (400, 98), "+25 and a faster delay (the Band)", font)
    sheet.save(out)
    print(out, sheet.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--only", default="hammer,hammerpng,amber,stalactites,alarmobo,spring")
    a = ap.parse_args()
    only = set(a.only.split(","))
    v = {n: N.load(os.path.join(a.vanilla, n + ".png")) for n in ("Tiles_165", "Tiles_1", "NPC_488", "Item_1")
         if os.path.exists(os.path.join(a.vanilla, n + ".png"))}
    if "hammerpng" in only:
        hammer_png(OUT + "weapon-amber-hammer.png")
    if "hammer" in only:
        hammer_scene(v, OUT + "weapon-amber-hammer.gif")
    if "amber" in only:
        amber_scene(v, OUT + "secrets-well-preserved.gif")
    if "stalactites" in only:
        stalactite_scene(v, OUT + "world-falling-stalactites.gif")
    if "alarmobo" in only:
        alarmobo_png(OUT + "mecharmy-alarmobo-smaller.png")
    if "spring" in only:
        spring_png(OUT + "secrets-ruins-spring.png")


if __name__ == "__main__":
    main()
