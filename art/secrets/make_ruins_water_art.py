"""Source for the Fundamental Ruins' water (D4, 0.40.0). Run from the repo root:

    python -P art/secrets/make_ruins_water_art.py

User, 2026-12-14: "add a light shader cyan color to fundamental ruins area water so it looks a bit different from regular
water". The ruins' water is vanilla water with its own water style (Content/Secrets/Water/RuinsWaterStyle.cs), so its
textures keep the Junkyard tar's liquid layouts and patterns (art/junkyard/make_tar_art.py: decompiled LiquidRenderer,
TileDrawing.DrawPartialLiquid, WaterfallManager, ExampleMod 1.4.4's sizes), recoloured in the RuinsWater ramp (the palette's
light cyan, added for this): the body RuinsWater 1, its slow swirls RuinsWater 0, the crest, the exposed sides and the gloss
RuinsWater 2, the glints RuinsWater 3. Vanilla draws water at 60% opacity, so the pixels stay opaque (D4 rule 9).
Outputs, 2x nearest-neighbour, in Content/Secrets/Water/:

    RuinsWaterStyle.png         48x1360  16 animation frames of 48x80 + the calm surface strip at y = 1280
    RuinsWaterStyle_Block.png   306x16   liquid drawn behind half blocks and slopes
    RuinsWaterStyle_Slope.png   72x16    4 slope variants on an 18 px stride
    RuinsWaterfallStyle.png     512x40   16 frames of 32 px: the stream and its lip
    RuinsDroplet.png            18x300   15 frames of 18x20: forming, remnant, falling, splash
    RuinsSplash.png             8x28     3 droplets at the modded-dust offsets
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "junkyard"))
sys.path.insert(0, os.path.join(HERE, "..", "scrap"))
import make_tar_art as tar  # noqa: E402
from make_scrap_art import PAL, Canvas, export  # noqa: E402

# RuinsWater 0-3 (art/palettes/cogpunk.gpl)
PAL.update({"1": (46, 128, 160), "2": (96, 196, 212), "3": (156, 230, 232), "4": (220, 250, 242)})

# The tar's letters -> the ruins' water: body, swirl, skin, gloss, glint, sheen.
RECOLOUR = {"l": "2", "i": "1", "j": "3", "k": "3", "q": "4", "C": "3"}

OUT = "Content/Secrets/Water/"


def recolour(c):
    out = Canvas(c.w, c.h)
    for y in range(c.h):
        for x in range(c.w):
            ch = c.get(x, y)
            out.set(x, y, RECOLOUR.get(ch, ch))
    return out


def sheets():
    return {
        "RuinsWaterStyle.png": tar.make_water(),
        "RuinsWaterStyle_Block.png": tar.make_block(),
        "RuinsWaterStyle_Slope.png": tar.make_slope(),
        "RuinsWaterfallStyle.png": tar.make_waterfall(),
        "RuinsDroplet.png": tar.make_droplet(),
        "RuinsSplash.png": tar.make_splash(),
    }


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, canvas in sheets().items():
        export(recolour(canvas), OUT + name)
        print("wrote", OUT + name)
