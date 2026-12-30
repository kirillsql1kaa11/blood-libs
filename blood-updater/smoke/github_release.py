from pathlib import Path
import os
import shutil
import subprocess
import tempfile


def main():
    package = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="blood-updater-live-") as directory:
        root = Path(directory)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        shutil.copytree(package, root / "updater", ignore=shutil.ignore_patterns("smoke", "__pycache__", "package.lock"))
        probe = root / "probe"
        probe.mkdir()
        (root / "workspace.blood").write_text('Workspace { members:["updater","probe"] }\n', encoding="utf-8")
        (probe / "package.blood").write_text(
            'Package { name:"releaseprobe",entry:"releaseprobe.main",caps:[.Process,.Fs],'
            'deps:[Dep { name:"updater",caps:[.Process,.Fs],allow_ffi:true }] }\n',
            encoding="utf-8",
        )
        shutil.copyfile(package / "smoke" / "github.blood.example", probe / "main.blood")
        subprocess.run(["blood", "pkg", "lock", "--offline"], cwd=root, check=True)
        executable = root / ("releaseprobe.exe" if os.name == "nt" else "releaseprobe")
        subprocess.run(["blood", "build", "releaseprobe.main", "--frozen", "-o", str(executable)], cwd=root, check=True)
        result = subprocess.run([str(executable)], cwd=root, timeout=80)
        if result.returncode:
            raise SystemExit(f"GitHub metadata smoke failed (code {result.returncode}): check network, rate limit and latest asset.")
        print("Verified latest public release contains Demo.exe; no asset was downloaded.")


if __name__ == "__main__":
    main()
