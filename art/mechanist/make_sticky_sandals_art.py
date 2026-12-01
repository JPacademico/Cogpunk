"""Draw the Sticky Sandals inventory icon at 2x Terraria pixel scale."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scrap"))
from make_scrap_art import Canvas, export


def main():
    sandal = Canvas.from_rows((
        "......iii...",
        ".....innli..",
        "....innddmi.",
        "....ilFGEli.",
        "...ilFDnDCi.",
        "...inEDnml..",
        "..imFGDlil..",
        "..ilDnmmi...",
        ".imnnmili...",
        ".inmmiiv....",
        ".imliviw....",
        "..iivuw.....",
        "...v.w......",
    ))
    pair = Canvas(16, 16)
    pair.blit(sandal, 4, 0)
    pair.blit(sandal, 0, 3)
    export(pair, "Content/Mechanist/Accessories/StickySandals.png")


if __name__ == "__main__":
    main()
