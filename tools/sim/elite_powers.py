"""Run 'python -m tools.sim.elite_powers <vanilla-folder>' from the repo root.
Supply decompressed NPC_49.bin, Projectile_375.bin and Projectile_376.bin XNB textures.
The scene uses still targets and simple floor/wall collision, with no lighting or networking.
"""

import argparse
from io import BytesIO
import math
from pathlib import Path
import random
import re
import struct

from PIL import Image, ImageDraw

from .boombat_sim import BAT, BLAST, BLAST_FRAMES, BLAST_TPF, FLAP, sheet
from .elite_visuals import VISUALS

OUT = Path("docs/media/2026-12-03_enemies-elite-powers.gif")
EFFECTS = (VISUALS / "EliteEffects.cs").read_text(encoding="utf-8")
PROJECTILES = (VISUALS / "ElitePowerProjectiles.cs").read_text(encoding="utf-8")
SCRAP = Path("Content/Scrap/Armor/ScrapCogProjectile.cs").read_text(encoding="utf-8")
JADE = Path("Content/Bosses/Jadey").joinpath("JadeyRigData.cs").read_text(encoding="utf-8")


def constant(text, name):
    return float(re.search(r"\b" + name + r" = ([\d.]+)", text)[1])


def sprite(path):
    return Image.open(path).convert("RGBA")


def vanilla_texture(path):
    reader = BytesIO(path.read_bytes())

    def seven():
        value = 0
        for shift in range(0, 35, 7):
            byte = reader.read(1)[0]
            value |= (byte & 127) << shift
            if not (byte & 128):
                return value
        raise ValueError(f"Invalid texture header in {path}")

    for _ in range(seven()):
        reader.read(seven() + 4)
    assert seven() == 0 and seven() == 1
    surface, width, height, levels, size = struct.unpack("<5I", reader.read(20))
    assert surface == 0 and levels == 1
    return Image.frombytes("RGBa", (width, height), reader.read(size)).convert("RGBA")


def frame(art, count, index):
    height = art.height // count
    top = (index % count) * height
    return art.crop((0, top, art.width, top + height - 2))


def at(panel, art, pos):
    panel.alpha_composite(art, (round(pos[0] - art.width / 2), round(pos[1] - art.height / 2)))


def main(vanilla):
    cave = vanilla_texture(vanilla / "NPC_49.bin")
    imp = vanilla_texture(vanilla / "Projectile_375.bin")
    fireball = vanilla_texture(vanilla / "Projectile_376.bin")
    jade = sheet("Content/Bosses/Jadey/NPCs/JadeBat.png", *(int(constant(JADE, n)) for n in ("BatFrames", "BatWidth", "BatHeight")))
    mouse = sprite("Content/MechArmy/NPCs/RogueMiceBot.png").crop((0, 0, 32, 22))
    cog = sprite("Content/Scrap/Items/RustedCog.png")
    crowns = sprite(VISUALS / "EliteCrowns.png")
    infernal = sprite(VISUALS / "EliteCrownInfernal.png")
    cw, ch = (int(constant((VISUALS / "EliteVisuals.cs").read_text(encoding="utf-8"), n)) for n in ("CrownWidth", "CrownHeight"))
    bronze = crowns.crop((0, 0, cw, ch))                 # 0.15.0: 26x20 cells (32x24 before), read from the C#
    silver = crowns.crop((0, ch, cw, 2 * ch))
    gold = crowns.crop((0, 2 * ch, cw, 3 * ch))
    bat_interval, cog_interval = (int(constant(EFFECTS, n)) for n in ("BatInterval", "CogInterval"))
    orbit, fire_interval, imp_frames, flight_frames, imp_frame_ticks = (
        int(constant(PROJECTILES, n)) for n in ("OrbitTicks", "FireInterval", "FrameCount", "FlightFrames", "FrameTicks")
    )
    orbit_width, orbit_height, follow, fire_speed, blast_radius = (
        constant(PROJECTILES, n) for n in ("OrbitWidth", "OrbitHeight", "Follow", "Speed", "RadiusPixels")
    )
    gravity, damping, max_speed, spin = (constant(SCRAP, n) for n in ("Gravity", "BounceDamping", "MaxFallSpeed", "SpinSpeed"))
    max_bounces = int(constant(SCRAP, "MaxBounces"))
    rng = random.Random(1701)
    imps, shots, cogs, movie = [], [], [], []
    center, floor = (155, 105), 117
    for i in range(3):
        angle = i * math.tau / 3
        imps.append([center[0] + math.cos(angle) * (10 + orbit_width), center[1] + math.sin(angle) * orbit_height - 31])
    for tick in range(504):
        for i, pos in enumerate(imps):
            angle = ((tick + 1) % orbit / orbit + i / 3) * math.tau
            pos[0] += (center[0] + math.cos(angle) * (10 + orbit_width) - pos[0]) * follow
            pos[1] += (center[1] + math.sin(angle) * orbit_height - 31 - pos[1]) * follow
            if (tick + 1) % (fire_interval + i * 16) == 0:
                dx, dy = 279 - pos[0], 104 - pos[1]
                distance = math.hypot(dx, dy)
                shots.append([*pos, dx * fire_speed / distance, dy * fire_speed / distance])
        for shot in shots:
            shot[0] += shot[2]
            shot[1] += shot[3]
        shots = [shot for shot in shots if shot[0] < 279]
        if (tick + 1) % cog_interval == 0:
            angle = rng.random() * math.tau
            cogs.append([*center, math.cos(angle) * 7, math.sin(angle) * 7, 0, 0.0])
        for shot in cogs:
            shot[3] = min(shot[3] + gravity, max_speed)
            shot[0] += shot[2]
            shot[1] += shot[3]
            shot[5] += spin if shot[2] >= 0 else -spin
            if shot[1] > floor - 9:
                shot[1] = floor - 9
                shot[3] *= -damping
                shot[4] += 1
            if not 22 <= shot[0] <= 288:
                shot[0] = min(288, max(22, shot[0]))
                shot[2] *= -damping
                shot[4] += 1
        cogs = [shot for shot in cogs if shot[4] <= max_bounces]
        if tick % 3:
            continue
        panels = [Image.new("RGBA", (312, 148), (37, 43, 58)) for _ in range(4)]
        for panel, title in zip(panels, ("Infernal bats · 7 s", "Gold imps · 3 companions", "Silver split and death blast", "Bouncing cog · 2.5 s")):
            draw = ImageDraw.Draw(panel)
            draw.line((12, floor, 300, floor), fill=(83, 96, 110))
            draw.text((14, 9), title, fill=(232, 236, 244))
        bat_panel, imp_panel, split_panel, cog_panel = panels
        at(bat_panel, mouse, center)
        fire_frame = (tick // 4) % 8 * 38
        at(bat_panel, infernal.crop((0, fire_frame, 32, fire_frame + 36)), (155, 74))
        bat_age = tick + 1 - bat_interval
        if bat_age >= 0:
            for i, bat in enumerate((frame(cave, 5, tick // 4), jade[(tick // 4) % len(jade)], BAT[(tick // FLAP) % len(BAT)])):
                at(bat_panel, bat, (155 + (i - 1) * (32 + min(31, bat_age)), 66 - min(21, bat_age) + 5 * math.sin(tick / 7 + i)))
        ImageDraw.Draw(bat_panel).text((14, 127), f"{min((tick + 1) / 60, 7):.1f} / 7.0 s", fill=(189, 202, 222))
        at(imp_panel, mouse, center)
        at(imp_panel, gold, (155, 80))
        for i, pos in enumerate(imps):
            fire_age = (tick + 1) % (fire_interval + i * 16)
            imp_pose = ((tick + 1) % orbit) // imp_frame_ticks % flight_frames
            if tick + 1 >= fire_interval + i * 16 and fire_age < flight_frames * imp_frame_ticks:
                imp_pose = flight_frames + fire_age // imp_frame_ticks
            at(imp_panel, frame(imp, imp_frames, imp_pose), pos)
        for x, y, vx, vy in shots:
            at(imp_panel, fireball.rotate(-math.degrees(math.atan2(vy, vx)) - 90), (x, y))
        death_age = tick % 168 - 60
        if death_age < 0:
            at(split_panel, mouse, center)
            at(split_panel, silver, (155, 80))
        else:
            for side in (-1, 1):
                x = 155 + side * (12 + min(death_age * 2, 90))
                at(split_panel, mouse, (x, 105))
                at(split_panel, bronze, (x, 80))
            if death_age < BLAST_TPF * BLAST_FRAMES:
                fx = BLAST[death_age // BLAST_TPF]
                scale = blast_radius / 32
                at(split_panel, fx.resize((round(fx.width * scale), round(fx.height * scale)), Image.Resampling.NEAREST), center)
        at(cog_panel, mouse, center)
        for x, y, _, _, _, rotation in cogs:
            at(cog_panel, cog.rotate(-math.degrees(rotation), resample=Image.Resampling.NEAREST, expand=True), (x, y))
        image = Image.new("RGB", (642, 334), (22, 26, 37))
        for i, panel in enumerate(panels):
            image.paste(panel.convert("RGB"), (6 + (i % 2) * 318, 6 + (i // 2) * 154))
        ImageDraw.Draw(image).text((321, 316), "Offline preview · tile and movement stand-ins", anchor="mt", fill=(178, 188, 206))
        movie.append(image)
    movie[0].save(OUT, save_all=True, append_images=movie[1:], duration=50, loop=0, optimize=True)
    print(f"{OUT}: {len(movie)} frames, {OUT.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vanilla", type=Path)
    main(parser.parse_args().vanilla)
