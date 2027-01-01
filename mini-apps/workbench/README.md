# Blood Workbench · Demo 0.2.0

Native Windows x64 example using all fifteen Blood Libs packages. The original `v0.1.0` example and standalone UI showcase are preserved in their original releases. Workbench is the new default `Demo.exe`; building this repository still produces `ClassicDemo.exe` for the older UI showcase.

## Run / Запуск

Download `Demo.exe` from [the release](https://github.com/kirillsql1kaa11/blood-libs/releases/tag/v0.2.0), put it in a writable folder and launch it. Windows x64 and Direct3D 12 are required. No Blood compiler, Office or database is bundled or required. From source:

```powershell
pwsh -File build.ps1
pwsh -File test.ps1
.\out\Demo.exe
```

| Lab | Libraries | Real operation |
| --- | --- | --- |
| Documents / Документы | DOCX, XLSX | Create, reopen, edit and export a styled Word and Excel pair with checked data, an Excel formula and chart. |
| Native interface / Интерфейс | UI | Native Blood components, application state, navigation and actions. |
| Diagnostics / Диагностика | SysInfo, Display, Gamepad | Read system capacity, sampled CPU usage, monitor modes and current XInput state; no vibration. |
| Desktop / Рабочий стол | Notify, Tray, Clipboard, Shortcut | Real Windows notification and app-owned tray icon, fixed sample clipboard round trip, shortcut to the demo. |
| Graphics / Графика | GDI, Capture | Render a PNG in an owned offscreen bitmap; capture a dedicated app-owned preview only after affirmative confirmation. |
| Integration / Интеграции | IPC, GeoIP, Updater | Framed message to an actual same-user child of the demo; fictional offline MMDB fixture; offline release and SHA-256 integrity verification. |

## Boundaries / Ограничения

- Outputs are created in the current folder using exclusive creation. Move the sample files before exporting again; no existing files are overwritten.
- Clipboard replacement happens only after the explicit UI confirmation. It writes one fixed sample string, not personal data. It does not inspect the previous clipboard.
- Capture is limited to the application's own visible, active synthetic preview window. It does not capture the desktop or other apps. The user must confirm each shot.
- No automatic IPC or network access on startup. The user starts the loopback IPC demo; its endpoint is random and belongs to the same user. The updater demonstrates verified offline fixtures without downloading, installing or running software. The fictional GeoIP example does not identify any real-world user or location.
- Physical Xbox devices and an interactive desktop are best checked manually. The automated self-test is noninteractive and does not change the clipboard, start a tray icon, or capture anything.

The individual package APIs, supported platforms, and independent version tags are documented in the [package catalog](../../README.md).

### Reproduce the demo visuals

For automated, offscreen visuals only, run `Demo.exe --render-demo` from an empty writable directory on Windows. The mode produces five PNG frames of the real native dashboard and actual document export/offline fixture results, plus the two sample Office files. No desktop recording is involved. It refuses to overwrite existing files.

### Blood UI 0.5 laboratory

With the independent Blood UI 0.5 release build, run `.\Demo.exe --showcase` to explore the native rich text editor, editable charts, distinct visual looks and the separate inspector window. `--test-ui05` exercises the independent native offscreen surfaces and scene input, and `--render-ui05` renders a genuine synthetic PNG of the showcase to a fresh `workbench-ui05.png`. The original v0.2.0 release remains unchanged.

In the Blood UI 0.6 release, `Demo.exe --showcase` starts in Atelier. Open **Rich blocks & data** to edit a document or inspect two traces. Existing --test-ui05 and --render-ui05 command names are retained for automation compatibility and exercise/render the current showcase.
