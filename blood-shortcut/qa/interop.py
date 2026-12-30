"""Cross-check a real .lnk with Windows Shell COM on Windows or file(1) on Unix.
Nothing follows or executes a target. Requires git and Blood on PATH."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    pkg = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="shortcut-smoke-") as directory:
        root = Path(directory)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        shutil.copytree(pkg, root / "shortcut", ignore=shutil.ignore_patterns("qa", "package.lock"))
        (root / "workspace.blood").write_text('Workspace { members:["shortcut","probe"] }\n')
        p = root / "probe"
        p.mkdir()
        (p / "package.blood").write_text('Package { name:"shortcutprobe",entry:"shortcutprobe.main",caps:[.Fs,.Env],deps:[Dep { name:"shortcut",caps:[.Fs] }] }\n')
        shutil.copyfile(pkg / "qa" / "interop.blood.example", p / "main.blood")
        subprocess.run(["blood", "pkg", "lock", "--offline"], cwd=root, check=True)
        exe = root / ("probe.exe" if os.name == "nt" else "probe-bin")
        subprocess.run(["blood", "build", "--frozen", "shortcutprobe.main", "-o", str(exe)], cwd=root, check=True)
        if len(sys.argv) > 1:
            subprocess.run([str(exe), "reference", str(Path(sys.argv[1]).absolute()), r"C:\test\a.txt"], check=True)
            print("PASS: Microsoft MS-SHLLINK §3.1 example, including IDList and tracking data")
        doc = root / "Report Example.txt"
        doc.write_text("Test only")
        target = str(doc) if os.name == "nt" else r"C:\Reports\Report Example.txt"
        shortcut = root / "created.lnk"
        cmd = [str(exe), "create", str(shortcut), target]
        subprocess.run(cmd, check=True)
        contents = shortcut.read_bytes()
        assert subprocess.run(cmd).returncode == 2 and shortcut.read_bytes() == contents
        subprocess.run([str(exe), "inspect", str(shortcut), target], check=True)
        if os.name == "nt":
            source = root / "native.lnk"
            ps = r'''
$ErrorActionPreference = 'Stop'
$shell = New-Object -ComObject WScript.Shell
$fromBlood = $shell.CreateShortcut($env:BLOOD_TEST_LNK)
if ($fromBlood.TargetPath -ne $env:BLOOD_TEST_TARGET -or $fromBlood.Description -ne 'Blood report' -or $fromBlood.Arguments -ne '"report file" ""') { throw 'Blood link not understood by Windows Shell' }
$link = $shell.CreateShortcut($env:BLOOD_TEST_NATIVE)
$link.TargetPath = $env:BLOOD_TEST_TARGET; $link.Description = 'Blood report'; $link.Arguments = '"report file" ""'
$link.Save()
'''
            env = dict(os.environ, BLOOD_TEST_LNK=str(shortcut), BLOOD_TEST_TARGET=target,
                       BLOOD_TEST_NATIVE=str(source))
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], check=True, env=env)
            subprocess.run([str(exe), "inspect", str(source), target], check=True)
            print("PASS: real Windows COM reads Blood .lnk and Blood reads a native Windows .lnk")
        else:
            label = subprocess.check_output(["file", "-b", str(shortcut)], text=True)
            assert "ms windows shortcut" in label.lower(), label
            print("PASS: independent file(1) recognized real .lnk; native Blood read/write and no-clobber verified")


if __name__ == "__main__":
    main()
