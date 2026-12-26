"""Every effect in the mod is what its source compiles to, and has what the code sets on it (0.82.0: an edit to PrismBeams.fx was never built, and nothing
said so: the code sets a shader's parameters with `?.`, so one that isn't there is skipped in silence). Run it after every shader edit, from the repo root:

    python -P tools/check_effects.py [NAME ...]

* art/effects/X.fx is compiled in memory (tools/compile_fx.py; the same compiler gives the same bytes) with each set of options the mod uses, and one of the
  results must be Assets/Effects/X.fxc, byte for byte. A source without its .fxc fails, and so does a .fxc without its source.
* Every `Parameters["uName"]` in a C# file must be in one of the effects that file names ("Assets/Effects/X" or Request("X")).

Exit code 1 on a failure.
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compile_fx import D3DCOMPILE_AVOID_FLOW_CONTROL as GFA, D3DCOMPILE_NO_PRESHADER as OP, compile_fx  # noqa: E402

OPTIONS = (("--op --gfa", OP | GFA), ("", 0), ("--op", OP), ("--gfa", GFA))


def name_of(path):
    return os.path.splitext(os.path.basename(path))[0]


def built(name):
    """What is wrong with this effect's binary, or None."""
    source, binary = "art/effects/%s.fx" % name, "Assets/Effects/%s.fxc" % name
    if not os.path.exists(source):
        return "no source: %s" % source
    if not os.path.exists(binary):
        return "never built: python -P tools/compile_fx.py %s %s --op --gfa" % (source, binary)
    text, have = open(source, "rb").read(), open(binary, "rb").read()
    for _, flags in OPTIONS:
        got, messages = compile_fx(text, name + ".fx", flags)
        if got is None:
            return "its source doesn't compile: %s" % messages.splitlines()[-1]
        if got == have:
            return None
    return "not what its source compiles to: build it again"


def main():
    only = set(sys.argv[1:])
    names = sorted({name_of(p) for p in glob.glob("art/effects/*.fx") + glob.glob("Assets/Effects/*.fxc")})
    failed = 0
    for name in names:
        wrong = built(name) if not only or name in only else None
        if wrong:
            failed += 1
            print("  %-20s FAIL  %s" % (name, wrong))
    globals_of = {n: set(re.findall(r"^\s*(?:float\dx\d|float\d?|int|bool|texture\w*|sampler\w*)\s+(\w+)", open("art/effects/%s.fx" % n, encoding="utf-8-sig").read(), re.M))
                  for n in names if os.path.exists("art/effects/%s.fx" % n)}
    asked = 0
    for path in glob.glob("Content/**/*.cs", recursive=True) + glob.glob("Core/**/*.cs", recursive=True):
        text = open(path, encoding="utf-8-sig").read()
        if 'Parameters["' not in text:
            continue
        uses = {n for n in re.findall(r'Assets/Effects/(\w+)', text) + re.findall(r'Request\("(\w+)"\)', text) if n in globals_of}
        if not uses or only and not uses & only:
            continue
        have = set().union(*(globals_of[n] for n in uses))
        for p in sorted(set(re.findall(r'Parameters\["(\w+)"\]', text))):
            asked += 1
            if p not in have:
                failed += 1
                print("  %-20s FAIL  sets %s, which %s doesn't have" % (name_of(path), p, " / ".join(sorted(uses))))
    print("%d effects, %d parameters set by the code; failed: %d" % (len(names) if not only else len(only), asked, failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
