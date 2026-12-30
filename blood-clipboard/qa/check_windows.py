from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
windows = sys.platform == "win32"
with tempfile.TemporaryDirectory(prefix="blood-clipboard-win-") as directory:
    work = Path(directory)
    project = work / "project"
    source = project / "clipboard"
    consumer = project / "probe"
    source.mkdir(parents=True)
    consumer.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    for name in ("package.blood", "windows.blood", "formats.blood"):
        shutil.copy2(root / name, source / name)
    shutil.copy2(root / "qa" / "windows_probe.blood.in", consumer / "main.blood")
    (project / "workspace.blood").write_text('Workspace { members:["clipboard","probe"] }', encoding="utf-8")
    (consumer / "package.blood").write_text(
        'Package { name:"probe",entry:"probe.main",deps:[Dep { name:"clipboard",allow_ffi:true }],'
        'ffi:Ffi { symbols:["CreateWindowExA","DestroyWindow"],windows:Link { libs:["user32"] } } }', encoding="utf-8")
    env = {**os.environ, "BLOOD_CACHE_DIR": str(work / "cache")}
    subprocess.run(["blood", "pkg", "lock"], cwd=project, env=env, check=True)
    ir = work / "ir"
    command = ["blood", "build", "probe.main", "--frozen", "--emit", "ir", "-o", str(ir)]
    if not windows:
        command += ["--target", "x86_64-pc-windows-msvc"]
    subprocess.run(command, cwd=project, env=env, check=True)
    modules = sorted(ir.glob("*.ll"))
    if not modules:
        raise SystemExit("No Windows IR shards.")
    if windows:
        exe = work / "clipboard-check.exe"
        subprocess.run(["clang", "-Wno-override-module", *map(str, modules), "-luser32", "-lkernel32",
                        "-lsynchronization", "-lbcrypt", "-lws2_32", "-lshell32", "-ladvapi32",
                        "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)
        print("Linked Windows x64 probe and ran the no-clipboard branch.")
    else:
        for i, module in enumerate(modules):
            subprocess.run(["clang", "--target=x86_64-pc-windows-msvc", "-Wno-override-module",
                            "-c", str(module), "-o", str(work / f"{i}.obj")], check=True)
        print(f"Compiled {len(modules)} Windows x64 COFF shards; no Windows desktop was accessed.")
