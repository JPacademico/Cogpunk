"""D5 proofs for Cogpunk 0.10.0 (2026-12-02), built from the real sprite sheets and the constants parsed out of the C#
files, replayed tick by tick (60 ticks = 1 s).

    python -P tools/sim/update_0_10_0_sim.py [--out docs/media] [--only flames,slash,cylinders,lantern,whistles]

Writes:
    2026-12-02_boss-cursed-conductor-ghost-flames.gif  the Cursed Conductor against a low ceiling, his lantern's glass
                                              inside it: a fan of the redrawn ghost flames (7 px a tick, a trail of four
                                              puffs) passes out of the ceiling, dimmed while in it, and lands on the floor
                                              (the first to land opens the rift, its ghost rises 1.5 s later); a fan at a
                                              player level with him: a flame going up stays in the ceiling, dimmed, and
                                              never bursts on it. Then a close-up (3x, 1/3 speed) of 0.9.0's flame over
                                              0.10.0's crossing a band of blocks. ConductorFlame.AI and PreDraw step for
                                              step.
    2026-12-02_research-bandits-dream-slash.gif  the right-click slash, 0.9.0 (12 ticks, linear, no trail) beside 0.10.0
                                              (8 ticks, smoothstep, the gold phantom slash over the last 3 ticks' sweep),
                                              2x, 1/3 speed, then real speed (BanditsSlash.AngleAt and PreDraw).
    2026-12-02_weapons-gun-cylinders.gif       the Sheriff's Revolver and the Bandit's Dream, each its own cylinder (the
                                              rounds over the head as RevolverCylinderLayer draws them): four shots, a
                                              swap, two shots, a swap back; 1.5 s without a shot and the gun tops itself
                                              up a round every 0.25 s; a shot stops the top-up; the holstered gun topped
                                              itself up too (GunCylinderPlayer).
    2026-12-02_weapon-cursed-lantern-souls.gif  the Cursed Lantern's souls passing through a wall to an enemy behind it,
                                              and a soul whose life runs out mid-chase held until it catches its enemy
                                              (its life drawn under it as a bar; SoulFire.AI).
    2026-12-02_items-whistles.png              the Cursed Whistle (the Broken Whistle was removed in 0.10.1), 0.9.0's beside 0.10.0's, as
                                              exported (2x), at 4x, over dark and light, and in an inventory slot.

The 0.9.0 sprites are read from the last commit before 0.10.0 (d50919d). Leaves out: lighting (all drawn full bright),
dust, sounds, vanilla's player art and physics (a stand-in player), netcode; the enemies are stand-ins (vanilla's art is
not in this repository). Numbers are Expert's.
"""
import argparse
import io
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from trashtr0m_loot_sim import Gif, consts, load, player_sprite, TPF  # noqa: E402
from update_2026_11_04_sim import town_backdrop, HURT, STEAM  # noqa: E402
from update_2026_11_04b_sim import Conductor, faded  # noqa: E402
from update_2026_11_05_sim import Rift, Ghost  # noqa: E402
from update_2026_11_09_sim import KC, idle_frame, draw_halo, lantern_point  # noqa: E402

BEFORE = "d50919d"                                       # the last commit before 0.10.0
BOSS = "Content/Bosses/CursedConductor/"
WEP = BOSS + "Weapons/"
TOWN = "Content/OldBrassTown/"
RW = "Content/Research/Weapons/"
GHOST_GREEN = (140, 201, 176)
CURSE = (118, 220, 162)
GOLD = (255, 199, 90)
SOUL = (198, 168, 255)
TILE = 16


def old_png(path):
    """A sprite as it was in 0.9.0."""
    data = subprocess.run(["git", "show", BEFORE + ":" + path], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


def cells(sheet, w, h, n, gap=2):
    return [sheet.crop((0, k * (h + gap), w, k * (h + gap) + h)) for k in range(n)]


def over(img, sprite, xy, opacity=1.0):
    """alpha_composite at any position (off the edges clipped), faded by `opacity` (Color.White * opacity)."""
    if opacity <= 0:
        return
    if opacity < 1.0:
        sprite = faded(sprite, opacity)
    x, y = int(math.floor(xy[0])), int(math.floor(xy[1]))
    sx, sy = max(0, -x), max(0, -y)
    if sx >= sprite.width or sy >= sprite.height or x >= img.width or y >= img.height:
        return
    if sx or sy:
        sprite = sprite.crop((sx, sy, sprite.width, sprite.height))
    img.alpha_composite(sprite, (x + sx, y + sy))


def add_light(img, sprite, xy, opacity):
    """Drawn added onto what is behind it (new Color(255, 255, 255, 0) * opacity in the premultiplied batch)."""
    if opacity <= 0:
        return
    x, y = int(math.floor(xy[0])), int(math.floor(xy[1]))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.width, x + sprite.width), min(img.height, y + sprite.height)
    if x1 <= x0 or y1 <= y0:
        return
    s = sprite.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    a = s.getchannel("A").point(lambda v: int(v * min(1.0, opacity)))
    light = Image.composite(s.convert("RGB"), Image.new("RGB", s.size, (0, 0, 0)), a)   # rgb * alpha * opacity
    region = img.crop((x0, y0, x1, y1))
    rgb = ImageChops.add(region.convert("RGB"), light)
    img.paste(Image.merge("RGBA", rgb.split() + (region.getchannel("A"),)), (x0, y0))


def draw_turned(img, sprite, at, origin, angle, flip_v=False, opacity=1.0, additive=False):
    """SpriteBatch.Draw with a rotation and an origin: the sprite (flipped first, the origin given in the flipped image as
    the C# gives it) turned by `angle` (radians, clockwise on screen) about the origin, which lands on `at`; nearest
    neighbour, like the GPU's point sampling."""
    s = sprite.transpose(Image.FLIP_TOP_BOTTOM) if flip_v else sprite
    ox, oy = origin
    r = int(math.ceil(max(math.hypot(cx - ox, cy - oy) for cx in (0, s.width) for cy in (0, s.height)))) + 2
    pad = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    pad.paste(s, (int(round(r - ox)), int(round(r - oy))))
    pad = pad.rotate(-math.degrees(angle), resample=Image.NEAREST, center=(r, r))
    xy = (int(round(at[0] - r)), int(round(at[1] - r)))
    if additive:
        add_light(img, pad, xy, opacity)
    else:
        over(img, pad, xy, opacity)


def caption(gif, img, xy, s, chars, fill=(238, 241, 243)):
    """Text wrapped at `chars` characters a line, 18 px apart."""
    lines, line = [], ""
    for word in s.split(" "):
        if line and len(line) + 1 + len(word) > chars:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word) if line else word
    lines.append(line)
    for k, ln in enumerate(lines):
        gif.text(img, (xy[0], xy[1] + 18 * k), ln, fill=fill)


def blocks(img, solid, x0, y0, x1, y1, base=(74, 66, 74), edge=(52, 46, 56), lit=(102, 92, 98)):
    """Draws the solid tiles in a rectangle of the canvas: a plain block with a lit top-left and a dark seam."""
    d = ImageDraw.Draw(img)
    for tx in range(x0 // TILE, (x1 + TILE - 1) // TILE):
        for ty in range(y0 // TILE, (y1 + TILE - 1) // TILE):
            if not solid(tx, ty):
                continue
            x, y = tx * TILE, ty * TILE
            d.rectangle([x, y, x + TILE - 1, y + TILE - 1], fill=base + (255,))
            d.line([x, y + TILE - 1, x + TILE - 1, y + TILE - 1], fill=edge + (255,))
            d.line([x + TILE - 1, y, x + TILE - 1, y + TILE - 1], fill=edge + (255,))
            if not solid(tx, ty - 1):
                d.line([x, y, x + TILE - 1, y], fill=lit + (255,))
            if not solid(tx - 1, ty):
                d.line([x, y, x, y + TILE - 1], fill=lit + (255,))


def box_solid(solid, x, y, w, h):
    """Collision.SolidCollision: any solid tile overlapping the box."""
    for tx in range(int(math.floor(x / TILE)), int(math.ceil((x + w) / TILE))):
        for ty in range(int(math.floor(y / TILE)), int(math.ceil((y + h) / TILE))):
            if solid(tx, ty):
                return True
    return False


def boxes_meet(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ================================================================================================
# 1. The ghost flames
# ================================================================================================
KF = consts(BOSS + "Projectiles/ConductorFlame.cs")
_src = open(BOSS + "Projectiles/ConductorFlame.cs", encoding="utf-8").read()
PUFF_OPACITY = [float(v.strip().rstrip("f")) for v in re.search(r"PuffOpacity = \{([^}]*)\}", _src).group(1).split(",")]
FC, FN, TC, TN = KC["FlameCell"], KC["FlameFrames"], KC["FlameTrailCell"], KC["FlameTrailFrames"]
FLAMES = cells(load(BOSS + "Projectiles/ConductorFlame.png"), FC, FC, FN)
PUFFS = cells(load(BOSS + "Projectiles/ConductorFlame_Trail.png"), TC, TC, TN)
SIZE = 16                                                 # Projectile.width/height


class GhostFlame:
    """ConductorFlame, tick for tick: it flies straight; every tick it is "in a block" when its box overlaps one, it is
    "cleared" once it has been out of blocks, and it can land (tileCollide) only when cleared and going down faster than
    LandingFall. oldPos as vanilla keeps it (TrailingMode 0: after the move, [0] = where it is now)."""

    def __init__(self, cx, cy, vx, vy, volley):
        self.x, self.y = cx - SIZE / 2, cy - SIZE / 2
        self.vx, self.vy = vx, vy
        self.volley = volley
        self.cleared = self.in_block = self.landed = self.dead = False
        self.left = KF["Lifetime"]
        self.frame = self.counter = 0
        self.old = []

    @property
    def centre(self):
        return (self.x + SIZE / 2, self.y + SIZE / 2)

    def box(self):
        return (self.x, self.y, self.x + SIZE, self.y + SIZE)

    def update(self, solid):
        self.in_block = box_solid(solid, self.x, self.y, SIZE, SIZE)
        self.cleared |= not self.in_block
        collide = self.cleared and self.vy > KF["LandingFall"]
        self.counter += 1
        if self.counter >= KF["FrameTicks"]:
            self.counter = 0
            self.frame = (self.frame + 1) % FN
        if collide and box_solid(solid, self.x + self.vx, self.y + self.vy, SIZE, SIZE):
            n = int(math.hypot(self.vx, self.vy)) + 1             # Collision.TileCollision: up to the block, then
            for _ in range(n):                                    # OnTileCollide (landed) and the kill
                sx, sy = self.vx / n, self.vy / n
                if box_solid(solid, self.x + sx, self.y + sy, SIZE, SIZE):
                    break
                self.x += sx
                self.y += sy
            self.landed = self.dead = True
        else:
            self.x += self.vx
            self.y += self.vy
        self.old.insert(0, (self.x, self.y))
        del self.old[KF["TrailFirst"] + TN:]
        self.left -= 1
        if self.left <= 0:
            self.dead = True

    def draw(self, img, cam=(0, 0)):
        """PreDraw: the puffs (oldPos[TrailFirst + i]), swaying across the way it flies, see-through; then the head a
        little see-through with its light added; all dimmer in a block."""
        dim = KF["InBlockDim"] if self.in_block else 1.0
        n = math.hypot(self.vx, self.vy) or 1.0
        across = (-self.vy / n, self.vx / n)
        half = SIZE / 2 - TC / 2
        age = KF["Lifetime"] - self.left
        for i in range(min(TN, len(PUFF_OPACITY)) - 1, -1, -1):
            k = KF["TrailFirst"] + i
            if k >= len(self.old):
                continue
            sway = math.sin(age * 0.21 + i * 1.9) * KF["SwayPixels"]
            at = (math.floor(self.old[k][0] + half + across[0] * sway - cam[0]), math.floor(self.old[k][1] + half + across[1] * sway - cam[1]))
            over(img, PUFFS[i], at, PUFF_OPACITY[i] * dim)
        c = self.centre
        head = (math.floor(c[0] - FC / 2 - cam[0]), math.floor(c[1] - FC / 2 - cam[1]))
        over(img, FLAMES[self.frame], head, KF["HeadOpacity"] * dim)
        add_light(img, FLAMES[self.frame], head, KF["GlowOpacity"] * dim)


def fan(origin, target, volley):
    fx, fy = origin
    dx, dy = target[0] - fx, target[1] - fy
    n = math.hypot(dx, dy) or 1.0
    ax, ay = dx / n * KC["BoltSpeed"], dy / n * KC["BoltSpeed"]
    out = []
    for k in range(int(KC["Bolts"])):
        turn = (k - (KC["Bolts"] - 1) * 0.5) * KC["BoltSpread"]
        c, s = math.cos(turn), math.sin(turn)
        out.append(GhostFlame(fx, fy, ax * c - ay * s, ax * s + ay * c, volley))
    return out


def scene_flames(out, font):
    W, H = 900, 440
    CEIL, G, LEDGE, LEDGE_X0, LEDGE_X1 = 128, 400, 224, 704, 816

    def solid(tx, ty):
        if ty * TILE < CEIL or ty * TILE >= G:
            return True
        return LEDGE_X0 <= tx * TILE < LEDGE_X1 and ty * TILE >= LEDGE

    bg = Image.new("RGBA", (W, H))
    dbg = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        dbg.line([0, y, W, y], fill=(int(46 - 16 * t), int(40 - 12 * t), int(58 - 10 * t), 255))
    blocks(bg, solid, 0, 0, W, H)
    gif = Gif(font, (W, H), scale=1.0)
    boss = Conductor()
    players = [(170.0, float(G)), (760.0, float(LEDGE))]
    boss.x, boss.y = 452.0, 0.0
    lx, ly = lantern_point(boss, idle_frame(0))
    boss.y += (CEIL - 3) - ly                                   # his lantern's glass 3 px inside the ceiling's last row
    flames, rifts, ghosts, pops = [], [], [], []
    claimed = set()
    throws = [(0, 0), (150, 1)]                                 # (windup start, target)
    volley_target, throw_tick = 0, -1
    landed_count = 0
    notes = [(0, "0.10.0: he hovers against a low ceiling, his lantern's glass inside it, and throws at the player below"),
             (30, "the fan of 3 redrawn ghost flames (7 px a tick, was 8.5): thrown inside the ceiling, they pass out of it"),
             (66, "going down they land: the first to land opens the rift (one ghost a volley); 0.9.0 burst them on the ceiling"),
             (150, "a target level with him: a flame going up or level never lands, so it can't burst on the ceiling"),
             (210, "it passes through, dimmed (45%) while in a block, and fades at the end of its 2.5 s; the rift's ghost rises")]
    total = 330
    for tick in range(total):
        for (t0, target) in throws:
            if tick == t0:
                throw_tick, volley_target = 0, target
        t = players[volley_target]
        if abs(t[0] - boss.x) > 8:
            boss.face = 1 if t[0] > boss.x else -1
        frame = idle_frame(tick)
        if throw_tick >= 0:
            throw_tick += 1
            if throw_tick == KC["ThrowWindup"]:
                flames += fan(lantern_point(boss, frame), (t[0], t[1] - 21), tick)
            if throw_tick >= KC["ThrowWindup"] + KC["ThrowRelease"] + KC["ThrowRecover"]:
                throw_tick = -1
        for f in flames:
            f.update(solid)
            if f.dead:
                if f.landed:
                    landed_count += 1
                    if f.volley not in claimed:                   # CursedConductor.ClaimVolleyGhost
                        claimed.add(f.volley)
                        n = math.hypot(f.vx, f.vy) or 1.0
                        c = f.centre
                        rifts.append(Rift(c[0] - f.vx / n * 10, c[1] - f.vy / n * 10, KC["RiftDelay"]))
                        pops.append((tick, c[0] - 30, c[1] - 30, "lands: a rift", GHOST_GREEN))
                    else:
                        pops.append((tick, f.centre[0] - 16, f.centre[1] - 24, "lands", GHOST_GREEN))
                continue
            for p in players:
                if boxes_meet(f.box(), (p[0] - 10, p[1] - 42, p[0] + 10, p[1])):
                    f.dead = True
                    pops.append((tick, p[0] - 22, p[1] - 70, "cursed", CURSE))
        flames = [f for f in flames if not f.dead]
        for r in list(rifts):
            if not r.update():
                rifts.remove(r)
                ghosts.append(Ghost(r.x, r.y - 10))
        for g in ghosts:
            g.update((players[0][0], players[0][1] - 21))
        if tick % TPF:
            continue
        img = bg.copy()
        boss.draw(img, frame, 1.0, TPF)
        draw_halo(img, boss, frame, throw_tick)
        for p in players:
            over(img, player_sprite(flip=p[0] > boss.x), (p[0] - 20, p[1] - 56))
        for r in rifts:
            r.draw(img)
        for g in ghosts:
            g.draw(img)
        for f in flames:
            f.draw(img)
        dimmed = [f for f in flames if f.in_block]
        if dimmed and tick >= 150:
            c = dimmed[0].centre
            gif.text(img, (min(int(c[0]) + 14, W - 300), int(c[1]) - 26), "in the ceiling: dimmed, passing through", fill=GHOST_GREEN)
        for (t0, x, y, s, col) in pops:
            if tick - t0 < 45:
                gif.text(img, (int(x), int(y - (tick - t0) * 0.5)), s, fill=col)
        gif.text(img, (8, 6), [n for (t0, n) in notes if tick >= t0][-1])
        gif.text(img, (8, H - 22), "flames: %d | in a block (dimmed): %d | landed: %d | rifts: %d | 2.5 s life, %d px a tick" % (
            len(flames), len(dimmed), landed_count, len(claimed), KC["BoltSpeed"]), fill=STEAM)
        gif.push(img)
    closeup_flames(gif, W, H)
    gif.save(out)


def closeup_flames(gif, W, H):
    """3x, 1/3 speed (a frame a tick): 0.9.0's flame (drawn plain, no trail) over 0.10.0's, flying level through a band
    of blocks."""
    CW, CH, S = W // 3, H // 3, 3
    band = (6, 9)                                              # tile columns 6..8: x 96..143, in 0.10.0's lane only

    def solid(tx, ty):
        return band[0] <= tx < band[1] and ty * TILE >= CH // 2

    old = cells(old_png(BOSS + "Projectiles/ConductorFlame.png"), FC, FC, FN)
    for loop in range(2):
        new = GhostFlame(-24.0, CH * 0.72, KC["BoltSpeed"], 0.0, 0)
        ox, oy, oframe, ocount = -24.0, CH * 0.3, 0, 0
        for tick in range(int((CW + 60) / KC["BoltSpeed"])):
            new.update(solid)
            ox += 8.5                                           # 0.9.0's speed
            ocount += 1
            if ocount >= KF["FrameTicks"]:
                ocount, oframe = 0, (oframe + 1) % FN
            small = Image.new("RGBA", (CW, CH), (30, 28, 40, 255))
            d = ImageDraw.Draw(small)
            d.line([0, CH // 2, CW, CH // 2], fill=(60, 56, 72, 255))
            blocks(small, lambda tx, ty: solid(tx, ty), 0, 0, CW, CH)
            over(small, old[oframe], (ox - FC / 2, oy - FC / 2))
            new.draw(small)
            img = small.resize((CW * S, CH * S), Image.NEAREST)
            if img.size != (W, H):
                full = Image.new("RGBA", (W, H), (30, 28, 40, 255))
                full.paste(img, (0, 0))
                img = full
            gif.text(img, (8, 6), "close-up, 3x, 1/3 speed: 0.9.0 (top: plain, 8.5 px a tick; it burst on any block) over 0.10.0")
            gif.text(img, (8, CH * S * 0.5 + 8), "0.10.0: a wailing ghost, 88% opaque with its light added, a trail of 4 puffs; dimmed in a block",
                     fill=GHOST_GREEN)
            gif.push(img)


# ================================================================================================
# 2. The Bandit's Dream's slash
# ================================================================================================
KB = consts(RW + "BanditsDream.cs")
KB["TrailStep"] = math.radians(12)                         # 12f * MathHelper.Pi / 180f (the parser skips MathHelper)
OLD_TICKS, OLD_PAUSE, OLD_MULT, OLD_DAMAGE = 12, 6, 6.0, 34  # 0.9.0 (d50919d)
GUN = load(RW + "BanditsDream.png")
SLASHES = cells(load(RW + "BanditsSlashTrail.png"), KB["TrailW"], KB["TrailH"], KB["TrailFrames"], KB["TrailGap"])


def angle_new(elapsed, aim=0.0, side=1):
    t = min(1.0, max(0.0, elapsed / KB["Ticks"]))
    return aim - side * KB["Arc"] * 0.5 + side * KB["Arc"] * (t * t * (3 - 2 * t))


def angle_old(progress, aim=0.0, side=1):
    return aim - side * KB["Arc"] * 0.5 + side * KB["Arc"] * progress


def draw_gun(img, hand, angle):
    left = math.cos(angle) < 0
    origin = (KB["GripX"], GUN.height - KB["GripY"] if left else KB["GripY"])
    draw_turned(img, GUN, hand, origin, angle + (-KB["TipTilt"] if left else KB["TipTilt"]), flip_v=left)


def draw_trail(img, hand, elapsed, side=1):
    angle = angle_new(elapsed, side=side)
    span = abs(angle - angle_new(elapsed - KB["TrailTicks"], side=side))
    if span < KB["TrailMin"]:
        return
    frame = min(KB["TrailFrames"], max(1, int(span / KB["TrailStep"] + 0.5))) - 1
    clockwise = side > 0
    pivot = (KB["TrailPivotX"], KB["TrailPivotY"] if clockwise else KB["TrailH"] - KB["TrailPivotY"])
    opacity = KB["TrailOpacity"] * min(1.0, max(0.35, span / KB["TrailFull"]))
    draw_turned(img, SLASHES[frame], hand, pivot, angle, flip_v=not clockwise, opacity=opacity, additive=True)


def blade_hits(hand, angle, box):
    """CheckAABBvLineCollision along the blade (BladeWidth wide), sampled."""
    for k in range(21):
        u = k / 20 * KB["Reach"]
        x, y = hand[0] + math.cos(angle) * u, hand[1] + math.sin(angle) * u
        hw = KB["BladeWidth"] / 2
        if box[0] - hw < x < box[2] + hw and box[1] - hw < y < box[3] + hw:
            return True
    return False


def scene_slash(out, font):
    PW, PH, S = 250, 160, 2
    W, H = PW * S * 2 + 12, PH * S + 34
    feet = 140
    hand = (78.0, feet - 21.0)
    dummy = (150, feet - 48, 182, feet)
    gif = Gif(font, (W, H), scale=1.0)
    cycle = KB["Ticks"] + KB["PauseTicks"]
    assert cycle == OLD_TICKS + OLD_PAUSE                    # a slash every 18 ticks, then and now

    def panel(tick, new):
        img = Image.new("RGBA", (PW, PH), (40, 36, 52, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([0, feet, PW, PH], fill=(78, 62, 54, 255))
        d.line([0, feet, PW, feet], fill=(120, 96, 70, 255))
        d.rectangle(list(dummy), fill=(138, 90, 60, 255), outline=(47, 27, 20, 255))
        over(img, player_sprite(), (hand[0] - 20, feet - 56))
        e = tick % cycle + 1                                    # the tick of the sweep (1 = its first)
        sweep = KB["Ticks"] if new else OLD_TICKS
        if e < sweep:                                           # drawn on ticks 1 .. sweep - 1 (killed on the last)
            if new:
                draw_trail(img, hand, e)
                draw_gun(img, hand, angle_new(e))
            else:
                draw_gun(img, hand, angle_old(e / OLD_TICKS))
        else:
            draw_gun(img, hand, 0.0)                            # held at rest between slashes
        return img, e

    pops = {True: [], False: []}
    hit = {True: -1, False: -1}
    total_slow, total_fast = cycle * 4, cycle * 4
    for tick in range(total_slow + total_fast):
        fast = tick >= total_slow
        frames = []
        for new in (False, True):
            img, e = panel(tick, new)
            sweep = KB["Ticks"] if new else OLD_TICKS
            n = tick // cycle
            if e <= sweep and hit[new] != n:
                a1 = angle_new(e) if new else angle_old(min(1.0, e / OLD_TICKS))
                if blade_hits(hand, a1, dummy):
                    hit[new] = n
                    dmg = int(round(KB["SlashMultiplier"] * KB["Damage"])) if new else int(OLD_MULT * OLD_DAMAGE)
                    pops[new].append((tick, str(dmg)))
            frames.append((img, e, new))
        if fast and tick % TPF:
            continue
        canvas = Image.new("RGBA", (W, H), (24, 22, 30, 255))
        for k, (img, e, new) in enumerate(frames):
            big = img.resize((PW * S, PH * S), Image.NEAREST)
            canvas.paste(big, (k * (PW * S + 12), 34))
            x0 = k * (PW * S + 12)
            sweep = KB["Ticks"] if new else OLD_TICKS
            label = ("0.10.0 on: %d ticks, eased, the phantom slash; now %.1fx %d = %d a hit" % (
                KB["Ticks"], KB["SlashMultiplier"], KB["Damage"], int(round(KB["SlashMultiplier"] * KB["Damage"]))) if new else
                "0.9.0: %d ticks, linear, no trail; %dx %d = %d a hit" % (OLD_TICKS, OLD_MULT, OLD_DAMAGE, OLD_MULT * OLD_DAMAGE))
            gif.text(canvas, (x0 + 8, 8), label, fill=GOLD if new else (238, 241, 243))
            gif.text(canvas, (x0 + 8, H - 24), ("sweep tick %d of %d" % (e, sweep)) if e < sweep else "between slashes", fill=STEAM)
            for (t0, s) in pops[new]:
                if tick - t0 < (40 if not fast else 60):
                    gif.text(canvas, (x0 + 166 * S - 20, 34 + (dummy[1] - 18) * S - (tick - t0) * (1.2 if not fast else 0.4)), s, fill=HURT)
        gif.text(canvas, (W - 120, H - 24), "real speed" if fast else "1/3 speed, 2x", fill=GOLD)
        gif.push(canvas)
    gif.save(out)


# ================================================================================================
# 3. One cylinder a gun, and the top-up
# ================================================================================================
KG = consts(TOWN + "Weapons/GunCylinderPlayer.cs", TOWN + "Weapons/RevolverCylinderLayer.cs")
KS = consts(TOWN + "Weapons/SheriffsRevolver.cs")
ROUND = load(TOWN + "Weapons/SheriffsRevolver_Round.png")
PIP_FULL = ROUND.crop((0, 0, KG["Size"], KG["Size"]))
PIP_EMPTY = ROUND.crop((0, KG["Stride"], KG["Size"], KG["Stride"] + KG["Size"]))


class Cylinder:
    """GunCylinderPlayer's per-gun cylinder, step for step."""

    def __init__(self):
        self.spent = self.reload = self.idle = 0
        self.locked = False

    def rounds(self):
        return KG["Chambers"] - min(KG["Chambers"], max(0, self.spent))

    def topping_up(self):
        return not self.locked and self.spent > 0 and self.idle >= KG["AutoReloadDelay"]

    def fired(self):
        if self.locked:
            return
        self.spent = min(KG["Chambers"], self.spent + 1)
        self.idle = self.reload = 0
        if self.spent >= KG["Chambers"]:
            self.locked, self.reload = True, KG["ReloadTicks"]

    def update(self):
        if self.locked:
            self.reload -= 1
            if self.reload <= 0:
                self.__init__()
            return
        if self.spent <= 0:
            return
        if self.idle < KG["AutoReloadDelay"]:
            self.idle += 1
            return
        if self.reload <= 0:
            self.reload = KG["RoundTicks"]
        self.reload -= 1
        if self.reload > 0:
            return
        self.spent -= 1
        if self.spent <= 0:
            self.__init__()


def scene_cylinders(out, font):
    WW, WH, S = 300, 150, 2
    TOP = 44
    W, H = WW * S, TOP + WH * S + 84
    feet, px = 128, 110
    guns = {"revolver": (load(TOWN + "Weapons/SheriffsRevolver.png"), KS["MuzzleDistance"], "Sheriff's Revolver"),
            "bandit": (GUN, KB["MuzzleDistance"], "Bandit's Dream")}
    cyl = {"revolver": Cylinder(), "bandit": Cylinder()}
    use = int(KS["UseTime"])
    plan = [(0, "hold", "revolver"), (12, "fire", None), (12 + use, "fire", None), (12 + 2 * use, "fire", None),
            (12 + 3 * use, "fire", None), (110, "hold", "bandit"), (122, "fire", None), (122 + use, "fire", None),
            (170, "hold", "revolver"), (226, "fire", None), (390, "hold", "bandit")]
    notes = [(0, "0.10.0: every reloading gun has its own cylinder (GunCylinderPlayer): 4 shots from the Sheriff's Revolver"),
             (110, "swap to the Bandit's Dream: its own 6 rounds (0.9.0: the guns shared one count); 2 shots"),
             (170, "back to the revolver: still its 2 rounds; 1.5 s without a shot, and it tops itself up"),
             (226, "a shot stops the top-up where it is; 1.5 s more and it goes on, a round every 0.25 s"),
             (390, "the Bandit's Dream topped itself up in the holster too (each gun keeps its own count)")]
    held = "revolver"
    shots = []                                                  # [x, y, age]
    total = 450
    gif = Gif(font, (W, H), scale=1.0)
    bg = Image.new("RGBA", (WW, WH))
    dbg = ImageDraw.Draw(bg)
    for y in range(WH):
        dbg.line([0, y, WW, y], fill=(int(150 - 40 * y / WH), int(180 - 50 * y / WH), int(210 - 40 * y / WH), 255))
    dbg.rectangle([0, feet, WW, WH], fill=(120, 92, 60, 255))
    dbg.rectangle([0, feet, WW, feet + 3], fill=(147, 110, 70, 255))
    for tick in range(total):
        for (t0, act, what) in plan:
            if tick == t0:
                if act == "hold":
                    held = what
                elif act == "fire" and not cyl[held].locked and cyl[held].rounds() > 0:
                    cyl[held].fired()
                    shots.append([px + 6 + guns[held][1], feet - 28.0, 0])
        for c in cyl.values():                                  # PostUpdate: every registered gun, held or not
            c.update()
        for s in shots:
            s[0] += 32
            s[2] += 1
        shots = [s for s in shots if s[0] < WW + 20]
        if tick % TPF:
            continue
        world = bg.copy()
        over(world, player_sprite(), (px - 20, feet - 56))
        sprite, muzzle, _ = guns[held]
        over(world, sprite, (px + 2, feet - 28 - sprite.height // 2))
        d = ImageDraw.Draw(world)
        for s in shots:
            d.line([s[0] - 10, s[1], s[0], s[1]], fill=(255, 220, 120, 255), width=2)
            if s[2] <= 2:
                d.ellipse([px + muzzle, feet - 33, px + muzzle + 8, feet - 23], fill=(255, 230, 150, 255))
        c = cyl[held]                                           # RevolverCylinderLayer.Draw
        loaded = int((1 - c.reload / KG["ReloadTicks"]) * KG["Chambers"]) if c.locked else c.rounds()
        opacity = 0.75 if c.locked or c.topping_up() else 1.0
        top = (px, feet - 42 - KG["Rise"])
        mid = (KG["Chambers"] - 1) * 0.5
        for k in range(int(KG["Chambers"])):
            x = (k - mid) * KG["Spacing"]
            y = abs(k - mid) * 2
            over(world, PIP_FULL if k < loaded else PIP_EMPTY, (round(top[0] + x - KG["Size"] * 0.5), round(top[1] + y - KG["Size"] * 0.5)), opacity)
        img = Image.new("RGBA", (W, H), (24, 22, 30, 255))
        img.paste(world.resize((WW * S, WH * S), Image.NEAREST), (0, TOP))
        rows = (("revolver", TOP + WH * S + 8), ("bandit", TOP + WH * S + 44))
        for name, y in rows:
            cc = cyl[name]
            for k in range(int(KG["Chambers"])):
                over(img, (PIP_FULL if k < cc.rounds() else PIP_EMPTY).resize((16, 16), Image.NEAREST), (172 + k * 20, y + 2))
            state = ("full" if cc.spent == 0 else "topping up, a round every 0.25 s" if cc.topping_up() else
                     "idle %.1f s of 1.5" % (cc.idle / 60.0))
            gif.text(img, (8, y + 2), ("> " if name == held else "  ") + guns[name][2], fill=GOLD if name == held else (238, 241, 243))
            gif.text(img, (300, y + 2), "%d/6  %s" % (cc.rounds(), state), fill=STEAM)
        caption(gif, img, (8, 4), [n for (t0, n) in notes if tick >= t0][-1], 76)
        gif.push(img)
    gif.save(out)


# ================================================================================================
# 4. The Cursed Lantern's souls
# ================================================================================================
KL = consts(WEP + "SoulFire.cs", WEP + "CursedLantern.cs")
SOULS = cells(load(WEP + "SoulFire.png"), 20, 28, int(KL["Frames"]))
SOUL_GLOWS = cells(load(WEP + "SoulFire_Glow.png"), 20, 28, int(KL["Frames"]))
LANTERN = load(WEP + "CursedLantern.png")


class Soul:
    """SoulFire.AI, tick for tick (no tile collision since 0.10.0)."""

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.left = KL["Lifetime"]
        self.age = 0
        self.target = None
        self.dead = False
        self.held = False

    def update(self, enemies):
        self.age += 1
        valid = lambda e: e is not None and e.alive and math.hypot(e.x - self.x, e.y - self.y) < KL["HomingRange"]
        if self.age % KL["SeekInterval"] == 0 or not valid(self.target):
            best, bd = None, KL["HomingRange"]
            for e in enemies:
                d = math.hypot(e.x - self.x, e.y - self.y)
                if e.alive and d < bd:
                    best, bd = e, d
            self.target = best
        self.held = False
        if valid(self.target):
            dx, dy = self.target.x - self.x, self.target.y - self.y
            n = math.hypot(dx, dy) or 1.0
            want = (dx / n * KL["ChaseSpeed"], dy / n * KL["ChaseSpeed"])
            self.vx += (want[0] - self.vx) * KL["Turn"]
            self.vy += (want[1] - self.vy) * KL["Turn"]
            if self.age < KL["MaxChaseAge"] and self.left < KL["ChaseHold"]:
                self.left = KL["ChaseHold"]
                self.held = True
        elif self.vx * self.vx + self.vy * self.vy > KL["DriftSpeed"] ** 2:
            self.vx *= KL["Slow"]
            self.vy *= KL["Slow"]
        self.x += self.vx
        self.y += self.vy
        for e in enemies:
            if e.alive and boxes_meet((self.x - 7, self.y - 7, self.x + 7, self.y + 7), e.box()):
                e.hits.append(self.age)
                self.dead = True
                return e
        self.left -= 1
        if self.left <= 0:
            self.dead = True
        return None

    def draw(self, img):
        f = (self.age // int(KL["FrameTicks"])) % int(KL["Frames"])
        bob = self.age // 20 % 2 * 2
        at = (math.floor(self.x - 10), math.floor(self.y - 14 - 4) + bob)
        fade = self.left / KL["FadeTicks"] if self.left < KL["FadeTicks"] else 1.0
        over(img, SOULS[f], at, fade)
        over(img, SOUL_GLOWS[f], at, fade)
        d = ImageDraw.Draw(img)                                 # its life (timeLeft), not drawn in game
        w = max(1, int(round(24 * self.left / KL["Lifetime"])))
        d.rectangle([at[0] - 2, at[1] + 30, at[0] + 21, at[1] + 32], fill=(40, 30, 60, 255))
        d.rectangle([at[0] - 2, at[1] + 30, at[0] - 3 + w, at[1] + 32], fill=(255, 199, 90, 255) if self.held else SOUL + (255,))


class Foe:
    def __init__(self, x, y, vx=0.0, vy=0.0, flyer=False):
        self.x, self.y, self.vx, self.vy, self.flyer = x, y, vx, vy, flyer
        self.alive = True
        self.hits = []

    def box(self):
        return (self.x - 12, self.y - 8, self.x + 12, self.y + 8) if self.flyer else (self.x - 16, self.y - 24, self.x + 16, self.y + 24)

    def step(self):
        self.x += self.vx
        self.y += self.vy

    def draw(self, img, tick):
        d = ImageDraw.Draw(img)
        if self.flyer:                                          # a stand-in bat
            up = (tick // 6) % 2 == 0
            x, y = self.x, self.y
            wing = -8 if up else 6
            d.polygon([(x - 14, y + wing), (x - 4, y - 3), (x + 4, y - 3), (x + 14, y + wing), (x + 5, y + 4), (x - 5, y + 4)], fill=(70, 50, 92, 255))
            d.ellipse([x - 5, y - 6, x + 5, y + 5], fill=(92, 66, 118, 255))
            d.point([(x - 2, y - 2), (x + 2, y - 2)], fill=(255, 120, 120, 255))
        else:                                                   # a training dummy
            d.rectangle([self.x - 16, self.y - 24, self.x + 16, self.y + 24], fill=(138, 90, 60, 255), outline=(47, 27, 20, 255))


def scene_lantern(out, font):
    WW, WH, S = 600, 260, 1.5
    W, H = int(WW * S), int(WH * S) + 30
    G = 236
    WALL = (352, 384, 40)                                       # x0, x1, top
    px = 260

    def solid(tx, ty):
        return ty * TILE >= G or (WALL[0] <= tx * TILE < WALL[1] and ty * TILE >= WALL[2])

    bg = Image.new("RGBA", (WW, WH))
    dbg = ImageDraw.Draw(bg)
    for y in range(WH):
        dbg.line([0, y, WW, y], fill=(int(40 - 16 * y / WH), int(34 - 14 * y / WH), int(60 - 22 * y / WH), 255))
    blocks(bg, solid, 0, 0, WW, WH)
    dummy = Foe(470.0, G - 24.0)
    bat = Foe(-30.0, 92.0, 2.6, 0.1, flyer=True)
    foes = [dummy]
    souls, pops = [], []
    hand = (px + 8, G - 30)
    shots = [(10, (dummy.x, dummy.y)), (10 + int(KL["UseTime"]), (dummy.x, dummy.y)), (46, (px - 160, G - 186))]
    notes = [(0, "0.10.0: the Cursed Lantern's souls pass through blocks (a ghost); %d damage, %d mana (was 40, 16)" % (KL["Damage"], KL["Mana"])),
             (46, "a soul let go into the open drifts; the bar under each soul is its life (not drawn in game)"),
             (290, "an enemy comes within 10 tiles: the drifting soul chases it"),
             (330, "its life would run out mid-chase: it holds at %d ticks (gold) until it catches its enemy (at most 15 s)" % KL["ChaseHold"])]
    total, caught = 640, None
    gif = Gif(font, (W, H), scale=1.0)
    for tick in range(total):
        if caught is not None and tick > caught + 45:
            break
        for (t0, aim) in shots:
            if tick == t0:
                dx, dy = aim[0] - hand[0], aim[1] - hand[1]
                n = math.hypot(dx, dy) or 1.0
                ux, uy = dx / n, dy / n
                souls.append(Soul(hand[0] + ux * 18, hand[1] + uy * 18, ux * KL["SoulSpeed"], uy * KL["SoulSpeed"]))
        if tick == 290:
            foes.append(bat)
        for f in foes:
            if f.flyer:
                f.step()
        for s in souls:
            e = s.update([f for f in foes if f.alive])
            if e is not None:
                pops.append((tick, e.x - 8, e.y - 40, str(int(KL["Damage"])), HURT))
                if e.flyer:
                    e.alive = False
                    caught = tick
        souls = [s for s in souls if not s.dead]
        if tick % TPF:
            continue
        world = bg.copy()
        over(world, player_sprite(), (px - 20, G - 56))
        over(world, LANTERN, (hand[0], hand[1] - 14))
        for f in foes:
            if f.alive:
                f.draw(world, tick)
        for s in souls:
            s.draw(world)
        img = Image.new("RGBA", (W, H), (24, 22, 30, 255))
        img.paste(world.resize((W, int(WH * S)), Image.NEAREST), (0, 0))
        for s in souls:
            if box_solid(solid, s.x - 7, s.y - 7, 14, 14):
                gif.text(img, (int(s.x * S) + 16, int(s.y * S) - 30), "through the wall", fill=SOUL)
            if s.held:
                gif.text(img, (int(s.x * S) - 50, int(s.y * S) + 34), "life held at %.2f s" % (KL["ChaseHold"] / 60.0), fill=GOLD)
        for (t0, x, y, s, col) in pops:
            if tick - t0 < 40:
                gif.text(img, (int(x * S), int((y - (tick - t0) * 0.5) * S)), s, fill=col)
        gif.text(img, (8, 6), [n for (t0, n) in notes if tick >= t0][-1])
        drifting = sum(1 for s in souls if s.target is None)
        gif.text(img, (8, H - 24), "souls: %d (drifting %d, at most %d drifting; chasing %d, never faded by the cap)" % (
            len(souls), drifting, KL["MaxSouls"], len(souls) - drifting), fill=STEAM)
        gif.push(img)
    gif.save(out)


# ================================================================================================
# 5. The whistles
# ================================================================================================
def whistles_png(out, font):
    names = (("Cursed Whistle", BOSS + "Items/CursedWhistle.png"),)   # the Broken Whistle was removed in 0.10.1
    gif = Gif(font, (1, 1))                                     # its text helper
    col_w, row_h, top = 150, 330, 40
    W, H = 30 + col_w * 4, top + row_h * len(names)
    img = Image.new("RGBA", (W, H), (24, 22, 30, 255))
    gif.text(img, (10, 10), "0.9.0 (left pair) and 0.10.0 (right pair): 2x as exported, in a slot, at 4x")
    for r, (name, path) in enumerate(names):
        y0 = top + r * row_h
        gif.text(img, (10, y0 + 4), name, fill=GOLD)
        for c, (label, sprite) in enumerate((("0.9.0", old_png(path)), ("0.10.0", load(path)))):
            for b, bgc in enumerate(((36, 40, 48), (150, 180, 210))):
                x0 = 10 + (c * 2 + b) * col_w
                panel = Image.new("RGBA", (col_w - 10, row_h - 34), bgc + (255,))
                over(panel, sprite, (8, 8))
                slot = Image.new("RGBA", (52, 52), (0, 0, 0, 0))
                ImageDraw.Draw(slot).rounded_rectangle([0, 0, 51, 51], radius=8, fill=(63, 82, 151, 220), outline=(30, 38, 90, 255), width=2)
                over(slot, sprite, ((52 - sprite.width) // 2, (52 - sprite.height) // 2))
                over(panel, slot, (col_w - 10 - 60, 6))
                big = sprite.resize((sprite.width * 4, sprite.height * 4), Image.NEAREST)
                over(panel, big, ((col_w - 10 - big.width) // 2, 70))
                img.paste(panel, (x0, y0 + 28))
                gif.text(img, (x0 + 4, y0 + row_h - 26), "%s %dx%d" % (label, sprite.width, sprite.height), fill=STEAM)
    img.convert("RGB").save(out)
    print("%s: %dx%d" % (out, W, H))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default="docs/media")
    a.add_argument("--only")
    a.add_argument("--font", default="C:/Windows/Fonts/arialbd.ttf")
    args = a.parse_args()
    o = lambda name: os.path.join(args.out, name)
    jobs = [("flames", lambda: scene_flames(o("2026-12-02_boss-cursed-conductor-ghost-flames.gif"), args.font)),
            ("slash", lambda: scene_slash(o("2026-12-02_research-bandits-dream-slash.gif"), args.font)),
            ("cylinders", lambda: scene_cylinders(o("2026-12-02_weapons-gun-cylinders.gif"), args.font)),
            ("lantern", lambda: scene_lantern(o("2026-12-02_weapon-cursed-lantern-souls.gif"), args.font)),
            ("whistles", lambda: whistles_png(o("2026-12-02_items-whistles.png"), args.font))]
    only = set(args.only.split(",")) if args.only else None
    for name, job in jobs:
        if only is None or name in only:
            job()


if __name__ == "__main__":
    main()
