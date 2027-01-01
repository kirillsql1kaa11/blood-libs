import argparse
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
WIN_C_TESTS = {
    "blood-sysinfo": ("unknown readings", "typed snapshot", "CPU usage", "load counters", "nonfinite or invalid"),
    "blood-display": ("hardware modes", "edge ownership", "malformed snapshots", "observe logical", "restore at different DPI"),
    "blood-capture": ("copies caller", "rejects zero dimensions", "PNG header"),
    "blood-ipc": (),
    "blood-gdi": (),
    "blood-shortcut": (),
}
PACKAGES = ("blood-notify", "blood-docx", "blood-xlsx", "blood-tray", "blood-clipboard", "blood-gamepad", "blood-updater", "blood-sysinfo", "blood-shortcut", "blood-capture", "blood-ipc", "blood-display", "blood-gdi", "blood-geoip")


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
            if os.name == "nt" and name in WIN_C_TESTS:
                selected_filters = [part for key in WIN_C_TESTS[name] for part in ("-k", key)]
                run(dest, "test", "--frozen", "--engine", "vm", *selected_filters)
                print(f"[{name}] pure Windows VM checks passed; explicit native probe below (Blood C driver limitation).", flush=True)
            else:
                run(dest, "test", "--frozen", "--engine", "native")
    print(f"{len(selected)} standalone package checks passed.", flush=True)
    if not args.packages:
        subprocess.run([sys.executable, str(ROOT / "scripts/ci/check-new-examples.py")], cwd=ROOT, check=True)
        subprocess.run([sys.executable, str(ROOT / "blood-ipc/qa/check_transport.py")], cwd=ROOT, check=True)
        subprocess.run([sys.executable, str(ROOT / "blood-gdi/qa/check_gdi.py")], cwd=ROOT, check=True)
        subprocess.run([sys.executable, str(ROOT / "blood-geoip/qa/interop.py")], cwd=ROOT, check=True)
        if os.name == "nt":
            subprocess.run(["pwsh", "-NoProfile", "-File", str(ROOT / "mini-apps" / "build.ps1"), "-Test"], cwd=ROOT, check=True)
            subprocess.run([sys.executable, str(ROOT / "blood-display/qa/check_windows.py")], cwd=ROOT, check=True)
            subprocess.run([sys.executable, str(ROOT / "blood-shortcut/qa/interop.py")], cwd=ROOT, check=True)
            subprocess.run([sys.executable, str(ROOT / "blood-capture/qa/check_windows.py")], cwd=ROOT, check=True)
        else:
            with tempfile.TemporaryDirectory(prefix="blood-mini-apps-") as temp:
                exe = Path(temp) / "ReportKit"
                run(ROOT, "build", "reportkit.main", "--frozen", "-o", str(exe))
                subprocess.run([sys.executable, str(ROOT / "mini-apps/test_apps.py"), "--report-kit", str(exe)], cwd=ROOT, check=True)
                run(ROOT, "test", "--frozen", "-k", "inputlab.", "--engine", "native")
                subprocess.run([sys.executable, str(ROOT / "blood-ui/host/test_linux_appearance.py")], cwd=ROOT, check=True)
                subprocess.run([sys.executable, str(ROOT / "blood-sysinfo/qa/test_linux.py")], cwd=ROOT, check=True)
            available = (shutil.which("gdbus") and shutil.which("dbus-run-session") and
                         subprocess.run(["/usr/bin/python3", "-c", "import gi"], capture_output=True).returncode == 0)
            if available:
                subprocess.run([sys.executable, str(ROOT / "blood-notify/qa/linux_bus.py")], cwd=ROOT, check=True)
            else:
                print("Private D-Bus fixture skipped: gdbus, dbus-run-session and system PyGObject are required.", flush=True)


if __name__ == "__main__":
    os.environ.setdefault("BLOOD_NO_VERDICT_CACHE", "1")
    main()
