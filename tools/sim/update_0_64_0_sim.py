"""Offline proofs of 0.64.0, from the real sheets and the constants parsed out of the C# files. Run from the repo root:

    python -P tools/sim/update_0_64_0_sim.py --vanilla DIR [--only cogs,lizard]

DIR holds vanilla textures exported to PNG (Tiles_0, Tiles_2, NPC_3). Writes docs/media/2026-12-22_*:

    armor-cog-cultist-ghost-cog.gif    the Cog Cultist set's ghost cog (0.64.1: CogCultistArmorPlayer, CogCultistGhostCog): it floats
                                       by the wearer's shoulder; a Zombie walks in; it spins up for 2 s (the aim line over the last
                                       0.6 s), throws itself, hits for 120 (the base damage), bounces straight back, settles, spins
                                       up again where it stopped and throws again; the Zombie dead, it flies back to the wearer
    underground-crystal-lizard-stuck.gif  a fleeing Crystal Lizard stuck at a wall it can't jump (6 tiles; its jump reaches about
                                       4), side by side: 0.63.0's check (on the ground after the run step, which re-jumps on the
                                       very tick it lands: it never digs away) and 0.64.0's (the ground read before the run step:
                                       it digs away at its first landing after the 5 s flee)

A simulation: no lighting, flat physics (vanilla's NPC gravity 0.3 a tick, at most 10; the wall a straight stop), the Zombie a
straight walk with no hit reaction; the cogs drawn translucent as PreDraw does (78% plus an added aether glow).
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update_0_63_0_sim as Q  # noqa: E402  (save_gif, label)
import update_0_63_1_sim as P  # noqa: E402  (ground_strip)
import armor_preview as AP  # noqa: E402

OUT = "docs/media/2026-12-22_"
ARM = "Content/CogCultists/Armor/"


def consts(path):
    out = {}
    for m in re.finditer(r"const\s+(?:int|float)\s+([^;]+);", open(path, encoding="utf-8").read()):
        for part in m.group(1).split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                v = v.strip().rstrip("f")
                try:
                    out[k.strip()] = float(eval(v.replace("f", ""), {"__builtins__": {}}, dict(out)))
                except Exception:
                    pass
    return out


SET = consts(ARM + "CogCultistArmorPlayer.cs")
COG = consts(ARM + "CogCultistGhostCog.cs")
LIZ = consts("Content/Underground/NPCs/CrystalLizard.cs")
LR = consts("Content/Underground/NPCs/CrystalLizardRigData.cs")


def translucent(img, k):
    """A sprite at k opacity over what's under it, as PreDraw's Color.White * k (premultiplied), done here with alpha."""
    out = img.copy()
    a = out.getchannel("A").point(lambda v: int(v * k))
    out.putalpha(a)
    return out


def glow_of(img, rgb, k):
    """The added glow: the sprite's shape in rgb at k strength (an alpha-0 colour adds light)."""
    g = Image.new("RGBA", img.size, rgb + (0,))
    g.putalpha(img.getchannel("A").point(lambda v: int(v * k)))
    return g


# --- the ghost cog (0.64.1: one cog, Horacio's cycle) ---------------------------------------------------------------------------
def cogs_scene(v, out):
    """CogCultistGhostCog.AI step by step: it floats by the wearer's shoulder; a Zombie walks in; it spins up for 2 s (the aim line
    over the last 0.6 s), throws itself, hits for 120, bounces straight back, settles, spins up again where it stopped, throws
    again; the Zombie dead, it flies back to the wearer."""
    sheet = Image.open(ARM + "CogCultistGhostCog.png").convert("RGBA")
    cell, stride, frames = int(COG["Cell"]), int(COG["Stride"]), int(COG["Frames"])
    cog_frames = [sheet.crop((0, k * stride, cell, k * stride + cell)) for k in range(frames)]
    head = Image.open(ARM + "CogCultistHood_Head.png").convert("RGBA")
    body = Image.open(ARM + "CogCultistRobes_Body.png").convert("RGBA")
    legs = Image.open(ARM + "CogCultistRobes_Legs.png").convert("RGBA")
    wearer = AP.compose(head, body, legs, 0, [0] * 20, skin=True, face=False)
    zombie = Image.open(os.path.join(v, "NPC_3.png")).convert("RGBA")
    zh = zombie.height // 3
    W, H = 640, 300
    ground_y = 250
    ground = P.ground_strip(v, W, rows=3)
    px, py = 180.0, ground_y - 21.0                                  # the wearer's centre (hitbox 20x42 on the ground)
    charge, aim, fly_max, settle_t = (int(COG[k]) for k in ("ChargeTicks", "AimTicks", "FlyMax", "SettleTicks"))
    speed, keep, drag = COG["LaunchSpeed"], COG["BounceKeep"], COG["SettleDrag"]
    damage = int(SET["CogDamage"])
    hover = (px - 34.0, py - 40.0)                                   # facing right: over the back shoulder
    cog = {"x": hover[0], "y": hover[1], "vx": 0.0, "vy": 0.0, "state": "idle", "clock": 0, "bounced": False,
           "anchored": False, "spin": 0.0, "aim": None}
    zombie_x, zombie_life = None, 220.0                              # a Zombie in Expert (two throws), for the show
    texts, frames_out = [], []

    def glide(c, speed_, ease):
        wx, wy = (hover[0] - c["x"]) * 0.1, (hover[1] + math.sin(t * 0.05) * 4 - c["y"]) * 0.1
        n = math.hypot(wx, wy)
        if n > speed_:
            wx, wy = wx / n * speed_, wy / n * speed_
        c["vx"] += (wx - c["vx"]) * ease
        c["vy"] += (wy - c["vy"]) * ease

    def target():
        return (zombie_x, ground_y - 20.0) if zombie_x is not None and zombie_life > 0 else None

    def switch(c, s):
        c["state"], c["clock"] = s, 0

    for t in range(540):
        if t == 50:
            zombie_x = float(W - 40)
        if zombie_x is not None and zombie_life > 0:
            zombie_x -= 0.8
        c = cog
        c["clock"] += 1
        st = c["state"]
        if st == "idle":
            glide(c, COG["HoverSpeed"], 0.2)
            if t % int(COG["ScanTicks"]) == 0 and target():
                c["anchored"] = False
                switch(c, "charge")
        elif st == "charge":
            if c["anchored"]:
                c["vx"] *= 0.85
                c["vy"] *= 0.85
            else:
                glide(c, COG["HoverSpeed"], 0.2)
            if c["clock"] == charge - aim:
                c["aim"] = target()
                if c["aim"] is None:
                    switch(c, "return" if c["anchored"] else "idle")
            if c["state"] == "charge" and c["clock"] >= charge:
                tg = target()
                if tg is None:
                    switch(c, "return" if c["anchored"] else "idle")
                else:
                    dx, dy = tg[0] - c["x"], tg[1] - c["y"]
                    n = math.hypot(dx, dy) or 1.0
                    c["vx"], c["vy"] = dx / n * speed, dy / n * speed
                    c["bounced"] = False
                    switch(c, "fly")
        elif st == "fly":
            tg = target()
            if tg and abs(c["x"] - tg[0]) < 11 + 9 and abs(c["y"] - tg[1]) < 11 + 20 and not c["bounced"]:
                zombie_life -= damage                                    # OnHitNPC: the hit, then straight back
                texts.append([tg[0], tg[1] - 34, 45, str(damage)])
                texts.append([px, ground_y - 62, 45, "+%d" % max(1, int(damage * COG["HealShare"]))])       # 0.70.0: 5% back to the wearer
                c["vx"], c["vy"] = -c["vx"] * keep, -c["vy"] * keep
                c["bounced"] = True
                switch(c, "settle")
            elif c["clock"] >= fly_max:
                switch(c, "settle")
        elif st == "settle":
            c["vx"] *= drag
            c["vy"] *= drag
            if c["clock"] >= settle_t:
                if target():
                    c["anchored"] = True
                    switch(c, "charge")
                else:
                    c["anchored"] = False
                    switch(c, "return")
        elif st == "return":
            glide(c, COG["ReturnSpeed"], 0.12)
            if math.hypot(hover[0] - c["x"], hover[1] - c["y"]) < 24 or c["clock"] >= COG["ReturnMax"]:
                switch(c, "idle")
        c["x"] += c["vx"]
        c["y"] += c["vy"]
        prog = min(1.0, c["clock"] / charge) if c["state"] == "charge" else 0.0
        c["spin"] = (c["spin"] + {"idle": 0.2, "charge": 0.15 + 1.45 * prog * prog, "fly": 1.4, "settle": 0.7,
                                  "return": 0.45}[c["state"]]) % 1024
        for tx in texts:
            tx[1] -= 0.6
            tx[2] -= 1
        texts = [tx for tx in texts if tx[2] > 0]
        if t % 3:
            continue
        img = Image.new("RGBA", (W, H), (26, 30, 46, 255))
        img.alpha_composite(ground, (0, ground_y))
        img.alpha_composite(wearer, (int(px - AP.FW / 2), int(py + 21 - AP.FH - 2 + 4)))
        if zombie_x is not None and zombie_life > 0:
            z = zombie.crop((0, (t // 8 % 3) * zh, zombie.width, (t // 8 % 3) * zh + zh))
            img.alpha_composite(z, (int(zombie_x - zombie.width / 2), int(ground_y - zh + 4 - 2)))
        d = ImageDraw.Draw(img, "RGBA")
        if c["state"] == "charge" and c["clock"] > charge - aim and c["aim"]:
            k = (c["clock"] - (charge - aim)) / aim
            tg = target() or c["aim"]
            dx, dy = tg[0] - c["x"], tg[1] - c["y"]
            n = math.hypot(dx, dy) or 1.0
            for s in range(1, min(60, int(n / 12))):
                if (s + c["clock"] // 2) % 3 == 0:
                    continue
                qx, qy = int(c["x"] + dx / n * s * 12) & ~1, int(c["y"] + dy / n * s * 12) & ~1
                d.rectangle([qx, qy, qx + 1, qy + 1], fill=(120, 255, 90, int(255 * (0.12 + 0.3 * k))))
        f = cog_frames[int(c["spin"]) % frames]
        at = (int(c["x"] - cell / 2), int(c["y"] - cell / 2))
        a = 0.6 if c["state"] == "return" else 1.0
        img.alpha_composite(translucent(f, 0.72 * a), at)
        glow = 0.45 if c["state"] == "fly" else (min(1.0, c["clock"] / charge) ** 2 * 0.7 if c["state"] == "charge" else 0.0)
        if glow > 0.02:
            img.alpha_composite(glow_of(f, (110, 255, 120), glow * a), at)
        for tx in texts:
            d.text((tx[0] - 10, tx[1]), tx[3], fill=(110, 230, 110, 255) if tx[3][0] == "+" else (255, 160, 60, 255))
        Q.label(img, (10, 8), "Cog Cultist set: one ghost cog, %d mechanist damage a throw" % damage, 13)
        note = {"idle": "it floats by your shoulder", "charge": "it spins up for 2 s" + (" where it stopped" if c["anchored"] else ""),
                "fly": "thrown", "settle": "it bounced: it settles", "return": "no enemy left: back to you"}[c["state"]]
        Q.label(img, (10, 28), note, 12)
        frames_out.append(img)
    frames_out += [frames_out[-1]] * 6
    Q.save_gif(frames_out, out, tpf=3)


# --- the stuck lizard ----------------------------------------------------------------------------------------------------------
def lizard_scene(v, out):
    mid = Image.open("Content/Underground/NPCs/CrystalLizard.png").convert("RGBA")
    far = Image.open("Content/Underground/NPCs/CrystalLizard_Far.png").convert("RGBA")
    cw, ch, ox, oy = int(LR["CellWidth"]), int(LR["CellHeight"]), int(LR["OriginX"]), int(LR["OriginY"])
    cols = int(LR["MiddleColumns"])

    def cell_img(sheet, index, columns):
        col, row = index % columns, index // columns
        return sheet.crop((col * (cw + 2), row * (ch + 2), col * (cw + 2) + cw, row * (ch + 2) + ch))

    flee_ticks, dig_ticks = int(LIZ["FleeTicks"]), int(LIZ["DigTicks"])
    grace = int(LIZ["DigGraceTicks"])
    speed, accel, jump = LIZ["FleeSpeed"], LIZ["FleeAccel"], LIZ["JumpSpeed"]
    W, H = 360, 200
    ground_y = 150
    wall_x = 300
    ground = P.ground_strip(v, W, rows=3)
    grass = Image.open(os.path.join(v, "Tiles_0.png")).convert("RGBA")

    def run(fixed):
        x, y, vx, vy = 120.0, float(ground_y), 0.0, 0.0
        state, timer, collide = "flee", 0, False
        frames = []
        for t in range(flee_ticks + 160):
            timer += 1
            if state == "flee":
                landed = vy == 0.0
                want = speed
                vx = min(want, vx + accel)
                if collide and vy == 0.0:
                    vy = -jump                                            # Run: blocked on the ground -> jump
                grounded = vy == 0.0
                ok = (landed or grounded or timer >= flee_ticks + grace) if fixed else grounded
                if timer >= flee_ticks and ok:
                    if vy < 0:
                        vy = 0.0
                    state, timer = "dig", 0
            elif state == "dig":
                vx *= 0.6
                if timer >= dig_ticks:
                    state = "gone"
            vy = min(10.0, vy + 0.3)
            x += vx
            collide = False
            if x + 26 > wall_x:
                x, vx, collide = wall_x - 26.0, 0.0, True
            y += vy
            if y >= ground_y:
                y, vy = float(ground_y), 0.0
            frames.append((x, y, state, timer))
        return frames

    old, new = run(False), run(True)
    frames_out = []
    for t in range(0, len(new), 3):
        img = Image.new("RGBA", (W * 2 + 8, H), (12, 12, 16, 255))
        for side, (seq, title) in enumerate(((old, "0.63.0: it jumps on, never digging away"),
                                             (new, "0.64.0: it digs away at its next landing"))):
            panel = Image.new("RGBA", (W, H), (30, 34, 50, 255))
            panel.alpha_composite(ground, (0, ground_y))
            for ty in range(6):                                              # the wall it can't jump: six tiles of dirt
                for tx in range(3):
                    panel.alpha_composite(grass.crop((18 * (1 + tx % 3), 18, 18 * (1 + tx % 3) + 16, 34)), (wall_x + tx * 16, ground_y - (ty + 1) * 16))
            x, y, state, timer = seq[t]
            if state != "gone":
                if state == "dig":
                    f = int(LR["Dig"]) + min(int(LR["DigFrames"]) - 1, timer * int(LR["DigFrames"]) // dig_ticks)
                    buried = int(min(1.0, timer / dig_ticks) * ch) & ~1
                else:
                    f = int(LR["Run"]) + (t // 4) % int(LR["RunFrames"])
                    buried = 0
                visible = max(0, min(ch, oy + 2 - buried))
                for img_cell in (cell_img(far, f, 1), cell_img(mid, f * cols, cols)):
                    piece = img_cell.crop((0, 0, cw, visible)).transpose(Image.FLIP_LEFT_RIGHT)   # running right: flipped
                    if visible > 0:
                        panel.alpha_composite(piece, (int(x - (cw - ox)), int(y - oy + buried)))
            flee_t = min(t, flee_ticks) / 60.0
            d = ImageDraw.Draw(panel)
            d.rectangle([10, 30, 110, 36], outline=(90, 90, 110))
            d.rectangle([10, 30, 10 + int(100 * min(1.0, t / flee_ticks)), 36], fill=(120, 200, 230))
            Q.label(panel, (116, 26), "flee timer %.1f / %d s" % (flee_t, flee_ticks // 60), 11)
            Q.label(panel, (8, 6), title, 12)
            img.alpha_composite(panel, (side * (W + 8), 0))
        frames_out.append(img)
    Q.save_gif(frames_out, out, tpf=3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--only", default="cogs,lizard")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    only = set(a.only.split(","))
    if "cogs" in only:
        cogs_scene(a.vanilla, a.out + "armor-cog-cultist-ghost-cog.gif")
    if "lizard" in only:
        lizard_scene(a.vanilla, a.out + "underground-crystal-lizard-stuck.gif")


if __name__ == "__main__":
    main()
