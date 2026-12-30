"""Opt-in loopback HTTPS Range fixture. No external connection, installed file, or system trust changes.

Run from repository root with Blood 0.0.25, curl and openssl:
  python blood-updater/smoke/range_local.py
"""
import http.server
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess as sp
import tempfile
import threading

PAYLOAD = b"abcdefghi0123456789"
requests = []


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        requests.append((self.path, self.headers.get("Range")))
        match = re.fullmatch(r"bytes=(\d+)-(\d+)", self.headers.get("Range", ""))
        if match is None or self.headers.get("Accept-Encoding") != "identity":
            self.send_error(400)
            return
        start, end = map(int, match.groups())
        if start > end or end >= len(PAYLOAD):
            self.send_error(416)
            return
        data = PAYLOAD[start:end + 1]
        if self.path == "/ignored":
            data = PAYLOAD
            self.send_response(200)
        else:
            self.send_response(206)
            first = start + 1 if self.path == "/wrong-range" else start
            total = len(PAYLOAD) + (self.path == "/wrong-total")
            self.send_header("Content-Range", f"bytes {first}-{end}/{total}")
        if self.path == "/encoded":
            self.send_header("Content-Encoding", "gzip")
        if self.path == "/short":
            data = data[:-1]
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *_):
        pass


def main():
    package = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="blood-updater-range-") as directory:
        root = Path(directory)
        cert = root / "fixture-cert.pem"
        key = root / "fixture-key.pem"
        sp.run(["openssl", "req", "-x509", "-nodes", "-newkey", "rsa:2048",
                "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1",
                "-days", "1", "-keyout", str(key), "-out", str(cert)],
               stdout=sp.DEVNULL, stderr=sp.DEVNULL, check=True, timeout=30)
        project = root / "project"
        lib = project / "updater"
        probe = project / "probe"
        lib.mkdir(parents=True)
        probe.mkdir()
        for source in package.glob("*.blood"):
            shutil.copyfile(source, lib / source.name)
        if (package / "host").is_dir():
            shutil.copytree(package / "host", lib / "host")
        shutil.copyfile(package / "smoke" / "range_local.blood.example", lib / "local_fixture.blood")
        (project / "workspace.blood").write_text('Workspace {members:["updater","probe"]}', encoding="utf-8")
        (probe / "package.blood").write_text(
            'Package {name:"rangefixture",entry:"rangefixture.main",caps:[.Env,.Fs,.Process],'
            'deps:[Dep{name:"updater",allow_ffi:true,caps:[.Fs,.Process]}]}', encoding="utf-8")
        (probe / "main.blood").write_text("""
namespace rangefixture
pub fn main()->u8 {
    provide {std.sys.SystemEnv,std.sys.SystemProcess,updater.Digest} {
        let args=std.os.args()
        if args.len()!=2 {return 1}
        let port=std.text.parse_u64(args[0]) ?? return 2
        updater.local_range_fixture(port,args[1])
    }
}
""", encoding="utf-8")
        sp.run(["git", "init", "-q"], cwd=project, check=True)
        sp.run(["blood", "pkg", "lock", "--offline"], cwd=project, check=True, timeout=120)
        exe = root / ("rangefixture.exe" if os.name == "nt" else "rangefixture")
        sp.run(["blood", "build", "rangefixture.main", "--frozen", "-o", str(exe)], cwd=project, check=True, timeout=180)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert, key)
            server.socket = ctx.wrap_socket(server.socket, server_side=True)
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                sp.run([str(exe), str(server.server_port), str(cert)], cwd=project, check=True, timeout=90)
            finally:
                server.shutdown()
                t.join()
        expected = [("/good", "bytes=0-4"), ("/good", "bytes=5-9"), ("/good", "bytes=10-14"), ("/good", "bytes=15-18")]
        if requests[:4] != expected or len(requests) != 9:
            raise RuntimeError(f"Unexpected Range history: {requests!r}")
        print("Real HTTPS/curl: exact bounded requests, checkpoint resume, five malformed server replies rejected, untrusted certificate rejected.")


if __name__ == "__main__":
    main()
