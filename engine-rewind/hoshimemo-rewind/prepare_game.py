"""Build the local bridge for the exact Hoshimemo HD laboratory copy."""

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


LAB = Path(__file__).resolve().parent
GAME = LAB / "game"
PINNED_EXE = "d195c8916ba32089347b79e0ee24c505a6cd2cd230c6f3b1d97584c9fa9f8b0c"
SWAPS = {"SHGetFolderPathA": "rw_folder", "CreateFileA": "rw_open", "CloseHandle": "rw_close",
         "FindFirstFileA": "rw_find", "DeleteFileA": "rw_delete", "CopyFileA": "rw_copy"}
STDCALL = {"rw_folder": 20, "rw_open": 28, "rw_close": 4, "rw_find": 8, "rw_delete": 4, "rw_copy": 12}


def script_for_lab():
    repo = LAB.parents[1] / "github-1.05"
    path = GAME / ".Hoshimemo_HD.hcb"
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    profiles = json.loads((repo / "profiles.json").read_text("utf-8"))
    profile = next(p for p in profiles if p["script"] == path.name and sha in (p["original"], p["patched"]))
    if sha == profile["patched"]:
        return
    boundary = profile.get("boundary", len(data))
    out = bytearray(data[:boundary] + bytes.fromhex(profile["extra"]) + data[boundary:])
    for offset, edit in profile["edits"]:
        patch = bytes.fromhex(edit)
        out[offset:offset + len(patch)] = patch
    if hashlib.sha256(out).hexdigest() != profile["patched"]:
        raise ValueError("HCB patch verification failed")
    path.write_bytes(out)


def image_layout(image):
    def u32(offset):
        return struct.unpack_from("<I", image, offset)[0]

    pe = u32(0x3C)
    if image[pe:pe + 6] != b"PE\0\0\x4c\x01":
        raise ValueError("Expected a 32-bit PE image")
    count, = struct.unpack_from("<H", image, pe + 6)
    optional = pe + 24
    section_size, = struct.unpack_from("<H", image, pe + 20)
    sections = [struct.unpack_from("<8sIIII", image, optional + section_size + 40 * i) for i in range(count)]

    def offset(rva):
        return next(start + rva - va for _, _, va, raw_size, start in sections if 0 <= rva - va < raw_size)

    return optional, u32, offset


def edition_imports(raw, swaps=SWAPS, stdcall=STDCALL):
    exe = bytearray(raw)
    optional, u32, offset = image_layout(exe)

    def name(start):
        return exe[start:exe.index(0, start)].decode("ascii")

    def replace(start, old, new):
        if len(new) > len(old):
            raise ValueError("Replacement import name is too long")
        exe[start:start + len(old)] = new.encode("ascii").ljust(len(old), b"\0")

    exports = []
    replaced = set()
    entry = offset(u32(optional + 104))
    while u32(entry + 12):
        lib_offset = offset(u32(entry + 12))
        library = name(lib_offset)
        if library in ("KERNEL32.dll", "SHELL32.dll"):
            replace(lib_offset, library, "RWBench.dll")
            lookup = offset(u32(entry) or u32(entry + 16))
            while u32(lookup):
                value = u32(lookup)
                if value == 0x800000A5 and library == "SHELL32.dll":
                    exports.append("    ShellOrdinal165 = SHELL32.#165 @165 NONAME")
                    lookup += 4
                    continue
                symbol_offset = offset(value) + 2
                symbol = name(symbol_offset)
                if symbol in swaps:
                    replace(symbol_offset, symbol, swaps[symbol])
                    replaced.add(symbol)
                else:
                    exports.append(f"    {symbol} = {library[:-4]}.{symbol}")
                lookup += 4
        entry += 20
    if replaced != swaps.keys():
        raise ValueError("Unexpected import list for the test executable")
    exports.extend(f"    {symbol} = {symbol}@{size}" for symbol, size in stdcall.items())
    return bytes(exe), "LIBRARY RWBench\nEXPORTS\n" + "\n".join(exports) + "\n"


def fix_bridge_forwarders(raw, recipe):
    """Remove the COFF prefix from DLL names in the adapter's export RVAs."""
    expected = set()
    for line in recipe.splitlines()[2:]:
        target = line.split(" = ", 1)[1].split()[0]
        if target.startswith(("KERNEL32.", "SHELL32.")):
            expected.add(target)

    dll = bytearray(raw)
    optional, u32, offset = image_layout(dll)
    start, length = struct.unpack_from("<II", dll, optional + 96)
    directory = offset(start)
    functions = offset(u32(directory + 28))
    found = set()
    for index in range(u32(directory + 20)):
        entry = functions + 4 * index
        rva = u32(entry)
        if not start <= rva < start + length:
            continue
        first = offset(rva)
        last = dll.index(0, first, offset(start + length - 1) + 1)
        forwarder = dll[first:last].decode("ascii")
        target = forwarder.removeprefix("_")
        if target not in expected or target in found:
            raise ValueError(f"Unexpected bridge forwarder: {forwarder}")
        if target != forwarder:
            struct.pack_into("<I", dll, entry, rva + 1)
        found.add(target)
    if found != expected:
        raise ValueError("Bridge export table does not contain all expected forwarders")
    return bytes(dll)


def install_bridge(payload):
    destination = GAME / "RWBench.dll"
    if destination.resolve() != destination:
        raise ValueError("The bridge destination is linked elsewhere")
    # NTFS keeps the staging directory's ACL when a file is renamed. Create
    # the replacement in the game directory so it inherits the game's ACL.
    with tempfile.NamedTemporaryFile(dir=GAME, prefix="RWBench-", suffix=".tmp", delete=False) as output:
        staged = Path(output.name)
    try:
        staged.write_bytes(payload)
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)


def main():
    sentinel = GAME / ".rwbench"
    if GAME.resolve() != GAME or not GAME.is_dir():
        raise ValueError("The local game copy is missing or linked")
    sentinel.mkdir(exist_ok=True)
    native = sentinel / "Hoshimemo_HD.original"
    engine = GAME / "Hoshimemo_HD.exe"
    raw = (native if native.is_file() else engine).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINNED_EXE:
        raise ValueError("This test supports only the pinned Hoshimemo HD executable")
    edited, exports = edition_imports(raw)
    recipe = sentinel / "bridged.def"
    recipe.write_text(exports, encoding="ascii")
    compiler = Path(sys.argv[1]).resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=sentinel, prefix="bridge-") as folder:
        output = Path(folder) / "RWBench.dll"
        subprocess.run([str(compiler), "cc", "-target", "x86-windows-gnu", "-O2", "-shared",
                        "-o", str(output), str(LAB / "bridge.c"), str(recipe)], check=True)
        install_bridge(fix_bridge_forwarders(output.read_bytes(), exports))
    script_for_lab()
    if not native.exists():
        native.write_bytes(raw)
    engine.write_bytes(edited)


if __name__ == "__main__":
    main()
