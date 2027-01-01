import html
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("sysinfo", "shortcut", "capture", "ipc", "display", "gdi", "geoip")


def main():
    with tempfile.TemporaryDirectory(prefix="blood-doc-examples-") as temp:
        project = Path(temp)
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        members = [*NAMES, "probes"]
        (project / "workspace.blood").write_text('Workspace { members: [' + ','.join('"'+n+'"' for n in members) + '] }')
        for name in NAMES:
            shutil.copytree(ROOT / ('blood-'+name), project / name, ignore=shutil.ignore_patterns('qa','out','package.lock','__pycache__'))
        probe = project / "probes"
        probe.mkdir()
        deps = ','.join('Dep { name:"'+name+'", '+('caps:[.Fs],allow_ffi:true' if name == 'shortcut' else '' if name == 'geoip' else 'allow_ffi:true')+' }' for name in NAMES)
        (probe / "package.blood").write_text('Package { name:"probes", deps:['+deps+'] }')
        for lang, file in (("en", "docs/en/index.html"),("ru", "docs/index.html")):
            snippets=[]
            for name in NAMES:
                text = (ROOT / file).parent.joinpath("packages",name,"index.html").read_text(encoding="utf-8")
                section=text.split(f'<section id="{name}">',1)[1].split('</section>',1)[0]
                snippets.append(html.unescape(re.findall(r'<pre tabindex="0"><code>(.*?)</code></pre>',section,re.S)[0]))
            (probe / f"{lang}.blood").write_text(f"namespace probes.{lang}\n"+"\n\n".join(snippets),encoding="utf-8")
        subprocess.run(["blood","pkg","lock"],cwd=project,check=True)
        subprocess.run(["blood","check","--frozen"],cwd=project,check=True)
    print("All 14 new native documentation examples compile.")

if __name__ == "__main__":
    main()
