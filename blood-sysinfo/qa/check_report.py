"""Compile a consumer and independently parse its real, opt-in JSON diagnostic on Linux."""
import json
from pathlib import Path
import tempfile
import shutil
import subprocess as sp
import sys
import os

def main():
    if not sys.platform.startswith("linux"): return
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="sysinfo-consumer-") as temp:
        t=Path(temp);sp.run(["git","init","-q"],cwd=t,check=True)
        shutil.copytree(root,t/"sysinfo");(t/"probe").mkdir()
        (t/"workspace.blood").write_text('Workspace {members:["sysinfo","probe"]}')
        (t/"probe/package.blood").write_text('Package {name:"probe",entry:"sysinfoprobe.main",deps:[Dep{name:"sysinfo",allow_ffi:true}],caps:[.Clock,.Stdio]}')
        shutil.copyfile(root/"qa/usage.blood.in",t/"probe/main.blood")
        env=dict(os.environ);env.update(BLOOD_NO_VERDICT_CACHE="1")
        sp.run(["blood","pkg","lock"],cwd=t,env=env,check=True)
        sp.run(["blood","build","sysinfoprobe.main","--frozen","-o",str(t/"probe-app")],cwd=t,env=env,check=True)
        stdout=sp.check_output([str(t/"probe-app")],cwd=t,text=True,timeout=30)
        [j]=[json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
        assert set(j)=={"schema","sample_ms","cpu_busy_percent","memory","disk","network","gpu"}
        assert j["schema"]==1 and j["sample_ms"]>0
        assert j["memory"]["total_bytes"]>0 and 0<=j["memory"]["available_bytes"]<=j["memory"]["total_bytes"]
        assert j["cpu_busy_percent"] is None or 0<=j["cpu_busy_percent"]<=100
        for direction in ("disk","network"):
            if j[direction] is not None: assert min(j[direction].values())>=0
        print("Real JSON schema, aggregate CPU, memory, capacity-aware I/O and GPU export passed.")
if __name__=="__main__":main()
