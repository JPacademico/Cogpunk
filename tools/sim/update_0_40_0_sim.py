"""D5 proofs for the 0.40.0 batch (user, 2026-12-14), from the real sprites and the C# constants.

    python -P tools/sim/update_0_40_0_sim.py water   # docs/media/2026-12-14_biome-ruins-water.gif
    python -P tools/sim/update_0_40_0_sim.py homing  # docs/media/2026-12-14_accessory-star-platinum-homing.gif

water: a pool in the Fundamental Ruins (FundamentalBrickTile, framed by tools/sim/terrain.py) drawn with RuinsWaterStyle the
  way vanilla draws water (decompiled LiquidRenderer: 16 animation frames, surface cells on top; a background pass at full
  opacity behind the entities, the front pass at 60% after them, so the water is see-through for what stands in it), a
  RuinsWaterfallStyle pour from a ledge (16 frames: the stream and its lip) splashing RuinsSplash droplets, and a player in
  Scrap armor wading in it.
homing: Star Platinum on two vanilla homing styles (StarPlatinumHoming.PreAI / PostAI, MaxSteer and MinSpeed from the C#):
  the proportional homing of the Chlorophyte Bullet (velocity = (velocity x 7 + direction x speed) / 8, decompiled AI_001)
  and a turn-capped homing (0.06 rad a tick, as bees and souls turn). Each volley fires the same shot twice: one without the
  roll (grey, it homes on the enemy's centre) and one with it (gold: its velocity is turned back by the angle between the
  centre and the mark before the AI, forward after it, so the AI steers it at the mark). The enemy bobs; a Star of Honor star
  is lodged off its centre with its 24 px weak spot (StarOfHonor.WeakSpotRadius). Tallies count weak-spot hits.
Leaves out: lighting, liquid flow and edge smoothing, wind, the real enemy sprite (a block), dust physics.
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import consts, Gif, TPF  # noqa: E402
import armor_preview as ap  # noqa: E402
from terrain import load_frames, render  # noqa: E402

FONT = "C:/Windows/Fonts/arialbd.ttf"
K_HOME = consts("Content/OldBrassTown/Accessories/StarPlatinumHoming.cs")
K_STAR = consts("Content/OldBrassTown/Accessories/StarOfHonor.cs")
WATER_OPACITY, WATER_FRAME_TICKS, FALL_FRAME_TICKS = 0.6, 10, 6


def scene_water(out):
    cols, rows = 40, 15
    ledge_y, pool_top, floor_y = 5, 9, 13
    grid = []
    water = set()
    for y in range(rows):
        row = ""
        for x in range(cols):
            solid = (y >= floor_y or (x <= 2 or x >= cols - 3) and y >= 2
                     or (3 <= x <= 9 and ledge_y <= y <= ledge_y + 1)
                     or (x <= 9 and y >= pool_top - 1 and x <= 4))
            if not solid and 5 <= x <= cols - 4 and pool_top <= y < floor_y:
                water.add((x, y))
            row += "#" if solid else "."
        grid.append(row)
    meta = load_frames("art/templates/terrain_exposure.json")
    bricks = render(grid, {"#": Image.open("Content/Secrets/Ruins/Tiles/FundamentalBrickTile.png").convert("RGBA")}, meta, seed=9)
    sheet = Image.open("Content/Secrets/Water/RuinsWaterStyle.png").convert("RGBA")
    fall = Image.open("Content/Secrets/Water/RuinsWaterfallStyle.png").convert("RGBA")
    splash = Image.open("Content/Secrets/Water/RuinsSplash.png").convert("RGBA")
    w, h = cols * 16, rows * 16
    back = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(back)
    for y in range(h):
        t = y / h
        d.line([0, y, w, y], fill=(int(40 - 16 * t), int(30 - 12 * t), int(72 - 30 * t), 255))
    for x in range(56, w - 48, 72):                     # pillars behind the pool, to see through the water
        d.rectangle([x, 40, x + 22, h], fill=(58, 48, 92, 255))
        d.rectangle([x + 2, 40, x + 6, h], fill=(74, 62, 116, 255))
    back.alpha_composite(bricks)
    heads = ap.load_frames("Content/Scrap/Armor/ScrapHelmet_Head.png", 4)
    bodies = ap.load_frames("Content/Scrap/Armor/ScrapBreastplate_Body.png", 4)
    legs = ap.load_frames("Content/Scrap/Armor/ScrapLeggings_Legs.png", 4)
    player = ap.compose(heads[0], bodies[0], legs[0], 0, [0] * 20)
    fall_x = 10 * 16                                    # the pour off the ledge's right edge
    gif = Gif(FONT)
    rng = random.Random(4)
    drops = []
    for tick in range(160):                             # one loop of the 16 water frames
        if tick % 4 == 0:
            for _ in range(2):
                drops.append([fall_x + rng.uniform(0, 16), pool_top * 16 - 2.0, rng.uniform(-1.2, 1.2), rng.uniform(-2.6, -1.2), rng.randrange(3), 0])
        for q in drops:
            q[0] += q[2]
            q[1] += q[3]
            q[3] += 0.2
            q[5] += 1
        drops = [q for q in drops if q[5] < 18]
        if tick % TPF:
            continue
        img = back.copy()
        anim = (tick // WATER_FRAME_TICKS) % 16
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        for (x, y) in water:
            top = (x, y - 1) not in water
            sy = anim * 80 + (0 if top else 48)
            layer.alpha_composite(sheet.crop((16, sy, 32, sy + 16)), (x * 16, y * 16))
        ff = (tick // FALL_FRAME_TICKS) % 16
        stream = fall.crop((ff * 32, 0, ff * 32 + 16, 16))
        lip = fall.crop((ff * 32, 24, ff * 32 + 32, 40))
        layer.alpha_composite(lip, (fall_x - 16, (ledge_y) * 16))
        for y in range(ledge_y + 1, pool_top):
            layer.alpha_composite(stream, (fall_x, y * 16))
        img.alpha_composite(layer)                      # background pass: full opacity
        img.alpha_composite(player, (24 * 16, floor_y * 16 - player.height + 2))
        for q in drops:
            img.alpha_composite(splash.crop((0, q[4] * 10, 8, q[4] * 10 + 8)), (int(q[0]), int(q[1])))
        front = layer.copy()
        front.putalpha(front.getchannel("A").point(lambda v: int(v * WATER_OPACITY)))
        img.alpha_composite(front)                      # front pass: 60%, over the wading player
        gif.text(img, (8, 6), "Fundamental Ruins water (RuinsWaterStyle, 0.40.0): light cyan, drawn as vanilla draws water")
        gif.text(img, (8, 24), "16 frames x %d ticks; waterfall %d frames x %d ticks; front pass at %d%%" % (
            WATER_FRAME_TICKS, 16, FALL_FRAME_TICKS, int(WATER_OPACITY * 100)))
        gif.push(img)
    gif.save(out)


def rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def ang(v):
    return math.atan2(v[1], v[0])


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def scene_homing(out):
    W, H = 760, 330
    max_steer, min_speed = K_HOME["MaxSteer"], K_HOME["MinSpeed"]
    radius = K_STAR["WeakSpotRadius"]
    star_sheet = Image.open("Content/OldBrassTown/Accessories/StarOfHonorStar.png").convert("RGBA")
    fh = star_sheet.height // 6
    gif = Gif(FONT)
    bg = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=(int(40 - 14 * t), int(44 - 14 * t), int(60 - 18 * t), 255))
    ew, eh = 64, 56
    mark_off = (-24.0, -22.0)                           # the star lodged where it struck: the upper corner facing the shooter
    shots, trails, tally = [], [], {"steered": [0, 0], "vanilla": [0, 0]}
    origin = (70.0, 250.0)
    styles = ["proportional", "turn-capped"]
    for tick in range(9 * 60):
        ey = 150 + 26 * math.sin(tick / 50)
        centre = (560.0, ey)
        spot = (centre[0] + mark_off[0], centre[1] + mark_off[1])
        box = (centre[0] - ew / 2, centre[1] - eh / 2, centre[0] + ew / 2, centre[1] + eh / 2)
        if tick % 70 == 10 and tick < 8 * 60:
            style = styles[(tick // 70) % 2]
            for rolled in (False, True):
                v = rot((9.0, 0.0), -0.75 + (0.18 if rolled else 0.0))
                shots.append({"p": list(origin), "v": v, "rolled": rolled, "style": style, "trail": [], "alive": True})
        for s in shots:
            if not s["alive"]:
                continue
            p, v = s["p"], s["v"]
            to_c = (centre[0] - p[0], centre[1] - p[1])
            steer = 0.0
            overlapping = box[0] - 4 <= p[0] <= box[2] + 4 and box[1] - 4 <= p[1] <= box[3] + 4
            if s["rolled"] and math.hypot(*v) >= min_speed and not overlapping and v[0] * to_c[0] + v[1] * to_c[1] > 0:
                to_s = (spot[0] - p[0], spot[1] - p[1])
                steer = max(-max_steer, min(max_steer, wrap(ang(to_s) - ang(to_c))))
                v = rot(v, -steer)                       # PreAI
            # the vanilla AI, homing on the centre
            dist = math.hypot(*to_c)
            if s["style"] == "proportional":
                speed = 9.0
                dirn = (to_c[0] / dist * speed, to_c[1] / dist * speed)
                v = ((v[0] * 7 + dirn[0]) / 8, (v[1] * 7 + dirn[1]) / 8)
            else:
                turn = max(-0.06, min(0.06, wrap(ang(to_c) - ang(v))))
                v = rot(v, turn)
            v = rot(v, steer)                            # PostAI
            p[0] += v[0]
            p[1] += v[1]
            s["v"] = v
            s["trail"].append((p[0], p[1]))
            if box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]:
                s["alive"] = False
                weak = math.hypot(p[0] - spot[0], p[1] - spot[1]) <= radius
                key = "steered" if s["rolled"] else "vanilla"
                tally[key][0] += 1
                tally[key][1] += 1 if weak else 0
                trails.append([s["trail"], s["rolled"], weak, 40, (p[0] - centre[0], p[1] - centre[1])])
            elif not (0 <= p[0] <= W and 0 <= p[1] <= H):
                s["alive"] = False
        trails = [[t, r, wk, age - 1, off] for t, r, wk, age, off in trails if age > 0]
        if tick % TPF:
            continue
        img = bg.copy()
        dd = ImageDraw.Draw(img)
        dd.rectangle(box, fill=(79, 85, 98, 255), outline=(21, 22, 28, 255))
        dd.ellipse([spot[0] - radius, spot[1] - radius, spot[0] + radius, spot[1] + radius], outline=(223, 185, 78, 255), width=2)
        frame = star_sheet.crop((0, ((tick // 2) % 6) * fh, star_sheet.width, ((tick // 2) % 6) * fh + fh))
        img.alpha_composite(frame, (int(spot[0] - frame.width / 2), int(spot[1] - fh / 2)))
        for t, r, wk, age, off in trails:
            col = (223, 185, 78, 255) if r else (150, 156, 168, 255)
            if len(t) > 1:
                dd.line(t, fill=col, width=2)
            hx, hy = centre[0] + off[0], centre[1] + off[1]
            dd.ellipse([hx - 4, hy - 4, hx + 4, hy + 4], fill=col)
        for s in shots:
            if s["alive"] and len(s["trail"]) > 1:
                col = (223, 185, 78, 255) if s["rolled"] else (150, 156, 168, 255)
                dd.line(s["trail"][-24:], fill=col, width=2)
                x, y = s["p"]
                dd.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(238, 241, 243, 255), outline=col)
        dd.rectangle([origin[0] - 10, origin[1] - 21, origin[0] + 10, origin[1] + 21], fill=(184, 138, 51, 255))
        gif.text(img, (8, 6), "Star Platinum (0.40.0): every vanilla homing shot, 50% roll per shot (gold: rolled; grey: not)")
        gif.text(img, (8, 24), "the AI's own homing, its velocity turned by the centre-to-mark angle around it (max %.2f rad)" % max_steer)
        gif.text(img, (8, H - 40), "rolled: %d hits, %d on the weak spot   |   not rolled: %d hits, %d on the weak spot" % (
            tally["steered"][0], tally["steered"][1], tally["vanilla"][0], tally["vanilla"][1]))
        gif.text(img, (8, H - 22), "volleys alternate: proportional homing (Chlorophyte Bullet) / turn-capped homing (bees, souls)")
        gif.push(img)
    gif.save(out)
    print("tally", tally)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("water", "all"):
        scene_water("docs/media/2026-12-14_biome-ruins-water.gif")
    if which in ("homing", "all"):
        scene_homing("docs/media/2026-12-14_accessory-star-platinum-homing.gif")
