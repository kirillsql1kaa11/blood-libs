"""Private D-Bus fixture. No live desktop or user notification daemon is contacted."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
INTERFACE = """<node><interface name="org.freedesktop.Notifications">
<method name="GetCapabilities"><arg type="as" direction="out"/></method>
<method name="Notify"><arg type="s" direction="in"/><arg type="u" direction="in"/>
<arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="s" direction="in"/>
<arg type="as" direction="in"/><arg type="a{sv}" direction="in"/><arg type="i" direction="in"/>
<arg type="u" direction="out"/></method></interface></node>"""


def isolated(executable):
    import gi
    gi.require_version("Gio", "2.0")
    from gi.repository import Gio, GLib

    loop = GLib.MainLoop()
    connection = Gio.bus_get_sync(Gio.BusType.SESSION)
    name = "org.freedesktop.Notifications"
    result = connection.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
        "org.freedesktop.DBus", "RequestName", GLib.Variant("(su)", (name, 4)),
        GLib.VariantType("(u)"), Gio.DBusCallFlags.NONE, 3000, None)
    if result.unpack() != (1,):
        raise AssertionError("private notification name unavailable")
    reports = []
    errors = []
    probes = []

    def notify(_conn, sender, path, iface, method, params, invocation):
        try:
            if method == "GetCapabilities":
                probes.append(True)
                # Our fixture explicitly has no action support. Require clients to negotiate.
                invocation.return_value(GLib.Variant("(as)", (["body", "body-markup"],)))
                return
            app, replacement, icon, title, body, actions, hints, expiry = params.unpack()
            if title == "download.zip":
                assert app == "Blood.QA" and replacement == 0 and not actions and not icon
                assert body == "5 / 10 B (50%)" and hints.get("value") == 50 and expiry == -1
                reports.append("template")
                invocation.return_value(GLib.Variant("(u)", (73,)))
                return
            assert app == "Blood.QA" and title == "Отчёт '<&>" and expiry == 4000
            assert actions == [] and icon == "file:///tmp/icon.png"
            assert hints["image-path"] == "file:///tmp/hero.png" and hints["suppress-sound"] is True
            assert replacement == (0 if not reports else 72) and hints["value"] == (25 if not reports else 100)
            assert "Literal &lt;tag&gt;" in body and "\\ slash" in body and "$" in body
            assert body.endswith("working (25%)" if not reports else "done (100%)")
            reports.append(replacement)
            invocation.return_value(GLib.Variant("(u)", (72,)))
        except Exception as exc:
            errors.append(repr(exc))
            invocation.return_dbus_error("org.example.TestFailure", repr(exc))

    info = Gio.DBusNodeInfo.new_for_xml(INTERFACE)
    connection.register_object("/org/freedesktop/Notifications", info.interfaces[0], notify, None, None)
    child = subprocess.Popen([executable])
    start = time.monotonic()

    def check():
        if child.poll() is not None or time.monotonic() - start > 20:
            if child.poll() is None:
                child.kill()
                errors.append("client timeout")
            loop.quit()
            return False
        return True

    GLib.timeout_add(25, check)
    loop.run()
    if child.wait() != 0 or errors or reports != [0, 72, "template"] or len(probes) != 2:
        raise RuntimeError(f"consumer={child.returncode}; calls={reports}; failure={errors}")
    print("Real Blood -> gdbus -> isolated D-Bus daemon: send, replace, capability negotiation and template delivery passed.")


def build_and_run():
    with tempfile.TemporaryDirectory(prefix="notify-dbus-") as workdir:
        work = Path(workdir)
        subprocess.run(["git", "init", "-q", str(work)], check=True)
        for sub in ("notify", "consumer"):
            (work / sub).mkdir()
        for src in ROOT.glob("*.blood"):
            shutil.copy2(src, work / "notify" / src.name)
        (work / "workspace.blood").write_text('Workspace { members:["notify","consumer"] }')
        (work / "consumer/package.blood").write_text('Package { name:"fixture", entry:"fixture.main", caps:[.Process], deps:[Dep { name:"notify",caps:[.Process],allow_ffi:true }] }')
        shutil.copy2(ROOT / "qa/linux_consumer.blood.in", work / "consumer/main.blood")
        subprocess.run(["blood", "pkg", "lock"], cwd=work, check=True)
        exe = work / "fixture"
        subprocess.run(["blood", "build", "fixture.main", "--frozen", "-o", str(exe)], cwd=work, check=True)
        subprocess.run(["dbus-run-session", "--", "/usr/bin/python3", str(Path(__file__).resolve()), str(exe)], check=True)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        isolated(sys.argv[1])
    else:
        build_and_run()
