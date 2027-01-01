"""Compile the new exact package examples displayed in both public docs locales."""
import html
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = {"docx":"blood-docx","xlsx":"blood-xlsx","bui":"blood-ui","updater":"blood-updater"}


def main():
    with tempfile.TemporaryDirectory(prefix="blood-release-examples-") as temp:
        project = Path(temp)
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        members = [*PACKAGES, "probes"]
        (project / "workspace.blood").write_text('Workspace { members:[' + ','.join('"'+n+'"' for n in members) + '] }')
        for name,source in PACKAGES.items():
            shutil.copytree(ROOT / source, project / name, ignore=shutil.ignore_patterns('qa','tools','smoke','out','package.lock','__pycache__'))
        probe = project / "probes"; probe.mkdir()
        (probe / "package.blood").write_text('Package {name:"probes",deps:[Dep{name:"docx"},Dep{name:"xlsx"},Dep{name:"bui",allow_ffi:true},Dep{name:"ui",source:.Blood,allow_ffi:true,allow_callbacks:["blood_ui_live_relayout_cb"]},Dep{name:"updater",allow_ffi:true,caps:[.Fs,.Process]}]}')
        for lang,file in [("ru","docs/index.html"),("en","docs/en/index.html")]:
            source="\n".join(path.read_text(encoding="utf-8") for path in sorted((ROOT / file).parent.glob("packages/*/index.html")))
            snippets=re.findall(r'<code data-release-example="([^"]+)">(.*?)</code>',source,re.S)
            assert {k for k,_ in snippets}==set(PACKAGES) and len(snippets)==len(PACKAGES)
            (probe / f"{lang}.blood").write_text(f"namespace probes.{lang}\n"+"\n\n".join(html.unescape(s) for _,s in snippets),encoding="utf-8")
        subprocess.run(["blood","pkg","lock","--offline"],cwd=project,check=True)
        subprocess.run(["blood","pkg","fetch","--frozen"],cwd=project,check=True)
        subprocess.run(["blood","check","--frozen"],cwd=project,check=True)
    print("All 8 new package documentation examples compile in a clean consumer.")

if __name__ == "__main__":
    main()
