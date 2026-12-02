"""Draw the tall 3x5-tile Metal Cactus sheet and research icon (1x art -> 2x nearest-neighbor export).

Matches the exact silhouette, vertical rib structure, horizontal rib notches, prickle ticks,
upper-right saguaro arm, lower-left tall saguaro arm, and lower-right upturned nub of a tall
vanilla Terraria cactus, shaded in Cogpunk's 9-step Steel/Iron metal ramp (`art/palettes/cogpunk.gpl`).
"""
from pathlib import Path
import sys
from PIL import Image

ART = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ART / "templates"))
sys.path.insert(0, str(ART / "bosses" / "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/MetalCactus/"
ST = RAMP["steel"]  # 9-step Cogpunk steel/iron ramp: 0=darkest outline .. 8=bright specular

# Character codes -> exact index in ST (0..8):
#   0: (21, 22, 28)   Iron 0   (deep shadow outline)
#   1: (46, 50, 59)   Iron 1   (selective lit-side / spine outline)
#   2: (61, 66, 78)   Steel 2  (deep rib groove / underside shadow)
#   3: (79, 85, 98)   Iron 2   (shaded right rib)
#   4: (102, 109, 123) Steel 4 (mid-dark steel / horizontal rib notch)
#   5: (127, 135, 148) Iron 3  (mid steel body)
#   6: (155, 163, 175) Steel 6 (lit steel rib)
#   7: (183, 191, 202) Iron 4  (bright left rib)
#   8: (224, 230, 236) Steel 8 (top-left specular glint)

# 24 x 40 art pixels = 3 columns x 5 rows of 8x8 art-pixel tiles (48 x 80 game pixels at 2x).
# Occupied tiles:
#   col 1: rows 0..4 (5-tile tall ribbed central trunk)
#   col 2: rows 1..2 (upper-right saguaro arm) + row 3 (lower-right upturned nub)
#   col 0: rows 2..3 (lower-left tall saguaro arm)
PLANT_ROWS = (
    # Row 0 (y = 0..7): Central trunk rounded ribbed crown (long irregular organic rib segments like vanilla!)
    "........ ..1100.. ........",
    "........ .187530. ........",
    "........ .1865230 ........",
    "........ .1775320 ........",
    "........ .1765230 ........",
    "........ .1754230 ........",
    "........ .1876330 ........",
    "........ .1765230 ........",
    # Row 1 (y = 8..15): Trunk + Upper-Right Saguaro Arm rising tip (col 2)
    "........ .1765230 ........",
    "........ .1864230 ..110...",
    "........ .1765320 .18630..",
    "........ .1754230 .17630..",
    "........ .1776230 .17520..",
    "........ .1865230 .17620..",
    "........ .1765320 .18630..",
    "........ .1754230 .17520..",
    # Row 2 (y = 16..23): Lower-Left Arm top (col 0) + Trunk + Upper-Right Arm L-elbow (col 2)
    "...10... .1765230 .17620..",
    "..1851.. .1875256 776420..",
    "..17620. .1765355 54320...",
    "..17520. .1764220 0000....",
    "..17620. .1754230 ........",
    "..18520. .1876230 ........",
    "..17620. .1765320 ........",
    "..17520. .1765230 ........",
    # Row 3 (y = 24..31): Lower-Left Arm L-elbow (col 0) + Trunk + Lower-Right Upturned Nub (col 2)
    "..17620. .1754230 ........",
    "..18520. .1865230 ..110...",
    "..17620. .1776230 .17630..",
    "..176411 11765256 7764320.",
    "..167766 66865344 543220..",
    "...02443 32754220 0000....",
    "....0000 01765230 ........",
    "........ .1765320 ........",
    # Row 4 (y = 32..39): Trunk base planted cleanly into the desert sand
    "........ .1876230 ........",
    "........ .1765230 ........",
    "........ .1754230 ........",
    "........ .1765320 ........",
    "........ .1865230 ........",
    "........ .1764230 ........",
    "........ .1654220 ........",
    "........ .1543220 ........",
)

# 16 x 16 art-pixel (32 x 32 game-pixel) crisp miniature saguaro icon for the Secrets research node
ICON_ROWS = (
    "......1100......",
    ".....187530.....",
    ".....176420.....",
    ".....185420.110.",
    ".....17642018620",
    "..10.17542017520",
    ".185018642576420",
    ".17401754244320.",
    ".175017642000...",
    ".1740185420.....",
    ".17656764257630.",
    "..0244754244320.",
    "...0017642000...",
    ".....185420.....",
    ".....176420.....",
    ".....144320.....",
)


def parse_art(rows):
    cleaned = [r.replace(" ", "") for r in rows]
    h = len(cleaned)
    w = len(cleaned[0])
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y, r in enumerate(cleaned):
        assert len(r) == w, f"Row {y} len {len(r)} != {w}"
        for x, ch in enumerate(r):
            if ch != ".":
                im.putpixel((x, y), ST[int(ch)] + (255,))
    return im


def main():
    plant = parse_art(PLANT_ROWS)
    # 3 columns x 5 rows on 9-px art stride (18-px game stride at 2x: 16px tile + 2px padding) -> 27x45 1x -> 54x90 2x
    sheet = Image.new("RGBA", (3 * 9, 5 * 9), (0, 0, 0, 0))
    for row in range(5):
        for col in range(3):
            cell = plant.crop((col * 8, row * 8, (col + 1) * 8, (row + 1) * 8))
            sheet.alpha_composite(cell, (col * 9, row * 9))

    export(sheet, OUT + "MetalCactusTile.png")
    export(parse_art(ICON_ROWS), OUT + "MetalCactusIcon.png")

    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        prev_path = sys.argv[2]
        # Render assembled 1x plant on desert-sky & night backgrounds at 8x magnification
        p_w, p_h = plant.size
        comp = Image.new("RGBA", ((p_w + 8) * 2 + 24, p_h + 10), (24, 28, 38, 255))
        for idx, bg in enumerate(((205, 198, 132, 255), (24, 30, 46, 255))):
            box = Image.new("RGBA", (p_w + 6, p_h + 6), bg)
            box.alpha_composite(plant, (3, 3))
            comp.alpha_composite(box, (4 + idx * (p_w + 10), 2))
        icon_im = parse_art(ICON_ROWS)
        comp.alpha_composite(icon_im, (comp.width - 20, 6))
        comp.resize((comp.width * 6, comp.height * 6), Image.NEAREST).save(prev_path)
        print("preview", prev_path)


if __name__ == "__main__":
    main()
