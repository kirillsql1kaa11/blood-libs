"""Start real Blood processes communicating on disposable local endpoints (no network access)."""
import argparse
import os
from pathlib import Path
import shutil
import socket
import subprocess as sp
import tempfile
import time
import uuid


def run_fixture(args, rpc):
    here = Path(__file__).resolve().parents[1]
    key = ("rpc-" + uuid.uuid4().hex[:22]) if rpc else "test-" + uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="blood-ipc-test-") as temp:
        work = Path(temp)
        sp.run(["git", "init", "-q"], cwd=work, check=True)
        (work / "workspace.blood").write_text('Workspace { members:["ipc", "probe"] }')
        shutil.copytree(here, work / "ipc", ignore=shutil.ignore_patterns("out", "package.lock", ".git", "qa"))
        (work / "probe").mkdir()
        (work / "probe" / "package.blood").write_text('Package { name:"ipcprobe", entry:"ipcprobe.main", caps:[.Env], deps:[Dep { name:"ipc", allow_ffi:true }] }')
        shutil.copy2(here / "qa" / ("rpc_probe.blood.in" if rpc else "probe.blood.in"), work / "probe" / "main.blood")
        exe = work / ("ipc-fixture.exe" if os.name == "nt" else "ipc-fixture")
        sp.run(["blood", "pkg", "lock"], cwd=work, check=True)
        if os.name == "nt" or args.windows_cc:
            ir = work / "win-ir"
            cmd = ["blood", "build", "ipcprobe.main", "--frozen", "--emit", "ir", "-o", str(ir)]
            if os.name != "nt": cmd += ["--target", "x86_64-pc-windows-msvc"]
            sp.run(cmd, cwd=work, check=True)
            modules = sorted(ir.glob("*.ll"))
            assert modules, "Blood did not generate Windows IR"
            exe = work / "ipc-fixture.exe"
            sp.run([args.windows_cc or "clang", "-Wno-override-module", *map(str, modules), str(here / "host" / "local.c"),
                    "-ladvapi32", "-lkernel32", "-lsynchronization", "-lbcrypt", "-lws2_32", "-lshell32", "-o", str(exe)], check=True)
            if os.name != "nt":
                assert exe.read_bytes()[:2] == b"MZ"
                print(f"Windows x64 PE linked from {len(modules)} Blood IR shard(s) and real named-pipe backend; not executed on this OS.")
                return
        else:
            sp.run(["blood", "build", "ipcprobe.main", "--frozen", "-o", str(exe)], cwd=work, check=True)
        if rpc:
            def cli(mode, *extra):
                return [str(exe), mode, key, *map(str, extra)]
            def one(server, client, pin=False):
                with sp.Popen(cli(server), cwd=work) as peer:
                    sp.run(cli(client, peer.pid) if pin else cli(client), cwd=work, timeout=7, check=True)
                    assert peer.wait(timeout=7) == 0, (server, client)
            one("serve", "call", True); one("serve", "zero"); one("typedserve", "typedcall",True); one("bus-once","join-leave")
            one("reject-method", "forbidden"); one("reject-version", "old")
            sp.run(cli("timeout"), cwd=work, timeout=3, check=True)
            # Server expects a different, live OS peer (the Python parent) and rejects the client.
            with sp.Popen(cli("reject-pid", os.getpid()), cwd=work) as peer:
                sp.run(cli("rejectedpeer"), cwd=work, timeout=7, check=True)
                assert peer.wait(timeout=7) == 0
            with sp.Popen(cli("broker"), cwd=work) as broker, sp.Popen(cli("sub1"), cwd=work) as sub:
                sp.run(cli("waitready"), cwd=work, timeout=7, check=True)
                sp.run(cli("sub2"), cwd=work, timeout=9, check=True)
                assert sub.wait(timeout=6)==0 and broker.wait(timeout=6)==0
            print("Real process RPC with typed result/fault, versions, OS process policy, shared deadline and two subscribers passed.")
            return
        def run(mode): sp.run([str(exe), mode, key], cwd=work, timeout=6, check=True)
        run("missing"); run("wait")
        for _ in range(2):
            with sp.Popen([str(exe), "read", key], cwd=work) as server:
                run("write"); assert server.wait(timeout=6) == 0
        if os.name != "nt":
            endpoint = Path("/tmp") / ("blood-ipc-%d" % os.geteuid()) / key
            def wait_path():
                deadline = time.monotonic() + 2
                while time.monotonic() < deadline and not endpoint.is_socket(): time.sleep(.005)
                assert endpoint.is_socket()
            with sp.Popen([str(exe), "read", key], cwd=work) as server:
                wait_path(); assert endpoint.stat().st_mode & 0o777 == 0o600
                run("busy"); run("write"); assert server.wait(timeout=6) == 0
            assert not endpoint.exists()
            with sp.Popen([str(exe), "bad", key], cwd=work) as server:
                wait_path()
                with socket.socket(socket.AF_UNIX) as s:
                    s.connect(str(endpoint)); s.sendall(b"BI\x01\x01\x00\x01\x00\x01")
                assert server.wait(timeout=6) == 0
            assert not endpoint.exists()
            # Never replace or delete an unrelated existing user-owned file at the chosen name.
            endpoint.write_bytes(b"not a socket")
            try:
                run("busy"); assert endpoint.read_bytes() == b"not a socket"
            finally:
                endpoint.unlink()
        print("Real local send/receive, receipt, deadline, rebind and cleanup passed.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--windows-cc", help="Link Windows IR with LLVM-MinGW; cross-build only on non-Windows")
    parser.add_argument("--rpc", action="store_true", help="Compatibility: the full RPC and pub-sub checks run by default")
    args = parser.parse_args()
    run_fixture(args, False)
    run_fixture(args, True)

if __name__ == "__main__": main()
