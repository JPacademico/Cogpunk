"""Plays Cogpunk on a headless dedicated server (see README.md beside this file). Run from the repo root:

    python -P tools/server-test/run.py --work DIR --dll PATH [--only bezorro] [--record] [--fresh [--seed ratfever] [--size 1]] [--port 7999] [--tml DIR] [--minutes 6]
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
	<PropertyGroup>
		<BuildMod>false</BuildMod>
		<TargetFramework>net8.0</TargetFramework>
		<LangVersion>latest</LangVersion>
		<AssemblyName>CogTest</AssemblyName>
	</PropertyGroup>
	<Import Project="%s" />
	<ItemGroup>
		<Reference Include="%s" Private="false" />
	</ItemGroup>
</Project>
"""
BUILD = "displayName = CogTest\nauthor = test\nversion = 0.1\nmodReferences = Cogpunk\nincludeSource = false\nbuildIgnore = *.csproj, obj\\*, bin\\*\n"
SERVER = "world=%s\nautocreate=%d\nworldname=RatTest\ndifficulty=1\nseed=%s\nmaxplayers=2\nport=%d\npassword=\nupnp=0\nsecure=0\nlanguage=en-US\npriority=4\n"


def call(args, cwd, log, minutes):
    with open(log, "w", encoding="utf-8", errors="replace") as out:
        code = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, timeout=minutes * 60).returncode
    if code:
        sys.exit("failed: %s\n%s" % (" ".join(args[:4]), "".join(open(log, encoding="utf-8", errors="replace").readlines()[-15:])))


def unlink(run):
    """Takes the links to the game's folders away again (the links only: RemoveDirectory never enters one), so that nobody who later
    deletes the work folder deletes the game's files through them."""
    for d in ("Content", "Libraries"):
        link = os.path.join(run, d)
        if os.path.isjunction(link):
            os.rmdir(link)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--dll", required=True)
    ap.add_argument("--tml", default="E:/SteamLibrary/steamapps/common/tModLoader")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--seed", default="ratfever")                     # of a new world (--fresh, or the work folder's first run)
    ap.add_argument("--size", type=int, default=1, choices=(1, 2, 3))
    ap.add_argument("--only", default="")
    ap.add_argument("--worlds", default="")                           # --only worlds: new worlds to make one after another, "seed:size,seed:size"
    ap.add_argument("--port", type=int, default=7999)
    ap.add_argument("--minutes", type=float, default=6)
    a = ap.parse_args()
    work, tml, repo = os.path.abspath(a.work), os.path.abspath(a.tml), os.getcwd()
    if work.startswith(repo):
        sys.exit("--work must be outside the repo")
    run, save, mod, test = (os.path.join(work, *p) for p in (("run",), ("save",), ("src", "Cogpunk"), ("src", "CogTest")))
    for d in (run, os.path.join(save, "Mods"), os.path.join(save, "Worlds"), mod, test):
        os.makedirs(d, exist_ok=True)
    try:
        for d in ("Content", "Libraries"):                          # the game's own, only read: a link each, taken away at the end
            if not os.path.exists(os.path.join(run, d)):
                subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(run, d), os.path.join(tml, d)], check=True, stdout=subprocess.DEVNULL)
        play(a, repo, tml, run, save, mod, test, work)
    finally:
        unlink(run)


def play(a, repo, tml, run, save, mod, test, work):
    for d in ("Content", "Core", "Localization", "Assets"):
        for here, _, files in os.walk(os.path.join(mod, d)):                    # what the repo has dropped since the last run goes from the copy, too, or a missing picture would never show
            there = os.path.join(repo, os.path.relpath(here, mod))
            for f in files:
                if not os.path.exists(os.path.join(there, f)):
                    os.remove(os.path.join(here, f))
        shutil.copytree(os.path.join(repo, d), os.path.join(mod, d), dirs_exist_ok=True)
    for f in ("CogpunkMod.cs", "build.txt", "description.txt", "icon.png", "icon_small.png"):
        if os.path.exists(os.path.join(repo, f)):
            shutil.copy2(os.path.join(repo, f), mod)
    dll = os.path.join(work, "Cogpunk.dll")
    shutil.copy2(a.dll, dll)
    ours = ("CogTest.cs", "Recorder.cs", "Beetle.cs", "Parry.cs", "Hog.cs", "Mech.cs", "Grabs.cs", "Bull.cs", "Garden.cs", "Dragon.cs", "Worlds.cs", "Facility.cs", "FacilityScenes.cs", "SalamancerMoves.cs", "SalamancerLeap.cs", "Blob.cs", "Stones.cs", "Batch80.cs", "Conductor.cs", "Fungi.cs", "Batch83.cs", "Batch84.cs", "Batch85.cs", "Fire.cs", "Mind.cs", "MindScenes.cs", "Shock.cs", "Fair.cs", "Slot.cs", "Fruit.cs", "Batch93.cs", "Batch94.cs", "Batch95.cs", "Batch96.cs", "Batch97.cs", "Batch98.cs", "Batch99.cs", "Batch100.cs", "Batch100Scales.cs", "Batch101.cs", "Screen.cs", "Batch102.cs", "Mirror.cs", "Blows.cs", "Anchors.cs")
    for old in os.listdir(test):                                      # a test file that is no longer one
        if old.endswith(".cs") and old not in ours:
            os.remove(os.path.join(test, old))
    for f in ours:
        shutil.copy2(os.path.join(HERE, f + ".txt"), os.path.join(test, f))
    for name, text in (("CogTest.csproj", PROJECT % (os.path.join(tml, "tMLMod.targets"), dll)), ("build.txt", BUILD)):
        with open(os.path.join(test, name), "w", encoding="utf-8") as f:
            f.write(text)
    server = os.path.join(tml, "tModLoader.dll")
    flags = ["-define", "TML_2026_10", "-unsafe", "False", "-tmlsavedirectory", save]
    call(["dotnet", "build", "-p:BuildMod=false", "-p:RunAnalyzers=false", "-nologo", "-v", "q"], test, os.path.join(work, "build_test.txt"), 2)
    call(["dotnet", server, "-server", "-build", mod, "-eac", dll] + flags, run, os.path.join(work, "pack_mod.txt"), 3)
    call(["dotnet", server, "-server", "-build", test, "-eac", os.path.join(test, "bin", "Debug", "net8.0", "CogTest.dll")] + flags, run, os.path.join(work, "pack_test.txt"), 3)
    with open(os.path.join(save, "Mods", "enabled.json"), "w") as f:
        f.write('["Cogpunk","CogTest"]')
    world, clean = os.path.join(save, "Worlds", "RatTest"), os.path.join(work, "world")
    for ext in (".wld", ".twld"):                                     # every run starts from the same untouched world
        if a.fresh:
            for p in (world + ext, clean + ext):
                if os.path.exists(p):
                    os.remove(p)
        elif os.path.exists(clean + ext):
            shutil.copy2(clean + ext, world + ext)
    config, flag, result = os.path.join(work, "server.txt"), os.path.join(save, "record.txt"), os.path.join(save, "cogtest.txt")
    with open(config, "w") as f:
        f.write(SERVER % (world + ".wld", a.size, a.seed, a.port))
    with open(os.path.join(save, "only.txt"), "w") as f:
        f.write(a.only)
    with open(os.path.join(save, "worlds.txt"), "w") as f:
        f.writelines("%s %s\n" % tuple(w.rsplit(":", 1)) for w in a.worlds.split(",") if ":" in w)
    if a.record:
        open(flag, "w").close()
    elif os.path.exists(flag):
        os.remove(flag)
    if os.path.exists(result):
        os.remove(result)
    first = not os.path.exists(world + ".wld")
    call(["dotnet", server, "-server", "-tmlsavedirectory", save, "-config", config], run, os.path.join(work, "server_out.txt"), a.minutes)
    if first:                                                         # made just now and never saved again (the driver ends without saving)
        for ext in (".wld", ".twld"):
            if os.path.exists(world + ext):
                shutil.copy2(world + ext, clean + ext)
    said = open(result, encoding="utf-8").read() if os.path.exists(result) else "no result: see " + os.path.join(work, "server_out.txt")
    print(said)
    if "no result: see" in said or "EXCEPTION" in said or " WRONG" in said:       # whoever runs several looks at this, not at the words
        sys.exit(1)


if __name__ == "__main__":
    main()
