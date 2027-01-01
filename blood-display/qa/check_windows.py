"""Compile/link two read-only desktop consumers; run Windows' real monitor/storage probe only on Windows.

Windows: python blood-display/qa/check_windows.py
Cross:   python3 blood-display/qa/check_windows.py --cc /path/to/x86_64-w64-mingw32-clang
Requires Blood 0.0.25 on PATH and its compatible LLVM-MinGW compiler. No GUI, disk scan or system changes.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

args=argparse.ArgumentParser(description=__doc__)
args.add_argument('--cc',default='clang' if os.name=='nt' else 'x86_64-w64-mingw32-clang')
args.add_argument('--output',type=Path,help='Optionally keep the linked PE executable at this path')
a=args.parse_args();repo=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(prefix='blood-desktop-readonly-') as name:
    tmp=Path(name);project=tmp/'project';probe=project/'probe';probe.mkdir(parents=True)
    sp.run(['git','init','-q',str(project)],check=True)
    for pkg in ['sysinfo','display']:
        src=repo/('blood-'+pkg);dst=project/pkg;dst.mkdir();shutil.copytree(src/'host',dst/'host')
        for f in ('package.blood',pkg+'.blood'): shutil.copyfile(src/f,dst/f)
    shutil.copyfile(repo/'blood-display/qa/windows_probe.blood.in',probe/'main.blood')
    (project/'workspace.blood').write_text('Workspace {members:["sysinfo","display","probe"]}',encoding='utf-8')
    (probe/'package.blood').write_text('Package {name:"desktopprobe",caps:[.Clock],entry:"desktopprobe.main",deps:[Dep{name:"sysinfo",allow_ffi:true},Dep{name:"display",allow_ffi:true}]}',encoding='utf-8')
    env={**os.environ,'BLOOD_CACHE_DIR':str(tmp/'cache')}
    sp.run(['blood','pkg','lock'],cwd=project,env=env,check=True)
    ir=tmp/'ir';cmd=['blood','build','desktopprobe.main','--frozen','--emit','ir','-o',str(ir)]
    if os.name!='nt':cmd+=['--target','x86_64-pc-windows-msvc']
    sp.run(cmd,cwd=project,env=env,check=True)
    modules=sorted(ir.glob('*.ll'))
    if not modules:sys.exit('No Blood Windows IR shards generated')
    exe=tmp/'desktop-readonly.exe';c=[project/k/'host'/(k+'.c') for k in ('sysinfo','display')]
    sp.run([a.cc,'-Wno-override-module',*map(str,modules),*map(str,c),'-luser32','-lgdi32','-lshcore','-lkernel32','-lsynchronization','-lbcrypt','-lws2_32','-lshell32','-ladvapi32','-o',str(exe)],check=True)
    if a.output:shutil.copyfile(exe,a.output)
    fixture=tmp/'layout-fixture.exe'
    sp.run([a.cc,'-std=c11','-Wall','-Wextra','-Werror','-UNDEBUG',str(repo/'blood-display/qa/layout_fixture.c'),
            '-lgdi32','-luser32','-lshcore','-o',str(fixture)],check=True)
    if os.name=='nt':
        sp.run([str(fixture)],check=True,timeout=30)
        finished=sp.run([str(exe)],cwd=project)
        if finished.returncode==8:
            import ctypes
            if ctypes.windll.user32.GetSystemMetrics(80)!=0: finished.check_returncode()  # SM_CMONITORS
            print('Windows: SysInfo probe passed; monitor backend linked, no enumeratable Windows display in this headless session.')
        else:
            finished.check_returncode()
            print('Windows: both Blood consumers linked and the real read-only probe passed.')
    else:print(f'Cross-linked a Windows x64 executable from {len(modules)} Blood IR shard(s) and both native backends; not run on this OS.')
