"""Compile a separate public-API consumer and independently decode its 16x16 icon image."""
import argparse
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", help="Cross-link Windows x64 only, do not claim a runtime test.")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="blood-tray-external-") as tmp:
        cwd = Path(tmp)
        subprocess.run(["git", "init", "-q", tmp], check=True)
        for directory in ("tray", "consumer"):
            (cwd / directory).mkdir()
        for source in ROOT.glob("*.blood"):
            shutil.copyfile(source, cwd / "tray" / source.name)
        (cwd / "workspace.blood").write_text('Workspace { members:["tray","consumer"] }')
        (cwd / "consumer/package.blood").write_text('Package {name:"fixture",entry:"fixture.main",caps:[.Fs],deps:[Dep { name:"tray",allow_ffi:true }]}')
        shutil.copyfile(ROOT / "qa/frame.blood.in", cwd / "consumer/main.blood")
        subprocess.run(["blood", "pkg", "lock"], cwd=cwd, check=True)
        exe = cwd / ("frame.exe" if args.cc or os.name=="nt" else "frame")
        if args.cc or os.name=="nt":
            ir = cwd / "ir"
            cmd = ["blood","build","fixture.main","--frozen","--emit","ir","-o",str(ir)]
            if os.name!="nt":
                cmd += ["--target","x86_64-pc-windows-msvc"]
            subprocess.run(cmd,cwd=cwd,check=True)
            modules=sorted(ir.glob("*.ll"))
            assert modules, "missing Blood IR"
            subprocess.run([args.cc or "clang","-Wno-override-module",*map(str,modules),"-luser32",
                            "-lshell32","-lkernel32","-lsynchronization","-lbcrypt",
                            "-lws2_32","-ladvapi32","-o",str(exe)],cwd=cwd,check=True)
            assert exe.read_bytes()[:2]==b"MZ"
            if os.name!="nt":
                print("Cross-linked public tray client (no Windows execution).")
                return
        else:
            subprocess.run(["blood","build","fixture.main","--frozen","-o",str(exe)],cwd=cwd,check=True)
        subprocess.run([str(exe)],cwd=cwd,check=True)
        data = (cwd / "frame.dib").read_bytes()
        assert len(data)==1128 and struct.unpack_from("<IiiHH",data)==(40,16,32,1,32)
        # Reconstruct the icon directory and let a separate reader validate the raster.
        from PIL import Image
        header=struct.pack("<HHHBBBBHHII",0,1,1,16,16,0,0,1,32,len(data),22)
        im=Image.open(io.BytesIO(header+data)).convert("RGBA")
        assert im.size==(16,16) and im.getpixel((0,0))[3]==0 and im.getpixel((3,3))==(37,42,54,255)
        glyphs=[["".join("#" if im.getpixel((x+xx,y))[0]==255 else "." for xx in range(3)) for y in range(5,10)] for x in (4,9)]
        assert glyphs==[["#.#","#.#","###","..#","..#"],["###","..#","###","#..","###"]], glyphs
        print("Public package compiled and emitted a valid icon: Pillow independently read both '42' glyphs, orientation, color and alpha.")

if __name__=="__main__":
    main()
