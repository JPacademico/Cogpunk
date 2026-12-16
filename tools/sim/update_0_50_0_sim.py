"""D5 visual proofs for 0.50.0: the Cog Cultist variants (2026-12-16). Run from the repo root:

    python -P tools/sim/update_0_50_0_sim.py

Writes to docs/media/:
    2026-12-16_npc-cog-cultist-variants.png   The Archer's and the Assassin's frames from the real exported sheets (2x
                                              over dark and light), the Mage (the prototype's body), the Spirit Cog, the
                                              Cultist Arrow, the Enchanting Residue and the Enchanted Cog.
    2026-12-16_npc-cog-cultist-variants.gif   An offline simulation that replays the C# timings tick by tick (constants
                                              read from the .cs files): a Mage and an Archer worship round one shared
                                              ritual cog, notice a player, and the Archer draws and looses while the Mage
                                              gathers three spirit cogs and sweeps them at the player; then an Assassin and
                                              an Archer, the Assassin running in, crouching and lunging.
It leaves out lighting, tile collision, knockback and netcode; the player is a stand-in figure.
"""
import math
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from update_2026_10_27_sim import Gif, TPF  # noqa: E402

FONT = "C:/Windows/Fonts/arialbd.ttf"
PNG_OUT = "docs/media/2026-12-16_npc-cog-cultist-variants.png"
GIF_OUT = "docs/media/2026-12-16_npc-cog-cultist-variants.gif"
NPCS = "Content/CogCultists/NPCs/"
PROJ = "Content/CogCultists/Projectiles/"
ITEMS = "Content/CogCultists/Items/"


def consts(path):
    """`Name = expr` constants of a C# file, evaluated (8f * 16f -> 128.0); expressions it can't read are skipped."""
    out = {}
    for name, expr in re.findall(r"\b([A-Z]\w*)\s*=\s*([-\d.f*/+ ()]+?)\s*[,;]", open(path, encoding="utf-8").read()):
        try:
            out[name] = eval(re.sub(r"(\d)f\b", r"\1", expr), {}, {})
        except Exception:
            pass
    return out


MAGE = consts(NPCS + "CogCultistMage.cs")
ARCHER = consts(NPCS + "CogCultistArcher.cs")
ASSASSIN = consts(NPCS + "CogCultistAssassin.cs")
BASE = consts(NPCS + "CogCultistVariant.cs")
PROTO = consts(NPCS + "CogCultist.cs")
SPIRIT = consts(PROJ + "SpiritCog.cs")
R0 = consts(NPCS + "CogCultistRigData.cs")
RA = consts(NPCS + "CogCultistArcherRigData.cs")
RS = consts(NPCS + "CogCultistAssassinRigData.cs")
MAGE_SLOTS = [(float(x), float(y)) for x, y in re.findall(r"new\((-?[\d.]+)f, (-?[\d.]+)f\)",
                                                          open(NPCS + "CogCultistMage.cs", encoding="utf-8").read())][:3]


class Sheet:
    """A variant's composited cells (far, middle, near, glow) from its real sheets."""

    def __init__(self, base, rig):
        self.rig = rig
        cw, ch, n = int(rig["CellWidth"]), int(rig["CellHeight"]), int(rig["Frames"])
        layers = [Image.open(base + s + ".png").convert("RGBA") for s in ("_Far", "", "_Near", "_Glow") if os.path.exists(base + s + ".png")]
        self.cells = []
        for k in range(n):
            cell = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            for im in layers:
                cell.alpha_composite(im.crop((0, k * (ch + 2), cw, k * (ch + 2) + ch)))
            self.cells.append(cell)

    def draw(self, canvas, frame, foot_x, foot_y, facing_right):
        spr = self.cells[max(0, min(frame, len(self.cells) - 1))]
        ox = int(self.rig["OriginX"])
        if facing_right:
            spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
            ox = int(self.rig["CellWidth"]) - ox
        canvas.alpha_composite(spr, (int(round(foot_x)) - ox, int(round(foot_y)) - int(self.rig["OriginY"])))


def strip(path, cell, n, pad=0):
    im = Image.open(path).convert("RGBA")
    return [im.crop((0, k * (cell + pad), cell, k * (cell + pad) + cell)) for k in range(n)]


def faded(im, a):
    if a >= 0.999:
        return im
    out = im.copy()
    alpha = out.getchannel("A").point(lambda v: int(v * max(0.0, a)))
    out.putalpha(alpha)
    return out


def paste_center(canvas, im, cx, cy, a=1.0):
    canvas.alpha_composite(faded(im, a), (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))


# ------------------------------------------------------------------------------------------------------------------
# The simulated cultists (the C# state machines, reduced to what the proof shows)
# ------------------------------------------------------------------------------------------------------------------
WORSHIP, FIGHT = 0, 1


class Cultist:
    def __init__(self, kind, x, sheet, rig):
        self.kind, self.x, self.sheet, self.rig = kind, x, sheet, rig
        self.state, self.timer, self.cooldown = WORSHIP, 0, 0
        self.vx = 0.0
        self.dir = -1
        self.fc = 0.0
        self.lunge_dir = -1

    def change(self, state):
        self.state, self.timer = state, 0


def walk_frame(c, speed):
    r = c.rig
    if abs(speed) > 0.15:
        stride = r["WalkStep"] * r["WalkFrames"]
        c.fc = (c.fc + abs(speed)) % stride
        return int(r["Walk"] + int(c.fc / r["WalkStep"]) % r["WalkFrames"])
    c.fc += 1
    return int(r["Idle"] + int(c.fc / PROTO["IdleFrameTicks"]) % r["IdleFrames"])


def approach(v, want, accel):
    return min(want, v + accel) if v < want else max(want, v - accel)


class Player:
    W, H = 20, 42

    def __init__(self, x):
        self.x, self.hit_ticks, self.texts = x, 0, []

    def rect(self, floor):
        return (self.x - self.W / 2, floor - self.H, self.x + self.W / 2, floor)

    def hurt(self, dmg, floor):
        if self.hit_ticks > 0:
            return False
        self.hit_ticks = 40                                        # vanilla's hurt immunity
        self.texts.append([self.x, floor - self.H - 8, str(dmg), 40])
        return True

    def draw(self, canvas, floor):
        d = ImageDraw.Draw(canvas)
        x0, y0, x1, y1 = self.rect(floor)
        flash = self.hit_ticks > 0 and (self.hit_ticks // 3) % 2 == 0
        skin, shirt, pants = ((255, 230, 230), (255, 120, 120), (200, 80, 80)) if flash else ((222, 180, 132), (70, 145, 126), (46, 50, 59))
        d.rectangle([x0 + 5, y0, x1 - 5, y0 + 10], fill=skin)
        d.rectangle([x0 + 3, y0 + 11, x1 - 3, y0 + 26], fill=shirt)
        d.rectangle([x0 + 4, y0 + 27, x1 - 4, y1 - 1], fill=pants)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def scene(gif, title, kinds, sheets, rigs, xs, player_x0, ticks, notes):
    W, H, FLOOR = 480, 210, 176
    mage_cog = strip(PROJ + "SpiritCog.png", int(SPIRIT["Cell"]), int(SPIRIT["Frames"]))
    ritual = strip(NPCS + "CogCultist_RitualCog.png", int(R0["RitualCogSize"]), int(R0["RitualCogFrames"]), int(R0["RitualCogPadding"]))
    arrow_im = Image.open(PROJ + "CultistArrow.png").convert("RGBA")
    cults = [Cultist(k, x, sheets[k], rigs[k]) for k, x in zip(kinds, xs)]
    player = Player(player_x0)
    cogs, arrows = [], []                                         # [x, y, vx, vy, age]; [x, y, vx, vy, age]
    # found already at prayer: the shared ritual cog is up when the scene opens
    cog_fade, cog_pos = 1.0, ((min(xs) + max(xs)) / 2, FLOOR - PROTO["RitualCogGroupHeight"])
    for t in range(ticks):
        # the player walks in from the right and stops
        if player.x > player_x0 - 120:
            player.x -= 2.0
        if player.hit_ticks > 0:
            player.hit_ticks -= 1
        for c in cults:
            c.timer += 1
            if c.cooldown > 0:
                c.cooldown -= 1
            dx = player.x - c.x
            pdir = 1 if dx >= 0 else -1
            if c.state == WORSHIP:
                c.vx = approach(c.vx, 0.0, BASE["WalkAccel"] * 3)
                mid = sum(o.x for o in cults) / len(cults)
                c.dir = 1 if mid - c.x > 4 else -1
                if c.timer % BASE["NoticeInterval"] == 0 and abs(dx) <= BASE["NoticeRangeX"]:
                    c.change(FIGHT)
            elif c.state == FIGHT:
                if c.kind == "assassin":
                    c.vx = approach(c.vx, pdir * ASSASSIN["RunSpeed"] if abs(dx) > 8 else 0.0, ASSASSIN["RunAccel"])
                    c.dir = pdir
                    if c.cooldown <= 0 and abs(dx) <= ASSASSIN["LungeRangeX"]:
                        c.lunge_dir = pdir
                        c.change(2)
                else:
                    near, far = (MAGE if c.kind == "mage" else ARCHER)["KeepNear"], (MAGE if c.kind == "mage" else ARCHER)["KeepFar"]
                    move = pdir if abs(dx) > far else (-pdir if abs(dx) < near else 0)
                    c.vx = approach(c.vx, move * BASE["WalkSpeed"], BASE["WalkAccel"])
                    c.dir = pdir if abs(c.vx) <= 0.15 else (1 if c.vx > 0 else -1)
                    rng = MAGE["CastRange"] if c.kind == "mage" else ARCHER["ShootRange"]
                    if c.cooldown <= 0 and abs(dx) <= rng:
                        c.dir = pdir
                        c.change(2)
            elif c.kind == "mage":
                c.vx = approach(c.vx, 0.0, BASE["WalkAccel"] * 3)
                c.dir = pdir
                if c.state == 2 and c.timer >= MAGE["ChannelTicks"]:
                    c.change(3)
                elif c.state == 3:
                    k, rem = divmod(c.timer - 1, int(MAGE["LaunchEvery"]))
                    if rem == 0 and 0 <= k < MAGE["Cogs"]:
                        sx, sy = MAGE_SLOTS[k]
                        ox, oy = c.x + sx * -c.dir, FLOOR + sy
                        a = math.atan2((FLOOR - Player.H / 2) - oy, player.x - ox)
                        cogs.append([ox, oy, math.cos(a) * MAGE["CogSpeed"], math.sin(a) * MAGE["CogSpeed"], 0])
                    if c.timer >= MAGE["CastTicks"]:
                        c.cooldown = MAGE["CooldownMin"] + 20
                        c.change(FIGHT)
            elif c.kind == "archer":
                c.vx = approach(c.vx, 0.0, BASE["WalkAccel"] * 3)
                c.dir = pdir
                if c.state == 2 and c.timer == ARCHER["DrawTicks"]:
                    hx, hy = c.x + RA["HeadLevelX"] * -c.dir, FLOOR + RA["HeadLevelY"]
                    a = math.atan2((FLOOR - Player.H / 2) - hy, abs(player.x - hx))
                    ux, uy = c.dir * math.cos(a), math.sin(a)
                    arrows.append([hx - ux * ARCHER["ArrowHalf"], hy - uy * ARCHER["ArrowHalf"], ux * ARCHER["ArrowSpeed"], uy * ARCHER["ArrowSpeed"], 0])
                    c.change(3)
                elif c.state == 3 and c.timer >= ARCHER["ReleaseTicks"]:
                    c.cooldown = ARCHER["CooldownMin"] + 10
                    c.change(FIGHT)
            else:                                                   # the assassin's lunge
                c.dir = c.lunge_dir
                if c.state == 2:
                    c.vx = approach(c.vx, 0.0, 0.35)
                    if c.timer >= ASSASSIN["CrouchTicks"]:
                        c.change(3)
                elif c.state == 3:
                    c.vx = c.lunge_dir * ASSASSIN["LungeSpeed"]
                    if c.timer >= ASSASSIN["LungeTicks"]:
                        c.change(4)
                elif c.state == 4:
                    c.vx = approach(c.vx, 0.0, 0.4)
                    if c.timer >= ASSASSIN["RecoverTicks"]:
                        c.cooldown = ASSASSIN["CooldownMin"] + 15
                        c.change(FIGHT)
                body = (c.x - 10, FLOOR - 42, c.x + 10, FLOOR)
                if c.state != WORSHIP and overlaps(body, player.rect(FLOOR)):
                    player.hurt(int(ASSASSIN["ContactDamage"]), FLOOR)
            c.x += c.vx
        # projectiles
        for p in cogs:
            p[4] += 1
            if p[4] < SPIRIT["HomingTicks"]:
                want = math.atan2((FLOOR - Player.H / 2) - p[1], player.x - p[0])
                now = math.atan2(p[3], p[2])
                turn = max(-SPIRIT["TurnRate"], min(SPIRIT["TurnRate"], (want - now + math.pi) % (2 * math.pi) - math.pi))
                sp = math.hypot(p[2], p[3])
                p[2], p[3] = math.cos(now + turn) * sp, math.sin(now + turn) * sp
            p[0] += p[2]
            p[1] += p[3]
            if overlaps((p[0] - 9, p[1] - 9, p[0] + 9, p[1] + 9), player.rect(FLOOR)) and p[4] > 3:
                player.hurt(int(MAGE["CogDamage"]), FLOOR)
        for p in arrows:
            p[4] += 1
            p[0] += p[2]
            p[1] += p[3]
            if overlaps((p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5), player.rect(FLOOR)):
                player.hurt(int(ARCHER["ArrowDamage"]), FLOOR)
        cogs = [p for p in cogs if p[4] < SPIRIT["Lifetime"] and -40 < p[0] < W + 40]
        arrows = [p for p in arrows if -40 < p[0] < W + 40 and p[4] < 120]
        for tx in player.texts:
            tx[1] -= 0.5
            tx[3] -= 1
        player.texts = [tx for tx in player.texts if tx[3] > 0]
        # the shared ritual cog over a worshipping pair
        worshipping = [c for c in cults if c.state == WORSHIP]
        if len(worshipping) >= 2:
            want = ((min(c.x for c in worshipping) + max(c.x for c in worshipping)) / 2, FLOOR - PROTO["RitualCogGroupHeight"])
            cog_pos = want if cog_fade <= 0.04 or cog_pos is None else (cog_pos[0] + (want[0] - cog_pos[0]) * 0.2, cog_pos[1] + (want[1] - cog_pos[1]) * 0.2)
            cog_fade = min(1.0, cog_fade + 0.04)
        else:
            cog_fade = max(0.0, cog_fade - 0.05)

        if t % TPF:
            continue
        img = Image.new("RGBA", (W, H), (22, 25, 36, 255))
        d = ImageDraw.Draw(img)
        for by in range(30, FLOOR, 16):
            off = 12 if (by // 16) % 2 else 0
            for bx in range(-16 + off, W, 24):
                d.rectangle([bx, by, bx + 22, by + 14], fill=(34, 39, 54, 255), outline=(24, 27, 38, 255))
        d.rectangle([0, FLOOR, W, H], fill=(60, 52, 44, 255))
        d.rectangle([0, FLOOR, W, FLOOR + 2], fill=(96, 84, 66, 255))
        if cog_fade > 0.01 and cog_pos is not None:
            frame = int((t // PROTO["RitualCogFrameTicks"]) % R0["RitualCogFrames"])
            paste_center(img, ritual[frame], cog_pos[0], cog_pos[1] + round(math.sin(t * 0.045) * 1.3) * 2, 0.45 * cog_fade)
        for c in cults:
            c.sheet.draw(img, frame_of(c, player), c.x, FLOOR, c.dir == 1)
            if c.kind == "mage" and c.state in (2, 3):
                first = 0 if c.state == 2 else (c.timer - 1) // int(MAGE["LaunchEvery"]) + 1
                for k in range(int(first), int(MAGE["Cogs"])):
                    since = c.timer - (MAGE["CogFirst"] + k * MAGE["CogEvery"]) if c.state == 2 else 99
                    if since < 0:
                        continue
                    sx, sy = MAGE_SLOTS[k]
                    paste_center(img, mage_cog[(t // int(SPIRIT["FrameTicks"]) + k * 3) % int(SPIRIT["Frames"])],
                                 c.x + sx * -c.dir, FLOOR + sy, min(1.0, since / MAGE["CogFadeIn"]))
        player.draw(img, FLOOR)
        for p in cogs:
            life = SPIRIT["Lifetime"] - p[4]
            a = max(0.0, min(1.0, min(p[4] / SPIRIT["FadeIn"], life / SPIRIT["FadeOut"])))
            paste_center(img, mage_cog[(t // int(SPIRIT["FrameTicks"])) % int(SPIRIT["Frames"])], p[0], p[1], a)
        for p in arrows:
            ang = math.degrees(math.atan2(p[3], p[2])) + 90
            rot = arrow_im.rotate(-ang, resample=Image.NEAREST, expand=True)
            paste_center(img, rot, p[0], p[1])
        for tx in player.texts:
            gif.text(img, (int(tx[0]) - 10, int(tx[1])), tx[2], fill=(255, 120, 90))
        gif.text(img, (8, 6), title, big=True)
        note = ""
        for start, text in notes:
            if t >= start:
                note = text
        gif.text(img, (8, 28), note)
        gif.push(img, 2.0)


def frame_of(c, player):
    r = c.rig
    if c.state == WORSHIP:
        return int(r["Worship"] + (c.timer // PROTO["WorshipFrameTicks"]) % r["WorshipFrames"])
    if c.state == FIGHT:
        return walk_frame(c, c.vx)
    if c.kind == "mage":
        if c.state == 2:
            return int(r["Worship"])
        tt = c.timer
        return int(r["Worship"] + 2 if tt < 10 else (r["Worship"] + 3 if tt < 20 else (r["Worship"] + 6 if tt < MAGE["CastTicks"] else r["Idle"])))
    if c.kind == "archer":
        if c.state == 2:
            return int(r["Raise"] if c.timer <= ARCHER["RaiseTicks"] else r["Draw"])
        return int(r["Release"])
    if c.state == 2:
        return int(r["Crouch"] if c.timer < 6 else r["Crouch"] + 1)
    if c.state == 3:
        return int(r["Lunge"] if c.timer < 3 else r["Lunge"] + 1)
    return int(r["Recover"]) if c.timer < 8 else walk_frame(c, c.vx)


def render_gif():
    gif = Gif(FONT)
    sheets = {"mage": Sheet(NPCS + "CogCultist", R0), "archer": Sheet(NPCS + "CogCultistArcher", RA),
              "assassin": Sheet(NPCS + "CogCultistAssassin", RS)}
    rigs = {"mage": R0, "archer": RA, "assassin": RS}
    scene(gif, "Cog Cultists: a Mage and an Archer", ["mage", "archer"], sheets, rigs, [90, 142], 520, 285, [
        (0, "a pair worships round one ritual cog"),
        (40, "noticed: the Archer draws (36 ticks), the Mage gathers 3 cogs (45)"),
        (90, "spirit cogs, 8 ticks apart, through walls, homing at first"),
        (190, "they keep their distance and attack again"),
    ])
    scene(gif, "Cog Cultists: an Assassin and an Archer", ["assassin", "archer"], sheets, rigs, [190, 120], 520, 255, [
        (0, "a pair worships round one ritual cog"),
        (40, "the Assassin runs in at 2.0 px/tick (the others walk 1.35)"),
        (75, "crouch 24 ticks (the blade lit), lunge 14 at 8.5 px/tick, recover"),
    ])
    gif.save(GIF_OUT)


def render_png():
    rows = []
    for title, base, rig, frames in (
            ("Archer: idle, walk, worship, raise, draw level/up/down, release level/up/down", NPCS + "CogCultistArcher", RA,
             [0, 12, 14, 4, 22, 23, 24, 25, 26, 27, 28]),
            ("Assassin: idle, walk, worship, crouch 0-1, lunge 0-1, recover", NPCS + "CogCultistAssassin", RS,
             [0, 12, 14, 4, 22, 23, 24, 25, 26]),
            ("Mage (the prototype's body): idle, walk, channel (worship crest), cast sweep and follow-through", NPCS + "CogCultist", R0,
             [0, 12, 14, 4, 6, 7, 10])):
        sh = Sheet(base, rig)
        cw, ch = int(rig["CellWidth"]), int(rig["CellHeight"])
        row = Image.new("RGBA", (cw * len(frames), ch * 2), (0, 0, 0, 0))
        for half, bg in ((0, (30, 34, 44, 255)), (1, (162, 186, 212, 255))):
            tile = Image.new("RGBA", (cw * len(frames), ch), bg)
            for i, k in enumerate(frames):
                tile.alpha_composite(sh.cells[k], (i * cw, 0))
            row.paste(tile, (0, half * ch))
        rows.append((title, row.resize((row.width * 2, row.height * 2), Image.NEAREST)))
    extras = strip(PROJ + "SpiritCog.png", int(SPIRIT["Cell"]), int(SPIRIT["Frames"])) + [
        Image.open(PROJ + "CultistArrow.png").convert("RGBA"), Image.open(ITEMS + "EnchantingResidue.png").convert("RGBA"),
        Image.open(ITEMS + "EnchantedCog.png").convert("RGBA")]
    ex = Image.new("RGBA", (sum(im.width + 8 for im in extras), 36 * 2), (0, 0, 0, 0))
    x = 0
    for half, bg in ((0, (30, 34, 44, 255)), (1, (162, 186, 212, 255))):
        ImageDraw.Draw(ex).rectangle([0, half * 36, ex.width, half * 36 + 35], fill=bg)
    for im in extras:
        for half in (0, 1):
            ex.alpha_composite(im, (x, half * 36 + (36 - im.height) // 2))
        x += im.width + 8
    rows.append(("Spirit Cog (8 frames, 45 degrees), Cultist Arrow, Enchanting Residue, Enchanted Cog", ex.resize((ex.width * 2, ex.height * 2), Image.NEAREST)))
    gif = Gif(FONT)
    width = max(r.width for _, r in rows) + 16
    height = sum(r.height + 30 for _, r in rows) + 8
    out = Image.new("RGBA", (width, height), (16, 18, 24, 255))
    y = 8
    for title, r in rows:
        gif.text(out, (8, y), title)
        out.alpha_composite(r, (8, y + 22))
        y += r.height + 30
    out.save(PNG_OUT)
    print("wrote", PNG_OUT, out.size)


if __name__ == "__main__":
    render_png()
    render_gif()
