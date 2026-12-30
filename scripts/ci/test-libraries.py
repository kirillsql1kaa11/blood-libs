import argparse
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = ("blood-docx", "blood-xlsx", "blood-tray", "blood-clipboard", "blood-gamepad", "blood-updater")


def run(cwd, *args):
    print(f"[{cwd.name}] blood {' '.join(args)}", flush=True)
    subprocess.run(["blood", *args], cwd=cwd, check=True)


def locked_sources(path):
    text = path.read_text(encoding="utf-8")
    return {match[0]: (match[1], match[2]) for match in re.findall(
        r'LockedDep\s*\{\s*name:\s*"([^"\n]+)".*?commit:\s*"([a-f0-9]{40})".*?hash:\s*"(blake3:[a-f0-9]{64})"', text, re.S)}


def main():
    parser = argparse.ArgumentParser(description="Check standalone Blood library sources without the UI linker.")
    parser.add_argument("packages", nargs="*")
    args = parser.parse_args()
    selected = args.packages or PACKAGES
    if any(name not in PACKAGES for name in selected):
        parser.error("unknown library")
    reviewed = locked_sources(ROOT / "package.lock")
    with tempfile.TemporaryDirectory(prefix="blood-libraries-tests-") as temp:
        for name in selected:
            source = ROOT / name
            dest = Path(temp) / name
            shutil.copytree(source, dest, ignore=shutil.ignore_patterns("out", "package.lock", ".blood", "__pycache__", ".git"))
            subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
            run(dest, "pkg", "lock")
            run(dest, "pkg", "fetch")
            run(dest, "pkg", "fetch", "--frozen")
            for name, identity in locked_sources(dest / "package.lock").items():
                if reviewed.get(name) != identity:
                    raise RuntimeError(f"Dependency {name} differs from the reviewed workspace lock")
            run(dest, "check", "--frozen")
            run(dest, "test", "--frozen", "--engine", "native")
    print(f"{len(selected)} standalone package test suites passed.", flush=True)


if __name__ == "__main__":
    os.environ.setdefault("BLOOD_NO_VERDICT_CACHE", "1")
    main()
