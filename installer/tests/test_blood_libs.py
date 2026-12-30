import contextlib
import importlib.util
import io
import json
import os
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
        self.assertEqual(out.count(CLI.TAG), 3)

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
        for key in ("docx", "notify", "bui", "ui"):
            info = json.loads(self.native("pkg", "info", key, "--json"))
            self.assertEqual(info["allow_ffi"], key != "docx")
            if key == "ui":
                self.assertEqual(info["allow_callbacks"], [CLI.CALLBACK])
            else:
                self.assertEqual(info["source"]["commit"], CLI.RELEASE_COMMIT)
        self.native("pkg", "fetch", "--frozen", *self.offline)
        old = snapshot(self.project)
        self.assertIn("Already installed", self.install("blood-docx", "blood-notify", "blood-ui", *self.offline))
        self.assertEqual(snapshot(self.project), old)

    def test_docx_in_a_real_consumer(self):
        self.install("docx", *self.offline)
        (self.project / "main.blood").write_text(
            'namespace consumer\nfn sample() -> str fails { docx.Error } {\n'
            ' let d = docx.Document.new()?\n d.paragraph("Hello")\n d.text()\n}\n'
            'test "external docx" { assert (sample() ?? "") == "Hello\\n" }\n', encoding="utf-8")
        self.native("test", "--frozen")

    def test_batch_conflict_rolls_back(self):
        self.native("pkg", "add", CLI.URL, "--rev=" + CLI.RELEASE_COMMIT, "--name=notify",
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
