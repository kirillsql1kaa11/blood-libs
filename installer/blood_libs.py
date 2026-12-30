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

URL = "https://github.com/kirillsql1kaa11/blood-libs.git"
TAG = "v0.1.0"
RELEASE_COMMIT = "7bc1ea39987a12aef37782d932227e7e9d1d7f34"
BLOOD_VERSION = "0.0.25"
BLOOD_REPO = "https://github.com/anomalyco/blood.git"
BLOOD_COMMIT = "427981f4d5a53da52eaa1f70b75170bd23c2de46"
CALLBACK = "blood_ui_live_relayout_cb"
PACKAGES = {
    "docx": ("blood-docx", "Create and edit DOCX documents"),
    "notify": ("blood-notify", "Windows notification area (FFI)"),
    "bui": ("blood-ui", "Desktop UI components (FFI; also installs official ui)"),
}
FILES = ("package.blood", "package.lock")


class InstallError(Exception):
    pass


def plan(names, version):
    if version not in (TAG, TAG[1:]):
        raise InstallError(f"Unknown release {version!r}. Available: {TAG}.")
    aliases = {key: key for key in PACKAGES}
    aliases.update({value[0]: key for key, value in PACKAGES.items()})
    if "all" in names and names != ["all"]:
        raise InstallError("Use 'all' on its own or list individual packages.")
    selected = list(PACKAGES) if names == ["all"] else []
    for name in ([] if names == ["all"] else names):
        if name not in aliases:
            raise InstallError(f"Unknown package {name!r}; use 'list' to see package names.")
        if aliases[name] not in selected:
            selected.append(aliases[name])
    result = []
    for key in selected:
        if key == "bui":
            result.append(("ui", ["ui", "--allow-ffi", f"--allow-callback={CALLBACK}"]))
        args = [URL, f"--tag={TAG}", f"--name={key}", f"--path={PACKAGES[key][0]}"]
        if key in ("notify", "bui"):
            args.append("--allow-ffi")
        result.append((key, args))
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


def verify_release(binary, stage, key):
    info = json.loads(run(binary, stage, ["pkg", "info", key, "--json"]))
    src = info.get("source", {})
    if key == "ui":
        valid = (src.get("kind") == "git" and src.get("tag") == f"v{BLOOD_VERSION}"
                 and src.get("url") == BLOOD_REPO and src.get("commit") == BLOOD_COMMIT
                 and src.get("path") == "pkg/ui" and info.get("allow_ffi") is True
                 and info.get("allow_callbacks") == [CALLBACK])
    else:
        valid = (src.get("url") == URL and src.get("tag") == TAG
                 and src.get("commit") == RELEASE_COMMIT and src.get("path") == PACKAGES[key][0]
                 and info.get("allow_ffi") is (key in ("notify", "bui"))
                 and info.get("version") == TAG[1:])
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
        for _, spec in targets:
            print("blood pkg add", *spec, *extras)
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
        for key, spec in targets:
            print(f"Resolving {key}...", flush=True)
            out = run(binary, stage, ["pkg", "add", *spec, *extras, "--format=compact", "--no-color"])
            lines = out.splitlines()
            permitted = (f"pkg: added {key}", f"pkg: reconciled lockfile for {key}", "pkg: add: unchanged")
            if not lines or lines[0] not in permitted:
                raise InstallError(f"Refusing to replace an existing dependency named {key!r} or an unknown resolver result.\n{out}")
            if any(line.startswith(("  ~ ", "  - ")) for line in lines[1:]):
                raise InstallError(f"Refusing to change an existing dependency pin.\n{out}")
        run(binary, stage, ["pkg", "fetch", "--frozen", *extras, "--format=compact"])
        for key, _ in targets:
            verify_release(binary, stage, key)
        result = {name: (stage / name).read_bytes() for name in FILES}
        changed = publish(project, original, result)
    print(f"{'Installed' if changed else 'Already installed'}: {', '.join(k for k, _ in targets)} ({TAG}).")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Install published Blood Libs packages into a standalone project.")
    cmds = parser.add_subparsers(dest="cmd", required=True)
    cmds.add_parser("list", help="show the reviewed package catalog")
    sub = cmds.add_parser("install", help="add packages to an existing standalone package.blood")
    sub.add_argument("packages", nargs="+", help="full package names, namespaces, or all")
    sub.add_argument("--project", type=Path, default=Path.cwd(), help="standalone project directory (default: current directory)")
    sub.add_argument("--version", default=TAG, help=f"reviewed release tag (default: {TAG})")
    sub.add_argument("--dry-run", action="store_true", help="print the exact plan without running Blood")
    sub.add_argument("--offline", action="store_true", help="use Blood's previously populated package cache")
    sub.add_argument("--blood", default="blood", help="Blood executable (default: blood on PATH)")
    args = parser.parse_args(argv)
    try:
        if args.cmd == "list":
            for key, (name, description) in PACKAGES.items():
                print(f"{name:14} {key:8} {TAG:8} {description}")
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
