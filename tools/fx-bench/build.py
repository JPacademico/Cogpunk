"""Builds the shader bench (see README.md beside this file) in a folder of its own outside the repo, and prints the path of its program:

    python -P tools/fx-bench/build.py --work DIR [--tml DIR]
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <PlatformTarget>x64</PlatformTarget>
    <AssemblyName>fxbench</AssemblyName>
    <Nullable>disable</Nullable>
    <ImplicitUsings>disable</ImplicitUsings>
  </PropertyGroup>
  <ItemGroup><Reference Include="FNA"><HintPath>%s</HintPath></Reference><Reference Include="ReLogic"><HintPath>%s</HintPath></Reference></ItemGroup>
</Project>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--tml", default="E:/SteamLibrary/steamapps/common/tModLoader")
    a = ap.parse_args()
    work = os.path.abspath(a.work)
    if work.startswith(os.getcwd()):
        sys.exit("--work must be outside the repo: the mod's project compiles every .cs under it")
    os.makedirs(work, exist_ok=True)
    fna = next((os.path.join(p, "FNA.dll") for p, _, files in os.walk(os.path.join(a.tml, "Libraries", "FNA")) if "FNA.dll" in files), None)
    relogic = next((os.path.join(p, "ReLogic.dll") for p, _, files in os.walk(os.path.join(a.tml, "Libraries", "ReLogic")) if "ReLogic.dll" in files), None)      # it reads the game's fonts
    if not fna or not relogic:
        sys.exit("no FNA.dll or ReLogic.dll under " + a.tml)
    shutil.copy2(os.path.join(HERE, "Program.cs.txt"), os.path.join(work, "Program.cs"))
    with open(os.path.join(work, "fxbench.csproj"), "w", encoding="utf-8") as out:
        out.write(PROJECT % (fna, relogic))
    done = subprocess.run(["dotnet", "build", "-c", "Release", "-nologo", "-v", "q"], cwd=work, capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stdout[-1500:])
    home = os.path.join(work, "bin", "Release", "net8.0")
    for f in ("FNA3D.dll", "SDL2.dll", "FAudio.dll"):
        shutil.copy2(os.path.join(a.tml, "Libraries", "Native", "Windows", f), home)
    print(os.path.join(home, "fxbench.exe"))


if __name__ == "__main__":
    main()
