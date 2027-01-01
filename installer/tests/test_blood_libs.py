import contextlib
import html
import importlib.util
import io
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "blood_libs.py"
SPEC = importlib.util.spec_from_file_location("blood_libs", SCRIPT)
CLI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLI)
ORIGINAL = b'Package { name: "consumer", version: "0.2.0" }\n'


def snapshot(directory):
    return {name: CLI.contents(directory / name) for name in CLI.FILES}


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "project with spaces"
        self.project.mkdir()
        (self.project / "package.blood").write_bytes(ORIGINAL)

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = CLI.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_list_names_and_versions(self):
        status, out, _ = self.cli("list")
        self.assertEqual(status, 0)
        for key, (name, _) in CLI.PACKAGES.items():
            self.assertIn(name, out)
            self.assertIn(key, out)
            row = next(line for line in out.splitlines() if line.startswith(name + " "))
            for release in CLI.RELEASES[key]:
                self.assertIn(release.tag, row)

    def test_unknown_options_leave_project_intact(self):
        for args in (["typo"], ["docx", "all"], ["docx", "--version", "v9.9.9"]):
            with self.subTest(args=args):
                status, _, _ = self.cli("install", *args, "--project", str(self.project))
                self.assertNotEqual(status, 0)
                self.assertEqual(snapshot(self.project), {"package.blood": ORIGINAL, "package.lock": None})

    def test_preview_aliases_without_blood_or_file_writes(self):
        old = snapshot(self.project)
        status, out, err = self.cli("install", "blood-ui", "bui", "blood-notify", "docx",
                                    "--project", str(self.project), "--version", "0.1.0", "--dry-run",
                                    "--blood", str(self.root / "no binary"))
        self.assertEqual(status, 0, err)
        self.assertIn("blood pkg add ui --allow-ffi --allow-callback=" + CLI.CALLBACK, out)
        self.assertEqual(out.count("--name=bui"), 1)
        self.assertLess(out.index("pkg add ui"), out.index("--name=bui"))
        self.assertIn("--name=notify --path=blood-notify --allow-ffi", out)
        self.assertNotIn("--allow-ffi", next(l for l in out.splitlines() if "--name=docx" in l))
        self.assertEqual(snapshot(self.project), old)

    def test_independent_release_catalog(self):
        new = CLI.Release("0.2.0", "blood-ui-v0.2.0", "a" * 40)
        releases = {
            "docx": (CLI.COMMON_RELEASE,),
            "notify": (CLI.COMMON_RELEASE,),
            "bui": (CLI.COMMON_RELEASE, new),
        }
        with mock.patch.object(CLI, "RELEASES", releases), mock.patch.object(CLI, "PACKAGES", {k: CLI.PACKAGES[k] for k in releases}):
            self.assertEqual(
                {t.key: t.release for t in CLI.plan(["all"]) if t.release},
                {"docx": CLI.COMMON_RELEASE, "notify": CLI.COMMON_RELEASE, "bui": new},
            )
            self.assertEqual(
                {t.key: t.release for t in CLI.plan(["all"], "v0.1.0") if t.release},
                {k: CLI.COMMON_RELEASE for k in releases},
            )
            for version in ("0.2.0", "v0.2.0", "blood-ui-v0.2.0", "latest"):
                self.assertEqual(CLI.plan(["blood-ui"], version)[-1].release, new)
            status, out, err = self.cli("list")
            self.assertEqual(status, 0, err)
            ui_row = next(line for line in out.splitlines() if line.startswith("blood-ui"))
            self.assertIn(new.tag, ui_row)
            self.assertIn(CLI.COMMON_RELEASE.tag, ui_row)
            old = snapshot(self.project)
            for selected in ("all", "docx", "notify"):
                status, _, error = self.cli("install", selected, "--version", "v0.2.0",
                                            "--project", str(self.project), "--dry-run")
                self.assertNotEqual(status, 0)
                self.assertIn("Available:", error)
            self.assertEqual(snapshot(self.project), old)

    def test_expanded_catalog_capabilities(self):
        expected = {"docx", "notify", "bui", "xlsx", "tray", "clipboard", "gamepad", "updater", "sysinfo", "shortcut", "capture", "ipc", "display", "gdi", "geoip"}
        self.assertEqual(set(CLI.PACKAGES), expected)
        plan = {t.key: t for t in CLI.plan(["all"])}
        self.assertEqual(set(plan), expected | {"ui"})
        for key in expected:
            self.assertEqual("--allow-ffi" in plan[key].args, key in CLI.FFI_PACKAGES)
            if key == "updater":
                self.assertIn("--caps=Fs,Process", plan[key].args)
            elif key == "shortcut":
                self.assertIn("--caps=Fs", plan[key].args)
            elif key == "notify" and plan[key].release != CLI.COMMON_RELEASE:
                self.assertIn("--caps=Process", plan[key].args)
            else:
                self.assertFalse(any(arg.startswith("--caps=") for arg in plan[key].args))
        historical = {t.key for t in CLI.plan(["all"], "v0.1.0")}
        self.assertEqual(historical, {"docx", "notify", "bui", "ui"})
        self.assertNotIn("--caps=Process", CLI.plan(["notify"], "v0.1.0")[-1].args)

    def test_verifier_uses_selected_release_metadata(self):
        new = CLI.Release("0.2.0", "blood-ui-v0.2.0", "a" * 40)
        with mock.patch.dict(CLI.RELEASES, {"bui": (CLI.COMMON_RELEASE, new)}):
            target = CLI.plan(["bui"])[-1]
            info = {"name": "bui", "version": new.version, "allow_ffi": True, "cached": True,
                    "source": {"kind": "git", "url": CLI.URL, "path": "blood-ui",
                               "tag": new.tag, "commit": new.commit}}
            with mock.patch.object(CLI, "run", return_value=json.dumps(info)):
                CLI.verify_release("blood", self.project, target)
            for field, value in (("commit", CLI.COMMON_RELEASE.commit), ("tag", CLI.COMMON_RELEASE.tag),
                                 ("path", "blood-docx"), ("url", "https://example.invalid/repo.git")):
                with self.subTest(field=field):
                    wrong = {**info, "source": {**info["source"], field: value}}
                    with mock.patch.object(CLI, "run", return_value=json.dumps(wrong)):
                        with self.assertRaises(CLI.InstallError):
                            CLI.verify_release("blood", self.project, target)
            with mock.patch.object(CLI, "run", return_value=json.dumps({**info, "version": "0.1.0"})):
                with self.assertRaises(CLI.InstallError):
                    CLI.verify_release("blood", self.project, target)

    def test_workspace_and_missing_project_are_refused(self):
        (self.root / "workspace.blood").write_text('Workspace { members: ["project with spaces"] }')
        for where in (self.project, self.root, self.root / "missing"):
            with self.subTest(where=where):
                status, _, _ = self.cli("install", "all", "--project", str(where), "--dry-run")
                self.assertNotEqual(status, 0)

    def test_publication_rolls_back_new_or_existing_lock(self):
        real_write = CLI.write_file
        for lock in (None, b"prior lock\n"):
            with self.subTest(lock=lock):
                if lock is not None:
                    (self.project / "package.lock").write_bytes(lock)
                old = snapshot(self.project)
                def fail_lock(path, data, mode=None):
                    if path.name == "package.lock":
                        raise OSError("simulated write failure")
                    real_write(path, data, mode)
                with mock.patch.object(CLI, "write_file", side_effect=fail_lock):
                    with self.assertRaises(OSError):
                        CLI.publish(self.project, old, {"package.blood": b"new", "package.lock": b"locked"})
                self.assertEqual(snapshot(self.project), old)

    def test_concurrent_edit_not_overwritten(self):
        old = snapshot(self.project)
        (self.project / "package.blood").write_bytes(b"edited")
        with self.assertRaises(CLI.InstallError):
            CLI.publish(self.project, old, {"package.blood": b"new", "package.lock": b"locked"})
        self.assertEqual((self.project / "package.blood").read_bytes(), b"edited")
        self.assertIsNone(CLI.contents(self.project / "package.lock"))

    def test_missing_compiler_leaves_project_intact(self):
        old = snapshot(self.project)
        status, _, _ = self.cli("install", "docx", "--project", str(self.project),
                                "--blood", str(self.root / "no binary"))
        self.assertNotEqual(status, 0)
        self.assertEqual(snapshot(self.project), old)

    def test_wrong_compiler_version_leaves_project_intact(self):
        old = snapshot(self.project)
        with mock.patch.object(CLI, "run", return_value="blood 0.0.24 (older)"):
            status, _, err = self.cli("install", "docx", "--project", str(self.project), "--blood", sys.executable)
        self.assertNotEqual(status, 0)
        self.assertIn("Expected Blood", err)
        self.assertEqual(snapshot(self.project), old)


@unittest.skipUnless(os.environ.get("BLOOD_LIBS_INTEGRATION") == "1", "set BLOOD_LIBS_INTEGRATION=1 to run Blood")
class RealBloodTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / "standalone consumer"
        self.project.mkdir()
        (self.project / "package.blood").write_bytes(ORIGINAL)
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)
        self.blood = os.environ.get("BLOOD_LIBS_TEST_BLOOD", "blood")
        self.offline = ["--offline"] if os.environ.get("BLOOD_LIBS_TEST_OFFLINE") == "1" else []

    def native(self, *args):
        run = subprocess.run([self.blood, *args], cwd=self.project, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr or run.stdout)
        return run.stdout

    def install(self, *args, expected=0, env=None):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "install", *args, "--blood", self.blood, "--project", str(self.project)],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, expected, proc.stderr or proc.stdout)
        return proc.stdout + proc.stderr

    def test_all_packages_and_existing_pin_then_repeat(self):
        self.native("pkg", "add", "zip", *self.offline)
        prior_zip = json.loads(self.native("pkg", "info", "zip", "--json"))["source"]
        self.install("all", *self.offline)
        manifest = (self.project / "package.blood").read_text()
        self.assertIn('version: "0.2.0"', manifest)
        self.assertIn('name: "zip"', manifest)
        self.assertEqual(prior_zip, json.loads(self.native("pkg", "info", "zip", "--json"))["source"])
        for key in (*CLI.PACKAGES, "ui"):
            info = json.loads(self.native("pkg", "info", key, "--json"))
            self.assertEqual(info["allow_ffi"], key in CLI.FFI_PACKAGES or key == "ui")
            self.assertEqual(sorted(info.get("caps", [])), sorted(CLI.release_caps(key, CLI.package_release(key)) if key in CLI.RELEASES else ()))
            if key == "ui":
                self.assertEqual(info["allow_callbacks"], [CLI.CALLBACK])
            else:
                release = CLI.package_release(key)
                self.assertEqual(info["source"]["commit"], release.commit)
                self.assertEqual(info["source"]["tag"], release.tag)
                self.assertEqual(info["version"], release.version)
        self.native("pkg", "fetch", "--frozen", *self.offline)
        old = snapshot(self.project)
        self.assertIn("Already installed", self.install("all", *self.offline))
        self.assertEqual(snapshot(self.project), old)

    def test_explicit_common_release_is_still_available(self):
        self.install("all", "--version", "v0.1.0", *self.offline)
        for key in ("docx", "notify", "bui"):
            info = json.loads(self.native("pkg", "info", key, "--json"))
            self.assertEqual(info["source"]["commit"], CLI.COMMON_RELEASE.commit)
            self.assertEqual(info["source"]["tag"], CLI.COMMON_RELEASE.tag)
            self.assertEqual(info["version"], CLI.COMMON_RELEASE.version)
        prior = snapshot(self.project)
        if CLI.package_release("bui") != CLI.COMMON_RELEASE:
            failure = self.install("bui", *self.offline, expected=1)
            self.assertIn("Refusing to replace", failure)
            self.assertEqual(snapshot(self.project), prior)

    def test_explicit_ui_release_exposes_native_function(self):
        release = CLI.package_release("bui", "blood-ui-v0.2.0")
        self.install("blood-ui", "--version", "0.2.0", *self.offline)
        info = json.loads(self.native("pkg", "info", "bui", "--json"))
        self.assertEqual(info["source"]["commit"], release.commit)
        self.assertEqual(info["source"]["tag"], release.tag)
        self.assertEqual(info["version"], "0.2.0")
        (self.project / "main.blood").write_text(
            'namespace consumer\n'
            'fn read_size() -> ui.Size {\n'
            ' bui.loader_size(bui.LoaderSpec { kind: .Skeleton, size: 20.0 })\n}\n'
            'test "published ui loader size" {\n'
            ' let size = read_size()\n assert size.w == 64.0\n assert size.h == 20.0\n}\n',
            encoding="utf-8")
        self.native("check", "--frozen")
        if os.name != "nt":
            self.assertIn("passed=1", self.native("test", "--frozen", "--engine", "native"))

    def test_current_notification_and_ui_examples_compile(self):
        if CLI.package_release("notify") == CLI.COMMON_RELEASE or CLI.package_release("bui").version not in ("0.3.0", "0.4.0", "0.5.0", "0.6.0"):
            self.skipTest("new independent tags not yet published")
        self.install("notify", "bui", *self.offline)
        n = json.loads(self.native("pkg", "info", "notify", "--json"))
        self.assertEqual(n.get("caps"), ["Process"])
        source = (SCRIPT.parents[1] / "docs/en/packages/notify/index.html").read_text(encoding="utf-8")
        section = source.split('<section id="notify">', 1)[1].split('</section>', 1)[0]
        code = html.unescape(re.findall(r'<pre tabindex="0"><code>(.*?)</code></pre>', section, re.S)[0])
        (self.project / "main.blood").write_text('namespace consumer\n' + code + '\n'
            'fn current_theme() -> bui.ResolvedAppearance { bui.resolve_appearance(bui.Appearance {}, bui.SystemAppearance {}) }\n', encoding="utf-8")
        self.native("check", "--frozen")

    def test_docx_in_a_real_consumer(self):
        self.install("docx", *self.offline)
        (self.project / "main.blood").write_text(
            'namespace consumer\nfn sample() -> str fails { docx.Error } {\n'
            ' let d = docx.Document.new()?\n d.paragraph("Hello")\n d.text()\n}\n'
            'test "external docx" { assert (sample() ?? "") == "Hello\\n" }\n', encoding="utf-8")
        self.native("test", "--frozen")

    def test_expanded_documentation_examples_compile(self):
        keys = ("docx", "xlsx", "tray", "clipboard", "gamepad", "updater", "sysinfo", "shortcut", "capture", "ipc", "display", "gdi", "geoip")
        self.install(*keys, *self.offline)
        docs = SCRIPT.parents[1] / "docs" / "en" / "packages"
        functions = []
        for key in keys:
            source = (docs / key / "index.html").read_text(encoding="utf-8")
            section = source.split(f'<section id="{key}">', 1)[1].split('</section>', 1)[0]
            blocks = re.findall(r'<pre tabindex="0"><code>(.*?)</code></pre>', section, re.S)
            code = blocks[1] if key == "docx" else blocks[0]
            functions.append(html.unescape(code))
        (self.project / "main.blood").write_text("namespace consumer\n" + "\n\n".join(functions), encoding="utf-8")
        self.native("check", "--frozen")

    def test_current_05_release_examples_compile(self):
        expected = {"docx":"0.4.0","xlsx":"0.3.0","bui":"0.5.0","updater":"0.2.0"}
        if any(tuple(map(int,CLI.package_release(k).version.split("."))) < tuple(map(int,v.split("."))) for k,v in expected.items()):
            self.skipTest("new independent tags not yet published")
        self.install(*expected, *self.offline)
        for lang,filepath in [("ru","docs/index.html"),("en","docs/en/index.html")]:
            source="\n".join(path.read_text(encoding="utf-8") for path in sorted((SCRIPT.parents[1] / filepath).parent.glob("packages/*/index.html")))
            samples=re.findall(r'<code data-release-example="([^"]+)">(.*?)</code>',source,re.S)
            self.assertEqual({name for name,_ in samples},set(expected))
            (self.project / f"{lang}.blood").write_text(f"namespace consumer.{lang}\n"+"\n\n".join(html.unescape(code) for _,code in samples),encoding="utf-8")
        self.native("check", "--frozen")

    def test_current_wave_release_examples_compile(self):
        expected = {"docx":"0.5.0","xlsx":"0.4.0","bui":"0.6.0","notify":"0.3.0","tray":"0.2.0","gamepad":"0.2.0","sysinfo":"0.2.0","capture":"0.2.0","ipc":"0.2.0","display":"0.2.0"}
        if any(tuple(map(int,CLI.package_release(k).version.split("."))) < tuple(map(int,v.split("."))) for k,v in expected.items()):
            self.skipTest("new independent tags not yet published")
        self.install(*expected, *self.offline)
        for lang,filepath in [("ru","docs/index.html"),("en","docs/en/index.html")]:
            source="\n".join(path.read_text(encoding="utf-8") for path in sorted((SCRIPT.parents[1] / filepath).parent.glob("packages/*/index.html")))
            samples=re.findall(r'<code data-wave-example="([^"]+)">(.*?)</code>',source,re.S)
            self.assertEqual(len(samples),len(expected))
            self.assertEqual({name for name,_ in samples},set(expected))
            for key,code in samples:
                (self.project / f"{lang}_{key}.blood").write_text(f"namespace consumer.{lang}_{key}\n"+html.unescape(code),encoding="utf-8")
        self.native("check", "--frozen")

    def test_batch_conflict_rolls_back(self):
        self.native("pkg", "add", CLI.URL, "--rev=" + CLI.COMMON_RELEASE.commit, "--name=notify",
                    "--path=blood-notify", "--allow-ffi", *self.offline)
        old = snapshot(self.project)
        output = self.install("docx", "notify", *self.offline, expected=1)
        self.assertIn("Refusing to replace", output)
        self.assertEqual(snapshot(self.project), old)

    def test_empty_offline_cache_preserves_files(self):
        self.native("pkg", "add", "zip", *self.offline)
        old = snapshot(self.project)
        empty = self.root / "empty cache"
        empty.mkdir()
        self.install("docx", "--offline", expected=1, env={**os.environ, "BLOOD_PKG_CACHE": str(empty)})
        self.assertEqual(snapshot(self.project), old)


if __name__ == "__main__":
    unittest.main()
