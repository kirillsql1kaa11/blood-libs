from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

if not sys.platform.startswith("linux"):
    raise SystemExit("The fixture uses the Linux native linker and never touches an OS clipboard.")

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="blood-clipboard-qa-") as directory:
    work = Path(directory)
    source = work / "clipboard"
    source.mkdir()
    subprocess.run(["git", "init", "-q", str(source)], check=True)
    for name in ("windows.blood", "formats.blood"):
        shutil.copy2(root / name, source / name)
    shutil.copy2(root / "qa" / "mock_win32.c", source)
    shutil.copy2(root / "qa" / "probe.blood.in", source / "probe.blood")
    manifest = (root / "package.blood").read_text(encoding="utf-8")
    manifest = manifest.replace('symbols:[', 'symbols:["clip_fixture_mode","clip_fixture_state",')
    manifest = manifest.replace('windows:Link', 'linux:Link { c_sources:["mock_win32.c"] }, windows:Link')
    (source / "package.blood").write_text(manifest, encoding="utf-8")
    env = {**os.environ, "BLOOD_CACHE_DIR": str(work / "cache")}
    exe = work / "clipboard-fixture"
    subprocess.run(["blood", "build", "clipboard.main", "-o", str(exe)], cwd=source, env=env, check=True)
    subprocess.run([str(exe)], cwd=source, env=env, check=True)
    print("Clipboard mock Win32: text, files, image, ownership, cleanup and busy/rejected writes passed.")
