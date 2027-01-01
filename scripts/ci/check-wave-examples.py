"""Compile both locales of the current native examples against the source tree."""
import html
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = {'docx':'docx','xlsx':'xlsx','bui':'ui','notify':'notify','tray':'tray','gamepad':'gamepad','sysinfo':'sysinfo','capture':'capture','ipc':'ipc','display':'display'}


def samples(lang):
    root = ROOT / 'docs' / ('en' if lang == 'en' else '.') / 'packages'
    found = {}
    for key, slug in PACKAGES.items():
        page=(root/slug/'index.html').read_text(encoding='utf-8')
        blocks=re.findall(r'<code data-wave-example="([^"]+)">(.*?)</code>',page,re.S)
        assert len(blocks)==1 and blocks[0][0]==key, (lang,key)
        found[key]=html.unescape(blocks[0][1])
    return found


def main():
    with tempfile.TemporaryDirectory(prefix='blood-wave-examples-') as name:
        project=Path(name)
        subprocess.run(['git','init','-q',str(project)],check=True)
        members=[*PACKAGES,'probes']
        (project/'workspace.blood').write_text('Workspace { members:['+','.join('"'+n+'"' for n in members)+'] }')
        for key,slug in PACKAGES.items():
            shutil.copytree(ROOT/('blood-'+slug), project/key, ignore=shutil.ignore_patterns('qa','tools','smoke','out','package.lock','__pycache__'))
        deps=[f'Dep {{name:"{key}"'+ (',allow_ffi:true' if key not in ('docx','xlsx') else '') + (',caps:[.Process]' if key=='notify' else '')+'}' for key in PACKAGES]
        deps.append('Dep {name:"ui",source:.Blood,allow_ffi:true,allow_callbacks:["blood_ui_live_relayout_cb"]}')
        probe=project/'probes';probe.mkdir()
        (probe/'package.blood').write_text('Package {name:"probes",deps:['+','.join(deps)+']}')
        for lang in ('ru','en'):
            for key, code in samples(lang).items():
                (probe/f'{lang}_{key}.blood').write_text(f'namespace probes.{lang}_{key}\n'+code,encoding='utf-8')
        subprocess.run(['blood','pkg','lock','--offline'],cwd=project,check=True)
        subprocess.run(['blood','pkg','fetch','--frozen'],cwd=project,check=True)
        subprocess.run(['blood','check','--frozen'],cwd=project,check=True)
    print(f'All {2*len(PACKAGES)} bilingual release examples compile against the local native packages.')

if __name__=='__main__':
    main()
