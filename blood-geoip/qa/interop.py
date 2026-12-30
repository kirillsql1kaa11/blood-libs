"""Synthetic MMDB data, validated by two separately implemented readers.
No external database, real location records, network connection or API secrets.
Activate the Blood compiler and run this file; install maxminddb to add independent cross-checking.
"""
import contextlib
import ipaddress
import os
from pathlib import Path
import shutil
import struct
import subprocess as sp
import tempfile


def ctl(kind, n):
    if n < 29:
        a, b = n, b""
    elif n < 285:
        a, b = 29, bytes([n - 29])
    elif n < 65821:
        a, b = 30, (n - 285).to_bytes(2, "big")
    else:
        a, b = 31, (n - 65821).to_bytes(3, "big")
    return bytes([(kind << 5) | a]) + b if kind < 8 else bytes([a, kind - 7]) + b


def text(s):
    b = s.encode("utf-8")
    return ctl(2, len(b)) + b


def number(k, n):
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return ctl(k, len(b)) + b


def mapping(items):
    return ctl(7, len(items)) + b"".join(text(k) + v for k, v in items)


def array(values):
    return ctl(11, len(values)) + b"".join(values)


def pointer(offset, force32=False):
    if force32:
        return b"\x38" + offset.to_bytes(4, "big")
    if offset < 2048:
        return bytes([32 | (offset >> 8), offset & 255])
    if offset < 526336:
        v = offset - 2048
        return bytes([40 | (v >> 16)]) + (v & 65535).to_bytes(2, "big")
    v = offset - 526336
    return bytes([48 | (v >> 24)]) + (v & 0xFFFFFF).to_bytes(3, "big")


def make_db(width, ipver):
    data = bytearray(text("Тестовое государство"))
    data += ctl(4, 2500) + bytes(2500)
    p2 = len(data)
    data += text("Test region")
    data += ctl(4, 530000) + bytes(530000)
    p3 = len(data)
    data += text("Synthetic CI City")
    root = len(data)
    data += mapping([
        ("country", mapping([("iso_code", text("ZZ")), ("names", mapping([("en", text("Artificial country")), ("ru", pointer(0))]))])),
        ("subdivisions", array([mapping([("iso_code", text("TX")), ("names", mapping([("en", pointer(p2))]))])])),
        ("city", mapping([("names", mapping([("en", pointer(p3))]))])),
        ("location", mapping([("latitude", ctl(3, 8) + struct.pack(">d", 12.25)), ("longitude", ctl(15, 4) + struct.pack(">f", -45.5))])),
        ("non_geo_field", pointer(0, force32=True)),
        ("bool", ctl(14, 1)),
    ])
    nodes = [[None, None]]
    ranges = ["8.0.0.0/8"] if ipver == 4 else ["::800:0/104", "::ffff:800:0/104", "2001:4860::/32"]
    for cidr in ranges:
        net = ipaddress.ip_network(cidr)
        addr = int(net.network_address)
        node = 0
        for i in range(net.prefixlen):
            b = (addr >> (net.max_prefixlen - i - 1)) & 1
            if i == net.prefixlen - 1:
                nodes[node][b] = "DATA"
            elif nodes[node][b] is None:
                nodes[node][b] = len(nodes)
                node = len(nodes)
                nodes.append([None, None])
            else:
                node = nodes[node][b]
    count = len(nodes)
    def val(v):
        return count if v is None else count + 16 + root if v == "DATA" else v
    tree = bytearray()
    for l, r in nodes:
        a, b = val(l), val(r)
        if width == 28:
            tree += (a & 0xffffff).to_bytes(3, "big") + bytes([(a >> 24) << 4 | (b >> 24)]) + (b & 0xffffff).to_bytes(3, "big")
        else:
            tree += a.to_bytes(width // 8, "big") + b.to_bytes(width // 8, "big")
    meta = mapping([
        ("binary_format_major_version", number(5, 2)),
        ("binary_format_minor_version", number(5, 0)),
        ("node_count", number(6, count)),
        ("record_size", number(5, width)),
        ("database_type", text("BloodSynthetic")),
        ("ip_version", number(5, ipver)),
        ("build_epoch", number(9, 1700000000)),
        ("languages", array([text("en"), text("ru")])),
        ("description", mapping([("en", text("Artificial interoperability fixture"))])),
    ])
    return bytes(tree) + bytes(16) + data + b"\xab\xcd\xefMaxMind.com" + meta


def main():
    try:
        import maxminddb
    except ImportError:
        maxminddb = None
        print("Independent Python MaxMind reader unavailable; running all synthetic fixture assertions in Blood only.")
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="blood-geoip-interop-") as temp:
        work = Path(temp)
        sp.run(["git", "init", "-q"], cwd=work, check=True)
        lib, app = work / "geoip", work / "probe"
        lib.mkdir(); app.mkdir()
        for f in root.glob("*.blood"):
            shutil.copyfile(f, lib / f.name)
        (work / "workspace.blood").write_text('Workspace { members:["geoip","probe"] }')
        (app / "package.blood").write_text('Package { name:"geoprober", entry:"geoprober.main", caps:[.Fs,.Env], deps:[Dep { name:"geoip" }] }')
        shutil.copyfile(root / "qa" / "probe.blood.in", app / "main.blood")
        exe = work / ("probe.exe" if os.name == "nt" else "probe-bin")
        sp.run(["blood", "pkg", "lock"], cwd=work, check=True)
        sp.run(["blood", "build", "geoprober.main", "--frozen", "-o", str(exe)], cwd=work, check=True)
        runs = 0
        for width in (24, 28, 32):
            for ver in (4, 6):
                file = work / "fixture.mmdb"
                file.write_bytes(make_db(width, ver))
                reader_context = maxminddb.open_database(file, mode=maxminddb.MODE_MEMORY) if maxminddb else contextlib.nullcontext(None)
                with reader_context as reader:
                    if reader:
                        assert reader.metadata().record_size == width
                    ips = ["8.12.34.56"] if ver == 4 else ["8.12.34.56", "2001:4860::1234", "::ffff:8.12.34.56"]
                    for ip in ips:
                        if reader:
                            got = reader.get(ip)
                            assert got["country"]["names"]["ru"] == "Тестовое государство"
                            assert got["subdivisions"][0]["names"]["en"] == "Test region"
                            assert got["city"]["names"]["en"] == "Synthetic CI City"
                            assert got["location"] == {"latitude":12.25, "longitude":-45.5}
                        sp.run([str(exe), str(file), ip], cwd=work, check=True)
                        runs += 1
        checked = "Blood and independent MaxMind Python reader agreed on" if maxminddb else "Blood passed"
        print(f"{checked} {runs} synthetic IPv4/IPv6 searches across all three record widths and all four data-pointer widths.")


if __name__ == "__main__":
    main()
