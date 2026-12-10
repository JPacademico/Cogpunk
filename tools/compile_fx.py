"""Compile an effect (.fx) to the fx_2_0 binary tModLoader loads (.fxc), without the Windows SDK's fxc.exe: it calls the
same compiler fxc uses, D3DCompile in Windows' own d3dcompiler_47.dll (System32), through ctypes (Windows only). 0.34.0.

    python -P tools/compile_fx.py art/effects/JadeNova.fx Assets/Effects/JadeNova.fxc [--op] [--gfa]

--op  = fxc /Op  (D3DCOMPILE_NO_PRESHADER: no preshader; the 0.19.1 lesson, see the cogpunk-dev skill §3.15)
--gfa = fxc /Gfa (D3DCOMPILE_AVOID_FLOW_CONTROL)
Prints the compiler's warnings; exits 1 with its errors when it fails.
"""
import argparse
import ctypes
import os
import sys
from ctypes import wintypes

D3DCOMPILE_NO_PRESHADER = 1 << 8
D3DCOMPILE_AVOID_FLOW_CONTROL = 1 << 9


def _blob_bytes(blob):
    """An ID3DBlob's contents (vtable: QueryInterface, AddRef, Release, GetBufferPointer, GetBufferSize)."""
    if not blob:
        return b""
    vtable = ctypes.cast(ctypes.cast(blob, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    get_pointer = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(vtable[3])
    get_size = ctypes.WINFUNCTYPE(ctypes.c_size_t, ctypes.c_void_p)(vtable[4])
    release = ctypes.WINFUNCTYPE(wintypes.ULONG, ctypes.c_void_p)(vtable[2])
    data = ctypes.string_at(get_pointer(blob), get_size(blob))
    release(blob)
    return data


def compile_fx(source, name, flags=0):
    """(binary, messages): binary is None when it failed."""
    lib = ctypes.WinDLL(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "d3dcompiler_47.dll"))
    fn = lib.D3DCompile
    fn.restype = ctypes.c_long
    fn.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p,
                   ctypes.c_char_p, wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p)]
    code, errors = ctypes.c_void_p(), ctypes.c_void_p()
    hr = fn(source, len(source), name.encode("utf-8"), None, None, None, b"fx_2_0", flags, 0, ctypes.byref(code), ctypes.byref(errors))
    messages = _blob_bytes(errors).decode("utf-8", "replace").strip("\x00").strip()
    binary = _blob_bytes(code)
    return (binary if hr >= 0 and binary else None), messages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("output")
    ap.add_argument("--op", action="store_true", help="no preshader (fxc /Op)")
    ap.add_argument("--gfa", action="store_true", help="avoid flow control (fxc /Gfa)")
    args = ap.parse_args()
    flags = (D3DCOMPILE_NO_PRESHADER if args.op else 0) | (D3DCOMPILE_AVOID_FLOW_CONTROL if args.gfa else 0)
    with open(args.source, "rb") as f:
        source = f.read()
    binary, messages = compile_fx(source, os.path.basename(args.source), flags)
    if messages:
        print(messages)
    if binary is None:
        print("FAILED:", args.source)
        sys.exit(1)
    with open(args.output, "wb") as f:
        f.write(binary)
    print("wrote %s (%d bytes)" % (args.output, len(binary)))


if __name__ == "__main__":
    main()
