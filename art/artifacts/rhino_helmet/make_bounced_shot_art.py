"""What the Rhino Helmet's horns send back (D4; 0.80.0) when the shot had no picture of its own that can be drawn: a bolt of the helmet's gold, flying right. Run from the
repo root:

    python -P art/artifacts/rhino_helmet/make_bounced_shot_art.py

Content/Bosses/Bezorro/Items/BouncedShot.png, drawn at 1x, exported 2x."""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

G = [tuple(c[:3]) for c in RAMP["gilt"]]
KEY = {"o": G[1], "a": G[3], "b": G[5], "c": G[7], "d": G[8], "w": G[9]}
BOLT = (
    "........oooo....",
    ".oo..oooabbboo..",
    "oabooabbccccbbo.",
    ".oabbccddddddcbo",
    "oabbccddwwwwwddo",
    ".oabbccddddddcbo",
    "oabooabbccccbbo.",
    ".oo..oooabbboo..",
    "........oooo....",
)
im = Image.new("RGBA", (16, 9))
for y, row in enumerate(BOLT):
    for x, ch in enumerate(row):
        if ch in KEY:
            im.putpixel((x, y), KEY[ch] + (255,))
export(im, "Content/Bosses/Bezorro/Items/BouncedShot.png")
