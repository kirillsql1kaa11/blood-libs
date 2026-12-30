"""Build/QA the actual GDI renderer; no UI windows are opened.

Native: python blood-gdi/qa/check_gdi.py
Cross:  python blood-gdi/qa/check_gdi.py --cc /path/to/x86_64-w64-mingw32-clang
On Linux native verifies explicit Unsupported and independent PNG decoding.
Windows additionally exercises real GDI, all primitive types and pixel checks.
"""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess as sp
import tempfile
import zlib


def verify_png(path, windows):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, stream, chunks = 8, bytearray(), []
    while pos < len(data):
        size = struct.unpack_from(">I", data, pos)[0]
        tag = data[pos+4:pos+8]
        payload = data[pos+8:pos+8+size]
        assert zlib.crc32(tag+payload) == struct.unpack_from(">I", data, pos+8+size)[0]
        chunks.append(tag)
        if tag == b"IHDR":
            assert size == 13
            w, h, depth, typ, c, f, interlace = struct.unpack(">IIBBBBB", payload)
            assert (w, h) == ((80, 64) if windows else (2, 1))
            assert (depth, typ, c, f, interlace) == (8, 6, 0, 0, 0)
        elif tag == b"IDAT":
            stream.extend(payload)
        pos += 12+size
    assert chunks == [b"IHDR", b"IDAT", b"IEND"]
    raw = zlib.decompress(stream)
    assert len(raw) == h*(1+4*w) and all(raw[y*(1+4*w)] == 0 for y in range(h))
    if windows:
        at = 10*(1+4*w)+1+10*4
        assert raw[at:at+4] == bytes((202,15,30,255))
        assert all(raw[y*(1+4*w)+4+4*x] == 255 for y in range(h) for x in range(w))
    else:
        assert raw == bytes((0,202,15,30,255,20,45,210,210))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", help="LLVM-MinGW clang to cross-link/run Windows probe")
    parser.add_argument("--output", type=Path, help="copy the built executable here")
    args = parser.parse_args()
    pkg = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="blood-gdi-") as directory:
        root = Path(directory)
        probe = root / "probe"
        probe.mkdir()
        sp.run(["git", "init", "-q", str(root)], check=True)
        shutil.copytree(pkg, root / "gdi", ignore=shutil.ignore_patterns("qa", "package.lock", "__pycache__"))
        shutil.copyfile(pkg / "qa" / "probe.blood.in", probe / "main.blood")
        (root / "workspace.blood").write_text('Workspace { members:["gdi","probe"] }\n')
        (probe / "package.blood").write_text('Package { name:"gdiprobe",entry:"gdiprobe.main",caps:[.Fs],deps:[Dep { name:"gdi",allow_ffi:true }] }\n')
        sp.run(["blood", "pkg", "lock", "--offline"], cwd=root, check=True)
        windows = bool(args.cc) or os.name == "nt"
        binary = root / ("probe.exe" if windows else "probe-bin")
        cmd = ["blood", "build", "--frozen", "gdiprobe.main"]
        if windows:
            ir = root / "ir"
            cmd += ["--emit", "ir", "-o", str(ir)]
            if os.name != "nt":
                cmd += ["--target", "x86_64-pc-windows-msvc"]
            sp.run(cmd, cwd=root, check=True)
            modules = sorted(ir.glob("*.ll"))
            assert modules, "no Blood IR shards"
            cc = args.cc or "clang"
            sp.run([cc, "-Wno-override-module", *map(str, modules), str(root/"gdi"/"host"/"gdi.c"),
                    "-lgdi32", "-lsynchronization", "-lbcrypt", "-lws2_32",
                    "-lshell32", "-ladvapi32", "-o", str(binary)], check=True)
            if args.output:
                with args.output.open("xb") as out:
                    out.write(binary.read_bytes())
            if os.name != "nt":
                print("PASS: real Blood + native GDI Windows x64 linked; native Windows render not executed")
                return
        else:
            sp.run(cmd + ["-o", str(binary)], cwd=root, check=True)
        sp.run([str(binary)], cwd=root, check=True, timeout=90)
        verify_png(root/"drawing.png", windows)
        print("PASS: " + ("actual GDI render, pixel colors, repeated cleanup, text, PNG" if windows else "unsupported Linux backend, pure PNG decoded independently"))


if __name__ == "__main__":
    main()
