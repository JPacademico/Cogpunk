"""Draw the Portable Pylon as a brass-framed crystal with a belt loop."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PIXELS = (
    "....BBb.....",
    "...BA.Bb....",
    "...Bb.bb....",
    "..aDBBDDa...",
    ".aDcIIDEda..",
    ".aDJKEEDda..",
    ".bIJLKEdDb..",
    ".bIJKLMdDb..",
    ".bDHKLdDdb..",
    "..bDHIDdb...",
    "..bDBBddb...",
    "...bbDBb....",
    "..bDDdddb...",
    "..bBBBbbb...",
    "...bbbbb....",
)
PALETTE = dict(zip("abABDEdHIJKLM", (
    "#2b1a0e", "#5a3a17", "#f6e7a1", "#8a5d22", "#b88a33", "#dfb94e", "#a2742a",
    "#173430", "#2a5e52", "#47917e", "#8cc9b0", "#c6bdff", "#463a93",
)))
PALETTE["c"] = "#f6e7a1"


def main():
    sprite = Image.new("RGBA", (len(PIXELS[0]), len(PIXELS)))
    for y, row in enumerate(PIXELS):
        assert len(row) == sprite.width
        for x, symbol in enumerate(row):
            if symbol != ".":
                sprite.putpixel((x, y), (*bytes.fromhex(PALETTE[symbol][1:]), 255))
    sprite.resize((24, 30), Image.Resampling.NEAREST).save(ROOT / "Content/Scrap/Accessories/PortablePylon.png")


if __name__ == "__main__":
    main()
