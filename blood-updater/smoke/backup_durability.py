"""Linux-only synthetic crash-order smoke; no network or real application files.

Run with Blood 0.0.25, its populated locked package cache, C compiler and git:
    python blood-updater/smoke/backup_durability.py

Builds a disposable Blood consumer of the public signed updater API. Only that
child receives a test LD_PRELOAD library, used to observe libc file sync/rename
and inject EIO before replacement or rollback. The fixture never launches
the staged asset, contacts GitHub, touches another process, or updates real files.
"""
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

OLD = b"old app"
NEW = b"verified replacement binary fixture"


def run_fixture(exe, observer, folder, flag=None, existing=False, expected=0):
    folder.mkdir(mode=0o700)
    target = folder / "App.exe"
    backup = folder / "App.exe.blood-prev"
    target.write_bytes(OLD)
    target.chmod(0o755)
    if existing:
        backup.write_bytes(OLD)
        initial_inode = backup.stat().st_ino
    env = {**os.environ, "LD_PRELOAD": str(observer)}
    for key in ("UPD_AUDIT_FAIL_BACKUP", "UPD_AUDIT_FAIL_PARENT",
                "UPD_AUDIT_FAIL_AFTER_BACKUP_PARENT", "UPD_AUDIT_FAIL_ROLLBACK"):
        env.pop(key, None)
    if flag:
        env[flag] = "1"
    result = sp.run([str(exe), str(target)], env=env, cwd=folder, capture_output=True, text=True, timeout=30)
    log = result.stderr.splitlines()
    renames = [i for i, line in enumerate(log)
               if line.startswith("rename") and line.endswith(", " + str(target) + ")")]
    assert result.returncode == expected, (flag, existing, result.returncode, result.stderr)
    if expected == 0:
        assert len(renames) == 2 and target.read_bytes() == OLD
        # Both update and rollback must sync the checked backup followed by the
        # parent dir and temp binary BEFORE renaming the installed file.
        start = 0
        for end in renames:
            between = log[start:end]
            backup_sync = next(i for i, line in enumerate(between)
                               if line.startswith(("fsync(", "fdatasync(")) and ".blood-prev" in line)
            parent_sync = next(i for i, line in enumerate(between)
                               if i > backup_sync and line == f"fsync({folder})")
            assert any(i > parent_sync and ".App.exe.blood-tmp-" in line and line.startswith(("fsync(", "fdatasync("))
                       for i, line in enumerate(between)), result.stderr
            start = end + 1
        assert target.stat().st_mode & 0o777 == 0o755
    elif expected == 7:
        assert not renames and target.read_bytes() == OLD, result.stderr
    else:
        assert expected == 9 and len(renames) == 1 and target.read_bytes() == NEW, result.stderr
    if existing:
        assert initial_inode == backup.stat().st_ino and backup.read_bytes() == OLD
    if flag:
        assert "injected EIO" in result.stderr, result.stderr
    print(f"PASS: {flag or 'normal'} (existing_backup={existing}), target renames={len(renames)}")


def main():
    if not sys.platform.startswith("linux"):
        print("SKIP: Linux-only libc fault injection")
        return
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="blood-updater-durability-") as name:
        work = Path(name).resolve()
        sp.run(["git", "init", "-q"], cwd=work, check=True)
        shutil.copytree(here.parent, work / "updater",
                        ignore=shutil.ignore_patterns("smoke", "__pycache__", "package.lock"))
        (work / "probe").mkdir()
        (work / "workspace.blood").write_text('Workspace { members:["updater","probe"] }\n')
        (work / "probe" / "package.blood").write_text(
            'Package { name:"auditprobe",entry:"auditprobe.main",caps:[.Fs,.Env,.Process],'
            'deps:[Dep { name:"updater",caps:[.Fs,.Process],allow_ffi:true }] }\n')
        shutil.copyfile(here / "backup_durability.blood.example", work / "probe" / "main.blood")
        observer = work / "observe.so"
        sp.run(["cc", "-shared", "-fPIC", str(here / "backup_durability.c"), "-o", str(observer), "-ldl"], check=True)
        exe = work / "probe-bin"
        sp.run(["blood", "pkg", "lock", "--offline"], cwd=work, check=True)
        sp.run(["blood", "build", "--frozen", "auditprobe.main", "-o", str(exe)], cwd=work, check=True)
        cases = [
            (None, False, 0), (None, True, 0),
            ("UPD_AUDIT_FAIL_BACKUP", False, 7),
            ("UPD_AUDIT_FAIL_AFTER_BACKUP_PARENT", False, 7),
            ("UPD_AUDIT_FAIL_BACKUP", True, 7),
            ("UPD_AUDIT_FAIL_ROLLBACK", False, 9),
        ]
        for i, (flag, existing, expected) in enumerate(cases):
            run_fixture(exe, observer, work / f"case-{i}", flag, existing, expected)
    print("PASS: actual stable flush ordering, explicit EIO preserves installed bytes, verified old backup is not clobbered")


if __name__ == "__main__":
    main()
