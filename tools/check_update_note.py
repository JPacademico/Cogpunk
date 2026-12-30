"""The update note for the players (changelog.txt) and the two descriptions, as tModLoader will read them when the mod is published. Run from the repo root:

    python -P tools/check_update_note.py

tModLoader sends changelog.txt to Steam as the update's note (decompiled Terraria.Social.Steam.WorkshopHelper.PublishMod); without it Steam only says "Version x has been published to ..." (user, 2026-12-29:
"now every update has to come with a very simple update note ... Simple list of additions or balancing updates (no heavy details)"). Exits 1 when the note is missing or empty, when the version went up and the note
is still the old one, when it is long or has long lines (it is a list, not CHANGELOG.md), or when a tag or a {placeholder} is wrong.
"""
import re
import subprocess
import sys

KNOWN = {"ModVersion", "ModHomepage", "tMLVersion", "tMLBuildPurpose"}          # ModCompile.UpdateSubstitutedDescriptionValues
MOST_LINES, MOST_LINE = 30, 150


def read(path):
    try:
        return open(path, encoding="utf-8-sig").read().replace("\r\n", "\n")
    except FileNotFoundError:
        return ""


def before(path):
    """The file as it was last committed ("" if it wasn't there)."""
    done = subprocess.run(["git", "show", "HEAD:" + path], capture_output=True)
    return done.stdout.decode("utf-8-sig", "replace").replace("\r\n", "\n") if done.returncode == 0 else ""


def version(text):
    found = re.search(r"^version\s*=\s*(\S+)", text, re.M)
    return found.group(1) if found else "?"


def main():
    wrong, note = [], read("changelog.txt")
    if not note.strip():
        wrong.append("changelog.txt is missing or empty: Steam's update note would stay blank")
    now, was = version(read("build.txt")), version(before("build.txt"))
    if now != was and note and note == before("changelog.txt"):
        wrong.append("the version went from %s to %s, but changelog.txt is still the old one" % (was, now))
    items = [line for line in note.split("\n") if line.startswith("[*]")]
    if note.strip() and not items:
        wrong.append("changelog.txt has no list")
    if len(items) > MOST_LINES:
        wrong.append("changelog.txt has %d points; %d at most: it is a simple list" % (len(items), MOST_LINES))
    wrong += ["too long for a simple list (%d characters): %s..." % (len(line), line[:60]) for line in items if len(line) > MOST_LINE]
    for path, limit in (("changelog.txt", 8000), ("description_workshop.txt", 7800), ("description.txt", 7800)):       # Steam's 8,000, less what tModLoader adds
        text = read(path)
        if len(text.encode("utf-8")) > limit:
            wrong.append("%s is %d bytes; Steam takes 8,000" % (path, len(text.encode("utf-8"))))
        wrong += ["%s: {%s} is nothing tModLoader fills in" % (path, name) for name in re.findall(r"\{([^{}]*)\}", text) if name not in KNOWN]
        for tag in ("b", "i", "list", "h1", "h2", "img", "url", "quote"):
            a, b = len(re.findall(r"\[%s(?:=[^\]]*)?\]" % tag, text)), text.count("[/%s]" % tag)
            if a != b:
                wrong.append("%s: %d [%s] and %d [/%s]" % (path, a, tag, b, tag))
    for line in wrong:
        print("[FAIL]", line)
    if not wrong:
        print("[ok] %s: %d points for the players; the version was %s in the last commit" % (now, len(items), was))
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
