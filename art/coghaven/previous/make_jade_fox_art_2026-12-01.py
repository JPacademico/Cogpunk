"""Draw the Jade Spirit pet and its icons at 1x, then export nearest-neighbor 2x sprites.

    python -P art/coghaven/make_jade_fox_art.py [--preview FILE] [--no-export]

The carved mask takes up most of the silhouette. Its pale face, stepped bronze rim,
jade brow jewel, offset eyes and cheek cuts stay readable on a small pet sprite.
The mask floats over a legless wisp that curls or stretches with each pose.

The 25 poses use 22 x 23 art-pixel cells with a clear row between frames.
Frames 0–3 hover and blink, 4–9 glide, 10–13 catch up, 14–16 settle (the mist
body draws up into the mask), 17–18 sleep (the mask alone, eyes shut, its brow
gem dark: no glow), 19–21 wake (the mist comes back out of the chin), and 22–24
rise and settle in the air. (0.7.0; the 2026-11-30 sheet with the body asleep
is in previous/.)
"""
import argparse
import math
from pathlib import Path
import sys

from PIL import Image

ART = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ART / "templates"))
sys.path.insert(0, str(ART / "bosses" / "trashtr0m"))
from pixkit import export, sheet  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Coghaven/Pets/"
CELL_W, CELL_H = 22, 23
GILT, IVORY, OAK = RAMP["gilt"], RAMP["ivory"], RAMP["oak"]
COPPER, VERDIGRIS, GHOST = RAMP["copper"], RAMP["verd"], RAMP["ghost"]
CYAN = (67, 221, 248)  # Fungimancer 42 in cogpunk.gpl
TEAL = (12, 176, 161)  # Fungimancer 28 in cogpunk.gpl
TEAL_SHADOW = (11, 135, 137)

# Opaque ceramic with a dense light cluster over the bridge of the nose, deep
# sockets, and little warm cuts breaking the pale face at the cheeks.
MASK_COLORS = {
    "d": OAK[0], "o": OAK[1], "b": GILT[4], "g": GILT[6], "G": GILT[8],
    "s": IVORY[2], "i": IVORY[3], "I": IVORY[4], "P": IVORY[5],
    "v": VERDIGRIS[1], "V": VERDIGRIS[2], "L": GHOST[4],
    "e": GHOST[0], "c": COPPER[2], "n": COPPER[3],
}
MASK = (
    ".......d.......",
    ".dd...dvd..dd..",
    ".dgd.dVLvddgd..",
    ".dIgdgvVvgGgd..",
    ".dgGbiGgbiGbd..",
    "dogbIIPPIPsbgd.",
    "dobgiIIPPIsbgd.",
    "dobiiePIeeiigd.",
    "dogieeIieeiigd.",
    ".dbicIPnniciiod",
    ".dobcIIddiicod.",
    "..dgsicdecsbd..",
    "...ddbsissd....",
    ".....ddddd.....",
)

# The shoulder knot and tail are separate so the tip can flex without moving
# the mask. Opacity fades only in the mist, leaving the carved features crisp.
MIST_COLORS = {
    "d": GHOST[0] + (195,), "s": GHOST[1] + (222,),
    "g": GHOST[2] + (225,), "v": TEAL_SHADOW + (216,),
    "t": TEAL + (220,), "h": GHOST[4] + (235,),
    "f": GHOST[4] + (165,), "w": GHOST[5] + (185,),
}
SHOULDERS = (
    "....dsssd....",
    "...dsgvgsd...",
    "..dsgthvgsd..",
    ".dsgvtwhvgsd.",
    ".dsgvhhvgsd..",
    "..dsgtvgsd...",
)
TAIL = (
    "....dsgtvgsd.",
    "....dsvhgsd..",
    "...dsvhtsd...",
    "..dsvhtsd....",
    "..dsvtsd.....",
    "...dsvd......",
    "....df.......",
    ".....f.......",
)
STREAM_TAIL = (
    ".....dsgtvgsd",
    "...dsgvhvgsd.",
    "..dsvhtvgsd..",
    ".dsvhtgsd....",
    ".dstgsd......",
    "..dfd........",
    ".f...........",
)
SLEEP_TAIL = (
    "..dssgthsdd..",
    ".dsgtvvgsd...",
    ".dsgghgsd....",
    "..ddssd......",
    ".....f.......",
)
# The body drawn up under the chin as the spirit falls asleep (and let out again as it wakes): a knot of mist,
# then a last curl. Painted from the shoulders' row, so most of it sits behind the mask's jaw.
CONDENSE = (
    ".....dsd.....",
    "....dsgsd....",
    "...dsgtvsd...",
    "...dsvhgsd...",
    "....dsgsd....",
    ".....ddd.....",
)
WISP = (
    ".....dsd.....",
    "....dsgsd....",
    ".....dvd.....",
    "......d......",
)


def rgba(color):
    return (*color, 255)


def paint_rows(image, origin, rows, colors):
    for y, row in enumerate(rows, start=origin[1]):
        for x, symbol in enumerate(row, start=origin[0]):
            if symbol in colors and 0 <= x < image.width and 0 <= y < image.height:
                image.putpixel((x, y), colors[symbol])


def mask(eyes, lit=True):
    face = Image.new("RGBA", (15, 14))
    glow = Image.new("RGBA", face.size)
    paint_rows(face, (0, 0), MASK, {symbol: rgba(color) for symbol, color in MASK_COLORS.items()})

    # Asymmetric eye shape suggests a slight turn to the right. The far eye is
    # narrower, and both share a fine, dark outline with the nose and jaw cuts.
    eye_pixels = {
        "open": ((5, 7, GHOST[4]), (4, 8, VERDIGRIS[2]), (5, 8, GHOST[5]),
                 (9, 7, GHOST[4]), (10, 7, GHOST[5]), (9, 8, VERDIGRIS[2])),
        "half": ((4, 8, VERDIGRIS[2]), (5, 8, GHOST[4]), (9, 8, GHOST[4]), (10, 8, VERDIGRIS[2])),
        "shut": (),
    }
    for x, y, color in eye_pixels[eyes]:
        face.putpixel((x, y), rgba(color))
        glow.putpixel((x, y), (*color, 210))
    if eyes == "shut":
        for x, y in ((4, 8), (5, 8), (9, 8), (10, 8)):
            face.putpixel((x, y), rgba(OAK[1]))

    if lit:
        for x, y, color in ((7, 2, GHOST[4]), (7, 3, GHOST[5]), (8, 3, TEAL)):
            face.putpixel((x, y), rgba(color))
            glow.putpixel((x, y), (*color, 170))
    else:                                       # asleep: the brow gem goes dark, nothing glows
        for x, y, color in ((7, 2, VERDIGRIS[1]), (7, 3, VERDIGRIS[2]), (8, 3, VERDIGRIS[0])):
            face.putpixel((x, y), rgba(color))
    return face, glow


def spirit_frame(x, y, phase, tail=TAIL, eyes="open", body="full", lit=True):
    """A pose: the mist body ("full": shoulders and tail; "condense" or "wisp": drawn up under the chin; "none": the mask
    alone), the mask over it."""
    spirit = Image.new("RGBA", (CELL_W, CELL_H))
    glow = Image.new("RGBA", spirit.size)
    tail_shift = (0, 0, 1, 1, 0, -1)[phase]
    shoulder_x = x + (0 if tail == STREAM_TAIL else 1)
    if body == "full":
        paint_rows(spirit, (shoulder_x, y + 10), SHOULDERS, MIST_COLORS)
        paint_rows(spirit, (shoulder_x - (2 if tail == STREAM_TAIL else 0) + tail_shift, y + 14), tail, MIST_COLORS)
    elif body == "condense":
        paint_rows(spirit, (shoulder_x, y + 10), CONDENSE, MIST_COLORS)
    elif body == "wisp":
        paint_rows(spirit, (shoulder_x, y + 11), WISP, MIST_COLORS)
    for j in range(spirit.height):
        for i in range(spirit.width):
            r, g, b, a = spirit.getpixel((i, j))
            if a and (r, g, b) in (TEAL, GHOST[4], GHOST[5]):
                glow.putpixel((i, j), (r, g, b, a // 3))

    face, face_glow = mask(eyes, lit)
    spirit.alpha_composite(face, (x, y))
    glow.paste(face_glow, (x, y), face.getchannel("A"))
    return spirit, glow


def poses():
    frames = [
        spirit_frame(3, 1, 0),
        spirit_frame(3, 0, 1),
        spirit_frame(3, 0, 2),
        spirit_frame(3, 1, 3, eyes="shut"),
    ]
    for phase, y in enumerate((1, 0, 0, 1, 2, 2)):
        frames.append(spirit_frame(4, y, phase, STREAM_TAIL))
    for phase, y in enumerate((2, 1, 1, 2)):
        frames.append(spirit_frame(5, y, phase, STREAM_TAIL))
    frames += [
        # settle: the tail curls up, the body draws up under the chin, a last curl, the gem going out
        spirit_frame(3, 2, 0, SLEEP_TAIL, "half"),
        spirit_frame(3, 3, 1, eyes="half", body="condense"),
        spirit_frame(3, 4, 0, eyes="shut", body="wisp", lit=False),
        # sleep: the mask alone, a pixel of bob
        spirit_frame(3, 4, 0, eyes="shut", body="none", lit=False),
        spirit_frame(3, 5, 0, eyes="shut", body="none", lit=False),
        # wake: the gem relights, the body comes back out of the chin
        spirit_frame(3, 4, 1, eyes="half", body="wisp"),
        spirit_frame(3, 2, 1, eyes="half", body="condense"),
        spirit_frame(3, 0, 2),
        # rise and settle in the air
        spirit_frame(4, 0, 1, STREAM_TAIL),
        spirit_frame(4, 0, 2),
        spirit_frame(3, 1, 3),
    ]
    return frames


def buff_icon():
    im = Image.new("RGBA", (16, 16))
    face, _ = mask("open")
    im.alpha_composite(face, (0, 1))
    return im


def jade_token():
    """Gilded jade talisman coin with an embossed spirit mask."""
    im = Image.new("RGBA", (14, 14))
    px = im.load()
    for y in range(14):
        for x in range(14):
            d = math.hypot(x - 6.5, y - 6.5)
            if d > 6.25:
                continue
            s = x + y
            if d > 5.25:
                col = GILT[0] if s >= 14 else (GILT[1] if s >= 10 else GILT[2])
            elif d > 4.25:
                col = GILT[9] if s < 7 else (GILT[8] if s < 10 else (GILT[6] if s < 14 else (GILT[4] if s < 17 else GILT[3])))
            else:
                col = VERDIGRIS[3] if s < 9 else (VERDIGRIS[2] if s < 12 else (VERDIGRIS[1] if s < 15 else VERDIGRIS[0]))
            px[x, y] = rgba(col)

    for x in range(4, 10):
        for y in range(5, 10):
            s = x + y
            px[x, y] = rgba(GILT[7] if s < 12 else (GILT[5] if s < 15 else GILT[4]))
    for x, y in ((4, 4), (6, 3), (7, 3), (9, 4)):
        px[x, y] = rgba(GILT[8] if x < 7 else GILT[5])
    px[4, 6], px[5, 6] = rgba(GHOST[4]), rgba(CYAN)
    px[8, 6], px[9, 6] = rgba(CYAN), rgba(TEAL)
    px[6, 4], px[7, 4] = rgba(GHOST[5]), rgba(TEAL_SHADOW)
    px[6, 7], px[7, 7] = rgba(COPPER[3]), rgba(COPPER[2])
    for x in (5, 8):
        px[x, 8] = rgba(IVORY[4])
    return im


def preview(frames, path):
    columns, tile_w, tile_h = 6, CELL_W + 4, CELL_H + 4
    canvas = Image.new("RGBA", (columns * tile_w, math.ceil(len(frames) / columns) * tile_h))
    for i, (sprite, _) in enumerate(frames):
        background = (24, 30, 46, 255) if i % 2 == 0 else (109, 123, 139, 255)
        tile = Image.new("RGBA", (tile_w, tile_h), background)
        tile.alpha_composite(sprite, (2, 2))
        canvas.alpha_composite(tile, (i % columns * tile_w, i // columns * tile_h))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((canvas.width * 5, canvas.height * 5), Image.Resampling.NEAREST).save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    args = parser.parse_args()
    frames = poses()
    if not args.no_export:
        export(sheet([sprite for sprite, _ in frames]), OUT + "JadeFoxPet.png")
        export(sheet([glow for _, glow in frames]), OUT + "JadeFoxPet_Glow.png")
        export(buff_icon(), OUT + "JadeFoxBuff.png")
        export(jade_token(), OUT + "JadeToken.png")
    if args.preview:
        preview(frames, args.preview)


if __name__ == "__main__":
    main()
