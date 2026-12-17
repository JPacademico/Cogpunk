"""Draw the one-block Ghedalar gold deposit, its ore, and the engraved reward bar."""

from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Content/Secrets/CulturalTreasure"
COLORS = {
    "a": "#2e323b",  # Shadow in the rock's clefts
    "b": "#3d424e",
    "c": "#4f5562",
    "d": "#666d7b",
    "e": "#7f8794",
    "f": "#9ba3af",
    "A": "#5a3a17",  # Shadow along the gold's lower edge
    "B": "#724a1b",
    "C": "#a2742a",
    "D": "#b88a33",
    "E": "#dfb94e",
    "F": "#f6e7a1",
    "G": "#fffade",
}


def export(name, rows):
    width = len(rows[0])
    assert all(len(row) == width for row in rows), name
    sprite = Image.new("RGBA", (width, len(rows)))
    for y, row in enumerate(rows):
        for x, shade in enumerate(row):
            if shade != ".":
                value = COLORS[shade]
                sprite.putpixel((x, y), tuple(bytes.fromhex(value[1:])) + (255,))
    sprite.resize((2 * width, 2 * len(rows)), Image.Resampling.NEAREST).save(OUT / (name + ".png"))


def main():
    # Stone vein. Gold sits in two chips with a dark cleft on the underside of each.
    export("GhedalarGoldOreTile", [
        "ccdccccc",
        "cdFEDbcc",
        "cFEEDBcd",
        "cDDBAcdc",
        "cbAcdecc",
        "ccccEFbc",
        "cdcdDBcc",
        "ccccbccc",
    ])
    # The pickup is a chipped stone with a main gold seam and a smaller exposed inclusion.
    export("GhedalarGoldOre", [
        ".............",
        "....ccdd.....",
        "...deFFdcb...",
        "..deGFEEDcb..",
        ".ddeFFEDCBcb.",
        ".ceEEDDCBAcb.",
        ".cdDCAabddccb",
        ".bccbddeFEccb",
        "..baccdEDBcb.",
        "...abccbcbba.",
        ".....aaaaa...",
        ".............",
    ])
    # Cast ingot with a bevel, a recessed sun stamp, and two glints on its upper rim.
    export("AncientGhedalarGoldBar", [
        "..............",
        "...CCCDDCCC...",
        "..CFGGFFFFFFC.",
        ".CFEEFEEFEEFC.",
        ".CFEEDCDDEEFB.",
        ".CEEDCFCDDEFB.",
        "CEEEEDCDEEEFCB",
        "CFEDEEDDEEDFCB",
        "BCCCCDDDDCCBCB",
        ".ABBBBBBBBBBA.",
        "..............",
    ])


if __name__ == "__main__":
    main()
