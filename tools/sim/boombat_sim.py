"""Offline simulation of the Boombat (D5). Run from the repo root:

    python -P tools/sim/boombat_sim.py

Two runs in a cave pocket, at the game's 2x zoom, 20 frames a second (3 ticks a frame):
1. it flies vanilla's Cave Bat flight at a player (the steering twice a tick, the caps, the wall bounces), its fuse
   flaring with a tick that speeds up as it closes in, touches the player and detonates (the blast's sheet, its hurt
   radius outlined for the 3 ticks it can hurt, the push);
2. another is shot down before it reaches the player: a dud pop, its three gores thrown out under gravity.

It replays Boombat.cs and BoombatBlast.cs with their own constants (read from the source) on the real sheets. Left out:
lighting, dust, tiles (the pocket's walls are the bounce), netcode; the player is a stand-in.
"""

import math
from pathlib import Path
import re

from PIL import Image, ImageDraw

NPCS = Path("Content/Underground/NPCs")
SRC = (NPCS / "Boombat.cs").read_text(encoding="utf-8")
BLAST_SRC = Path("Content/Underground/Projectiles/BoombatBlast.cs").read_text(encoding="utf-8")
RIG = (NPCS / "BoombatRigData.cs").read_text(encoding="utf-8")
OUT = Path("docs/media/2026-12-03_underground-boombat.gif")
ZOOM, TICKS_PER_FRAME = 2, 3
W, H = 400, 200                      # the pocket, game px


def num(text, name):
    """A constant's value: a number, or a product or sum of numbers (24f * 16f)."""
    expr = re.search(r"\b" + name + r" = ([\d.f *+\-/]+?)[,;]", text)[1]
    return float(eval(re.sub(r"(\d)f\b", r"\1", expr), {"__builtins__": {}}))


SPEED_X, ACC_X, SPEED_Y, ACC_Y = (num(SRC, n) for n in ("SpeedX", "AccelX", "SpeedY", "AccelY"))
WIDTH, HEIGHT, MARGIN = (int(num(SRC, n)) for n in ("Width", "Height", "TouchMargin"))
TICK_RANGE = num(SRC, "TickRange")
TICK_SLOW, TICK_FAST, FLASH, FLAP = (int(num(SRC, n)) for n in ("TickSlowest", "TickFastest", "FlashTicks", "FlapTicks"))
RADIUS, HURT, BLAST_TPF = num(BLAST_SRC, "Radius"), int(num(BLAST_SRC, "HurtTicks")), int(num(BLAST_SRC, "TicksPerFrame"))
CELL_W, CELL_H, FRAMES = (int(num(RIG, n)) for n in ("CellWidth", "CellHeight", "Frames"))
BELOW, BLAST_CELL, BLAST_FRAMES = (int(num(RIG, n)) for n in ("BelowCenter", "BlastCell", "BlastFrames"))


def sheet(path, n, cw, ch):
    im = Image.open(path).convert("RGBA")
    return [im.crop((0, k * (ch + 2), cw, k * (ch + 2) + ch)) for k in range(n)]


BAT = sheet(NPCS / "Boombat.png", FRAMES, CELL_W, CELL_H)
GLOW = sheet(NPCS / "Boombat_Glow.png", FRAMES, CELL_W, CELL_H)
BLAST = sheet("Content/Underground/Projectiles/BoombatBlast.png", BLAST_FRAMES, BLAST_CELL, BLAST_CELL)
GORES = [Image.open("Content/Underground/Gores/Boombat_Gore%s.png" % g).convert("RGBA") for g in ("Wing", "Head", "Cog")]


def steer(v, d, dy):
    """One pass of the bat's steering (Boombat.Steer, haste 1)."""
    vx, vy = v
    if d == -1 and vx > -SPEED_X:
        vx -= ACC_X
        if vx > SPEED_X:
            vx -= ACC_X
        elif vx > 0:
            vx += ACC_X * 0.5
        vx = max(vx, -SPEED_X)
    elif d == 1 and vx < SPEED_X:
        vx += ACC_X
        if vx < -SPEED_X:
            vx += ACC_X
        elif vx < 0:
            vx -= ACC_X * 0.5
        vx = min(vx, SPEED_X)
    if dy == -1 and vy > -SPEED_Y:
        vy -= ACC_Y
        if vy > SPEED_Y:
            vy -= 0.05
        elif vy > 0:
            vy += 0.03
        vy = max(vy, -SPEED_Y)
    elif dy == 1 and vy < SPEED_Y:
        vy += ACC_Y
        if vy < -SPEED_Y:
            vy += 0.05
        elif vy < 0:
            vy -= 0.03
        vy = min(vy, SPEED_Y)
    return [vx, vy]


class Bat:
    def __init__(self, x, y, vx, vy, seed):
        self.x, self.y, self.v = x, y, [vx, vy]
        self.timer, self.tick_timer, self.flash, self.seed = 0, 0, 0, seed
        self.face = 1 if vx > 0 else -1

    def update(self, target):
        self.timer += 1
        d = 1 if target[0] >= self.x else -1
        dy = 1 if target[1] >= self.y else -1
        self.v = steer(steer(self.v, d, dy), d, dy)
        nx, ny = self.x + self.v[0], self.y + self.v[1]
        if nx - WIDTH / 2 < 0 or nx + WIDTH / 2 > W:               # vanilla's bounce at half speed
            self.v[0] = -self.v[0] * 0.5
            if d == -1 and 0 < self.v[0] < 2:
                self.v[0] = 2
            if d == 1 and -2 < self.v[0] < 0:
                self.v[0] = -2
            nx = self.x
        if ny - HEIGHT / 2 < 0 or ny + HEIGHT / 2 > FLOOR:
            self.v[1] = -self.v[1] * 0.5
            if 0 < self.v[1] < 1:
                self.v[1] = 1
            if -1 < self.v[1] < 0:
                self.v[1] = -1
            ny = self.y
        self.x, self.y = nx, ny
        if abs(self.v[0]) > 0.15:
            self.face = 1 if self.v[0] > 0 else -1
        if self.flash:
            self.flash -= 1
        dist = math.hypot(target[0] - self.x, target[1] - self.y)
        ticked = False
        if dist <= TICK_RANGE:
            self.tick_timer -= 1
            if self.tick_timer <= 0:
                close = 1 - dist / TICK_RANGE
                self.tick_timer = int(TICK_SLOW + (TICK_FAST - TICK_SLOW) * close * close)
                self.flash = FLASH
                ticked = True
        return ticked

    def box(self, margin=0):
        return (self.x - WIDTH / 2 - margin, self.y - HEIGHT / 2 - margin, self.x + WIDTH / 2 + margin,
                self.y + HEIGHT / 2 + margin)


FLOOR = H - 24
PLAYER_W, PLAYER_H = 20, 42


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def background():
    bg = Image.new("RGBA", (W, H), (36, 28, 26, 255))
    d = ImageDraw.Draw(bg)
    for x in range(0, W, 16):                                       # a cave wall behind, the stone floor
        for y in range(0, H, 16):
            if (x // 16 + y // 16) % 3 == 0:
                d.rectangle((x, y, x + 15, y + 15), fill=(42, 32, 29, 255))
    d.rectangle((0, FLOOR, W, H), fill=(74, 58, 50, 255))
    for x in range(0, W, 16):
        d.rectangle((x, FLOOR, x + 15, FLOOR + 3), fill=(96, 78, 66, 255))
        d.line((x, FLOOR, x, H), fill=(58, 44, 38, 255))
    return bg


def draw_player(img, px, py, hurt):
    d = ImageDraw.Draw(img)
    body = (196, 86, 70, 255) if hurt else (88, 112, 160, 255)
    d.rectangle((px - 10, py - 42, px + 9, py - 1), fill=body)
    d.rectangle((px - 7, py - 40, px + 6, py - 28), fill=(232, 190, 150, 255))
    d.rectangle((px - 10, py - 12, px + 9, py - 1), fill=(60, 64, 80, 255))


def draw_bat(img, bat):
    frame = int((bat.timer + bat.seed * 3) / FLAP) % FRAMES
    spr, gl = BAT[frame], GLOW[frame]
    if bat.face == 1:
        spr, gl = spr.transpose(Image.FLIP_LEFT_RIGHT), gl.transpose(Image.FLIP_LEFT_RIGHT)
    at = (round(bat.x - CELL_W / 2), round(bat.y + BELOW - CELL_H))
    img.alpha_composite(spr, at)
    strength = 1.0 if bat.flash else 0.6
    base = img.load()
    g = gl.load()
    for y in range(CELL_H):
        for x in range(CELL_W):
            r, gg, b, a = g[x, y]
            if a and 0 <= at[0] + x < W and 0 <= at[1] + y < H:
                q = base[at[0] + x, at[1] + y]
                base[at[0] + x, at[1] + y] = (min(255, q[0] + int(r * strength * 0.35)), min(255, q[1] + int(gg * strength * 0.35)),
                                              min(255, q[2] + int(b * strength * 0.35)), 255)


def frame_image(scene):
    img = background()
    scene(img)
    return img.resize((W * ZOOM, H * ZOOM), Image.NEAREST)


def label(img, text, sub=None):
    d = ImageDraw.Draw(img)
    d.text((W * ZOOM // 2, 8), text, anchor="mt", fill=(236, 230, 220))
    if sub:
        d.text((W * ZOOM // 2, 22), sub, anchor="mt", fill=(200, 190, 176))
    d.text((W * ZOOM // 2, H * ZOOM - 6), "Offline simulation with the real sheets and constants (2x zoom); no lighting, tiles or dust",
           anchor="mb", fill=(176, 164, 150))


def run():
    movie = []
    # 1: it closes in and detonates on touch
    player = [W - 70.0, float(FLOOR)]
    bat = Bat(40.0, 60.0, 1.0, 0.4, 0)
    ticks_text = 0
    blast_at, blast_age, push = None, -1, 0.0
    for tick in range(0, 420):
        target = (player[0], player[1] - PLAYER_H / 2)
        if blast_at is None:
            if bat.update(target):
                ticks_text = 8
            pbox = (player[0] - PLAYER_W / 2, player[1] - PLAYER_H, player[0] + PLAYER_W / 2, player[1])
            if overlap(bat.box(MARGIN), pbox):
                blast_at, blast_age = (bat.x, bat.y), 0
                push = 6.0 if player[0] >= bat.x else -6.0
        else:
            blast_age += 1
            if blast_age < 14:
                player[0] = min(W - 14.0, max(14.0, player[0] + push * (1 - blast_age / 14)))
            if blast_age > BLAST_FRAMES * BLAST_TPF + 24:
                break
        if ticks_text:
            ticks_text -= 1
        if tick % TICKS_PER_FRAME:
            continue

        def scene(img, bat=bat, blast_at=blast_at, blast_age=blast_age, ticks_text=ticks_text):
            draw_player(img, round(player[0]), round(player[1]), blast_at is not None and 0 <= blast_age < 18)
            if blast_at is None:
                draw_bat(img, bat)
                if ticks_text:
                    ImageDraw.Draw(img).text((round(bat.x) + 6, round(bat.y) - 30), "tick", fill=(255, 199, 90, 255))
            else:
                k = min(BLAST_FRAMES - 1, blast_age // BLAST_TPF)
                if k < BLAST_FRAMES:
                    img.alpha_composite(BLAST[k], (round(blast_at[0] - BLAST_CELL / 2), round(blast_at[1] - BLAST_CELL / 2)))
                if blast_age < HURT:
                    ImageDraw.Draw(img).ellipse((blast_at[0] - RADIUS, blast_at[1] - RADIUS, blast_at[0] + RADIUS, blast_at[1] + RADIUS),
                                                outline=(255, 120, 90, 255))
                if 2 <= blast_age < 40:
                    ImageDraw.Draw(img).text((round(player[0]) - 8, round(player[1]) - 60 - blast_age // 3), "44",
                                             fill=(255, 140, 90, 255))

        img = frame_image(scene)
        dist = math.hypot(bat.x - player[0], bat.y - player[1] + PLAYER_H / 2)
        label(img, "1. It closes in, its fuse ticking faster, and detonates on touch",
              "blast 44 (Expert), 32 px radius, no blocks broken" if blast_at else "distance %d px, tick every %d ticks" % (
                  dist, max(TICK_FAST, int(TICK_SLOW + (TICK_FAST - TICK_SLOW) * max(0.0, 1 - dist / TICK_RANGE) ** 2))))
        movie.append(img)
    # 2: shot down first, it only pops
    bat = Bat(36.0, 50.0, 1.5, 0.2, 1)
    player = [W - 70.0, float(FLOOR)]
    dead_at, gores, shot = None, [], 0
    for tick in range(0, 260):
        target = (player[0], player[1] - PLAYER_H / 2)
        if dead_at is None:
            bat.update(target)
            if tick >= 24 and tick % 6 == 0:
                shot = 4
                if tick >= 42:
                    dead_at = (bat.x, bat.y)
                    for i, g in enumerate(GORES):
                        a = -2.4 + i * 0.9
                        gores.append([bat.x, bat.y, math.cos(a) * 2.6, math.sin(a) * 2.6 - 1.5, g])
        else:
            for g in gores:
                g[3] += 0.25
                g[0] += g[2]
                g[1] = min(FLOOR - g[4].height, g[1] + g[3])
                if g[1] >= FLOOR - g[4].height:
                    g[2] *= 0.8
        if shot:
            shot -= 1
        if tick % TICKS_PER_FRAME:
            continue

        def scene(img, bat=bat, dead_at=dead_at, shot=shot, tick=tick):
            draw_player(img, round(player[0]), round(player[1]), False)
            d = ImageDraw.Draw(img)
            if shot and dead_at is None:
                d.line((player[0] - 10, player[1] - 26, bat.x, bat.y), fill=(255, 230, 140, 255), width=1)
            if dead_at is None:
                draw_bat(img, bat)
            else:
                for g in gores:
                    img.alpha_composite(g[4], (round(g[0] - g[4].width / 2), round(g[1])))
                age = (tick - 42)
                if age < 24:
                    for j in range(5):
                        a = j * 1.26 + 0.3
                        r = 3 + age * 0.4
                        cx, cy = dead_at[0] + math.cos(a) * r, dead_at[1] + math.sin(a) * r - age * 0.3
                        size = max(1, 5 - age // 5)
                        d.ellipse((cx - size, cy - size, cx + size, cy + size), fill=(170, 172, 176, 255))

        img = frame_image(scene)
        label(img, "2. Shot down before it reaches anyone, it only pops", "no blast; it drops its loot (1-2 Rusted Cogs, 50%)")
        movie.append(img)
    return movie


def sheet_png(path=Path("docs/media/2026-12-03_underground-boombat.png"), z=3):
    """The sprites at 3x: the flap over a cave and a sky (the first frame again after the last), the glow, the blast,
    the gores and the banner."""
    pad = 10
    banner = Image.open("Content/Banners/Items/BoombatBanner.png").convert("RGBA")
    width = (FRAMES + 2) * (CELL_W * z + pad) + pad
    height = 2 * (CELL_H * z + pad) + max(BLAST_CELL * z // 2, banner.height * z) + 3 * pad + 20
    out = Image.new("RGBA", (width, height), (22, 20, 24, 255))
    d = ImageDraw.Draw(out)
    for row, bg in enumerate(((40, 34, 32, 255), (170, 190, 210, 255))):
        y = pad + row * (CELL_H * z + pad)
        for k in range(FRAMES + 2):
            cell = Image.new("RGBA", (CELL_W, CELL_H), bg)
            if k <= FRAMES:
                cell.alpha_composite(BAT[k % FRAMES])
            else:
                cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 255))
                cell.alpha_composite(GLOW[0])
            out.alpha_composite(cell.resize((CELL_W * z, CELL_H * z), Image.NEAREST), (pad + k * (CELL_W * z + pad), y))
    y = 2 * (CELL_H * z + pad) + pad
    for k in range(BLAST_FRAMES):
        cell = Image.new("RGBA", (BLAST_CELL, BLAST_CELL), (40, 34, 32, 255))
        cell.alpha_composite(BLAST[k])
        out.alpha_composite(cell.resize((BLAST_CELL * z // 2, BLAST_CELL * z // 2), Image.NEAREST),
                            (pad + k * (BLAST_CELL * z // 2 + pad), y))
    x = pad + BLAST_FRAMES * (BLAST_CELL * z // 2 + pad) + 2 * pad
    for g in GORES + [banner]:
        cell = Image.new("RGBA", g.size, (40, 34, 32, 255))
        cell.alpha_composite(g)
        out.alpha_composite(cell.resize((g.width * z, g.height * z), Image.NEAREST), (x, y))
        x += g.width * z + 2 * pad
    d.text((pad, height - 14), "Boombat: the flap (6 frames, 4 ticks each; frame 0 again), its glow; the blast (6 x 4 ticks, at 1.5x); "
           "the gores and the banner. 3x.", fill=(200, 190, 176))
    out.convert("RGB").save(path)
    print(path)


def main():
    sheet_png()
    movie = run()
    rgb = [m.convert("RGB") for m in movie]
    rgb[0].save(OUT, save_all=True, append_images=rgb[1:], duration=TICKS_PER_FRAME * 1000 // 60, loop=0, optimize=True)
    print(f"{OUT}: {len(rgb)} frames ({len(rgb) * TICKS_PER_FRAME / 60:.1f} s), {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
