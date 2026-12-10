"""D5 proofs for 0.34.0 (2026-12-10): offline simulations with the real sprites and the C# constants (read from the sources).

    python -P tools/sim/update_0_34_0_sim.py --nova-frames DIR [--out docs/media] [--only behemoth,nova,sheet]

Writes:
    2026-12-10_summon-jade-behemoth.gif    the Jade Behemoth's cycle (Content/Research/Summons/JadeSpirit.cs, UpdateBehemoth): its coin
                                           bursts over the player, it leaps to its post behind them and lands, braces, holds its
                                           beam on the enemy for 300 ticks (a hit every 10, the curse every 3rd hit: three stacks turn
                                           it to jade), then recharges for 90 with steam off its crystals, and braces again
    2026-12-10_research-jade-nova.gif      the Jade Nova cast by a player with a jade summon: the shader's frames rendered through
                                           tModLoader's own FNA (--nova-frames: one PNG per tick of the burst's 36, from the
                                           JadeNova.fxc the mod loads) added onto the scene; every enemy the front reaches within 20
                                           tiles turns to jade, the ones beyond stay; the recharge's icon after
    2026-12-10_summon-jade-behemoth-frames.png   the sheet's four frames and the glow, 4x over dark and light, with the reference

Simulations: no lighting, a flat floor, no netcode. The laser shader's soft aura round the beam (Core/Visuals/LaserShaderSystem)
is drawn as additive bands, not by its shader; the enemies are the Rust Collector's sprite; the player is the sims' mannequin.
"""
import argparse
import math
import os
import random
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "promo"))
import stage as S  # noqa: E402
import make_teaser as M  # noqa: E402
import update_2026_11_25_sim as U  # noqa: E402

BR = S.consts("Content/Research/Summons/JadeBehemothRigData.cs")
BR_ARRAYS = S.arrays("Content/Research/Summons/JadeBehemothRigData.cs")
CORE_DX = BR_ARRAYS["CoreDX"]
CORE_DY = BR_ARRAYS["CoreDY"]
JS = S.consts("Content/Research/Summons/JadeSpirit.cs")
JC = S.consts("Content/Gems/JadeCurseNPC.cs")
JN = S.consts("Content/Research/Summons/JadeNova.cs")
RADIUS = S.consts("Content/Elites/EliteEffects.cs")["AuraRadius"]
RC = S.consts("Content/Junkyard/NPCs/RustCollector.cs")
COIN_DAMAGE = S.consts("Content/Research/Summons/JadeCoin.cs")["Damage"]
spirit_source = (Path(S.ROOT) / "Content/Research/Summons/JadeSpirit.cs").read_text(encoding="utf-8")
behemoth_index = int(re.search(r"Behemoth = (\d+)", spirit_source)[1])
form_damage = re.search(r"FormDamage = \{([^}]+)\}", spirit_source)[1].split(",")
FORM_DAMAGE_BEHEMOTH = float(form_damage[behemoth_index].strip().removesuffix("f"))

STEP = 3
JADE = (96, 214, 150)
GOLD = (255, 224, 150)


def number(img, x, y, s, age, rgb):
    if 0 <= age < 40:
        dark = tuple(int(c * 0.6) for c in rgb)
        t = S.text(s, 11, "plain", rgb, dark, (21, 22, 28))
        S.blit(img, S.faded(t, min(1.0, (40 - age) / 12.0)), int(x) - t.width // 2, int(y - age * 0.8))


def enemy():
    sheet = S.load("Content/Junkyard/NPCs/RustCollector.png")
    fh = sheet.height // int(RC["FrameCount"])
    return sheet.crop((0, 0, sheet.width, fh))           # faces left (towards a player on its left)


def cells(path, cell_w, cell_h, stride, n):
    sheet = S.load(path)
    return [sheet.crop((0, k * stride, cell_w, k * stride + cell_h)) for k in range(n)]


# ================================================================================================
# The behemoth
# ================================================================================================
def behemoth_frame(landed, land_ticks, has_target, cycle, tick):
    if not landed:
        return int(BR["Air"])
    if land_ticks > 0:
        return int(BR["Brace0"]) + 1 if land_ticks > 8 else int(BR["Cool"]) + 2 if land_ticks > 4 else int(BR["Idle"])
    if not has_target:
        return int(BR["Idle"]) + (tick // 8) % int(BR["IdleFrames"])
    brace, fire, recharge = int(JS["BehemothBrace"]), int(JS["BehemothFire"]), int(JS["BehemothRecharge"])
    if cycle < brace:
        return int(BR["Brace0"]) + min(int(BR["BraceFrames"]) - 1, cycle * int(BR["BraceFrames"]) // brace)
    if cycle < brace + fire:
        return int(BR["Fire"]) + ((cycle - brace) // 5) % int(BR["FireFrames"])
    r = cycle - brace - fire
    return int(BR["Cool"]) + min(int(BR["CoolFrames"]) - 1, r * int(BR["CoolFrames"]) // recharge)


def behemoth_glow(landed, has_target, cycle, tick):
    if not landed or not has_target:
        return 0.45
    brace, fire, recharge = JS["BehemothBrace"], JS["BehemothFire"], JS["BehemothRecharge"]
    if cycle < brace:
        return 0.45 + 0.55 * cycle / brace
    if cycle < brace + fire:
        return 0.88 + 0.12 * math.sin(tick / 60 * 9)
    cool = (cycle - brace - fire) / recharge
    return 0.12 + 0.33 * cool * cool


def draw_charge(img, start, cycle, spark_sheet):
    brace = JS["BehemothBrace"]
    t = max(0.0, min(1.0, cycle / brace))
    stage = int(BR["SparkCharge0"]) if t < 0.5 else int(BR["SparkCharge0"]) + 1
    size, sstride = int(BR["SparkSize"]), int(BR["SparkStride"])
    orb = spark_sheet.crop((0, stage * sstride, size, stage * sstride + size))
    S.blit_add(img, orb, round(start[0] - size / 2), round(start[1] - size / 2), 0.35 + 0.65 * t)


def draw_beam(img, start, angle, length, tick, beam_sheet, spark_sheet):
    """The thick core-centered beam as the game draws it (JadeBehemothBeam + JadeBehemothSpark over the wide Fel-jade aura)."""
    d = (math.cos(angle), math.sin(angle))
    aura = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ad = ImageDraw.Draw(aura)
    end = (start[0] + d[0] * length, start[1] + d[1] * length)
    for width, alpha in ((56, 26), (38, 50), (24, 90)):
        r = width / 2.0
        s0 = (start[0] + d[0] * r * 0.55, start[1] + d[1] * r * 0.55)
        ad.line([s0, end], fill=(72, 224, 92, alpha), width=width)
        ad.ellipse([s0[0] - r, s0[1] - r, s0[0] + r, s0[1] + r], fill=(72, 224, 92, alpha // 2))
    S.blit_add(img, aura, 0, 0, 0.88)

    seg, bh, frames, stride = int(BR["BeamSegmentLength"]), int(BR["BeamHeight"]), int(BR["BeamFrames"]), int(BR["BeamStride"])
    f0 = tick // int(BR["BeamFrameTicks"])
    ilen = int(length) & ~1
    if ilen >= 2:
        strip_im = Image.new("RGBA", (ilen, bh), (0, 0, 0, 0))
        t, piece = 0, 0
        while t < ilen and piece < 96:
            w = min(seg, ilen - t) & ~1
            if w < 2:
                break
            f = (f0 - piece) % frames
            src = beam_sheet.crop((0, f * stride, w, f * stride + bh))
            strip_im.alpha_composite(src, (t, 0))
            t += seg
            piece += 1
        turned, pv = M.rotated(strip_im, angle, (0, bh / 2))
        S.blit_add(img, turned, round(start[0] - pv[0]), round(start[1] - pv[1]), 1.0)

    size, sframes, sstride = int(BR["SparkSize"]), int(BR["SparkFrames"]), int(BR["SparkStride"])
    sf = tick // int(BR["SparkFrameTicks"]) % sframes
    star = spark_sheet.crop((0, sf * sstride, size, sf * sstride + size))
    S.blit_add(img, star, round(start[0] - size / 2), round(start[1] - size / 2), 0.78)
    S.blit_add(img, star, round(end[0] - size / 2), round(end[1] - size / 2), 1.0)


def behemoth_gif(out):
    W, H, FLOOR = 640, 250, 222
    body = cells("Content/Research/Summons/JadeBehemoth.png", int(BR["CellWidth"]), int(BR["CellHeight"]), int(BR["Stride"]), int(BR["Frames"]))
    glow = cells("Content/Research/Summons/JadeBehemoth_Glow.png", int(BR["CellWidth"]), int(BR["CellHeight"]), int(BR["Stride"]), int(BR["Frames"]))
    coin = cells("Content/Research/Summons/JadeSpirit_Coin.png", int(JS["CoinCell"]), int(JS["CoinCell"]), int(JS["CoinCell"]) + 2, int(JS["CoinFrames"]))
    burst = cells("Content/Research/Summons/JadeSpirit_Burst.png", int(JS["BurstCell"]), int(JS["BurstCell"]), int(JS["BurstCell"]) + 2, int(JS["BurstFrames"]))
    beam_sheet = S.load("Content/Research/Summons/JadeBehemothBeam.png")
    spark_sheet = S.load("Content/Research/Summons/JadeBehemothSpark.png")
    foe = enemy()
    rng = random.Random(4)
    px = 250                                            # the player
    ex = 560                                            # the enemy
    wall = W - 14
    morph, transform = 0, int(JS["TransformTicks"])
    x, bottom, vx, vy = float(px), float(FLOOR - 40), 0.0, 0.0      # the spirit's bottom centre (the coin floats over the head)
    landed, land_ticks, cycle = False, 0, 0
    burst_left, flipped = 0, False
    angle = None
    span = JS["BehemothBrace"] + JS["BehemothFire"] + JS["BehemothRecharge"]
    hits, stacks, stone_until, ward_until = {}, 0, -1, -1
    popups, puffs, frames = [], [], []
    for tick in range(560):
        # the coin spins up and bursts into the behemoth
        if morph < transform:
            morph += 1
            if morph == transform // 2:
                burst_left, flipped = int(JS["BurstTicks"]), True
        awake = morph >= transform
        if awake:
            ground = vy >= 0 and bottom >= FLOOR
            vy = min(vy + JS["BehemothGravity"], JS["BehemothMaxFall"])
            if not ground:
                post = px - (JS["BehemothPost"])
                vx = max(-JS["BehemothLeap"], min(JS["BehemothLeap"], (post - x) * 0.12))
                landed = False
            else:
                vx *= 0.8
                if not landed:
                    landed, land_ticks = True, int(JS["BehemothLandTicks"])
                    for k in range(8):
                        puffs.append([x + rng.uniform(-40, 40), FLOOR - 2, rng.uniform(-1.5, 1.5), -rng.uniform(0.2, 1.0), 0])
                if land_ticks > 0:
                    land_ticks -= 1
            x += vx
            bottom += vy
            if bottom >= FLOOR:
                bottom, vy = float(FLOOR), 0.0
        frame = behemoth_frame(landed, land_ticks, True, cycle, tick)
        bx, by = round(x) & ~1, round(bottom) & ~1
        core = (bx + BR["CoreX"] + CORE_DX[frame], by + BR["CoreY"] + CORE_DY[frame])
        target = (ex, FLOOR - foe.height / 2)
        firing = False
        if awake and landed and land_ticks == 0:
            goal = math.atan2(target[1] - core[1], target[0] - core[0])
            if angle is None:
                angle = goal
            delta = (goal - angle + math.pi) % (2 * math.pi) - math.pi
            angle += max(-JS["BehemothTurn"], min(JS["BehemothTurn"], delta))
            cycle = (cycle + 1) % span
            firing = JS["BehemothBrace"] <= cycle < JS["BehemothBrace"] + JS["BehemothFire"]
            if firing and (tick - hits.get("last", -99)) >= JS["BehemothHitInterval"]:
                hits["last"] = tick
                n = hits.get("n", 0)
                hits["n"] = n + 1
                stone = tick < stone_until
                popups.append((ex + rng.uniform(-8, 8), FLOOR - foe.height - 4, str(int(COIN_DAMAGE * FORM_DAMAGE_BEHEMOTH)), tick, GOLD))
                if n % int(JS["BehemothCurseEvery"]) == 0 and not stone and tick >= ward_until:
                    stacks += 1
                    if stacks >= JC["Stacks"]:
                        stacks, stone_until, ward_until = 0, tick + int(JC["PetrifyTicks"]), tick + int(JC["WardTicks"])
            r = cycle - JS["BehemothBrace"] - JS["BehemothFire"]
            if 0 <= r < 40 and r % 4 == 0:
                puffs.append([x - 18 + rng.uniform(-10, 10), bottom - BR["CellHeight"] + 8, rng.uniform(-0.4, 0.4), -1.2, 0])
        for p in puffs:
            p[0] += p[2]
            p[1] += p[3]
            p[4] += 1
        puffs = [p for p in puffs if p[4] < 40]
        if burst_left > 0:
            burst_left -= 1
        if tick % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        d = ImageDraw.Draw(img)
        d.rectangle([wall, 30, W, FLOOR], fill=(60, 52, 70, 255))
        U.put_player(img, px, FLOOR, 0, True)
        fr = foe
        if tick < stone_until:
            fr = S.tinted(foe, JADE, 0.75)
        elif stacks:
            fr = S.tinted(foe, JADE, 0.18 * stacks)
        S.blit(img, fr, ex - fr.width // 2, FLOOR - fr.height + 2)
        if morph < transform // 2:
            c = coin[(tick // max(1, int(JS["CoinTurnTicks"]) - morph // 2)) % len(coin)]
            S.blit(img, c, round(x - c.width / 2), round(bottom - c.height / 2))
        else:
            b = body[frame]
            g = glow[frame]
            at = (bx - b.width // 2, by - b.height)
            S.blit(img, b, *at)
            S.blit_add(img, g, at[0], at[1], behemoth_glow(landed and land_ticks == 0, True, cycle, tick))
            if firing:
                length = (wall - core[0]) / max(0.2, math.cos(angle))
                draw_beam(img, core, angle, length, tick, beam_sheet, spark_sheet)
            elif awake and landed and land_ticks == 0 and cycle < JS["BehemothBrace"]:
                draw_charge(img, core, cycle, spark_sheet)
        if burst_left > 0:
            k = min(int(JS["BurstFrames"]) - 1, (int(JS["BurstTicks"]) - burst_left) * int(JS["BurstFrames"]) // int(JS["BurstTicks"]))
            bb = burst[k]
            S.blit_add(img, bb, round(x - bb.width / 2), round(bottom - BR["CellHeight"] / 2 - bb.height / 2), 1.0)
        for p in puffs:
            a = max(0, 150 - p[4] * 4)
            if a:
                d.ellipse([p[0] - 3 - p[4] * 0.1, p[1] - 3, p[0] + 3 + p[4] * 0.1, p[1] + 3], fill=(170, 176, 180, a))
        for (pxx, pyy, s, born, rgb) in popups:
            number(img, pxx, pyy, s, tick - born, rgb)
        state = "coin bursting" if not awake else "leaping to its post" if not landed else "landing" if land_ticks else \
            "brace" if cycle < JS["BehemothBrace"] else "beam %.1f s / 5.0" % ((cycle - JS["BehemothBrace"]) / 60) \
            if firing else "recharging %.1f s / 1.5" % ((cycle - JS["BehemothBrace"] - JS["BehemothFire"]) / 60)
        U.label(img, "Jade Behemoth: lands behind its owner, beam 5 s, recharge 1.5 s", 6, 4)
        curse = "turned to jade" if tick < stone_until else ("warded" if tick < ward_until else "curse %d/%d" % (stacks, JC["Stacks"]))
        U.label(img, "%s   enemy: %s   %d a hit (%g x %g)" % (
            state, curse, int(COIN_DAMAGE * FORM_DAMAGE_BEHEMOTH), COIN_DAMAGE, FORM_DAMAGE_BEHEMOTH), 6, 18)
        frames.append(img)
    U.save_gif(frames, out, scale=1)


# ================================================================================================
# The Jade Nova
# ================================================================================================
def nova_gif(out, frames_dir):
    W, H, FLOOR = 800, 420, 380
    life = int(JN["Life"])
    burst = [S.load(os.path.join(frames_dir, "f%03d.png" % k)) for k in range(life + 1)]
    quad = burst[0].width
    foe = enemy()
    body = cells("Content/Research/Summons/JadeBehemoth.png", int(BR["CellWidth"]), int(BR["CellHeight"]), int(BR["Stride"]), int(BR["Frames"]))
    px = 400
    foes = [dict(x=px + dx, stone=-1) for dx in (-360, -250, -140, 120, 230, 300, 390)]
    cast = 24
    icon = S.load("Content/Research/Summons/JadeNovaCooldown.png")
    frames = []
    for tick in range(cast + life + 90):
        age = tick - cast
        if 0 <= age <= life:
            v = 1 - min(1.0, age / life * 1.15)
            front = RADIUS * (1 - v * v * v) + 8
            centre = (px, FLOOR - 21)
            for f in foes:
                if f["stone"] < 0:
                    nx = min(max(centre[0], f["x"] - foe.width / 2), f["x"] + foe.width / 2)
                    ny = min(max(centre[1], FLOOR - foe.height), FLOOR)
                    if math.hypot(nx - centre[0], ny - centre[1]) <= front:
                        f["stone"] = tick
        if tick % STEP:
            continue
        img = U.backdrop(floor=FLOOR, w=W, h=H)
        S.blit(img, body[0], px - 84 - body[0].width // 2, FLOOR - body[0].height)      # the jade summon out: a behemoth
        U.put_player(img, px, FLOOR, 0, True)
        for f in foes:
            fr = foe if f["x"] > px else S.mirror(foe)
            if f["stone"] >= 0:
                fr = S.tinted(fr, JADE, 0.75)
            S.blit(img, fr, f["x"] - fr.width // 2, FLOOR - fr.height + 2)
        if 0 <= age <= life:
            S.blit_add(img, burst[age], px - quad // 2, FLOOR - 21 - quad // 2, 1.0)
        if age >= 0:
            S.blit(img, icon, W - 44, 40)
            U.label(img, "%d s" % max(0, 120 - age // 60), W - 46, 76)
        ring = ImageDraw.Draw(img)
        if age < 0:
            ring.ellipse([px - RADIUS, FLOOR - 21 - RADIUS, px + RADIUS, FLOOR - 21 + RADIUS], outline=(90, 110, 160, 255))
        U.label(img, "Jade Nova (its key, a jade summon out): enemies within 20 tiles (%d px) turn to jade" % RADIUS, 6, 4)
        U.label(img, "the burst: JadeNova.fxc rendered through tModLoader's own FNA; 120 s recharge (top right)", 6, 18)
        frames.append(img)
    U.save_gif(frames, out, scale=1)


def sheet_png(out):
    """Proof sheet at 3x (6x art px) over dark, light, and glow rows, with the user's reference beside key poses and loop wrap pairs."""
    z = 3
    body = cells("Content/Research/Summons/JadeBehemoth.png", int(BR["CellWidth"]), int(BR["CellHeight"]), int(BR["Stride"]), int(BR["Frames"]))
    glow = cells("Content/Research/Summons/JadeBehemoth_Glow.png", int(BR["CellWidth"]), int(BR["CellHeight"]), int(BR["Stride"]), int(BR["Frames"]))
    picks = (
        (0,  "0 idle start"),
        (3,  "3 idle breath"),
        (5,  "5 idle wrap->0"),
        (6,  "6 air leap"),
        (8,  "8 brace charge"),
        (10, "10 fire recoil"),
        (13, "13 fire hold"),
        (16, "16 cool dim"),
        (19, "19 cool ready"),
    )
    cw, ch = body[0].width * z // 2, body[0].height * z // 2
    ref = S.load("art/research/reference/jade_behemoth.jpg").convert("RGBA").crop((100, 15, 1380, 905))
    ref = ref.resize((ref.width * (ch * 2 + 10) // ref.height, ch * 2 + 10), Image.LANCZOS)
    cols = len(picks)
    out_img = Image.new("RGBA", (ref.width + 24 + cols * (cw + 10), ch * 3 + 56), (26, 28, 36, 255))
    out_img.alpha_composite(ref, (6, 20))
    U.label(out_img, "reference concept", 6, 4)
    for col, (idx, name) in enumerate(picks):
        x0 = ref.width + 20 + col * (cw + 10)
        big = body[idx].resize((cw, ch), Image.NEAREST)
        dark = Image.new("RGBA", (cw, ch), (38, 40, 52, 255))
        dark.alpha_composite(big)
        light = Image.new("RGBA", (cw, ch), (204, 214, 228, 255))
        light.alpha_composite(big)
        gl = Image.new("RGBA", (cw, ch), (10, 12, 16, 255))
        gl.alpha_composite(glow[idx].resize((cw, ch), Image.NEAREST))
        out_img.alpha_composite(dark, (x0, 20))
        out_img.alpha_composite(light, (x0, 30 + ch))
        out_img.alpha_composite(gl, (x0, 40 + 2 * ch))
        U.label(out_img, name, x0, 4)
    out_img.save(out)
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--nova-frames")
    ap.add_argument("--only", default="behemoth,nova,sheet")
    args = ap.parse_args()
    for key in args.only.split(","):
        key = key.strip()
        if key == "behemoth":
            behemoth_gif(os.path.join(args.out, "2026-12-10_summon-jade-behemoth.gif"))
        elif key == "nova":
            nova_gif(os.path.join(args.out, "2026-12-10_research-jade-nova.gif"), args.nova_frames)
        elif key == "sheet":
            sheet_png(os.path.join(args.out, "2026-12-10_summon-jade-behemoth-frames.png"))


if __name__ == "__main__":
    main()
