"""Export the Ghedalari mask's 2x pet poses, glow, buff, and visual proof.

The two text cels are the user's front and right-facing designs, reduced to the fixed
Ghedalar ramps at the art resolution and cleaned up along the eyes and silhouette.
They keep the original T-shaped crown, temple curls, eye sockets, and cyan flame.
"""

import argparse
from math import exp, sin, tau
from pathlib import Path
import random
import struct
import sys
import wave

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "art/bosses/trashtr0m"))
from rig import RAMP


OUT = ROOT / "Content/Secrets/CulturalTreasure"
MEDIA = ROOT / "docs/media/2026-12-17_pet-ghedalari-mask"
WIDTH, HEIGHT = 48, 56
YAWS = (0.0, 0.17, 0.45, 0.72, 1.0)
PHASES = 4
TURN_TICKS = 4
PHASE_TICKS = 6
GOLD, SPIRIT = "012345", "abcde"
COLORS = {shade: rgb + (255,) for shades, ramp in ((GOLD, "ghedalar_gold"), (SPIRIT, "ghedalar_spirit"))
          for shade, rgb in zip(shades, RAMP[ramp])}
COLORS["."] = (0, 0, 0, 0)

# The columns follow the silhouette, temple, near eye, central stem, far eye, and far temple.
# Warping each strip independently narrows the far eye and cheek while exposing the near temple.
LANDMARKS = (
    (0,  (0,  7, 16, 21, 24, 28, 33, 41, 47), (0,  7, 16, 21, 24, 28, 33, 41, 47)),
    (12, (0,  7, 15, 18, 24, 28, 33, 41, 47), (0,  9, 15, 18, 24, 29, 32, 38, 47)),
    (20, (0,  9, 13, 19, 24, 28, 33, 39, 47), (0, 10, 14, 21, 26, 31, 34, 37, 47)),
    (28, (0,  7, 12, 17, 24, 30, 35, 40, 47), (0,  9, 12, 17, 29, 31, 33, 35, 47)),
    (38, (0, 10, 14, 19, 24, 28, 33, 37, 47), (0, 12, 16, 26, 29, 32, 33, 34, 47)),
    (44, (0, 12, 16, 20, 24, 28, 32, 36, 47), (0, 15, 19, 25, 28, 31, 32, 33, 47)),
    (50, (0, 16, 18, 21, 24, 27, 30, 33, 47), (0, 20, 22, 24, 28, 29, 30, 31, 47)),
    (55, (0, 16, 18, 21, 24, 27, 30, 33, 47), (0, 20, 22, 24, 28, 29, 30, 31, 47)),
)


def cel(name):
    rows = (HERE / f"mask_{name}.txt").read_text(encoding="ascii").splitlines()
    if len(rows) != HEIGHT or any(len(row) != WIDTH or set(row) - COLORS.keys() for row in rows):
        raise ValueError(f"Bad mask source cel: {name}")
    return rows


def lerp(start, end, blend):
    return start + (end - start) * blend


def warp_rows(front, side, turn):
    if turn == 0.0:
        return front
    if turn == 1.0:
        return side

    rows = []
    for y in range(HEIGHT):
        low, high = next((a, b) for a, b in zip(LANDMARKS, LANDMARKS[1:]) if a[0] <= y <= b[0])
        height = (y - low[0]) / (high[0] - low[0])
        f = [lerp(a, b, height) for a, b in zip(low[1], high[1])]
        s = [lerp(a, b, height) for a, b in zip(low[2], high[2])]
        outline = [lerp(a, b, turn) for a, b in zip(f, s)]
        row = []
        for x in range(WIDTH):
            strip = next(i for i in range(len(outline) - 1) if x <= outline[i + 1])
            fraction = (x - outline[strip]) / (outline[strip + 1] - outline[strip])
            # Bring the near temple into view before replacing the narrower far cheek.
            temple_turn = 0.40 if strip < 3 else 0.58
            source, anchors = (front, f) if turn <= temple_turn else (side, s)
            source_x = round(lerp(anchors[strip], anchors[strip + 1], fraction))
            row.append(source[y][source_x])
        rows.append("".join(row))
    return rows


def shut_eyes(rows, front):
    rows = [list(row) for row in rows]
    sockets = ((16, 22), (25, 31)) if front else ((23, 29), (30, 33))
    for left, right in sockets:
        for y in range(37, 40):
            for x in range(left, right):
                if rows[y][x] in SPIRIT:
                    rows[y][x] = "a"
    lids = [(17, 38), (18, 39), (19, 39), (20, 39), (21, 38),
            (26, 38), (27, 39), (28, 39), (29, 39), (30, 38)] if front else [
            (23, 38), (24, 39), (25, 39), (26, 39), (27, 38), (30, 38), (31, 38), (32, 37)]
    for x, y in lids:
        rows[y][x] = "2"
    return ["".join(row) for row in rows]


def flame_pixel(pose, x, y, phase, sleeping):
    # The metal and embedded gems stay in part space. Only flame tongues above the crown move.
    boundary = 20
    shade = pose[y][x]
    if y >= boundary or shade in GOLD:
        return shade
    distance = (boundary - y) / boundary
    band = x // 5
    wave = tau * (phase / PHASES + band / 5)
    source_x = x + round(sin(wave) * distance * 2)
    stretch = 0.65 if sleeping else 1.0
    source_y = round(boundary + (y - boundary) / stretch + sin(wave + 0.8) * distance * 2)
    if not (0 <= source_x < WIDTH and 0 <= source_y < boundary):
        return shade if y >= boundary - 2 else "."
    shift = pose[source_y][source_x]
    if sleeping and shift in SPIRIT:
        return SPIRIT[max(1, SPIRIT.index(shift) - 1)]
    return shift if shift in SPIRIT else "."


def render(rows):
    width = len(rows[0])
    if any(len(row) != width for row in rows):
        raise ValueError("Mask rows must be equal widths")
    image = Image.new("RGBA", (width, len(rows)))
    image.putdata([COLORS[pixel] for row in rows for pixel in row])
    return image


def enlarged(image, scale=2):
    return image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)


def flame_frame(pose, phase, sleeping):
    return ["".join(flame_pixel(pose, x, y, phase, sleeping) for x in range(WIDTH)) for y in range(HEIGHT)]


def export_pet():
    front, side = cel("front"), cel("sideways")
    atlas = Image.new("RGBA", (WIDTH * len(YAWS), HEIGHT * PHASES * 2))
    glow = Image.new("RGBA", atlas.size)
    frames = []
    for sleeping in (False, True):
        sources = (shut_eyes(front, True), shut_eyes(side, False)) if sleeping else (front, side)
        poses = [warp_rows(*sources, turn) for turn in YAWS]
        for phase in range(PHASES):
            row = []
            for yaw, pose in enumerate(poses):
                pixels = flame_frame(pose, phase, sleeping)
                frame = render(pixels)
                row.append(frame)
                position = (yaw * WIDTH, len(frames) * HEIGHT)
                atlas.paste(frame, position)
                glow_pixels = ["".join(p if p in "cde" else "." for p in line) for line in pixels]
                glow.paste(render(glow_pixels), position)
            frames.append(row)
    enlarged(atlas).save(OUT / "GhedalariMaskPet.png", optimize=True)
    enlarged(glow).save(OUT / "GhedalariMaskPet_Glow.png", optimize=True)
    return frames


def export_buff():
    # Buff icon with a small lit crest and two distinctly readable eyes on the buff bar.
    buff = render((
        ".......b........",
        "......beb.......",
        "...b..beb..b....",
        "...bebdddbeb....",
        "....bb040bb.....",
        "..bb045540bb....",
        "..b0044300db....",
        ".b0540350450b...",
        ".b04335e53340...",
        "..043deded340...",
        "..035ada3da530..",
        "...035a3a530....",
        "....0353530.....",
        ".....00300......",
        ".......0........",
        "................",
    ))
    enlarged(buff).save(OUT / "GhedalariMaskBuff.png", optimize=True)
    return buff


def export_proof(frames, buff):
    dark, light = (24, 32, 40), (178, 206, 214)
    labels = ("Front", "Turn 1", "Turn 2", "Turn 3", "Right 3/4")
    cell_width, cell_height = 130, 134
    proof = Image.new("RGB", (cell_width * 5, 40 + cell_height * 4 + 115), dark)
    draw = ImageDraw.Draw(proof)
    draw.text((12, 10), "Ghedalari mask   /   2x exported sprites", fill="white")
    for row, (pose, name, bg) in enumerate(((0, "Awake", dark), (3, "Awake", light),
                                            (4, "Asleep", dark), (7, "Asleep", light))):
        y = 40 + cell_height * row
        draw.rectangle((0, y, proof.width, y + cell_height), fill=bg)
        ink = "white" if bg == dark else dark
        for column, label in enumerate(labels):
            x = column * cell_width
            frame = enlarged(frames[pose][column])
            proof.paste(frame, (x + 16, y), frame)
            draw.text((x + 7, y + cell_height - 18), f"{name} / {label}", fill=ink)
    item = Image.open(OUT / "AncientGhedalarGoldBar.png").convert("RGBA")
    for x, icon, label in ((18, enlarged(item, 2), "Inventory"), (128, enlarged(buff, 4), "Buff")):
        proof.paste(icon, (x, proof.height - 108), icon)
        draw.text((x, proof.height - 19), label, fill="white")
    proof.save(MEDIA.with_suffix(".png"), optimize=True)

    # Replay the atlas cadence on both backgrounds. Shorten the wait before speech and sleep for the preview.
    runes = Image.open(ROOT / "Content/Secrets/GhedalariGlyphs.png").convert("RGBA")
    animation = []
    for tick in range(0, 396, 2):
        yaw = 0
        direction = 1
        if 48 <= tick < 144:
            yaw = min(4, (tick - 48) // TURN_TICKS, (143 - tick) // TURN_TICKS)
        elif 156 <= tick < 250:
            yaw = min(4, (tick - 156) // TURN_TICKS, (249 - tick) // TURN_TICKS)
            direction = -1
        speaking = 250 <= tick < 336
        sleeping = tick >= 336
        phase = (tick // PHASE_TICKS) % PHASES + (PHASES if sleeping else 0)
        frame = enlarged(frames[phase][yaw], 4)
        if direction < 0 and yaw > 0:
            frame = frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        panel = Image.new("RGB", (400, 325), dark)
        lettering = ImageDraw.Draw(panel)
        lettering.rectangle((200, 0, 399, 324), fill=light)
        panel.paste(frame, (4, 78), frame)
        panel.paste(frame, (204, 78), frame)
        caption = "Asleep" if sleeping else "Runic speech" if speaking else "Turning" if yaw else "Awake"
        for x, ink in ((0, "white"), (200, dark)):
            lettering.text((x + 14, 305), caption, fill=ink)
            if speaking:
                rim, fill = (145, 109, 60), (22, 31, 43)
                lettering.rectangle((x + 10, 5, x + 189, 72), fill=rim)
                lettering.rectangle((x + 14, 9, x + 185, 68), fill=fill)
                lettering.rectangle((x + 92, 69, x + 107, 79), fill=rim)
                lettering.rectangle((x + 96, 67, x + 103, 75), fill=fill)
                for k, word in enumerate((15, 1, 9, 4)):
                    glyph = enlarged(runes.crop((20 * word, 0, 20 * word + 18, 22)))
                    panel.paste(glyph, (x + 22 + 40 * k, 17), glyph)
        animation.append(panel)
    animation[0].save(MEDIA.with_suffix(".gif"), save_all=True, append_images=animation[1:],
                      loop=0, duration=[30, 30, 40] * (len(animation) // 3), optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proof", action="store_true", help="also write the PNG and animated GIF proofs")
    args = parser.parse_args()
    frames = export_pet()
    buff = export_buff()
    export_murmur()
    if args.proof:
        export_proof(frames, buff)


def export_murmur():
    """Four short voiced syllables with vowel formants and a quiet echo."""
    rate = 22050
    syllables = (
        (0.13, 171, 510, 1170), (0.16, 206, 410, 1810),
        (0.11, 188, 640, 1420), (0.18, 144, 500, 940),
    )
    samples = []
    noise = random.Random(731)
    for duration, pitch, first_formant, second_formant in syllables:
        harmonics = []
        for n in range(1, 19):
            frequency = n * pitch
            first = exp(-((frequency - first_formant) / 150) ** 2)
            second = exp(-((frequency - second_formant) / 240) ** 2)
            harmonics.append((n, (0.12 + 0.95 * first + 0.55 * second) / n ** 0.7))
        for i in range(round(rate * duration)):
            t = i / rate
            envelope = min(1, t / 0.022, (duration - t) / 0.035)
            phase = tau * pitch * (t - 0.16 * t * t / duration) + 0.12 * sin(tau * 6 * t)
            voice = sum(weight * sin(n * phase) for n, weight in harmonics)
            breath = noise.uniform(-0.16, 0.16) * max(0, 1 - 24 * t)
            samples.append(envelope * (voice + breath))
        samples.extend([0] * round(rate * 0.045))
    delay = round(rate * 0.09)
    dry = samples + [0] * (delay * 2)
    echoed = [v + (0.26 * dry[i - delay] if i >= delay else 0)
              + (0.11 * dry[i - 2 * delay] if i >= 2 * delay else 0) for i, v in enumerate(dry)]
    scale = 14000 / max(map(abs, echoed))
    path = ROOT / "Assets/Sounds/GhedalariMaskMurmur.wav"
    with wave.open(str(path), "wb") as sound:
        sound.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        sound.writeframes(b"".join(struct.pack("<h", round(v * scale)) for v in echoed))


if __name__ == "__main__":
    main()
