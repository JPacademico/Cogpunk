"""D5 proofs for Cogpunk 0.7.0 (2026-12-01), simulated offline from the real sprites and constants. Run from the repo root:

    python -P tools/sim/update_0_7_0_sim.py [bags] [tetanus] [spirit] [driller] [menu] [splatter] [camera]

No argument makes all of them, into docs/media/2026-12-01_<name>:
  items-boss-bags.png          the five treasure bags before (0.6.4, read from git HEAD) and after (vanilla 1.4's pattern)
  items-tetanus-shot.png       the Tetanus Shot before and after (the vaccine syringe)
  pet-jade-spirit.gif          every pet state; settle, sleep and wake with GlowStrength's fade (JadeFoxPet's constants)
  mob-driller-underground.gif  drilling through rock, before (drawn over the tiles) and after (behind them; buried: the glow)
  menu-scroll-smooth.gif       the far plane at 1080p, before (whole pixels on the 60 Hz tick) and after (real time,
                               sub-pixel, the shader's SharpUV ported to Python)
  combat-kill-splatter.gif     slow-motion kills of a flesh, a machine and an uncoloured slime enemy (KillSplatter's sprays
                               and bits on the slow motion's speed curve), the bits floating in water (GoreFloatHooks)
  boss-kill-camera.gif         the camera through a boss kill's slow motion, before (released between the boss's updates)
                               and after (CinematicCamera.HeldGrace, SlowFocusFollow)
Dust is drawn as squares in each vanilla dust's colour (vanilla's textures aren't ours), lighting is approximate, and the
menu shows the plane's albedo (its lighting shader is unchanged). Pillow only (no numpy).
"""
import io
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = os.getcwd()
MEDIA = os.path.join(ROOT, "docs", "media")
DATE = "2026-12-01"
sys.path.insert(0, os.path.join(ROOT, "tools", "sim"))
from terrain import load_frames, render as render_terrain  # noqa: E402

FONT = ImageFont.load_default()
INK, DIM, WARN, GOOD = (232, 232, 236), (150, 156, 170), (236, 132, 104), (126, 220, 150)
DARK, LIGHT, PAGE = (27, 32, 46), (143, 163, 184), (14, 16, 24)
TERRAIN = load_frames(os.path.join(ROOT, "art", "templates", "terrain_exposure.json"))


# ---------------------------------------------------------------------------------------------------------------- helpers

def load(rel):
    return Image.open(os.path.join(ROOT, rel)).convert("RGBA")


def load_head(rel):
    """The file as committed: the version before this update."""
    data = subprocess.run(["git", "show", "HEAD:" + rel], capture_output=True, check=True, cwd=ROOT).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


def nn(im, k):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def text(draw, xy, s, fill=INK):
    draw.text(xy, s, fill=fill, font=FONT)


def out_path(name):
    return os.path.join(MEDIA, f"{DATE}_{name}")


def save_png(img, name):
    path = out_path(name)
    img.convert("RGB").save(path, optimize=True)
    print(f"wrote {path} ({os.path.getsize(path) / 1024:.0f} KB)")


def save_gif(frames, name, durations):
    """One palette for every frame (no colour flicker), built from frames spread over the whole run."""
    path = out_path(name)
    rgb = [f.convert("RGB") for f in frames]
    picks = rgb[:: max(1, len(rgb) // 10)][:10]
    w, h = rgb[0].size
    mosaic = Image.new("RGB", (w, h * len(picks)))
    for i, f in enumerate(picks):
        mosaic.paste(f, (0, i * h))
    pal = mosaic.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in rgb]
    out[0].save(path, save_all=True, append_images=out[1:], duration=durations, loop=0, optimize=False)
    print(f"wrote {path} ({os.path.getsize(path) / 1024:.0f} KB, {len(out)} frames)")


def scaled(im, light=1.0, opacity=1.0):
    """The image's colour times light (a number or an RGB triple), its alpha times opacity."""
    light = (light,) * 3 if isinstance(light, (int, float)) else tuple(light)
    if all(v == 1.0 for v in light) and opacity == 1.0:
        return im
    r, g, b, a = im.split()
    r, g, b = (ch.point(lambda v, k=k: min(255, int(v * k + 0.5))) for ch, k in zip((r, g, b), light))
    if opacity != 1.0:
        a = a.point(lambda v: int(v * opacity + 0.5))
    return Image.merge("RGBA", (r, g, b, a))


def blit(canvas, sprite, x, y, light=1.0, opacity=1.0):
    """alpha_composite clipped to the canvas, the sprite's colour times light (a number or an RGB triple)."""
    x, y = int(round(x)), int(round(y))
    sprite = scaled(sprite, light, opacity)
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(sprite.width, canvas.width - x), min(sprite.height, canvas.height - y)
    if sx1 > sx0 and sy1 > sy0:
        canvas.alpha_composite(sprite.crop((sx0, sy0, sx1, sy1)), (x + sx0, y + sy0))


_FALLOFF = {}


def falloff(radius, power):
    """An L mask 2r x 2r: 255 x (1 - d / r)^power (Pillow's radial gradient is 0 at the centre, 255 at the edge)."""
    key = (int(radius), power)
    if key not in _FALLOFF:
        size = max(2, int(radius) * 2)
        g = Image.radial_gradient("L").resize((size, size), Image.BILINEAR)
        steps = 8                                                 # banded, like the game's light: fewer colours, smaller GIFs
        _FALLOFF[key] = g.point(lambda v: int(255 * round(max(0.0, 1.0 - v / 255.0) ** power * steps) / steps + 0.5))
    return _FALLOFF[key]


def light_layer(radius, rgb, amount, power):
    """The light a soft disc adds: rgb x amount x falloff, as an RGB image 2r x 2r."""
    mask = falloff(radius, power)
    colour = Image.new("RGB", mask.size, tuple(min(255, int(c * amount + 0.5)) for c in rgb))
    return ImageChops.multiply(colour, Image.merge("RGB", (mask, mask, mask)))


def add_radial(canvas, cx, cy, radius, rgb, amount, power=2.0):
    """Adds light (additive) in a soft disc round (cx, cy)."""
    if amount <= 0.0:
        return canvas
    layer = light_layer(radius, rgb, amount, power)
    full = Image.new("RGB", canvas.size, (0, 0, 0))
    full.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))
    r, g, b = ImageChops.add(canvas.convert("RGB"), full).split()
    return Image.merge("RGBA", (r, g, b, canvas.getchannel("A")))


def gradient(w, h, top, bottom, bands=0):
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        if bands:
            t = min(1.0, math.floor(t * bands) / max(1, bands - 1))
        d.line([(0, y), (w, y)], fill=tuple(int(a * (1 - t) + b * t) for a, b in zip(top, bottom)) + (255,))
    return img


def smoothstep(s):
    return s * s * (3.0 - 2.0 * s)


# SlowMotion's speed curve and a zone's update schedule (Core/Systems/SlowMotion: Speed, PreUpdatePlayers)
ZONE_SPEED, EASE_IN, EASE_OUT = 0.2, 5, 15


def slow_speed(tick, total, low=ZONE_SPEED):
    if total <= 0 or tick >= total:
        return 1.0
    ease_in = min(EASE_IN, total // 3)
    ease_out = min(EASE_OUT, total - ease_in)
    if tick < ease_in:
        t = 1.0 - (tick + 1.0) / (ease_in + 1.0)
    elif tick >= total - ease_out:
        t = (tick - (total - ease_out) + 1.0) / (ease_out + 1.0)
    else:
        return low
    return low + (1.0 - low) * smoothstep(t)


class Zone:
    def __init__(self, length):
        self.length, self.age, self.acc = length, 0, 0.0

    @property
    def on(self):
        return self.age < self.length

    def tick(self):
        """True when the entities it holds update this tick."""
        if not self.on:
            return True
        self.acc += slow_speed(self.age, self.length)
        self.age += 1
        if self.acc >= 1.0:
            self.acc -= 1.0
            return True
        return False


# ------------------------------------------------------------------------------------------------------------ bags, shot

BAGS = (
    ("Trash-Tr0m", "Content/Bosses/TrashTr0m/Items/TrashTr0mBag.png"),
    ("Tar Tyrant", "Content/Bosses/TarTyrant/Items/TarTyrantBag.png"),
    ("Cursed Conductor", "Content/Bosses/CursedConductor/Items/CursedConductorBag.png"),
    ("Jadey", "Content/Bosses/Jadey/Items/JadeyBag.png"),
    ("Fungimancer", "Content/Bosses/Fungimancer/Items/FungimancerBag.png"),
)


def tile_of(im, k, size, bg):
    t = Image.new("RGBA", (size, size), bg + (255,))
    big = nn(im, k)
    t.alpha_composite(big, ((size - big.width) // 2, (size - big.height) // 2))
    return t


def bags():
    k, cell, left, top = 3, 112, 112, 50
    rows = (("before (0.6.4)", load_head, DARK), ("after (0.7.0)", load, DARK), ("after (0.7.0)", load, LIGHT))
    img = Image.new("RGBA", (left + cell * len(BAGS) + 4, top + len(rows) * cell + 4), PAGE + (255,))
    d = ImageDraw.Draw(img)
    text(d, (8, 6), "Boss treasure bags on vanilla 1.4's pattern: a plump round sack, a cinched rope-tied neck, a ruffled top,")
    text(d, (8, 18), "the boss's colours and face. 32 x 32 like vanilla's, shown 3x; vanilla adds the glow, sparkles and aura.", DIM)
    for j, (name, _) in enumerate(BAGS):
        text(d, (left + j * cell + 4, top - 14), name)
    for r, (label, loader, bg) in enumerate(rows):
        y = top + r * cell
        text(d, (8, y + cell // 2 - 10), label, INK if r < 2 else DIM)
        for j, (_, rel) in enumerate(BAGS):
            img.alpha_composite(tile_of(loader(rel), k, cell - 8, bg), (left + j * cell, y))
    save_png(img, "items-boss-bags.png")


def tetanus():
    rel = "Content/Bosses/TrashTr0m/Items/TetanusShot.png"
    k, size = 4, 32 * 4 + 16
    img = Image.new("RGBA", (130 + 2 * (size + 8) + 64, 50 + 2 * (size + 10)), PAGE + (255,))
    d = ImageDraw.Draw(img)
    text(d, (8, 6), "Tetanus Shot as a vaccine syringe: steel press, plunger and flanges, a glass barrel with graduation")
    text(d, (8, 18), "marks, the pale vaccine behind a rubber stopper, a brass hub, a thin needle. 4x, and 1x as in game.", DIM)
    for r, (label, im) in enumerate((("before (24 x 24)", load_head(rel)), ("after (32 x 32)", load(rel)))):
        y = 40 + r * (size + 10)
        text(d, (8, y + size // 2 - 6), label)
        for c, bg in enumerate((DARK, LIGHT)):
            img.alpha_composite(tile_of(im, k, size, bg), (130 + c * (size + 8), y))
        img.alpha_composite(tile_of(im, 1, 48, DARK), (130 + 2 * (size + 8), y + size // 2 - 24))
    save_png(img, "items-tetanus-shot.png")


# ---------------------------------------------------------------------------------------------------------- jade spirit

PET = "Content/Coghaven/Pets/"
PET_FRAMES, PET_PAD = 25, 2                                      # JadeFoxPet.FrameCount, BottomPadding
IDLE_SEQ, IDLE_TPF = (0, 1, 2, 1, 0, 1, 2, 3), 10
GLIDE, GLIDE_N, GLIDE_TPF = 4, 6, 5
FLOAT, FLOAT_N, FLOAT_TPF = 10, 4, 6
SETTLE, SETTLE_N, SETTLE_TPF = 14, 3, 12
SLEEP, SLEEP_TPF = 17, 36
WAKE, WAKE_N, WAKE_TPF = 19, 3, 6
SETTLE_TICKS, WAKE_TICKS = SETTLE_N * SETTLE_TPF, WAKE_N * WAKE_TPF
HALO_R, HALO_RGB, HALO_A = 30, (87, 231, 187), 86                # JadeSpiritGlow
PET_LIGHT = (0.06, 0.28, 0.22)                                    # JadeFoxPet.Light (Lighting.AddLight x GlowStrength)
SPIRIT_PLAN = (("idle", 60), ("sleep", SETTLE_TICKS + 3 * SLEEP_TPF), ("wake", WAKE_TICKS), ("idle", 42))


def spirit_state(tick):
    """The sleeping panel: (frame, GlowStrength, caption), as JadeFoxPet.UpdateFrame and GlowStrength compute them."""
    t = tick % sum(n for _, n in SPIRIT_PLAN)
    for state, n in SPIRIT_PLAN:
        if t < n:
            break
        t -= n
    pulse = 0.88 + 0.12 * math.sin(tick / 60.0 * 2.8)
    if state == "sleep":
        frame = SETTLE + t // SETTLE_TPF if t < SETTLE_TICKS else SLEEP + (t - SETTLE_TICKS) // SLEEP_TPF % 2
        rest = min(1.0, t / SETTLE_TICKS)
        caption = "settling: body draws into the mask" if t < SETTLE_TICKS else "asleep: the mask alone, no light"
    elif state == "wake":
        frame = WAKE + min(WAKE_N - 1, t // WAKE_TPF)
        rest = 1.0 - min(1.0, t / WAKE_TICKS)
        caption = "waking: the body flows back out"
    else:
        frame = IDLE_SEQ[tick // IDLE_TPF % len(IDLE_SEQ)]
        rest, caption = 0.0, "awake"
    return frame, pulse * (1.0 - rest), caption


def draw_spirit(canvas, sheet, glow, frame, strength, cx, bottom, k=2):
    """The light, the halo (additive, after the tiles), the sprite and its glow sheet (0.7 x strength), at k x."""
    fh = sheet.height // PET_FRAMES
    glow_y = bottom - 26 * k                                     # JadeFoxPet.GlowPosition
    if strength > 0.01:
        lit = round(strength * 10) / 10                           # the light in steps (its pulse barely moves frame to frame)
        canvas = add_radial(canvas, cx, glow_y, 46 * k, [c * 255 for c in PET_LIGHT], 0.8 * lit, 1.6)
        canvas = add_radial(canvas, cx, glow_y, HALO_R * k, HALO_RGB, HALO_A / 255.0 * lit, 2.0)
    src = nn(sheet.crop((0, frame * fh, sheet.width, (frame + 1) * fh)), k)
    x, y = cx - sheet.width * k // 2, bottom - (fh - PET_PAD) * k
    blit(canvas, src, x, y)
    if strength > 0.01:
        blit(canvas, nn(glow.crop((0, frame * fh, glow.width, (frame + 1) * fh)), k), x, y, opacity=0.7 * strength)
    return canvas


def spirit():
    sheet, glow = load(PET + "JadeFoxPet.png"), load(PET + "JadeFoxPet_Glow.png")
    assert sheet.height % PET_FRAMES == 0, sheet.size
    pw, H, floor = 176, 236, 188
    names = ("Idle", "Glide", "Spirit Float", "Settle > Sleep > Wake")
    base = gradient(pw * 4, H, (14, 20, 34), (28, 44, 62))
    d = ImageDraw.Draw(base)
    d.rectangle([0, floor, pw * 4, H], fill=(32, 26, 22))
    d.rectangle([0, floor, pw * 4, floor + 3], fill=(71, 145, 126))
    for k in range(1, 4):
        d.line([(k * pw, 24), (k * pw, floor - 2)], fill=(40, 56, 72), width=2)
    for i, n in enumerate(names):
        text(d, (i * pw + 8, 6), n)
    frames, total = [], sum(n for _, n in SPIRIT_PLAN)
    for tick in range(0, total, 3):
        c = base.copy()
        pulse = 0.88 + 0.12 * math.sin(tick / 60.0 * 2.8)
        c = draw_spirit(c, sheet, glow, IDLE_SEQ[tick // IDLE_TPF % 8], pulse, pw // 2, floor)
        c = draw_spirit(c, sheet, glow, GLIDE + tick // GLIDE_TPF % GLIDE_N, pulse, pw + pw // 2, floor)
        bob = round(math.sin(tick / 40.0 * math.tau) * 4)
        c = draw_spirit(c, sheet, glow, FLOAT + tick // FLOAT_TPF % FLOAT_N, pulse, 2 * pw + pw // 2, floor - 24 + bob)
        frame, strength, caption = spirit_state(tick)
        c = draw_spirit(c, sheet, glow, frame, strength, 3 * pw + pw // 2, floor)
        dd = ImageDraw.Draw(c)
        text(dd, (3 * pw + 8, floor + 10), caption, INK if strength > 0.01 else WARN)
        text(dd, (3 * pw + 8, floor + 24), f"frame {frame:2d}   glow {strength:.2f}", DIM)
        frames.append(c)
    save_gif(frames, "pet-jade-spirit.gif", 50)


# --------------------------------------------------------------------------------------------------------------- driller

DRILLER = "Content/Underground/NPCs/"
WALK_W, WALK_H, WALK_OX, WALK_OY, WALK_FRAMES, WALK_STRIDE = 80, 52, 40, 48, 4, 54   # DrillerRigData (the art faces left)
DRILL_CELL, DRILL_STRIDE, HEADINGS, SPINS = 68, 70, 16, 3
HIT_W, HIT_H = 54, 24                                            # BodyRight - BodyLeft, -BodyTop
BORE_TICKS, MIN_DRILL_TICKS = 24, 40                             # Driller
DRILL_SPEED, DRILL_ACCEL, DRILL_TURN = 5.0, 0.12, 0.06
ROLL_SPEED, ROLL_ACCEL = 2.4, 0.08
SURFACE_RANGE, SIGHT_RANGE = 6 * 16.0, 18 * 16.0
DRILL_GRID = (
    "........................",
    "........................",
    "........................",
    "........................",
    "########################",
    "########################",
    "########################",
    "########################",
    "##############......####",
    "#############........###",
    "#############........###",
    "##############......####",
    "########################",
    "########################",
    "########################",
)


def solid_at(tx, ty):
    return 0 <= ty < len(DRILL_GRID) and 0 <= tx < len(DRILL_GRID[0]) and DRILL_GRID[ty][tx] == "#"


def tiles_under(x, y, w, h):
    return [(tx, ty) for tx in range(int(x // 16), int((x + w - 1) // 16) + 1)
            for ty in range(int(y // 16), int((y + h - 1) // 16) + 1)]


def line_clear(a, b):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / 4) + 1
    return not any(solid_at(int((a[0] + (b[0] - a[0]) * i / n) // 16), int((a[1] + (b[1] - a[1]) * i / n) // 16))
                   for i in range(n + 1))


def simulate_driller():
    """Driller.UpdateState on the scene: roll, bore in, drill (DrillAt) and surface where the server would."""
    player = (16.5 * 16, 12 * 16 - 21)
    x, y, vx, vy = 24.0, 64.0 - HIT_H, 0.0, 0.0
    phase, timer, states, hold = "roll", 0, [], 0
    for tick in range(400):
        cx, cy = x + HIT_W / 2, y + HIT_H / 2
        if phase == "roll" and tick < 34:
            vx = min(ROLL_SPEED, vx + ROLL_ACCEL * 3)
            x += vx
        elif phase == "roll" and tick < 34 + BORE_TICKS:
            phase = "bore"
        if phase == "bore":
            vx *= 0.85
            x += vx
            timer += 1
            if timer >= BORE_TICKS:
                ax, ay = player[0] - cx, player[1] - cy
                n = math.hypot(ax, ay)
                vx, vy = ax / n * 2.0, ay / n * 2.0
                phase, timer = "drill", 0
        elif phase == "drill":
            want = math.atan2(player[1] - cy, player[0] - cx)
            ang = math.atan2(vy, vx)
            turn = (want - ang + math.pi) % math.tau - math.pi
            ang += max(-DRILL_TURN, min(DRILL_TURN, turn))
            speed = min(DRILL_SPEED, math.hypot(vx, vy) + DRILL_ACCEL)
            vx, vy = math.cos(ang) * speed, math.sin(ang) * speed
            x, y = x + vx, y + vy
            timer += 1
            open_air = not any(solid_at(*t) for t in tiles_under(x, y, HIT_W, HIT_H))
            dist = math.hypot(player[0] - (x + HIT_W / 2), player[1] - (y + HIT_H / 2))
            if timer >= MIN_DRILL_TICKS and open_air and (dist <= SURFACE_RANGE or (
                    dist <= SIGHT_RANGE and line_clear((x + HIT_W / 2, y + HIT_H / 2), player))):
                vx, vy, phase = vx * 0.5, vy * 0.5, "fall"
        elif phase == "fall":
            vy = min(10.0, vy + 0.3)
            dx = player[0] - (x + HIT_W / 2)
            vx = vx + math.copysign(ROLL_ACCEL, dx) if abs(dx) > 40 else vx * 0.8
            vx = max(-ROLL_SPEED, min(ROLL_SPEED, vx))
            x += vx
            if any(solid_at(*t) for t in tiles_under(x, y + vy, HIT_W, HIT_H)):
                y, vy = math.floor((y + HIT_H + vy) / 16) * 16 - HIT_H, 0.0
            else:
                y += vy
            if abs(dx) <= 40 and vy == 0.0:
                hold += 1
                if hold > 30:
                    break
        buried = phase == "drill" and all(solid_at(*t) for t in tiles_under(x, y, HIT_W, HIT_H))
        states.append(dict(tick=tick, phase=phase, x=x, y=y, vx=vx, vy=vy, buried=buried))
    return states, player


def driller_panel(scene, tiles, sheets, s, after, player):
    walk, walk_glow, drill, drill_glow = sheets
    cx, cy = s["x"] + HIT_W / 2, s["y"] + HIT_H / 2
    warm = Image.new("RGB", scene.size, (0, 0, 0))               # the Driller's ember light (approximate) over a 0.5 ambient
    warm.paste(light_layer(56, (102, 43, 13), 1.0, 1.5), (int(cx - 56), int(cy - 56)))

    def lit(im):
        rgb = im.convert("RGB")
        r2, g2, b2 = ImageChops.add(rgb.point(lambda v: int(v * 0.5)), ImageChops.multiply(rgb, warm)).split()
        return Image.merge("RGBA", (r2, g2, b2, im.getchannel("A")))

    c = lit(scene)
    lc = (0.9, 0.67, 0.55)                                        # the light at its own centre
    drilling = s["phase"] == "drill"
    if drilling:
        heading = round(math.atan2(s["vy"], s["vx"]) / math.tau * HEADINGS) % HEADINGS
        spin = s["tick"] // 3 % SPINS
        box = (heading * DRILL_STRIDE, spin * DRILL_STRIDE, heading * DRILL_STRIDE + DRILL_CELL, spin * DRILL_STRIDE + DRILL_CELL)
        at = (round((cx - DRILL_CELL / 2) / 2) * 2, round((cy - DRILL_CELL / 2) / 2) * 2)
        body, glow = drill.crop(box), drill_glow.crop(box)
    else:
        step = 3 if s["phase"] == "bore" else (6 if abs(s["vx"]) > 0.2 else 14)
        f = s["tick"] // step % WALK_FRAMES
        box = (0, f * WALK_STRIDE, WALK_W, f * WALK_STRIDE + WALK_H)
        body = walk.crop(box).transpose(Image.FLIP_LEFT_RIGHT)       # facing right
        glow = walk_glow.crop(box).transpose(Image.FLIP_LEFT_RIGHT)
        at = (s["x"] + 20 - (WALK_W - WALK_OX), s["y"] + HIT_H - WALK_OY)
    behind = after and drilling                                    # NPC.behindTiles while drilling
    if behind and not s["buried"]:
        blit(c, body, *at, light=lc)
    c.alpha_composite(lit(tiles))
    if not behind:
        blit(c, body, *at, light=lc)
    strength = 1.0
    if after and s["buried"]:
        strength = 0.55 + 0.3 * (math.sin(s["tick"] / 60.0 * 9.0) * 0.5 + 0.5)
    blit(c, glow, *at, opacity=strength)
    d = ImageDraw.Draw(c)
    px, py = player
    d.rectangle([px - 6, py - 13, px + 6, py + 21], fill=(150, 168, 196))
    d.ellipse([px - 6, py - 25, px + 6, py - 13], fill=(232, 196, 160))
    if drilling:                                                  # a 3x inset round the drill
        ix, iy = int(min(max(cx - 24, 0), c.width - 48)), int(min(max(cy - 24, 0), c.height - 48))
        inset = nn(c.crop((ix, iy, ix + 48, iy + 48)), 3)
        d.rectangle([ix, iy, ix + 47, iy + 47], outline=(200, 200, 210))
        ox = 4 if cx > c.width / 2 else c.width - 148
        c.alpha_composite(inset, (ox, c.height - 148))
        ImageDraw.Draw(c).rectangle([ox - 1, c.height - 149, ox + 144, c.height - 4], outline=(200, 200, 210))
        text(ImageDraw.Draw(c), (ox + 4, c.height - 146), "3x")
    return c, strength


def driller():
    states, player = simulate_driller()
    rock = load("Content/Scrap/Tiles/RustedScrapTile.png")
    grey = rock.convert("LA").convert("RGBA")                    # greyed to stand in for stone (its flecks would hide the glow)
    rock = Image.blend(rock, grey, 0.8)
    tiles = render_terrain(list(DRILL_GRID), {"#": rock}, TERRAIN)
    w, h = tiles.size
    scene = gradient(w, h, (30, 24, 30), (22, 18, 24))
    sheets = tuple(load(DRILLER + n) for n in ("Driller.png", "Driller_Glow.png", "Driller_Drill.png", "Driller_DrillGlow.png"))
    W, top = 8 + w + 12 + w + 8, 34
    frames = []
    for s in states[::3]:
        img = Image.new("RGBA", (W, top + h + 24), PAGE + (255,))
        d = ImageDraw.Draw(img)
        text(d, (8, 4), "before (0.6.4): drawn over the rock")
        text(d, (8 + w + 12, 4), "after (0.7.0): behind the tiles; fully buried, only the drill glow")
        text(d, (8, 18), "Driller drilling to a player in a cave pocket (rock: the Rusted Scrap tile greyed to stone; light approximate)", DIM)
        before, _ = driller_panel(scene, tiles, sheets, s, False, player)
        after, strength = driller_panel(scene, tiles, sheets, s, True, player)
        img.alpha_composite(before, (8, top))
        img.alpha_composite(after, (8 + w + 12, top))
        if s["phase"] == "drill":
            state = (f"drilling, fully buried: body hidden, glow {strength:.2f}" if s["buried"]
                     else "drilling, partly in the rock: the rock hides the buried part")
        else:
            state = {"roll": "rolling", "bore": "boring in", "fall": "surfaced: rolling again"}[s["phase"]]
        text(d, (8 + w + 12, top + h + 6), state, WARN if s["buried"] else INK)
        frames.append(img)
    save_gif(frames, "mob-driller-underground.gif", 50)


# ------------------------------------------------------------------------------------------------------------------ menu

def menu():
    tex = load("Content/Menu/MenuRuinsFar.png")
    flat = Image.new("RGBA", tex.size, (0, 0, 0, 255))
    flat.alpha_composite(tex)
    tex_w = tex.width
    scale = 2                                                     # artScale at 1080p
    far_speed, old_per_tick = 3.0, 0.05                           # CogpunkMenu.FarSpeed (px a second); before: menuTick * 0.05f
    x0, y0, cw, ch, zoom = 60, 590, 128, 72, 3                    # the crop, in 1080p screen px (y0 even)
    fps, seconds = 25, 2.4
    # no vertical motion: screen row y shows texel row (y0 + y) / 2, crisp in both versions
    band = flat.convert("RGB").crop((0, y0 // scale, tex_w, (y0 + ch) // scale)).resize((tex_w, ch), Image.NEAREST)
    cols = [band.crop((i, 0, i + 1, ch)) for i in range(tex_w)]

    def before(t):
        scroll = math.floor(math.floor(t * 60) * old_per_tick)    # the game tick's clock, the wrap floored to a pixel
        out = Image.new("RGB", (cw, ch))
        for x in range(cw):
            out.paste(cols[math.floor((x + x0 + 0.5 + scroll) / scale) % tex_w], (x, 0))
        return out

    def after(t):
        out = Image.new("RGB", (cw, ch))
        rng = 0.5 - 0.5 / scale
        for x in range(cw):
            u = (x + x0 + 0.5 + t * far_speed) / scale            # texel coordinate (MenuRuinsLighting.fx SharpUV)
            centre = u - math.floor(u) - 0.5
            f = (centre - max(-rng, min(rng, centre))) * scale + 0.5
            sp = math.floor(u) + f - 0.5                          # linear sampling: texel centres at i + 0.5
            i0 = math.floor(sp)
            out.paste(Image.blend(cols[i0 % tex_w], cols[(i0 + 1) % tex_w], sp - i0), (x, 0))
        return out

    def shown(im):
        return nn(im.point(lambda v: min(255, int(v * 1.9))), zoom).convert("RGBA")   # brightened for viewing

    pw, ph = cw * zoom, ch * zoom
    W, top, plot_h = 8 + pw + 12 + pw + 8, 34, 70
    frames = []
    for i in range(int(fps * seconds)):
        t = i / fps
        img = Image.new("RGBA", (W, top + ph + plot_h + 30), PAGE + (255,))
        d = ImageDraw.Draw(img)
        text(d, (8, 4), "before (0.6.4): whole pixels on the 60 Hz tick")
        text(d, (8 + pw + 12, 4), "after (0.7.0): real time, sub-pixel, sharp bilinear")
        text(d, (8, 18), f"far plane at 1080p (3 px a second): a {cw} x {ch} px corner shown 3x, albedo only, brightened", DIM)
        img.alpha_composite(shown(before(t)), (8, top))
        img.alpha_composite(shown(after(t)), (8 + pw + 12, top))
        gx0, gy0, gw, gh = 8, top + ph + 22, W - 16, plot_h - 8   # position over time: the old staircase, the new line
        d.rectangle([gx0, gy0, gx0 + gw, gy0 + gh], outline=(48, 54, 70))
        top_px = seconds * far_speed

        def pt(tt, px):
            return gx0 + tt / seconds * gw, gy0 + gh - px / top_px * gh
        d.line([pt(k / 250 * seconds, math.floor(math.floor(k / 250 * seconds * 60) * old_per_tick)) for k in range(251)],
               fill=WARN, width=1)
        d.line([pt(0, 0), pt(seconds, top_px)], fill=GOOD, width=1)
        d.line([pt(t, 0), pt(t, top_px)], fill=(120, 126, 140))
        text(d, (gx0 + 4, gy0 - 12), "scroll (px) over 2.4 s:  before (steps)  /  after (glides)", DIM)
        frames.append(img)
    save_gif(frames, "menu-scroll-smooth.gif", int(1000 / fps))


# -------------------------------------------------------------------------------------------------------------- splatter

KILL_TICKS = 42                                                   # CritKillSlowMotion.Ticks
SPRAYS, MAX_BITS, CONE = 34, 6, 0.6                               # KillSplatter
GEL_FALLBACK = (52, 48, 58)                                       # KillSplatter.GelFallback
DUST_RGB = {"blood": (152, 14, 20), "torch": (255, 172, 54), "asphalt": (40, 38, 44), "smoke": (150, 150, 158),
            "bone": (222, 214, 186)}
WATER_RGB = (46, 96, 210)


class Particle:
    def __init__(self, kind, x, y, vx, vy, scale=1.0, gravity=True, alpha=0, colour=None, sprite=None):
        self.kind, self.x, self.y, self.vx, self.vy = kind, x, y, vx, vy
        self.scale, self.gravity, self.alpha = scale, gravity, alpha
        self.colour, self.sprite = colour, sprite
        self.rot, self.time_left, self.alive, self.grounded = 0.0, 600, True, False


def burst(rng, at, direction, kind, size, tint):
    """KillSplatter.Burst."""
    dx, dy = direction
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    spread = max(16.0, min(96.0, size))
    box = spread * 0.5
    dusts, bits = [], []
    if kind == "slime" and tint is None:
        tint = GEL_FALLBACK

    def rot(a, s):
        return (dx * math.cos(a) - dy * math.sin(a)) * s, (dx * math.sin(a) + dy * math.cos(a)) * s

    for i in range(SPRAYS):
        vx, vy = rot(rng.uniform(-CONE, CONE), rng.uniform(2.5, 9.0))
        vy -= rng.uniform(0.5, 2.0)
        fx, fy = at[0] - box * 0.5 + rng.uniform(0, box), at[1] - box * 0.5 + rng.uniform(0, box)
        if kind == "machine":
            if i % 3 == 0:
                dusts.append(Particle("torch", fx, fy, vx * 1.2, vy * 1.2, 1.2))
            elif i % 3 == 1:
                dusts.append(Particle("asphalt", fx, fy, vx * 0.8, vy * 0.8, 1.1))
            else:
                dusts.append(Particle("smoke", fx, fy, vx * 0.35, vy * 0.35, 1.3, gravity=False, alpha=120))
        elif kind == "slime":
            dusts.append(Particle("gel", fx, fy, vx, vy, 1.2, alpha=120, colour=tint))
        elif kind == "bone":
            dusts.append(Particle("bone", fx, fy, vx, vy, 1.1))
        else:
            dusts.append(Particle("blood", fx, fy, vx, vy, 1.5 if i % 4 == 0 else 1.15))
    count = max(3, min(MAX_BITS, 2 + int(spread / 24)))
    for i in range(count):
        vx, vy = rot(rng.uniform(-CONE, CONE), rng.uniform(3.0, 7.5))
        vy -= rng.uniform(1.5, 3.5)
        if kind == "machine":
            name = ("KillBitNut", "KillBitPlate", "KillBitSpring")[i % 3]
        elif kind == "bone":
            name = "KillBitBone"
        elif kind == "slime":
            name = None                                             # gel only
        else:
            name = "KillBitBone" if i % 3 == 2 else ("KillBitFlesh0" if i % 2 == 0 else "KillBitFlesh1")
        if name:
            bits.append(Particle("gore", at[0] - 6, at[1] - 6, vx, vy, sprite=name))
    return dusts, bits


def update_dust(p, floor_at):
    """A vanilla dust, roughly: moves, falls, slows, shrinks; smoke slows and fades."""
    if p.grounded:
        p.scale -= 0.03
    else:
        p.x, p.y = p.x + p.vx, p.y + p.vy
        if p.kind == "smoke":
            p.vx, p.vy = p.vx * 0.93, p.vy * 0.93 - 0.02
            p.scale += 0.004
            p.alpha = min(255, p.alpha + 4)
        else:
            if p.gravity:
                p.vy += 0.1
            p.vx *= 0.98
            p.scale -= 0.02 if p.kind == "torch" else 0.012
            if p.y >= floor_at(p.x):
                p.y, p.grounded = floor_at(p.x), True
    if p.scale < 0.35 or p.alpha >= 250:
        p.alive = False


def update_gore(p, floor_at, water):
    """A plain vanilla gore, roughly (gravity 0.2, spin with its speed, friction on the ground), then GoreFloatHooks."""
    if not p.grounded:
        p.vy = min(16.0, p.vy + 0.2)
    p.rot += p.vx * 0.1
    p.x += p.vx
    ny = p.y + p.vy
    if ny + 12 >= floor_at(p.x + 6):
        p.y, p.vy, p.grounded = floor_at(p.x + 6) - 12, 0.0, True
        p.vx *= 0.9
    else:
        p.y, p.grounded = ny, False
    p.time_left -= 1
    cx, cy = p.x + 8, p.y + 8                                      # GoreFloatHooks.Float
    if water and water[0] <= cx < water[1] and water[2] - 4 <= cy < water[3]:
        p.grounded = False
        depth = cy - water[2]
        if depth > 2:
            p.vy = max(p.vy * 0.8 - 0.32, -2.2)
            p.vx *= 0.94
        else:
            p.vy = p.vy * 0.5 + (-0.12 if depth > 0 else 0.06) + math.sin(p.time_left * 0.08 + p.x * 0.05) * 0.45 * 0.1
            p.vx *= 0.97
            p.rot *= 0.96


SPLATTER_PANELS = (
    # caption, ground grid, enemy, killer x, kind, water (x0, x1, surface, bottom)
    ("flesh, struck from the left: blood, flesh and bone thrown along the blow; the bits float on the pool",
     ["." * 36] * 9 + ["#######" + "." * 28 + "#"] * 2 + ["#" * 36], "lizard", 18, "flesh", (112, 560, 150, 176)),
    ("a machine, struck from the right: sparks, oil, smoke",
     ["." * 18] * 9 + ["#" * 18] * 3, "driller", 262, "machine", None),
    ("Living Tar (a slime with no colour): dark gel",
     ["." * 18] * 9 + ["#" * 18] * 3, "tar", 40, "slime", None),
)


def enemy_sprite(name):
    if name == "lizard":
        return load(DRILLER + "CrystalLizard.png").crop((0, 0, 100, 48))
    if name == "driller":
        return load(DRILLER + "Driller.png").crop((0, 0, WALK_W, WALK_H)).transpose(Image.FLIP_LEFT_RIGHT)
    return load("Content/Junkyard/NPCs/LivingTar.png").crop((0, 0, 32, 24))


def splatter():
    rock = load("Content/Scrap/Tiles/RustedScrapTile.png")
    bit_sprites = {n: load("Assets/Gores/" + n + ".png") for n in
                   ("KillBitFlesh0", "KillBitFlesh1", "KillBitBone", "KillBitNut", "KillBitPlate", "KillBitSpring")}
    pre, total, step, ground = 18, 18 + KILL_TICKS + 150, 3, 144
    panels = []
    for p_i, (caption, grid, enemy, killer_x, kind, water) in enumerate(SPLATTER_PANELS):
        tiles = render_terrain(grid, {"#": rock}, TERRAIN)
        scene = gradient(tiles.width, tiles.height, (92, 122, 166), (156, 176, 198))   # a daylight sky: dark spray shows
        scene.alpha_composite(tiles)

        def floor_at(x, water=water):
            return water[3] if water and water[0] <= x < water[1] else ground

        sprite = enemy_sprite(enemy)
        at = (66 if p_i == 0 else 150, ground - sprite.height / 2)
        rng = random.Random(70 + p_i)
        zone, dusts, bits, frames = None, [], [], []
        for tick in range(total):
            if tick == pre:
                blow = (at[0] - killer_x, at[1] - (ground - 21))     # from the killer's centre through the enemy
                dusts, bits = burst(rng, at, blow, kind, max(sprite.width, sprite.height), None)
                zone = Zone(KILL_TICKS)
            moving = zone.tick() if zone else True
            if tick > pre and moving:
                for q in dusts:
                    if q.alive:
                        update_dust(q, floor_at)
                for q in bits:
                    update_gore(q, floor_at, water)
            if tick % step:
                continue
            c = scene.copy()
            d = ImageDraw.Draw(c)
            d.rectangle([killer_x - 6, ground - 34, killer_x + 6, ground], fill=(150, 168, 196))
            d.ellipse([killer_x - 6, ground - 46, killer_x + 6, ground - 34], fill=(232, 196, 160))
            if tick < pre:
                blit(c, sprite, at[0] - sprite.width / 2, ground - sprite.height)
            elif tick < pre + 6:
                side = 1 if killer_x < at[0] else -1
                box = [at[0] - 30 - side * 16, at[1] - 30, at[0] + 30 - side * 16, at[1] + 30]
                d.arc(box, -60 if side == 1 else 120, 60 if side == 1 else 240, fill=(255, 255, 255), width=2)
            for q in bits:
                im = bit_sprites[q.sprite].rotate(-math.degrees(q.rot), resample=Image.NEAREST, expand=True)
                blit(c, im, q.x + 6 - im.width / 2, q.y + 6 - im.height / 2)
            for q in dusts:
                if not q.alive:
                    continue
                s = max(1, round(4 * q.scale))
                col = q.colour if q.kind == "gel" else DUST_RGB[q.kind]
                blit(c, Image.new("RGBA", (s, s), tuple(col) + (int(255 - q.alpha),)), q.x - s / 2, q.y - s / 2)
            if water:
                x0, x1, surf, bot = water
                wa = Image.new("RGBA", (x1 - x0, bot - surf), WATER_RGB + (112,))
                ImageDraw.Draw(wa).line([(0, 0), (x1 - x0, 0)], fill=(150, 190, 255, 170))
                c.alpha_composite(wa, (x0, surf))
            if zone and zone.on:
                text(ImageDraw.Draw(c), (6, 6), f"SLOW MOTION  x{slow_speed(zone.age, KILL_TICKS):.2f}", WARN)
            frames.append(c)
        panels.append((caption, frames))
    wide, small = panels[0][1][0].size, panels[1][1][0].size      # the flesh panel on its own row (its bits fly far)
    W = 8 + max(wide[0], 2 * small[0] + 10) + 8
    row2 = 32 + wide[1] + 22
    out = []
    for i in range(len(panels[0][1])):
        img = Image.new("RGBA", (W, row2 + 14 + small[1] + 6), PAGE + (255,))
        d = ImageDraw.Draw(img)
        text(d, (8, 4), "Slow-motion kills throw the enemy's own stuff along the blow (dust drawn as squares; slow motion as in game)")
        text(d, (8, 18), panels[0][0], DIM)
        img.alpha_composite(panels[0][1][i], (8, 32))
        for j in (1, 2):
            x = 8 + (j - 1) * (small[0] + 10)
            text(d, (x, row2), panels[j][0], DIM)
            img.alpha_composite(panels[j][1][i], (x, row2 + 14))
        out.append(img)
    save_gif(out, "combat-kill-splatter.gif", 50)


# ---------------------------------------------------------------------------------------------------------------- camera

HELD_GRACE, SLOW_FOCUS_FOLLOW = 12, 0.25                         # CinematicCamera
BOSS_KILL_TICKS = 60                                              # BossKillSlowMotion.Ticks
DEATH_TICKS, CAMERA_EASE = 170, 30                                # Fungimancer.DeathTicks, CameraEaseTicks
SCREEN_W, SCREEN_H, CAM_WORLD_W = 640, 360, 1500
CAM_PLAYER_X, CAM_BOSS_X, CAM_FLOOR = 330, 1010, 300


def envelope(tick, length, ease_in, ease_out):
    if tick < 0 or tick > length:
        return 0.0
    return max(0.0, min(1.0, min(tick / ease_in, (length - tick) / ease_out)))


def simulate_camera(ticks):
    """Screen X a tick for the old camera (a request lives one update) and the new one (held, glided)."""
    zone, timer = Zone(BOSS_KILL_TICKS), 0
    vanilla = CAM_PLAYER_X - SCREEN_W / 2
    focus = CAM_BOSS_X
    old = dict(req=None, strength=0.0)
    new = dict(req=None, strength=0.0, smooth=None)
    rows = []
    for t in range(ticks):
        slowed = zone.on
        updated = zone.tick()
        if updated:
            timer += 1
            amount = envelope(timer, DEATH_TICKS, CAMERA_EASE, CAMERA_EASE)
            if amount > 0:
                for m in (old, new):
                    m["req"], m["strength"] = t, amount
        if old["req"] is not None and t - old["req"] <= 1:          # the old ModifyScreenPosition: one update, then released
            ox = round(vanilla + (focus - SCREEN_W / 2 - vanilla) * smoothstep(old["strength"]))
        else:
            ox = vanilla
        grace = HELD_GRACE if slowed else 1
        if new["req"] is not None and t - new["req"] <= grace:
            new["smooth"] = focus if new["smooth"] is None else (
                new["smooth"] + (focus - new["smooth"]) * SLOW_FOCUS_FOLLOW if slowed else focus)
            nx = round(vanilla + (new["smooth"] - SCREEN_W / 2 - vanilla) * smoothstep(new["strength"]))
        else:
            new["smooth"], nx = None, vanilla
        rows.append((t, ox, nx, updated, slowed))
    return rows


def camera_world():
    world = gradient(CAM_WORLD_W, SCREEN_H, (20, 24, 40), (40, 46, 70), bands=7)
    d = ImageDraw.Draw(world)
    for x in range(40, CAM_WORLD_W, 120):
        d.rectangle([x, 70, x + 22, CAM_FLOOR], fill=(30, 34, 52))
        d.rectangle([x - 4, 62, x + 26, 70], fill=(44, 50, 72))
    grid = ["#" * (CAM_WORLD_W // 16 + 1)] * 4
    floor = render_terrain(grid, {"#": load("Content/Coghaven/Tiles/PalaceFlagstoneTile.png")}, TERRAIN)
    world.alpha_composite(floor.crop((0, 0, CAM_WORLD_W, floor.height)), (0, CAM_FLOOR))
    d = ImageDraw.Draw(world)
    d.rectangle([CAM_PLAYER_X - 7, CAM_FLOOR - 36, CAM_PLAYER_X + 7, CAM_FLOOR], fill=(150, 168, 196))
    d.ellipse([CAM_PLAYER_X - 7, CAM_FLOOR - 50, CAM_PLAYER_X + 7, CAM_FLOOR - 36], fill=(232, 196, 160))
    text(d, (CAM_PLAYER_X - 18, CAM_FLOOR - 66), "player")
    cell = (0, 0, 146, 128)                                        # FungimancerRigData: frame 0 (Idle), origin (76, 124)
    for layer in ("Fungimancer_Far.png", "Fungimancer.png", "Fungimancer_Near.png"):
        blit(world, load("Content/Bosses/Fungimancer/" + layer).crop(cell), CAM_BOSS_X - 76, CAM_FLOOR - 124)
    text(ImageDraw.Draw(world), (CAM_BOSS_X - 60, CAM_FLOOR - 150), "the boss, dying")
    return world


def camera():
    ticks = 120
    rows = simulate_camera(ticks)
    world = camera_world()
    pw, ph = SCREEN_W // 2, SCREEN_H // 2
    W, top, plot_h = 8 + pw + 12 + pw + 8, 34, 96
    vanilla = CAM_PLAYER_X - SCREEN_W / 2
    span = CAM_BOSS_X - CAM_PLAYER_X
    frames, durations = [], []
    for t, ox, nx, updated, slowed in rows:
        if t >= 64 and t % 3:
            continue
        img = Image.new("RGBA", (W, top + ph + plot_h + 20), PAGE + (255,))
        d = ImageDraw.Draw(img)
        text(d, (8, 4), "before (0.6.4): the lock lapsed between the boss's updates")
        text(d, (8 + pw + 12, 4), "after (0.7.0): held 12 ticks, the focus glided")
        text(d, (8, 18), "a boss kill: its 1 s slow motion holds the boss to ~1 update in 5 while its death cinematic locks the camera", DIM)
        for j, x in enumerate((ox, nx)):
            view = world.crop((int(x), 0, int(x) + SCREEN_W, SCREEN_H)).resize((pw, ph), Image.NEAREST)
            img.alpha_composite(view, (8 + j * (pw + 12), top))
        gx0, gy0, gw, gh = 8, top + ph + 22, W - 16, plot_h - 30
        d.rectangle([gx0, gy0, gx0 + gw, gy0 + gh], outline=(48, 54, 70))
        d.rectangle([gx0 + 1, gy0 + 1, gx0 + BOSS_KILL_TICKS / ticks * gw, gy0 + gh - 1], fill=(30, 26, 36))
        text(d, (gx0 + 4, gy0 - 12), "camera from the player (bottom) towards the boss (top) over 2 s; shaded: the slow motion", DIM)

        def pt(tt, xx):
            return gx0 + tt / ticks * gw, gy0 + gh - (xx - vanilla) / span * gh
        if t > 0:
            d.line([pt(r[0], r[1]) for r in rows[: t + 1]], fill=WARN, width=1)
            d.line([pt(r[0], r[2]) for r in rows[: t + 1]], fill=GOOD, width=2)
        d.line([pt(t, vanilla), pt(t, vanilla + span)], fill=(120, 126, 140))
        frames.append(img)
        durations.append(20 if t < 64 else 50)
    save_gif(frames, "boss-kill-camera.gif", durations)


# ------------------------------------------------------------------------------------------------------------------ main

PROOFS = dict(bags=bags, tetanus=tetanus, spirit=spirit, driller=driller, menu=menu, splatter=splatter, camera=camera)

if __name__ == "__main__":
    os.makedirs(MEDIA, exist_ok=True)
    for name in sys.argv[1:] or list(PROOFS):
        PROOFS[name]()
