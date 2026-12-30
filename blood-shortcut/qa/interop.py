"""Cross-check an actual .lnk with Windows Shell COM or file(1) on Unix.
Nothing follows or executes a target. Requires git and Blood on PATH.
--cc supports cross-linking Windows with LLVM-MinGW on Linux."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def same_file(actual, expected):
    return bool(actual) and (os.path.samefile(actual, expected) if os.name == "nt" else actual == expected)


def argv_from_windows(line):
    if os.name != "nt":
        assert line == '"report file" ""', line
        return ["report file", ""]
    api = ctypes.windll.shell32.CommandLineToArgvW
    api.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    api.restype = ctypes.POINTER(ctypes.c_wchar_p)
    n = ctypes.c_int()
    args = api("probe.exe " + line, ctypes.byref(n))
    if not args:
        raise ctypes.WinError()
    try:
        return [args[i] for i in range(1, n.value)]
    finally:
        release = ctypes.windll.kernel32.LocalFree
        release.argtypes = [ctypes.c_void_p]
        release.restype = ctypes.c_void_p
        release(args)


def metadata_check(actual, expected_target):
    target, description, arguments = actual
    assert same_file(target, expected_target), (target, expected_target)
    assert description == "Blood report", description
    assert argv_from_windows(arguments) == ["report file", ""], arguments


def inspect(exe, path, target):
    value = subprocess.check_output([str(exe), "inspect", str(path), target], text=True, encoding="utf-8").splitlines()
    print("Blood parsed:", value, flush=True)
    metadata_check(value, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", nargs="?")
    parser.add_argument("--cc", help="native or cross LLVM-MinGW clang")
    args = parser.parse_args()
    pkg = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="shortcut-smoke-") as directory:
        root = Path(directory).resolve()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        shutil.copytree(pkg, root / "shortcut", ignore=shutil.ignore_patterns("qa", "package.lock"))
        (root / "workspace.blood").write_text('Workspace { members:["shortcut","probe"] }\n')
        p = root / "probe"; p.mkdir()
        (p / "package.blood").write_text('Package { name:"shortcutprobe",entry:"shortcutprobe.main",caps:[.Fs,.Env,.Stdio],deps:[Dep { name:"shortcut",caps:[.Fs],allow_ffi:true }] }\n')
        shutil.copyfile(pkg / "qa" / "interop.blood.example", p / "main.blood")
        subprocess.run(["blood", "pkg", "lock", "--offline"], cwd=root, check=True)
        windows = bool(args.cc) or os.name == "nt"
        exe = root / ("probe.exe" if windows else "probe-bin")
        cmd = ["blood", "build", "--frozen", "shortcutprobe.main"]
        if windows:
            ir = root / "ir"
            cmd += ["--emit", "ir", "-o", str(ir)]
            if os.name != "nt":
                cmd += ["--target", "x86_64-pc-windows-msvc"]
            subprocess.run(cmd, cwd=root, check=True)
            modules = sorted(ir.glob("*.ll"))
            assert modules, "no Blood IR shards"
            subprocess.run([args.cc or "clang", "-Wno-override-module", *map(str, modules),
                            str(root/"shortcut"/"host"/"shortcut.c"), "-lole32", "-luuid",
                            "-lsynchronization", "-lbcrypt", "-lws2_32", "-lshell32",
                            "-ladvapi32", "-o", str(exe)], check=True)
            if os.name != "nt":
                print("PASS: real Blood + Windows Shell Link COM backend linked; not executed here")
                return
        else:
            subprocess.run(cmd+["-o",str(exe)], cwd=root, check=True)
        if args.reference:
            subprocess.run([str(exe), "reference", str(Path(args.reference).absolute()), r"C:\test\a.txt"], check=True)
            print("PASS: Microsoft MS-SHLLINK §3.1 example, including IDList and tracking data")
        doc = root / "Report Example.txt"
        doc.write_text("Test only")
        target = str(doc.resolve()) if os.name == "nt" else r"C:\Reports\Report Example.txt"
        shortcut = root / "created.lnk"
        cmd = [str(exe), "create", str(shortcut), target]
        subprocess.run(cmd, check=True)
        contents = shortcut.read_bytes()
        assert subprocess.run(cmd).returncode == 2 and shortcut.read_bytes() == contents
        inspect(exe, shortcut, target)
        if os.name == "nt":
            source = root / "native.lnk"
            ps = r'''
$ErrorActionPreference = 'Stop'
$shell = New-Object -ComObject WScript.Shell
$fromBlood = $shell.CreateShortcut($env:BLOOD_TEST_LNK)
@{Target=$fromBlood.TargetPath;Description=$fromBlood.Description;Arguments=$fromBlood.Arguments} | ConvertTo-Json -Compress
$link = $shell.CreateShortcut($env:BLOOD_TEST_NATIVE)
$link.TargetPath = $env:BLOOD_TEST_TARGET; $link.Description = 'Blood report'; $link.Arguments = '"report file" ""'
$link.Save()
'''
            env = dict(os.environ, BLOOD_TEST_LNK=str(shortcut), BLOOD_TEST_TARGET=target,
                       BLOOD_TEST_NATIVE=str(source))
            observed = json.loads(subprocess.check_output(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                text=True, env=env))
            print("Windows COM read:", observed, flush=True)
            metadata_check([observed["Target"],observed["Description"],observed["Arguments"]], target)
            inspect(exe, source, target)
            print("PASS: Windows COM reads Blood .lnk and Blood reads a native Windows .lnk")
        else:
            label = subprocess.check_output(["file", "-b", str(shortcut)], text=True)
            assert "ms windows shortcut" in label.lower(), label
            print("PASS: independent file(1) recognized real .lnk; native Blood read/write and no-clobber verified")


if __name__ == "__main__":
    main()
