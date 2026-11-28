"""D5 visual proofs for Cogpunk 0.5.0 (2026-11-28). Run from repo root:

    python -P tools/sim/update_0_5_0_sim.py

Generates:
  1. docs/media/2026-11-28_spare-armor-sparkler-research.png
     Static 2x/4x comparison sheet over dark & light backgrounds: redesigned Construction Worker Spare Armor (male & female
     vs Scrap Armor + icons), redesigned Sparkler icon + 4 striker-hammer frames, and centered Cogpunk '?' teaser node +
     deduplicated node icons.
  2. docs/media/2026-11-28_0.5.0-showcase.gif
     Animated 4-panel simulation using the real exported sprites and C# constants:
       - Spare Construction Armor (spinning ratchet cogs) + Sparkler held hammer striking the metal tip to fire 4 sparks
       - Hand-made Gun bullet bouncing off a wall into a spark & Scrappy Wand bolts turning into normal sparks at 15 blocks
       - Induced Combustion chain-triggering across a line of 3 enemies
       - Trash-Tr0m's new standalone Direct Scrap Ball Spit (36-tick telegraph -> lobbed TrashTr0mScrapBall without sucking)
"""
import json
import math
import os
import random
import re
from PIL import Image, ImageDraw

ROOT = os.getcwd()
LAYOUT = json.load(open(os.path.join(ROOT, "art/templates/armor_layout.json"), encoding="utf-8"))

DARK_BG = (22, 20, 32, 255)
PANEL_BG = (28, 26, 40, 255)
LIGHT_BG = (196, 210, 224, 255)
BRASS_RIM = (184, 138, 51, 255)
GOLD_TXT = (223, 185, 78, 255)
DIM_TXT = (155, 163, 175, 255)
SPARK_COLS = [(255, 250, 222, 255), (255, 199, 90, 255), (236, 113, 40, 255), (163, 48, 26, 255)]


def load_rgba(rel):
    return Image.open(os.path.join(ROOT, rel)).convert("RGBA")


def scale_nn(im, factor):
    return im.resize((im.width * factor, im.height * factor), Image.NEAREST)


def compose_armor_player(prefix_h, prefix_b, prefix_l, anim=0, walk_f=0, female=False, hide_front_arm=False):
    suf = "" if anim == 0 else f"_{anim}"
    head = load_rgba(f"Content/Scrap/Armor/{prefix_h}_Head{suf}.png")
    body = load_rgba(f"Content/Scrap/Armor/{prefix_b}_Body{suf}.png")
    legs = load_rgba(f"Content/Scrap/Armor/{prefix_l}_Legs{suf}.png")
    canvas = Image.new("RGBA", (40, 56), (0, 0, 0, 0))
    # Stand-in face skin under open-face helmets (like construction hard hat)
    skin = Image.new("RGBA", (20, 28), (0, 0, 0, 0))
    sp = skin.load()
    bob = LAYOUT["head_bob"][walk_f]
    for y in range(6, 13):
        for x in range(7, 15):
            if x in (7, 14) and y in (6, 12):
                continue
            sp[x, y + bob] = (233, 160, 107, 255) if x < 13 else (196, 104, 58, 255)
    sp[12, 8 + bob] = (238, 241, 243, 255)
    sp[13, 8 + bob] = (21, 22, 28, 255)
    skin2x = scale_nn(skin, 2)

    row_off = 2 if female else 0
    bob_px = 0 if walk_f in (7, 8, 9, 14, 15, 16) else 2
    back_arm = body.crop((2 * 40, 2 * 56, 3 * 40, 3 * 56))
    torso = body.crop((0, row_off * 56, 40, (row_off + 1) * 56))
    pauldron = body.crop((0, (row_off + 1) * 56, 40, (row_off + 2) * 56))
    front_arm = body.crop((2 * 40, 0, 3 * 40, 56))
    leg_cell = legs.crop((0, walk_f * 56, 40, (walk_f + 1) * 56))
    head_cell = head.crop((0, walk_f * 56, 40, (walk_f + 1) * 56))

    canvas.alpha_composite(back_arm, (0, bob_px - 2))
    canvas.alpha_composite(leg_cell, (0, 0))
    canvas.alpha_composite(skin2x, (0, 0))
    canvas.alpha_composite(torso, (0, bob_px - 2))
    canvas.alpha_composite(head_cell, (0, 0))
    canvas.alpha_composite(pauldron, (0, bob_px - 2))
    if not hide_front_arm:
        canvas.alpha_composite(front_arm, (0, bob_px - 2))
    return canvas


def make_static_sheet():
    w, h = 880, 420
    sheet = Image.new("RGBA", (w, h), DARK_BG)
    d = ImageDraw.Draw(sheet)
    d.rectangle([w // 2, 0, w, h], fill=LIGHT_BG)
    d.line([(w // 2, 0), (w // 2, h)], fill=BRASS_RIM, width=2)

    node_sheet = load_rgba("Content/Research/UI/ResearchNode.png")
    node_locked = node_sheet.crop((0, 0, 56, 56))
    node_ready = node_sheet.crop((0, 58, 56, 114))
    q_mark = load_rgba("Content/Research/UI/ResearchQuestion.png")
    held_sparkler = load_rgba("Content/Mechanist/Weapons/Sparkler_Held.png")

    for side, ox in ((0, 18), (1, w // 2 + 18)):
        txt = GOLD_TXT if side == 0 else (43, 26, 14, 255)
        sub = DIM_TXT if side == 0 else (46, 50, 59, 255)
        d.text((ox, 8), "Scrap vs Construction Spare Armor (Male / Female)", fill=txt)
        scrap_m = scale_nn(compose_armor_player("ScrapHelmet", "ScrapBreastplate", "ScrapLeggings", 0, 0, False), 2)
        spare_m = scale_nn(compose_armor_player("SpareHelmet", "SpareVest", "SpareBoots", 0, 0, False), 2)
        spare_f = scale_nn(compose_armor_player("SpareHelmet", "SpareVest", "SpareBoots", 1, 8, True), 2)
        sheet.alpha_composite(scrap_m, (ox + 8, 28))
        sheet.alpha_composite(spare_m, (ox + 112, 28))
        sheet.alpha_composite(spare_f, (ox + 206, 28))
        d.text((ox + 22, 144), "Scrap", fill=sub)
        d.text((ox + 120, 144), "Spare (M)", fill=sub)
        d.text((ox + 214, 144), "Spare (F)", fill=sub)

        # Icons at 2x zoom (4x art px)
        ix = ox + 308
        iy = 34
        for rel in ("Content/Scrap/Armor/SpareHelmet.png", "Content/Scrap/Armor/SpareVest.png", "Content/Scrap/Armor/SpareBoots.png"):
            ic = scale_nn(load_rgba(rel), 2)
            sheet.alpha_composite(ic, (ix, iy))
            iy += ic.height + 10

        # Sparkler redesign + 4 striker frames
        d.text((ox, 170), "Sparkler Redesign (Hammer hitting metal tip - 14 dmg)", fill=txt)
        for f, label in enumerate(("0: Strike", "1: Rebound", "2: Cocked", "3: Poised/Icon")):
            cell = scale_nn(held_sparkler.crop((0, f * 28, 48, f * 28 + 26)), 2)
            cx = ox + f * 102
            sheet.alpha_composite(cell, (cx, 192))
            d.text((cx + 4, 248), label, fill=sub)

        # Research UI centered Cogpunk '?'
        d.text((ox, 276), "Centered Cogpunk '?' Teaser Node (exact 16px X / 12px Y margin)", fill=txt)
        teaser = node_locked.copy()
        qx = (56 - q_mark.width) // 2
        qy = (56 - q_mark.height) // 2
        teaser.alpha_composite(q_mark, (qx, qy))
        sheet.alpha_composite(scale_nn(teaser, 2), (ox + 8, 298))
        sheet.alpha_composite(teaser, (ox + 136, 326))
        sheet.alpha_composite(node_ready, (ox + 206, 326))
        d.text((ox + 136, 388), "1x UI (56x56)", fill=sub)

    out = os.path.join(ROOT, "docs/media/2026-11-28_spare-armor-sparkler-research.png")
    sheet.save(out)
    print("Wrote", out)


def parse_trashtr0m_rig():
    txt = open(os.path.join(ROOT, "Content/Bosses/TrashTr0m/TrashTr0mRigData.cs"), encoding="utf-8").read()

    def const_int(name):
        m = re.search(rf"public const int {name}\s*=\s*(-?\d+);", txt)
        return int(m.group(1)) if m else 0

    def array_shorts(name):
        m = re.search(rf"{name}\s*=\s*\{{([^}}]+)\}};", txt, re.S)
        vals = [int(v.strip()) for v in m.group(1).split(",") if v.strip()]
        return [vals[i:i + 7] for i in range(0, len(vals), 7)]

    def pairs(name):
        m = re.search(rf"{name}\s*=\s*\{{([^}}]+)\}};", txt, re.S)
        vals = [int(v.strip()) for v in m.group(1).split(",") if v.strip()]
        return [(vals[i], vals[i + 1]) for i in range(0, len(vals), 2)]

    return {
        "BodyIdle0": const_int("BodyIdle0"),
        "BodyJawOpen1": const_int("BodyJawOpen1"),
        "BodyGulp0": const_int("BodyGulp0"),
        "BodySpitWind0": const_int("BodySpitWind0"),
        "BodySpitWind": const_int("BodySpitWind"),
        "BodySpit": const_int("BodySpit"),
        "BodySpitFollow": const_int("BodySpitFollow"),
        "RestFrame": const_int("RestFrame"),
        "CrawlFrames": const_int("CrawlFrames"),
        "BodyFrames": array_shorts("BodyFrames"),
        "GlowFrames": array_shorts("GlowFrames"),
        "NearFrames": array_shorts("NearFrames"),
        "FarFrames": array_shorts("FarFrames"),
        "Mouth": pairs("Mouth"),
    }


def load_pages(base):
    pages = [load_rgba(base + ".png")]
    for i in range(1, 8):
        p = os.path.join(ROOT, f"{base}_Page{i}.png")
        if os.path.exists(p):
            pages.append(Image.open(p).convert("RGBA"))
        else:
            break
    return pages


def draw_rig_layer(canvas, pages, table, frame_idx, anchor_x, anchor_y, dim=1.0):
    page, sx, sy, sw, sh, ox, oy = table[frame_idx]
    if sw <= 0 or sh <= 0 or page >= len(pages):
        return
    crop = pages[page].crop((sx, sy, sx + sw, sy + sh))
    if dim < 0.99:
        px = crop.load()
        for y in range(crop.height):
            for x in range(crop.width):
                r, g, b, a = px[x, y]
                if a:
                    px[x, y] = (int(r * dim), int(g * dim), int(b * dim), a)
    canvas.alpha_composite(crop, (int(anchor_x - ox), int(anchor_y - oy)))


def draw_spark(d, x, y, age):
    ix, iy = int(x) & ~1, int(y) & ~1
    c0 = SPARK_COLS[0 if age % 4 < 2 else 1]
    c1 = SPARK_COLS[2]
    d.rectangle([ix - 2, iy - 2, ix + 1, iy + 1], fill=c0)
    d.rectangle([ix - 4, iy, ix - 3, iy + 1], fill=c1)
    d.rectangle([ix + 2, iy, ix + 3, iy + 1], fill=c1)
    d.rectangle([ix, iy - 4, ix + 1, iy - 3], fill=c1)


def make_showcase_gif():
    rig = parse_trashtr0m_rig()
    body_pages = load_pages("Content/Bosses/TrashTr0m/TrashTr0m")
    glow_pages = load_pages("Content/Bosses/TrashTr0m/TrashTr0m_Glow")
    near_pages = load_pages("Content/Bosses/TrashTr0m/TrashTr0m_ArmNear")
    far_pages = load_pages("Content/Bosses/TrashTr0m/TrashTr0m_ArmFar")
    scrap_ball_sheet = load_rgba("Content/Bosses/TrashTr0m/Projectiles/TrashTr0mScrapBall.png")
    held_sparkler = load_rgba("Content/Mechanist/Weapons/Sparkler_Held.png")
    handmade_gun = load_rgba("Content/Scrap/Weapons/HandMadeGun.png")
    handmade_bullet = load_rgba("Content/Scrap/Weapons/HandMadeBullet.png")
    scrappy_wand = load_rgba("Content/Scrap/Weapons/ScrappyWand.png")
    scrappy_bolt = load_rgba("Content/Scrap/Weapons/ScrappyWandBolt.png")
    dummy_mob = load_rgba("Content/Junkyard/NPCs/RustCollector.png").crop((0, 0, 36, 34))

    total_ticks = 144   # 48 frames at 3 ticks/frame = 2.4 s seamless loop
    step_ticks = 3

    # Pre-simulate world state across 144 ticks
    rng = random.Random(20261128)
    sparks_p1 = []   # [x, y, vx, vy, ai0]
    bullets_p2 = []  # [x, y, vx, vy]
    sparks_p2 = []   # [x, y, vx, vy, ai0]
    bolts_p2 = []    # [x, y, vx, vy, dist]
    chain_mobs = []  # [x, y, alive, death_tick]
    sparks_p3 = []   # [x, y, vx, vy, ai0, depth]
    boss_balls = []  # [x, y, vx, vy, frame, fc]

    def reset_p3():
        return [[96, 138, True], [184, 134, True], [272, 138, True]]

    chain_mobs = reset_p3()
    # Initial spark aimed at Enemy 1 in panel 3
    sparks_p3.append([28.0, 146.0, 6.2, -0.4, 4, 0])

    frames = []
    W, H = 760, 440
    pw, ph = 368, 204

    for tick in range(total_ticks):
        # --- Panel 1: Construction Spare Armor + Sparkler firing every 48 ticks ---
        t_use = tick % 48
        if t_use == 0:
            for i in range(4):
                frac = (i / 3.0) * 2.0 - 1.0
                ang = frac * math.radians(12.0) + rng.uniform(-0.03, 0.03)
                spd = 7.5 * rng.uniform(0.94, 1.06)
                sparks_p1.append([102.0, 136.0, math.cos(ang) * spd, math.sin(ang) * spd, 4])
        next_p1 = []
        for s in sparks_p1:
            s[4] += 1
            if s[4] >= 60 or s[0] > pw - 8 or s[1] > ph - 20:
                continue
            if s[4] >= 20:
                s[2] *= 0.99
                s[3] += 0.1
            s[0] += s[2]
            s[1] += s[3]
            next_p1.append(s)
        sparks_p1 = next_p1

        # --- Panel 2: Top = Hand-made Gun bullet bouncing off wall -> spark; Bottom = Scrappy Wand 15-block spark ---
        if tick % 48 == 4:
            bullets_p2.append([64.0, 56.0, 13.5, -1.8])
        next_bul = []
        for b in bullets_p2:
            bounced = False
            for _ in range(2):
                b[0] += b[2]
                b[1] += b[3]
                if b[0] >= 286.0:  # Wall at x=286! Bounce -> becomes WandOfSparkingSpark!
                    b[0] = 286.0
                    sparks_p2.append([b[0], b[1], -6.8, b[3] * 0.4 - 0.6, 4])
                    bounced = True
                    break
            if not bounced and b[0] < pw:
                next_bul.append(b)
        bullets_p2 = next_bul

        t_wand = tick % 48
        if t_wand in (0, 4, 8):
            ang = 0.0 if t_wand == 0 else rng.uniform(-0.13, 0.13)
            bolts_p2.append([64.0, 144.0, math.cos(ang) * 13.0, math.sin(ang) * 13.0, 0.0])
        next_bolts = []
        for bl in bolts_p2:
            converted = False
            for _ in range(2):
                step = math.hypot(bl[2], bl[3])
                if bl[4] + step >= 180.0:  # scaled 15-block marker in panel space (labelled 15 blocks = 240 px)
                    rem = max(0.0, 180.0 - bl[4])
                    nx, ny = bl[2] / step, bl[3] / step
                    sx, sy = bl[0] + nx * rem, bl[1] + ny * rem
                    sparks_p2.append([sx, sy, nx * 7.2, ny * 7.2, 4])
                    converted = True
                    break
                bl[0] += bl[2]
                bl[1] += bl[3]
                bl[4] += step
            if not converted and bl[0] < pw - 6:
                next_bolts.append(bl)
        bolts_p2 = next_bolts

        next_sp2 = []
        for s in sparks_p2:
            s[4] += 1
            if s[4] >= 58 or s[0] < 8 or s[0] > pw - 8 or s[1] > ph - 18:
                continue
            if s[4] >= 20:
                s[2] *= 0.99
                s[3] += 0.1
            s[0] += s[2]
            s[1] += s[3]
            next_sp2.append(s)
        sparks_p2 = next_sp2

        # --- Panel 3: Induced Combustion chain reaction across 3 enemies ---
        if tick == 96:
            chain_mobs = reset_p3()
            sparks_p3 = [[28.0, 146.0, 6.2, -0.4, 4, 0]]
        spawned_p3 = []
        next_sp3 = []
        for s in sparks_p3:
            s[4] += 1
            if s[4] >= 56 or s[0] < 6 or s[0] > pw - 6 or s[1] > ph - 18 or s[1] < 18:
                continue
            if s[4] >= 20:
                s[2] *= 0.99
                s[3] += 0.1
            s[0] += s[2]
            s[1] += s[3]
            hit = False
            for m in chain_mobs:
                if m[2] and abs(s[0] - (m[0] + 18)) < 18 and abs(s[1] - (m[1] + 17)) < 18:
                    m[2] = False
                    hit = True
                    if s[5] + 1 <= 24:
                        # Burst 4 sparks, ensuring one flies right into the next mob so the chain is crystal clear!
                        angles = [0.02, -0.45, -2.5, 2.3]
                        for a in angles:
                            spd = 6.2 if abs(a) < 0.2 else 5.4
                            spawned_p3.append([m[0] + 18.0, m[1] + 16.0, math.cos(a) * spd, math.sin(a) * spd - 0.5, 4, s[5] + 1])
                    break
            if not hit:
                next_sp3.append(s)
        sparks_p3 = next_sp3 + spawned_p3

        # --- Panel 4: Trash-Tr0m Crawl (ticks 0..35) -> Direct SpitBall (ticks 36..101, wind-up 36t -> fires at tick 72) ---
        if tick == 72:
            # Mouth of Trash-Tr0m (left-facing on right side of panel, shooting left at target!)
            mx, my = rig["Mouth"][rig["BodySpit"]]
            bx, by = 290 + mx * 0.5, 184 + my * 0.5
            boss_balls.append([bx, by, -6.2, -4.6, 0, 0])
        next_balls = []
        for bb in boss_balls:
            bb[3] = min(bb[3] + 0.22, 12.0)
            bb[0] += bb[2]
            bb[1] += bb[3]
            bb[5] += 1
            if bb[5] >= 5:
                bb[5] = 0
                bb[4] = (bb[4] + 3) % 4
            if bb[1] < 176 and bb[0] > 10:
                next_balls.append(bb)
        boss_balls = next_balls

        if tick % step_ticks != 0:
            continue

        # === Render composite frame ===
        im = Image.new("RGBA", (W, H), DARK_BG)
        d = ImageDraw.Draw(im)

        # Panel 1 (top-left)
        p1 = Image.new("RGBA", (pw, ph), PANEL_BG)
        dp1 = ImageDraw.Draw(p1)
        dp1.rectangle([0, ph - 20, pw, ph], fill=(46, 50, 59, 255))
        dp1.text((8, 6), "1. Construction Spare Armor + Sparkler Hammer Tip", fill=GOLD_TXT)
        anim_cog = (tick // 8) % 4
        walk_f = 6 + ((tick // 4) % 14)
        pl = compose_armor_player("SpareHelmet", "SpareVest", "SpareBoots", anim_cog, walk_f, False, hide_front_arm=True)
        p1.alpha_composite(pl, (44, ph - 20 - 54))
        done = t_use / 48.0
        h_frame = 0 if done < 0.22 else (1 if done < 0.48 else (2 if done < 0.78 else 3))
        gun_cell = held_sparkler.crop((0, h_frame * 28, 48, h_frame * 28 + 26))
        p1.alpha_composite(gun_cell, (62, ph - 20 - 38))
        for s in sparks_p1:
            draw_spark(dp1, s[0], s[1], s[4])
        dp1.rectangle([0, 0, pw - 1, ph - 1], outline=BRASS_RIM, width=2)
        im.alpha_composite(p1, (8, 8))

        # Panel 2 (top-right)
        p2 = Image.new("RGBA", (pw, ph), PANEL_BG)
        dp2 = ImageDraw.Draw(p2)
        dp2.text((8, 6), "2. Hand-made Bounce Spark & Scrappy Wand (15 blk)", fill=GOLD_TXT)
        # Wall for Hand-made Gun ricochet
        dp2.rectangle([288, 26, 306, 92], fill=(79, 85, 98, 255), outline=(21, 22, 28, 255))
        p2.alpha_composite(handmade_gun, (26, 46))
        for b in bullets_p2:
            p2.alpha_composite(handmade_bullet.crop((0, 0, 12, 12)), (int(b[0]) - 6, int(b[1]) - 6))
        # Divider + 15-block dashed marker for Scrappy Wand
        dp2.line([(8, 104), (pw - 8, 104)], fill=(61, 66, 78, 255))
        for my_y in range(114, ph - 16, 8):
            dp2.line([(244, my_y), (244, my_y + 4)], fill=(140, 201, 176, 255))
        dp2.text((216, 108), "15 blocks", fill=(140, 201, 176, 255))
        p2.alpha_composite(scrappy_wand, (26, 128))
        for bl in bolts_p2:
            p2.alpha_composite(scrappy_bolt, (int(bl[0]) - 6, int(bl[1]) - 4))
        for s in sparks_p2:
            draw_spark(dp2, s[0], s[1], s[4])
        dp2.rectangle([0, 0, pw - 1, ph - 1], outline=BRASS_RIM, width=2)
        im.alpha_composite(p2, (384, 8))

        # Panel 3 (bottom-left)
        p3 = Image.new("RGBA", (pw, ph), PANEL_BG)
        dp3 = ImageDraw.Draw(p3)
        dp3.rectangle([0, ph - 20, pw, ph], fill=(46, 50, 59, 255))
        dp3.text((8, 6), "3. Induced Combustion Chain Reaction (Gen 1 -> 2 -> 3)", fill=GOLD_TXT)
        for idx, m in enumerate(chain_mobs):
            if m[2]:
                p3.alpha_composite(dummy_mob, (m[0], ph - 20 - 34))
            else:
                dp3.text((m[0] + 2, ph - 52), f"CHAIN x{idx + 1}!", fill=(255, 199, 90, 255))
        for s in sparks_p3:
            draw_spark(dp3, s[0], s[1], s[4])
        dp3.rectangle([0, 0, pw - 1, ph - 1], outline=BRASS_RIM, width=2)
        im.alpha_composite(p3, (8, 224))

        # Panel 4 (bottom-right): Trash-Tr0m Direct Scrap Ball Spit (half-scale whole-pixel crop for panel fit)
        p4 = Image.new("RGBA", (pw, ph), PANEL_BG)
        dp4 = ImageDraw.Draw(p4)
        dp4.rectangle([0, ph - 20, pw, ph], fill=(90, 58, 23, 255))
        dp4.text((8, 6), "4. Trash-Tr0m Direct Scrap Ball Spit (no suction)", fill=GOLD_TXT)

        boss_canvas = Image.new("RGBA", (pw * 2, ph * 2), (0, 0, 0, 0))
        if tick < 36:
            arm_f = (rig["RestFrame"] + (tick * rig["CrawlFrames"] // 36)) % rig["CrawlFrames"]
            body_f = rig["BodyIdle0"] + (tick // 9) % 4
        else:
            bt = tick - 36
            arm_f = rig["RestFrame"]
            if bt < 6:
                body_f = rig["BodyJawOpen1"]
            elif bt < 18:
                body_f = rig["BodyGulp0"] + (bt // 6) % 2
            elif bt < 26:
                body_f = rig["BodySpitWind0"]
            elif bt < 36:
                body_f = rig["BodySpitWind"]
            elif bt < 44:
                body_f = rig["BodySpit"]
            elif bt < 52:
                body_f = rig["BodySpitFollow"]
            else:
                body_f = rig["BodyIdle0"]

        ax, ay = 580, (ph - 20) * 2
        draw_rig_layer(boss_canvas, far_pages, rig["FarFrames"], arm_f, ax, ay, dim=0.78)
        draw_rig_layer(boss_canvas, body_pages, rig["BodyFrames"], body_f, ax, ay)
        draw_rig_layer(boss_canvas, glow_pages, rig["GlowFrames"], body_f, ax, ay)
        draw_rig_layer(boss_canvas, near_pages, rig["NearFrames"], arm_f, ax, ay)
        boss_small = boss_canvas.resize((pw, ph), Image.NEAREST)
        p4.alpha_composite(boss_small, (0, 0))

        # Furnace throat telegraph sparks during wind-up (ticks 36..71)
        if 36 <= tick < 72:
            mx, my = rig["Mouth"][body_f]
            tx, ty = int(290 + mx * 0.5), int((ph - 20) + my * 0.5)
            draw_spark(dp4, tx - (tick % 6), ty, tick)
            dp4.text((168, 28), "Telegraph (36t)", fill=(236, 113, 40, 255))

        for bb in boss_balls:
            ball_cell = scrap_ball_sheet.crop((0, bb[4] * 62, 60, bb[4] * 62 + 60)).resize((30, 30), Image.NEAREST)
            p4.alpha_composite(ball_cell, (int(bb[0]) - 15, int(bb[1]) - 15))

        dp4.rectangle([0, 0, pw - 1, ph - 1], outline=BRASS_RIM, width=2)
        im.alpha_composite(p4, (384, 224))

        frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=255))

    out_gif = os.path.join(ROOT, "docs/media/2026-11-28_0.5.0-showcase.gif")
    frames[0].save(out_gif, save_all=True, append_images=frames[1:], duration=50, loop=0, optimize=False)
    print("Wrote", out_gif, f"({len(frames)} frames)")


if __name__ == "__main__":
    make_static_sheet()
    make_showcase_gif()
