"""Preview the Cogspring Whip and its three-target cog release with the exported sprites.

Uses Terraria's whip points and the projectile's flight constants. The demo uses stationary targets,
a flat floor, and no lighting, armor, knockback or network simulation.
"""

from ctypes import c_float
from dataclasses import dataclass
import math
from pathlib import Path
from random import Random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tar_weapons_sim import whip_points  # noqa: E402
from trashtr0m_loot_sim import Gif, TPF, backdrop, collector_sprite, consts, load, player_sprite  # noqa: E402


ROOT = "Content/Scrap/Weapons/"
BAG = "Content/Dungeon/Weapons/BagOfCogsCog"
WHIP = consts(ROOT + "CogwhipProjectile.cs", ROOT + "CogspringWhip.cs", ROOT + "CogspringWhipProjectile.cs")
COG = consts(BAG + ".cs")
GROUND = 185
ARM = (67, GROUND - 29)
USE_TIME = 30  # Item.DefaultToWhip
TARGETS = [(x - 12, GROUND - 46, x + 12, GROUND) for x in (131, 172, 222)]


@dataclass
class FlyingCog:
    x: float
    y: float
    vx: float
    vy: float
    size: int
    scale: float
    angle: float = 0.0
    age: int = 0
    bounces: int = 0


def overlaps(x, y, radius, bounds):
    left, top, right, bottom = bounds
    return x + radius > left and x - radius < right and y + radius > top and y - radius < bottom


def draw_whip(img, sheet, points):
    draw = ImageDraw.Draw(img)
    for a, b in zip(points, points[1:]):
        draw.line([a, b], fill=(149, 153, 155), width=2)
    tip = len(points) - 1
    parts = [(0, 0), *((i, 1) for i in range(int(WHIP["CollarInterval"]), tip, int(WHIP["CollarInterval"]))), (tip, 2)]
    for i, frame in parts:
        a, b = points[min(i, tip - 1)], points[min(i + 1, tip)]
        angle = math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2
        start = frame * int(WHIP["FrameHeight"])
        part = sheet.crop((0, start, int(WHIP["FrameWidth"]), start + int(WHIP["FrameHeight"])))
        pad = Image.new("RGBA", (32, 32))
        pad.alpha_composite(part, (8, 8))
        turned = pad.rotate(-math.degrees(angle), Image.Resampling.NEAREST)
        x, y = points[i]
        img.alpha_composite(turned, (round(x) - 16, round(y) - 16))


def main():
    width, height = 384, 221
    gif = Gif("C:/Windows/Fonts/arialbd.ttf", (width, height), scale=2)
    background = backdrop(width, height, GROUND, sky=((55, 68, 94), (32, 40, 61)))
    whip = load(ROOT + "CogspringWhipProjectile.png")
    icon = load(ROOT + "CogspringWhip.png")
    sheet = load(BAG + ".png")
    cell, stride = int(COG["Cell"]), int(COG["Stride"])
    cogs = [sheet.crop((i * stride, 0, i * stride + cell, cell)) for i in range(int(COG["Sizes"]))]
    foe = collector_sprite().transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    player = player_sprite()
    rng = Random(4)
    active, hit, shown_sizes = [], {}, set()
    released = 0

    for tick in range(210):
        swing_tick = tick % 60
        points = None
        if swing_tick == 0:
            hit.clear()
            lash = int(WHIP["Damage"])
        if swing_tick < USE_TIME:
            for substep in range(2):
                points = whip_points(swing_tick * 2 + substep + 1, USE_TIME * 2, (WHIP["ShootSpeed"], 0), ARM, 1,
                                     int(WHIP["Segments"]), WHIP["Reach"], USE_TIME)
                for i, bounds in enumerate(TARGETS):
                    if i in hit or not any(overlaps(x, y, 9, bounds) for x, y in points):
                        continue
                    size = rng.randrange(len(cogs))
                    scale = 0.5 + 0.25 * size
                    speed = 1.25 - 0.5 * (scale - 0.5)
                    share = c_float(lash * c_float(WHIP["CogDamageShare"]).value).value
                    damage = max(1, round(c_float(share * scale).value))
                    hit[i] = (size, damage, tick)
                    shown_sizes.add(size)
                    released += 1
                    active.append(FlyingCog(bounds[0] - WHIP["CogSpawnGap"], (bounds[1] + bounds[3]) / 2,
                                            WHIP["CogSpeed"] * speed, -WHIP["CogLift"] * speed, size, scale))
                    lash = int(lash * WHIP["DamageRetention"])
        if tick % TPF == 0:
            img = background.copy()
            img.alpha_composite(player, (40, GROUND - player.height))
            for i, bounds in enumerate(TARGETS):
                center = (bounds[0] + bounds[2]) // 2
                img.alpha_composite(foe, (center - foe.width // 2, GROUND - foe.height))
                if i in hit and tick - hit[i][2] < 24:
                    size, damage, _ = hit[i]
                    gif.text(img, (center - 18, GROUND - 65 - (i % 2) * 16), f"x{0.5 + 0.25 * size:g} ({damage})")
            if points:
                draw_whip(img, whip, points)
            for cog in active:
                spun = cogs[cog.size].rotate(-math.degrees(cog.angle), Image.Resampling.NEAREST)
                img.alpha_composite(spun, (round(cog.x) - cell // 2, round(cog.y) - cell // 2))
            img.alpha_composite(icon, (width - icon.width - 10, 10))
            gif.text(img, (12, 10), "Cogspring Whip", font=gif.big)
            gif.text(img, (12, 39), "One randomly sized cog per enemy hit")
            gif.text(img, (12, 58), f"Cogs fired: {released}")
            gif.push(img)
        flying = []
        for cog in active:
            radius = max(10, int((12 + 6 * cog.size) * 0.8)) / 2
            cog.vy = min(cog.vy + COG["Gravity"], COG["MaxFallSpeed"])
            cog.x += cog.vx
            cog.y += cog.vy
            if cog.x > width or cog.age >= COG["Lifetime"]:
                continue
            if cog.y + radius >= GROUND:
                if cog.bounces == COG["MaxBounces"]:
                    continue
                cog.y = GROUND - radius
                cog.vy *= -COG["BounceDamping"]
                cog.bounces += 1
            if not any(overlaps(cog.x, cog.y, radius, bounds) for bounds in TARGETS):
                cog.angle += COG["SpinSpeed"] / cog.scale
                cog.age += 1
                flying.append(cog)
        active = flying

    assert released >= 3 and len(shown_sizes) > 1
    gif.save("docs/media/2026-12-09_weapon-cogspring-whip.gif")


if __name__ == "__main__":
    main()
