"""Draw Old Plating at 1x and export its inventory sprite at 2x."""
from pathlib import Path
from struct import pack
from zlib import compress, crc32


ROOT = Path(__file__).resolve().parents[3]
PLATE = (
    "..................",
    ".....aaaaccca.....",
    "...aacccddccbaa...",
    "..acdddcccccbbba..",
    ".acddccbbbbbbbffa.",
    ".adccbmlcbcbbfffa.",
    ".acbclkdcbfbbfafe.",
    ".acbccabbbffbbafe.",
    ".abccbbbbffaaafee.",
    ".aabbbffbfaastfee.",
    "..afbbbbfaarstte..",
    "..eeffbffasrsrfe..",
    "...eafffaarrfee...",
    "...eaffaasrfee....",
    "....eeeasffee.....",
    ".....eeeeee.......",
    "..................",
    "..................",
)

# The turned steel face has a brass rivet at upper left and rust along the lower break.
MATERIAL = {
    "a": "Steel 2", "b": "Steel 4", "c": "Steel 6", "d": "Steel 8",
    "e": "Iron 0", "f": "Iron 2", "k": "Brass 1", "l": "Brass 3",
    "m": "Brass 5", "r": "Copper 1", "s": "Copper 2", "t": "Copper 3",
}


def chunk(kind, data):
    return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))


def export():
    assert all(len(row) == len(PLATE) for row in PLATE)
    palette = {}
    for line in (ROOT / "art/palettes/cogpunk.gpl").read_text(encoding="utf-8").splitlines():
        values = line.split()
        if len(values) >= 6 and all(value.isdigit() for value in values[:3]):
            palette[" ".join(values[3:5])] = bytes([*(int(value) for value in values[:3]), 255])
    pixel = {symbol: palette[name] for symbol, name in MATERIAL.items()}
    pixel["."] = bytes(4)
    rows = [(b"\0" + b"".join(pixel[symbol] * 2 for symbol in line)) * 2 for line in PLATE]
    size = len(PLATE) * 2
    image = b"\x89PNG\r\n\x1a\n"
    image += chunk(b"IHDR", pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    image += chunk(b"IDAT", compress(b"".join(rows)))
    image += chunk(b"IEND", b"")
    (ROOT / "Content/Bosses/TrashTr0m/Items/OldPlating.png").write_bytes(image)


if __name__ == "__main__":
    export()
