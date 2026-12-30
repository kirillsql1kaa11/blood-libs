"""Linux integration probe. Uses process-private GSettings memory, never the user's settings.
Run: python3 blood-ui/host/test_linux_appearance.py (C compiler + GNOME desktop schemas).
"""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class AppearanceBridge(unittest.TestCase):
    def test_headless_and_memory_preferences(self):
        for key in ("DBUS_SESSION_BUS_ADDRESS", "DISPLAY", "WAYLAND_DISPLAY", "GSETTINGS_BACKEND"):
            os.environ.pop(key, None)
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp) / "appearance.so"
            source = Path(__file__).with_name("appearance.c")
            subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-fPIC", "-shared", str(source), "-ldl", "-pthread", "-o", str(lib)],
                           check=True)
            bridge = ctypes.CDLL(str(lib))
            bridge.bui_host_appearance.restype = ctypes.c_uint32
            self.assertEqual(bridge.bui_host_appearance(), 0)
            os.environ["GSETTINGS_BACKEND"] = "memory"
            try:
                gio = ctypes.CDLL("libgio-2.0.so.0")
            except OSError:
                self.skipTest("GIO unavailable; headless fallback passed")
            for name, result, args in [
                ("g_settings_schema_source_get_default", ctypes.c_void_p, []),
                ("g_settings_schema_source_lookup", ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]),
                ("g_settings_schema_has_key", ctypes.c_int, [ctypes.c_void_p, ctypes.c_char_p]),
                ("g_settings_schema_unref", None, [ctypes.c_void_p]),
                ("g_settings_new_full", ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p]),
                ("g_settings_set_string", ctypes.c_int, [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]),
                ("g_settings_set_boolean", ctypes.c_int, [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]),
                ("g_object_unref", None, [ctypes.c_void_p]),
            ]:
                fn = getattr(gio, name)
                fn.restype, fn.argtypes = result, args
            root = gio.g_settings_schema_source_get_default()
            schema = root and gio.g_settings_schema_source_lookup(root, b"org.gnome.desktop.interface", 1)
            if not schema:
                self.skipTest("GNOME schema absent; headless fallback passed")
            self.addCleanup(gio.g_settings_schema_unref, schema)
            if not all(gio.g_settings_schema_has_key(schema, key) for key in (b"color-scheme", b"enable-animations")):
                self.skipTest("desktop schema lacks appearance keys")
            settings = gio.g_settings_new_full(schema, None, None)
            self.addCleanup(gio.g_object_unref, settings)
            for color, color_bits in [(b"prefer-dark", 3), (b"prefer-light", 1), (b"default", 0)]:
                for animations, motion_bits in [(True, 4), (False, 12)]:
                    with self.subTest(color=color, animations=animations):
                        self.assertTrue(gio.g_settings_set_string(settings, b"color-scheme", color))
                        self.assertTrue(gio.g_settings_set_boolean(settings, b"enable-animations", animations))
                        self.assertEqual(bridge.bui_host_appearance(), color_bits | motion_bits)


if __name__ == "__main__":
    unittest.main()
