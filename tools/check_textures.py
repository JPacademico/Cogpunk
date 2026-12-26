"""Every item, creature, shot, tile, wall and buff of the mod has its picture. Missing art never stops the mod from loading (Core/Templates/TextureFallback: a
placeholder and one line in the log), so nobody notices: from 0.77.0 to 0.81.1 the lights of the Salamancer's wreaths were three rows of the placeholder.
Run it after adding content, from the repo root:

    python -P tools/check_textures.py

A class's picture is its own `Texture`, or one it inherits, or <its folder>/<its name>.png. Only a path written out in full (or in a const of the same file) can be
looked up; the others are counted. Exit code 1 when one is missing.
"""
import glob
import os
import re
import sys

ROOTS = {"CogpunkItem", "CogpunkNPC", "CogpunkProjectile", "CogpunkTile", "CogpunkWall", "CogpunkBuff",
         "ModItem", "ModNPC", "ModProjectile", "ModTile", "ModWall", "ModBuff"}


def classes():
    """name: (base, abstract, its own text, the file, the file's text)."""
    out = {}
    for path in glob.glob("Content/**/*.cs", recursive=True) + glob.glob("Core/**/*.cs", recursive=True):
        text = open(path, encoding="utf-8-sig").read()
        for m in re.finditer(r"^\t((?:public|internal|sealed|abstract|partial)\s+)*class\s+(\w+)(?:<[^>]*>)?(?:\([^)]*\))?\s*:\s*(\w+)", text, re.M):
            end = re.search(r"^\t}", text[m.end():], re.M)
            body = text[m.end():m.end() + end.start()] if end else text[m.end():]
            name = m.group(2)
            if name in out:                                              # a partial class: its parts read as one
                old = out[name]
                out[name] = (old[0], old[1], old[2] + body, old[3], old[4] + text)
            else:
                out[name] = (m.group(3), "abstract" in m.group(0), body, path, text)
    return out


def picture(name, every):
    """(path or None, whether it could be read): the picture the class asks for."""
    at = name
    while at in every and at not in ROOTS:                               # the bases' own `Texture` is the fallback this looks behind
        base, _, body, _, text = every[at]
        m = re.search(r"override\s+string\s+Texture\s*=>\s*([^;]+);", body)
        if m:
            what = m.group(1).strip()
            c = re.fullmatch(r"\w+", what) and re.search(r"const\s+string\s+%s\s*=\s*([^;]+);" % what, text)
            what = c.group(1).strip() if c else what
            lit = re.fullmatch(r'"Cogpunk/([^"{}]+)"', what)
            return (lit.group(1), True) if lit else (None, False)
        at = base
    return os.path.splitext(os.path.join(os.path.dirname(every[name][3]), name))[0], True


def main():
    every, looked, unread, missing = classes(), 0, 0, 0
    for name, (base, abstract, _, path, _) in sorted(every.items()):
        root, seen = base, 0
        while root in every and root not in ROOTS and seen < 12:
            root, seen = every[root][0], seen + 1
        if abstract or root not in ROOTS:
            continue
        looked += 1
        want, readable = picture(name, every)
        if not readable:
            unread += 1
        elif not os.path.exists(want + ".png"):
            missing += 1
            print("  %-24s FAIL  no %s.png (%s)" % (name, want.replace(os.sep, "/"), path.replace(os.sep, "/")))
    print("%d looked at, %d with a path worked out by code; failed: %d" % (looked, unread, missing))
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
