import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import NamedTuple, Optional

URL = "https://github.com/kirillsql1kaa11/blood-libs.git"
BLOOD_VERSION = "0.0.25"
BLOOD_REPO = "https://github.com/anomalyco/blood.git"
BLOOD_COMMIT = "427981f4d5a53da52eaa1f70b75170bd23c2de46"
CALLBACK = "blood_ui_live_relayout_cb"
PACKAGES = {
    "docx": ("blood-docx", "Rich Word documents, templates and Markdown"),
    "notify": ("blood-notify", "Desktop notifications (FFI; Process in new releases)"),
    "bui": ("blood-ui", "Desktop UI components (FFI; also installs official ui)"),
    "xlsx": ("blood-xlsx", "Create and edit Excel workbooks"),
    "tray": ("blood-tray", "Windows tray icons and menus (FFI)"),
    "clipboard": ("blood-clipboard", "Windows clipboard text, file paths and bitmaps (FFI)"),
    "gamepad": ("blood-gamepad", "Xbox controller input via XInput (FFI)"),
    "updater": ("blood-updater", "Verified GitHub Releases updates (FFI, Fs, Process)"),
    "sysinfo": ("blood-sysinfo", "System metrics: CPU, memory, volumes and battery (FFI)"),
    "shortcut": ("blood-shortcut", "Windows shortcuts and portable LNK codec (FFI, Fs)"),
    "capture": ("blood-capture", "User-confirmed own-window capture and PNG (FFI)"),
    "ipc": ("blood-ipc", "Same-user local named pipes and Unix sockets (FFI)"),
    "display": ("blood-display", "Read-only Windows monitor information (FFI)"),
    "gdi": ("blood-gdi", "Windows offscreen GDI and PNG (FFI)"),
    "geoip": ("blood-geoip", "Offline MMDB geographic lookup (no capabilities)"),
}
FILES = ("package.blood", "package.lock")
FFI_PACKAGES = {"notify", "bui", "tray", "clipboard", "gamepad", "updater", "sysinfo", "shortcut", "capture", "ipc", "display", "gdi"}
PACKAGE_CAPS = {"updater": ("Fs", "Process"), "notify": ("Process",), "shortcut": ("Fs",)}


class Release(NamedTuple):
    version: str
    tag: str
    commit: str


COMMON_RELEASE = Release("0.1.0", "v0.1.0", "7bc1ea39987a12aef37782d932227e7e9d1d7f34")
RELEASES = {
    "docx": (COMMON_RELEASE, Release("0.2.0", "blood-docx-v0.2.0", "5b97ff84fe26d6a6238b0567805c2c2d7bb56593"), Release("0.3.0", "blood-docx-v0.3.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.4.0", "blood-docx-v0.4.0", "d8fda8a93df65edf98c614ed256055cf80fd10f6"), Release("0.5.0", "blood-docx-v0.5.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "notify": (COMMON_RELEASE, Release("0.2.0", "blood-notify-v0.2.0", "6bdbb59d39cbdb483268d1ab0db795eb6c01b93a"), Release("0.3.0", "blood-notify-v0.3.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "bui": (COMMON_RELEASE, Release("0.2.0", "blood-ui-v0.2.0", "866803f024ba3e89658de3b15fd9d285aa167860"), Release("0.3.0", "blood-ui-v0.3.0", "6bdbb59d39cbdb483268d1ab0db795eb6c01b93a"), Release("0.4.0", "blood-ui-v0.4.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.5.0", "blood-ui-v0.5.0", "d8fda8a93df65edf98c614ed256055cf80fd10f6"), Release("0.6.0", "blood-ui-v0.6.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "xlsx": (Release("0.1.0", "blood-xlsx-v0.1.0", "5b97ff84fe26d6a6238b0567805c2c2d7bb56593"), Release("0.2.0", "blood-xlsx-v0.2.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.3.0", "blood-xlsx-v0.3.0", "d8fda8a93df65edf98c614ed256055cf80fd10f6"), Release("0.4.0", "blood-xlsx-v0.4.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "tray": (Release("0.1.0", "blood-tray-v0.1.0", "5b97ff84fe26d6a6238b0567805c2c2d7bb56593"), Release("0.2.0", "blood-tray-v0.2.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "clipboard": (Release("0.1.0", "blood-clipboard-v0.1.0", "5b97ff84fe26d6a6238b0567805c2c2d7bb56593"),),
    "gamepad": (Release("0.1.0", "blood-gamepad-v0.1.0", "5b97ff84fe26d6a6238b0567805c2c2d7bb56593"), Release("0.2.0", "blood-gamepad-v0.2.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "updater": (Release("0.1.0", "blood-updater-v0.1.0", "5b97ff84fe26d6a6238b0567805c2c2d7bb56593"), Release("0.2.0", "blood-updater-v0.2.0", "d8fda8a93df65edf98c614ed256055cf80fd10f6")),
    "sysinfo": (Release("0.1.0", "blood-sysinfo-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.2.0", "blood-sysinfo-v0.2.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "shortcut": (Release("0.1.0", "blood-shortcut-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"),),
    "capture": (Release("0.1.0", "blood-capture-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.2.0", "blood-capture-v0.2.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "ipc": (Release("0.1.0", "blood-ipc-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.2.0", "blood-ipc-v0.2.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "display": (Release("0.1.0", "blood-display-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"), Release("0.2.0", "blood-display-v0.2.0", "cc7b796c7ca245dd50ea7b437e8d43f95f9aa899")),
    "gdi": (Release("0.1.0", "blood-gdi-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"),),
    "geoip": (Release("0.1.0", "blood-geoip-v0.1.0", "8c2db659c0ab22c1704506d35a6df142d7e70d1e"),),
}


class Target(NamedTuple):
    key: str
    args: list
    release: Optional[Release]


class InstallError(Exception):
    pass


def package_release(key, version="latest"):
    releases = RELEASES[key]
    if version == "latest":
        return releases[-1]
    exact = [release for release in releases if version == release.tag]
    matches = exact or [
        release for release in releases
        if version in (release.version, "v" + release.version)
    ]
    if len(matches) != 1:
        available = ", ".join(release.tag for release in releases)
        raise InstallError(f"Unknown or ambiguous release {version!r} for {PACKAGES[key][0]}. Available: {available}.")
    return matches[0]


def release_caps(key, release):
    if key == "notify" and release == COMMON_RELEASE:
        return ()
    return PACKAGE_CAPS.get(key, ())


def plan(names, version="latest"):
    aliases = {key: key for key in PACKAGES}
    aliases.update({value[0]: key for key, value in PACKAGES.items()})
    if "all" in names and names != ["all"]:
        raise InstallError("Use 'all' on its own or list individual packages.")
    selected = list(PACKAGES) if names == ["all"] else []
    if names == ["all"] and version == COMMON_RELEASE.tag:
        selected = [key for key in selected if COMMON_RELEASE in RELEASES[key]]
    for name in ([] if names == ["all"] else names):
        if name not in aliases:
            raise InstallError(f"Unknown package {name!r}; use 'list' to see package names.")
        if aliases[name] not in selected:
            selected.append(aliases[name])
    result = []
    for key in selected:
        release = package_release(key, version)
        if key == "bui":
            result.append(Target("ui", ["ui", "--allow-ffi", f"--allow-callback={CALLBACK}"], None))
        args = [URL, f"--tag={release.tag}", f"--name={key}", f"--path={PACKAGES[key][0]}"]
        if key in FFI_PACKAGES:
            args.append("--allow-ffi")
        if caps := release_caps(key, release):
            args.append("--caps=" + ",".join(caps))
        result.append(Target(key, args, release))
    return result


def contents(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise InstallError(f"Refusing a non-regular file: {path}")
    return path.read_bytes()


def write_file(path, data, mode=None):
    if data is None:
        path.unlink()
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(data)
        if mode is not None:
            temp.chmod(stat.S_IMODE(mode))
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def publish(project, original, result):
    if any(contents(project / k) != original[k] for k in FILES):
        raise InstallError("Project changed during resolution. No installation was applied.")
    written = []
    try:
        for name in FILES:
            if original[name] == result[name]:
                continue
            path = project / name
            if contents(path) != original[name]:
                raise InstallError(f"{name} changed during installation.")
            mode = path.stat().st_mode if original[name] is not None else None
            write_file(path, result[name], mode)
            written.append((path, mode))
    except BaseException:
        for path, mode in reversed(written):
            if contents(path) == result[path.name]:
                write_file(path, original[path.name], mode)
        raise
    return bool(written)


def run(binary, cwd, args):
    proc = subprocess.run(
        [binary, *args], cwd=cwd, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        encoding="utf-8", errors="replace", check=False,
    )
    if proc.returncode:
        message = proc.stderr.strip() or proc.stdout.strip() or f"exit code {proc.returncode}"
        raise InstallError(f"blood {' '.join(args)}:\n{message}")
    return proc.stdout.strip()


def verify_release(binary, stage, target):
    key, _, release = target
    info = json.loads(run(binary, stage, ["pkg", "info", key, "--json"]))
    src = info.get("source", {})
    if key == "ui":
        valid = (src.get("kind") == "git" and src.get("tag") == f"v{BLOOD_VERSION}"
                 and src.get("url") == BLOOD_REPO and src.get("commit") == BLOOD_COMMIT
                 and src.get("path") == "pkg/ui" and info.get("allow_ffi") is True
                 and info.get("allow_callbacks") == [CALLBACK])
    else:
        valid = (src.get("kind") == "git" and src.get("url") == URL and src.get("tag") == release.tag
                 and src.get("commit") == release.commit and src.get("path") == PACKAGES[key][0]
                 and info.get("allow_ffi") is (key in FFI_PACKAGES)
                 and sorted(info.get("caps", [])) == sorted(release_caps(key, release))
                 and info.get("version") == release.version)
    if not valid or info.get("name") != key or not info.get("cached"):
        raise InstallError(f"Resolved {key!r} does not match the reviewed release or is not cached.")


@contextlib.contextmanager
def installation_guard(project):
    marker = project / ".blood-libs-install.lock"
    try:
        f = marker.open("x", encoding="ascii")
    except FileExistsError as e:
        raise InstallError(f"Another installation is active. If it was interrupted, remove {marker}.") from e
    try:
        with f:
            f.write(str(os.getpid()))
        yield
    finally:
        marker.unlink()


def install(args):
    targets = plan(args.packages, args.version)
    project = args.project.expanduser().resolve(strict=True)
    if not project.is_dir() or contents(project / FILES[0]) is None:
        raise InstallError("Choose an existing project directory containing package.blood.")
    if any(os.path.lexists(p / "workspace.blood") for p in (project, *project.parents)):
        raise InstallError("Workspace detected. This installer only changes standalone projects.")
    contents(project / FILES[1])
    extras = ["--offline"] if args.offline else []
    if args.dry_run:
        print("Command preview only; no files, network or cache accessed by Blood.")
        for target in targets:
            print("blood pkg add", *target.args, *extras)
        print("blood pkg fetch --frozen", *extras)
        return
    location = shutil.which(args.blood)
    if not location:
        raise InstallError(f"Cannot find {args.blood!r}. Install Blood {BLOOD_VERSION} or use --blood PATH.")
    binary = str(Path(location).resolve(strict=True))
    with installation_guard(project), tempfile.TemporaryDirectory(prefix=".blood-libs-stage-", dir=project) as tmp:
        stage = Path(tmp)
        original = {name: contents(project / name) for name in FILES}
        for name, data in original.items():
            if data is not None:
                (stage / name).write_bytes(data)
        actual = run(binary, stage, ["--version"])
        if not re.match(r"^blood " + re.escape(BLOOD_VERSION) + r"(?:\s|$)", actual):
            raise InstallError(f"Expected Blood {BLOOD_VERSION}; found {actual!r}.")
        for key, spec, _ in targets:
            print(f"Resolving {key}...", flush=True)
            out = run(binary, stage, ["pkg", "add", *spec, *extras, "--format=compact", "--no-color"])
            lines = out.splitlines()
            permitted = (f"pkg: added {key}", f"pkg: reconciled lockfile for {key}", "pkg: add: unchanged")
            if not lines or lines[0] not in permitted:
                raise InstallError(f"Refusing to replace an existing dependency named {key!r} or an unknown resolver result.\n{out}")
            if any(line.startswith(("  ~ ", "  - ")) for line in lines[1:]):
                raise InstallError(f"Refusing to change an existing dependency pin.\n{out}")
        run(binary, stage, ["pkg", "fetch", "--frozen", *extras, "--format=compact"])
        for target in targets:
            verify_release(binary, stage, target)
        result = {name: (stage / name).read_bytes() for name in FILES}
        changed = publish(project, original, result)
    summary = ", ".join(f"{target.key} ({target.release.tag})" for target in targets if target.release)
    print(f"{'Installed' if changed else 'Already installed'}: {summary}.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Install published Blood Libs packages into a standalone project.")
    cmds = parser.add_subparsers(dest="cmd", required=True)
    cmds.add_parser("list", help="show the reviewed package catalog")
    sub = cmds.add_parser("install", help="add packages to an existing standalone package.blood")
    sub.add_argument("packages", nargs="+", help="full package names, namespaces, or all")
    sub.add_argument("--project", type=Path, default=Path.cwd(), help="standalone project directory (default: current directory)")
    sub.add_argument("--version", default="latest", help="reviewed version or tag for every selected package (default: latest per package)")
    sub.add_argument("--dry-run", action="store_true", help="print the exact plan without running Blood")
    sub.add_argument("--offline", action="store_true", help="use Blood's previously populated package cache")
    sub.add_argument("--blood", default="blood", help="Blood executable (default: blood on PATH)")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "list":
            for key, (name, description) in PACKAGES.items():
                latest = package_release(key)
                older = [release.tag for release in RELEASES[key] if release != latest]
                available = f"; older: {', '.join(older)}" if older else ""
                print(f"{name:14} {key:8} {latest.tag:20} {description}{available}")
        else:
            install(args)
    except (OSError, InstallError, ValueError) as e:
        print(f"blood-libs: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("blood-libs: interrupted.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
