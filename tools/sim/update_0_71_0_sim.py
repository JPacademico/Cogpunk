"""D5 proofs for Cogpunk 0.71.0: Bezorro a third smaller, the armors' walks drawn again, the parry. Run from the repo root:

    python -P tools/sim/update_0_71_0_sim.py --trace DIR --vanilla DIR --before DIR [--only size,walks,...] [--contacts DIR]

--trace: the server test's save folder (tools/server-test --only bezorro --record: trace_hall.json, trace_riposte.jsonl). --vanilla: vanilla
textures as PNG (Armor_Head/Body/Legs_*, Dust, Tiles_1). --before: a folder with 0.70.0's Content (its armor sheets; Bezorro's, drawn again by the
generator kept in art/bosses/bezorro/previous/0-70-0).

    boss-bezorro-frames.png    before and now beside a player, and his every frame
    armor-walks.gif            Terraria's own walks, ours before, ours now, one step at a time together
    mechanist-parry.gif        his Z parried and answered: the mod's own code on a server, tick by tick, drawn by ParryLayers' rules
    mechanist-parry-close.gif  the guard, the parry and a miss up close: ParryPlayer's clocks and SlowMotion.Speed ported
His fight's GIFs are update_0_70_0_sim.py's (the same recording, the same drawing), run again; so is the Rhino Helmet's.

Left out: lighting, most dust, sound, the camera's punch, and the glide the game draws between a slowed thing's steps.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_70_0_sim as bz  # noqa: E402
from update_0_65_0_sim import blit, load, snap, vanilla  # noqa: E402
from update_0_66_0_sim import cached, shade, turned  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base = bz.base
PARRY = "Content/Mechanist/Parry/"
N = consts(PARRY + "ParrySystem.cs", PARRY + "ParryPlayer.cs", PARRY + "ParryLayers.cs")
SLOW = consts("Core/Systems/SlowMotion.cs")
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


def font(size):
    return ImageFont.truetype(base.FONT, size)


def save(frames, name, args, ms=50, contact=()):
    path = "%s/%s_%s.gif" % (args.out, base.DATE, name)
    pal = [f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=ms, loop=0, optimize=True, disposal=1)
    print(path, len(frames), "frames, %.1f s, %.2f MB" % (len(frames) * ms / 1000, os.path.getsize(path) / 1e6))
    if args.contacts and contact:
        w, h = frames[0].size
        cols = 4 if w < 700 else 2
        sheet = Image.new("RGB", (w * cols, h * ((len(contact) + cols - 1) // cols)))
        for i, k in enumerate(contact):
            sheet.paste(frames[min(k, len(frames) - 1)].convert("RGB"), (i % cols * w, i // cols * h))
        sheet.save(os.path.join(args.contacts, name + ".png"))


# ================================================================================================
# Bezorro: 0.70.0's size and this one's
# ================================================================================================
def old_bezorro(frame, before):
    folder = os.path.join(before, bz.BZ)
    tables = cached("old tables", lambda: base.tables(folder + "BezorroRigData.cs"))
    img = Image.new("RGBA", (420, 380), bz.GROUND + (255,))
    x, y, box = 230, 340, [420, 380, 0, 0]
    for plane in ("Far", "Body", "Glow", "Light"):
        sx, sy, w, h, ox, oy = plane_cell(tables[plane + "Frames"], frame)
        if w <= 0:
            continue
        im = cached(("old sheet", plane), lambda: load(folder + "Bezorro" + bz.PLANES[plane] + ".png")).crop((sx, sy, sx + w, sy + h))
        blit(img, im, x - ox, y - oy, add=1.0 if plane == "Light" else 0.0)
        box = [min(box[0], x - ox), min(box[1], y - oy), max(box[2], x - ox + w), max(box[3], y - oy + h)]
    return img, box


def plane_cell(table, frame):
    row = table[frame * bz_stride(table):(frame + 1) * bz_stride(table)]
    return row[1], row[2], row[3], row[4], row[5], row[6]


def bz_stride(table):
    return 7


def cut(got, pad=4, height=None, foot=None):
    img, b = got
    top = foot - height if height else b[1] - pad
    return img.crop((b[0] - pad, top, b[2] + pad, (foot or b[3]) + 6))


@scene
def scene_size(args):
    """Both sizes on one floor beside a player, five moments; then every frame."""
    moments = (("Idle", 0), ("Guard", 0), ("Steep", 2), ("Thrust", 1), ("Stun", 0))
    tall = 236
    player = Image.new("RGBA", (52, tall + 6), bz.GROUND + (255,))
    player.alpha_composite(ap.compose(*jaeger(), 0, [0] * 20, skin=True), (6, tall - 58 + 2))
    before = [cut(old_bezorro(int(bz.R[k]) + e, args.before), height=tall, foot=340) for k, e in moments]
    now = [cut(bz.new_bezorro(int(bz.R[k]) + e), height=tall, foot=270) for k, e in moments]

    def high(cell):
        px = cell.convert("RGB").load()
        rows = [y for y in range(cell.height) if any(px[x, y] != bz.GROUND for x in range(cell.width))]
        return rows[-1] - rows[0] + 1
    a, b = high(before[0]), high(now[0])
    rows = [("Bezorro", []), ("Before (0.70.0): %d px tall, beside a player" % a, [player] + before),
            ("Now: %d px tall, %d%% smaller" % (b, round(100 - 100 * b / a)), [player] + now)]
    seen = 0
    for title, names in bz.GROUPS:
        frames = [int(bz.R[n]) + k for n in names for k in range(int(bz.R.get(n + "Frames", 1)))]
        seen += len(frames)
        rows.append(("%s (%d)" % (title, len(frames)), bz.row_of(frames)))
    print("frames shown", seen, "of", int(bz.R["Frames"]), "heights", a, b)
    bz.poster("boss-bezorro-frames", rows, 1720, args)


# ================================================================================================
# the armors' walks
# ================================================================================================
C = "Content/"
OURS = (("Brass", C + "Mechanist/Armor/BrassHelmet_Head", C + "Mechanist/Armor/BrassChestplate_Body", C + "Mechanist/Armor/BrassGreaves_Legs"),
        ("Polished", C + "Mechanist/Armor/PolishedHelmet_Head", C + "Mechanist/Armor/PolishedChestplate_Body", C + "Mechanist/Armor/PolishedPants_Legs"),
        ("Jaeger", C + "MechArmy/Armor/JaegerHelmet_Head", C + "MechArmy/Armor/JaegerChestplate_Body", C + "MechArmy/Armor/JaegerGreaves_Legs"),
        ("Law", C + "OldBrassTown/Items/LawHat_Head", C + "OldBrassTown/Items/LawVest_Body", C + "OldBrassTown/Items/LawBoots_Legs"),
        ("Scrap", C + "Scrap/Armor/ScrapHelmet_Head", C + "Scrap/Armor/ScrapBreastplate_Body", C + "Scrap/Armor/ScrapLeggings_Legs"),
        ("Spare", C + "Scrap/Armor/SpareHelmet_Head", C + "Scrap/Armor/SpareVest_Body", C + "Scrap/Armor/SpareBoots_Legs"),
        ("Tyrant", C + "Bosses/TarTyrant/Armor/TyrantSkull_Head", C + "Bosses/TarTyrant/Armor/TyrantCape_Body", C + "Bosses/TarTyrant/Armor/TyrantSandals_Legs"),
        ("Cog Cultist", C + "CogCultists/Armor/CogCultistHood_Head", C + "CogCultists/Armor/CogCultistRobes_Body", C + "CogCultists/Armor/CogCultistRobes_Legs"),
        ("Jade robe", None, C + "Gems/Items/JadeRobe_Body", C + "Gems/Items/JadeRobe_Legs"),
        ("Rainbow robe", None, C + "Research/Armor/RainbowRobe_Body", C + "Research/Armor/RainbowRobe_Legs"))
THEIRS = (("Copper", 1, 1, 1), ("Molten", 9, 9, 9), ("Titanium", None, 56, 51), ("Hallowed", 43, 24, 23), ("Iron", None, 2, 2), ("Silver", None, 3, 3),
          ("Gold", None, 4, 4), ("Amethyst robe", None, 58, 91), ("Topaz robe", None, 59, 92), ("Emerald robe", None, 61, 94))      # the skirts vanilla pairs them with


def jaeger():
    return cached("jaeger", lambda: [load(p + ".png") for p in OURS[2][1:]])


def walker(row, name, sheets, frame):
    return cached(("walker", row, name, frame), lambda: ap.compose(*sheets, frame, [0] * 20, skin=True))


@scene
def scene_walks(args):
    none = Image.new("RGBA", (40, 1120))
    vanilla_sets = [(n, [vanilla("Armor_Head_%d" % h) if h else none, vanilla("Armor_Body_%d" % b), vanilla("Armor_Legs_%d" % l)]) for n, h, b, l in THEIRS]
    ours = [(n, [load(p + ".png") if p else none for p in paths]) for n, *paths in OURS]
    old = [(n, [load(p + ".png" if not os.path.exists(os.path.join(args.before, p + ".png")) else os.path.join(args.before, p + ".png")) if p else none for p in paths])
           for n, *paths in OURS]
    rows = (("Terraria", vanilla_sets), ("Ours before", old), ("Ours now", ours))
    z, w, h, head = 3, 46, 66, 24
    left = 0
    tile = bz.framed([[False] * 4] + [[True] * 4] * 2, vanilla("Tiles_1"), (150, 148, 166)).crop((16, 16, 32, 24))
    frames = []
    for k in range(14):
        img = Image.new("RGB", (left + w * z * len(OURS), (h * z + head) * 3), (58, 64, 86))
        d = ImageDraw.Draw(img)
        shift = round(k * 80 / 14) % 16                       # vanilla's stride: 8 of its walk clock a frame, 1.3 of it a px (6.15 px a frame)
        for r, (title, sets) in enumerate(rows):
            top = r * (h * z + head)
            strip = Image.new("RGBA", (w * len(sets), h), (58, 64, 86, 255))
            for x in range(-1, w * len(sets) // 16 + 2):
                strip.alpha_composite(tile, (max(0, x * 16 - shift), h - 8)) if x * 16 - shift >= 0 else strip.alpha_composite(tile.crop((shift - x * 16, 0, 16, 8)), (0, h - 8)) if x * 16 - shift > -16 else None
            for i, (name, sheets) in enumerate(sets):
                strip.alpha_composite(walker(title, (i, name), sheets, 6 + k), (i * w + 3, h - 8 - 58 + 2))
            img.paste(strip.resize((strip.width * z, h * z), Image.NEAREST).convert("RGB"), (left, top + head))
            d.rectangle((0, top, img.width, top + head - 1), fill=(30, 33, 45))
            d.text((8, top + 3), title, fill=(236, 214, 112), font=font(15))
            for i, (name, _) in enumerate(sets):
                x = left + (i + 0.5) * w * z
                if i:
                    d.text((x - d.textlength(name, font=font(13)) / 2, top + 5), name, fill=(206, 212, 226), font=font(13))
                else:
                    d.text((x + 24 - d.textlength(name, font=font(13)) / 2 + (18 if r else 0), top + 5), name, fill=(206, 212, 226), font=font(13))
        frames.append(img)
    save(frames, "armor-walks", args, contact=(0, 3))



# ================================================================================================
# the parry: ParryPlayer.PostUpdate's arms, ParryLayers
# ================================================================================================
ROWS = {"Full": 0, "ThreeQuarters": 1}
FRONT, BACK = (15, 28), (26, 28)                               # the shoulders, facing right, in the 40 x 56 frame


def posed(front, back, sword=None):
    """The player facing right, both arms turned about their shoulders as a composite arm is: feet at (60, 94) of a 120 x 110 picture."""
    head, body, legs = jaeger()
    img, ox, oy = Image.new("RGBA", (120, 110)), 40, 38

    def arm(col, stretch, rotation, pivot):
        for sheet in (ap.skin_cell, lambda c, r: ap.cell(body, c, r)):
            turned(img, sheet(col, ROWS[stretch]), pivot, (ox + pivot[0], oy + pivot[1]), rotation)
    arm(8, back[0], back[1], BACK)
    for layer in (ap.skin_from_mask(ap._layout()["legs"][0]), ap.strip_frame(legs, 0), ap.skin_cell(0, 0), ap.cell(body, 0, 0), ap.cell(body, 1, 1), ap.stand_in_head(0),
                  ap.strip_frame(head, 0)):
        img.alpha_composite(layer, (ox, oy))
    if sword is not None:                                      # held at the end of the front arm, its blade along `sword`
        blade = load("Content/Mechanist/Weapons/CogspringSword.png")
        hx, hy = ox + FRONT[0] + math.cos(sword) * 12, oy + FRONT[1] + math.sin(sword) * 12
        turned(img, blade, (10, blade.height - 10), (int(hx), int(hy)), sword + math.pi / 4)
    arm(7, front[0], front[1], FRONT)
    img.alpha_composite(ap.cell(body, 0, 1), (ox, oy))
    return img


def stance(guard, ward, swing):
    if swing > 0:                                              # a directional swing, over the head and down
        t = swing * swing * (3 - 2 * swing)
        a = -2.5 + 3.0 * t
        return cached(("swing", round(a, 1)), lambda: posed(("Full", round(a, 1) - math.pi / 2), ("Full", -0.4), round(a, 1)))
    if guard > 0:
        return cached("guard", lambda: posed(("ThreeQuarters", -2.25), ("Full", -1.75)))
    opened = int(N["WardTicks"]) - ward
    if ward > 0 and opened < N["OpenArmTicks"]:
        t = 1 - opened / N["OpenArmTicks"]
        t = 1 - t * t
        return cached(("open", opened), lambda: posed(("Full", -2.6 + 2.25 * t), ("Full", -1.75 + 0.55 * t)))
    return cached("stand", lambda: posed(("Full", 0.0), ("Full", 0.0)))


def ring_frame(guard, ward, fold):
    """ParryArt.RingFrame."""
    guards, wards, folds = int(N["GuardFrames"]), int(N["WardFrames"]), int(N["FoldFrames"])
    if guard > 0:
        return min(guards - 1, (int(N["WindowTicks"]) - guard) // (int(N["WindowTicks"]) // guards))
    if ward > 0:
        return guards + min(wards - 1, (int(N["WardTicks"]) - ward) // (int(N["WardTicks"]) // wards))
    return -1 if fold < 0 or fold >= N["FoldTicks"] else guards + wards + min(folds - 1, fold // (int(N["FoldTicks"]) // folds))


def cell_of(name, cell, columns, frame):
    sheet, c = cached(("parry", name), lambda: load(PARRY + name + ".png")), int(cell)
    x, y = frame % columns * (c + 2), frame // columns * (c + 2)
    return sheet.crop((x, y, x + c, y + c))


def draw_parry(img, x, feet, face, guard, ward, fold, burst, angle, swing):
    """The ring, the player, the burst and its star, the player's middle at (x, feet - 21)."""
    y = feet - 21
    f = ring_frame(guard, ward, fold)
    if f >= 0:
        blit(img, cell_of("ParryRing", N["RingCell"], int(N["RingColumns"]), f), x - 52, y - 52)
    body = stance(guard, ward, swing)
    blit(img, body if face == 1 else ImageOps.mirror(body), x - 60, feet + 2 - 96 + 2)
    if 0 <= burst < N["BurstTicks"]:
        blit(img, cell_of("ParryBurst", N["BurstCell"], int(N["BurstColumns"]), min(int(N["BurstFrames"]) - 1, burst * int(N["BurstFrames"]) // int(N["BurstTicks"]))), x - 96, y - 96)
        star = burst // int(N["StarFrameTicks"])
        if star < N["StarFrames"]:
            blit(img, cell_of("ParryStar", N["StarCell"], int(N["StarFrames"]), star), int(x + math.cos(angle) * N["StarDistance"]) - 40, int(y + math.sin(angle) * N["StarDistance"]) - 40)


def words(img, x, y, text, colour, size=11):
    lay = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(lay)
    f = font(size)
    d.fontmode = "1"
    w = d.textlength(text, font=f)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.text((x - w / 2 + dx, y + dy), text, fill=(20, 16, 24, 255), font=f)
    d.text((x - w / 2, y), text, fill=colour + (255,), font=f)
    img.alpha_composite(lay)


@scene
def scene_parry(args):
    """The recording: the guard, what the stand-in's own side worked out, the slow motion as the server ran it."""
    state = {"burst": -1, "said": [], "ward": 0}

    def draw_player(scene, row, tape):
        pr = row.get("pr") or [0, 0, 0, 0, 0]
        x, y = scene.at(*row["p"][:2])
        draw_parry(scene.img, snap(x), snap(y), row["p"][4], pr[0], pr[1], -1, state["burst"], pr[2], pr[3])
        for t, tx, ty, text, colour in state["said"]:
            sx, sy = scene.at(tx, ty)
            words(scene.img, sx, sy - min(t, 20) * 0.8, text, colour, 12)

    def effects(scene, z, tape, old, plain=bz.effects):
        plain(scene, z, tape, old)
        row = tape.rows[state["at"]]
        pr = row.get("pr") or [0, 0, 0, 0, 0]
        state["at"] += 1
        state["burst"] = 0 if pr[1] and not state["ward"] else state["burst"] + 1 if state["burst"] >= 0 else -1
        state["said"] = [(t + 1, *rest) for t, *rest in state["said"] if t < 40]
        px, py = row["p"][:2]
        if pr[1] and not state["ward"]:
            state["said"].append((0, px, py - 66, "Parry!", (255, 226, 140)))
            scene.shake = 5
            for k in range(14):
                a = pr[2] + scene.rng.uniform(-0.8, 0.8)
                s = scene.rng.uniform(3, 9)
                scene.spray(px + math.cos(pr[2]) * 34 - 4, py - 21 + math.sin(pr[2]) * 34 - 4, 8, 8, 57 if k % 3 else 269, math.cos(a) * s, math.sin(a) * s, life=24)
        if pr[4]:
            state["said"].append((0, z["x"], z["y"] - 96, str(pr[4]), (255, 160, 80)))
            scene.burst(z["x"], z["y"] - 60, 10, 4, (57, 27))
        state["ward"] = pr[1]
    kept = bz.draw_player, bz.effects
    first, last = 22, 160
    state["at"] = first
    bz.draw_player, bz.effects = draw_player, effects
    try:
        bz.play("mechanist-parry", args, [("riposte", first, last)], size=(440, 272), still=8, focus=lambda r, z: (r["p"][0] + 40, -104),
                texts=(("riposte", 0, 53, "His Z is coming"), ("riposte", 53, 63, "Guard up: 0.33 s"), ("riposte", 63, 87, "Parried: no damage, and time slows"),
                       ("riposte", 87, 104, "Nothing can hurt you for 0.5 s"), ("riposte", 104, 400, "The parry recharges for 30 s")))
    finally:
        bz.draw_player, bz.effects = kept


def speed(tick, total, low):
    """SlowMotion.Speed."""
    if tick >= total:
        return 1.0
    ease_in, ease_out = min(int(SLOW["EaseInTicks"]), total // 3), min(int(SLOW["EaseOutTicks"]), total - min(int(SLOW["EaseInTicks"]), total // 3))
    if tick < ease_in:
        t = 1 - (tick + 1) / (ease_in + 1)
    elif tick >= total - ease_out:
        t = (tick - (total - ease_out) + 1) / (ease_out + 1)
    else:
        return low
    return low + (1 - low) * t * t * (3 - 2 * t)


@scene
def scene_parry_close(args):
    """Left: an arrow parried. Right: nothing came. The clocks as ParryPlayer runs them, held with the slow motion on the left."""
    zoom, w, h, press, total = 3, 150, 150, 18, 150
    icon = load(PARRY + "ParryRecharge.png")
    frames = []
    sides = [dict(hit=True, guard=0, ward=0, fold=-1, burst=-1, slow=-1, held=0.0, cool=0, ax=w + 188.0, said=-1), dict(hit=False, guard=0, ward=0, fold=-1, burst=-1, slow=-1, held=0.0, cool=0, ax=9999.0, said=-1)]
    for k in range(total):
        for s in sides:
            for clock in ("fold", "burst", "said"):
                s[clock] += 1 if s[clock] >= 0 else 0
            step = True
            if s["slow"] >= 0:
                s["held"] += speed(s["slow"], int(N["SlowMotionTicks"]), SLOW["ZoneSpeed"])
                s["slow"] = s["slow"] + 1 if s["slow"] + 1 < N["SlowMotionTicks"] else -1
                step = s["held"] >= 1
                s["held"] -= 1 if step else 0
            if not step:
                continue
            s["ward"] = max(0, s["ward"] - 1)
            if s["guard"]:
                s["guard"] -= 1
                if not s["guard"]:
                    s["fold"] = 0
            s["cool"] = max(0, s["cool"] - 1)
            if k == press:
                s["guard"], s["cool"] = int(N["WindowTicks"]), int(N["CooldownTicks"])
            s["ax"] -= 8
            if s["guard"] and s["hit"] and abs(s["ax"] - w / 2) < 22:
                s.update(guard=0, ward=int(N["WardTicks"]), burst=0, slow=0, held=0.0, said=0)
        if k % TPF:
            continue
        img = Image.new("RGB", (w * zoom * 2 + 6, h * zoom + 64), (30, 33, 45))
        for i, s in enumerate(sides):
            small = Image.new("RGBA", (w, h), (62, 70, 98, 255) if i == 0 else (74, 82, 108, 255))
            ImageDraw.Draw(small).rectangle((0, h - 26, w, h), fill=(48, 44, 58, 255))
            ImageDraw.Draw(small).rectangle((0, h - 26, w, h - 25), fill=(92, 86, 104, 255))
            draw_parry(small, w // 2, h - 28, 1, s["guard"], s["ward"], s["fold"], s["burst"], 0.0, 0)
            if -20 < s["ax"] < w + 20:                          # an arrow, going left
                d = ImageDraw.Draw(small)
                x, y = snap(s["ax"]), h - 28 - 24
                d.rectangle((x, y, x + 21, y + 1), fill=(150, 104, 62, 255))
                d.polygon([(x - 6, y), (x, y - 4), (x, y + 5)], fill=(206, 212, 222, 255))
                d.rectangle((x + 18, y - 4, x + 25, y + 5), fill=(236, 238, 242, 255))
                d.rectangle((x + 16, y, x + 25, y + 1), fill=(150, 104, 62, 255))
            if 0 <= s["said"] < 45:
                words(small, w // 2, h - 28 - 86 - min(s["said"], 14) * 0.6, "Parry!", (255, 226, 140), 13)
            img.paste(small.resize((w * zoom, h * zoom), Image.NEAREST).convert("RGB"), (i * (w * zoom + 6), 64))
            d = ImageDraw.Draw(img)
            x = i * (w * zoom + 6)
            what = ("Guard up: %.2f s left, no attacking" % (s["guard"] / 60) if s["guard"] else "Invincible: %.2f s left%s" % (s["ward"] / 60, ", time slowed" if s["slow"] >= 0 else "") if s["ward"]
                    else "The window closed on nothing" if s["cool"] and not s["hit"] else "Free to act" if s["cool"] else "Key pressed as the blow comes" if s["hit"] else "Key pressed too soon")
            d.text((x + 12, 10), what, fill=(236, 214, 112), font=font(18))
            if s["cool"]:
                img.paste(icon.convert("RGB"), (x + w * zoom - 46, 10), icon.split()[3])
                t = "%d s" % math.ceil(s["cool"] / 60)
                d.text((x + w * zoom - 54 - d.textlength(t, font=font(15)), 34), t, fill=(206, 212, 226), font=font(15))
        frames.append(img)
    save(frames, "mechanist-parry-close", args, contact=(5, 7, 9, 10, 11, 12, 14, 17, 21, 26, 32, 40))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--before", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    base.ARGS = args
    random.seed(1)
    for name in args.only.split(",") if args.only else SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
