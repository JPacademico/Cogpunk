"""Draw a ridged green Naga Scale with a chipped tip and a pale reflected edge."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
PIXELS = (
    "....ab....",
    "...bcba...",
    "..bcddba..",
    ".bcdefcba.",
    ".bdefccba.",
    "acdfcbbda.",
    "acdcbbdba.",
    ".accbdbaa.",
    "..abcbaa..",
    "...abba...",
    "....aa....",
)
PALETTE = dict(zip("abcdef", ("#173430", "#2a5e52", "#47917e", "#8cc9b0", "#c6bdff", "#e0e6ec")))


def main():
    sprite = Image.new("RGBA", (len(PIXELS[0]), len(PIXELS)))
    for y, row in enumerate(PIXELS):
        assert len(row) == sprite.width
        for x, symbol in enumerate(row):
            if symbol != ".":
                sprite.putpixel((x, y), (*bytes.fromhex(PALETTE[symbol][1:]), 255))
    sprite.resize((20, 22), Image.Resampling.NEAREST).save(ROOT / "Content/Secrets/Nagas/NagaScale.png")


if __name__ == "__main__":
    main()
