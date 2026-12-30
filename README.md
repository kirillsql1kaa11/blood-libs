<div align="center">
  <img src="assets/logo.svg" width="104" height="104" alt="Blood Libs logo">
  <h1>Blood Libs</h1>
  <p>Create Word documents, send Windows notifications and build desktop interfaces in <a href="https://github.com/anomalyco/blood">Blood</a>.</p>
  <p><a href="https://kirillsql1kaa11.github.io/blood-libs/">Documentation (RU)</a> · <a href="https://kirillsql1kaa11.github.io/blood-libs/en/">Documentation (EN)</a> · <a href="https://kirillsql1kaa11.github.io/blood-libs/gallery/">UI gallery</a> · <a href="https://kirillsql1kaa11.github.io/blood-libs/benchmarks/">Benchmarks</a> · <a href="https://kirillsql1kaa11.github.io/blood-libs/changelog/">Changelog</a> · <a href="CHANGELOG.md">Change log source</a></p>
  <a href="https://github.com/kirillsql1kaa11/blood-libs/releases/latest/download/Demo.exe"><img src="https://img.shields.io/badge/Download_demo-Windows_x64-e32948?style=for-the-badge" alt="Download the Windows x64 demo"></a>
  <p>
    <a href="https://github.com/kirillsql1kaa11/blood-libs/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/release-v0.1.0-24242e" alt="Release v0.1.0"></a>
    <a href="https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.2.0"><img src="https://img.shields.io/badge/blood--ui-v0.2.0-e32948" alt="Blood UI v0.2.0"></a>
    <a href="https://github.com/anomalyco/blood/releases/tag/v0.0.25"><img src="https://img.shields.io/badge/Blood-0.0.25-e32948" alt="Tested with Blood 0.0.25"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-18745b" alt="MIT license"></a>
    <a href="https://github.com/kirillsql1kaa11/blood-libs/actions/workflows/ci.yml"><img src="https://github.com/kirillsql1kaa11/blood-libs/actions/workflows/ci.yml/badge.svg?branch=main" alt="Automated checks"></a>
  </p>
</div>

| Package | Namespace | Version | What it does |
| --- | --- | --- | --- |
| [blood-docx](blood-docx) | `docx` | 0.1.0 | Create DOCX documents, extract text and edit text runs in memory |
| [blood-notify](blood-notify) | `notify` | 0.1.0 | Show and remove Windows x64 notification area icons with balloon messages |
| [blood-ui](blood-ui) | `bui` | 0.2.0 | Native form controls, navigation, loaders, motion, and configurable surfaces |

## Try all three in one app

<p align="center">
  <img src="assets/themes.gif" width="442" alt="The Blood Libs demo switching between dark and light themes">
</p>
<p align="center"><a href="assets/dark.jpg">Dark screenshot</a> · <a href="assets/light.jpg">Light screenshot</a> · <a href="examples/main.blood">Demo source</a></p>

[Download Demo.exe](https://github.com/kirillsql1kaa11/blood-libs/releases/latest/download/Demo.exe) to a writable folder on Windows x64 with Direct3D 12. The demo runs locally without Word or a Blood installation. Its interface is in Russian.

1. Switch the theme with **Тёмная тема** and turn Windows notifications on or off with **Уведомления Windows**.
2. Click **Создать DOCX** to create `blood-report.docx` in the working directory.
3. Open the file to see the heading and edited text. To run the demo again, rename the file first. The demo never overwrites it.

## Native UI showcase

After building the current Windows demo, launch `./out/Demo.exe --showcase` to explore a native form, navigation, drag-and-drop, loaders and material effects. The [web gallery](https://kirillsql1kaa11.github.io/blood-libs/gallery/) is a browser preview of the same APIs.

## Examples

### Create and edit a DOCX in memory

```blood
fn report() -> Vec<u8> fails { docx.Error } {
    let doc = docx.Document.new()?
    doc.heading("Project notes", 1)?
    doc.paragraph("Status: draft")
    let changed = doc.replace("draft", "ready")
    doc.bytes()?
}
```

[Document API and limits](blood-docx) · Text replacement operates inside individual Word text elements.

### Notify a Windows user

```blood
fn saved(hwnd: u64) needs { notify.Shell } fails { notify.Error } {
    notify.show(hwnd, 707, "Export", "Report saved", .Info)?
}
```

Provide `notify.Shell` at the application root. Keep the window alive and call `notify.remove(hwnd, 707)` before closing it. [Notification lifecycle](blood-notify)

### Add a progress bar and action button

```blood
@derive(Copy, Eq) enum Msg { Export }

fn panel(mut v: ui.View<Msg>, dark: bool) {
    bui.progress(mut v, "progress", 0.75, 280.0, dark)
    bui.primary(mut v, "export", "Export", dark, true, .Export)
}
```

[Component reference](blood-ui) · Progress uses a spring transition when the value changes.

## Using a package

### Unified installer (CLI)

Clone Blood Libs and run its installer with Python 3.8+ and Blood 0.0.25 available on PATH. The target must already be a standalone Blood project with a `package.blood` manifest.

```shell
git clone https://github.com/kirillsql1kaa11/blood-libs.git
cd blood-libs
python installer/blood_libs.py list
python installer/blood_libs.py install blood-docx blood-notify --project ../my-app
python installer/blood_libs.py install all --project ../my-app --dry-run
```

Use `docx`, `notify`, `bui` or their full package names. The installer uses Blood's package manager and the latest reviewed tag for each package (`v0.1.0` for docx/notify, `blood-ui-v0.2.0` for UI); UI also installs the official `ui` dependency with the necessary capabilities. `--dry-run` previews an installation without applying it. The installer keeps existing dependency pins, refuses conflicting versions and only writes the manifest and lockfile after successful resolution. Workspace-root installation is not supported. Use `--version v0.1.0` for the original packages, or `--version 0.2.0` when installing only blood-ui. Use `--blood PATH` to select the compiler and `--offline` to use an already populated cache.

### Manual installation

For a standalone project, add the dependency to `deps` in `package.blood`, then run `blood pkg lock` and commit the lockfile. Pick the subfolder with `path`. Use a commit hash in `rev` instead of `tag` for a fixed revision.

```blood
Dep {
    name: "docx"
    source: .Git {
        url: "https://github.com/kirillsql1kaa11/blood-libs.git"
        tag: "v0.1.0"
        path: "blood-docx"
    }
}
```

For the Windows package use `name: "notify"`, `path: "blood-notify"` and `allow_ffi: true`. For the current UI components use `name: "bui"`, `path: "blood-ui"` and `tag: "blood-ui-v0.2.0"`, and include the official `ui` dependency as in the [demo manifest](examples/package.blood). All application and library source is Blood. Native Windows calls and the official UI backend require FFI.

## Build and test

On Windows x64 install PowerShell 7, Git, Blood 0.0.25 and LLVM-MinGW with Clang 22 on PATH. The first build fetches the locked Blood packages. The desktop demo uses Direct3D 12.

```powershell
git clone https://github.com/kirillsql1kaa11/blood-libs.git
cd blood-libs
pwsh -File build.ps1
pwsh -File test.ps1
.\out\Demo.exe
```

Use `pwsh -File test.ps1 -Notify` in an interactive Windows session to also check shell registration and removal. Windows can suppress banners.

## Automated checks and benchmarks

[GitHub Actions](https://github.com/kirillsql1kaa11/blood-libs/actions/workflows/ci.yml) builds the native demo on Windows x64 with Blood 0.0.25 and LLVM-MinGW, including a non-interactive native UI showcase test. Linux runs the full native component unit suite and studio interaction test, and Chromium checks both web galleries. Direct notification delivery remains an optional interactive test (`-Notify`).

Run the native DOCX performance suite with PowerShell 7 from the repository root:

```powershell
pwsh -File benchmark.ps1 -Warmup 2 -Samples 7
```

The report at `out/benchmark-results.json` contains raw samples, medians, units, fixture size, compiler and machine information. It measures DOCX creation, opening, text replacement and serialization with 8 and 64 paragraphs; every sample is validated. CI publishes its JSON as the `blood-benchmarks-windows-x64` artifact. The native UI and system notification delivery are not benchmarked by this suite.

## Roadmap

Planned work, open to feedback:

- **DOCX** — tables, images and replacement across adjacent text runs.
- **Notify** — a reusable notification owner for command-line programs.
- **UI** — further native controls and refinements to the 0.2 component set.
- **Tooling** — compatibility checks for newer Blood releases.

[Request a feature or report an issue](https://github.com/kirillsql1kaa11/blood-libs/issues). Include your Blood version, OS and a minimal example.

## License

[MIT](LICENSE). The XML tree code was adapted from [ЕСКДЕШЕР Blood](https://github.com/kirillsql1kaa11/eskdesher-blood). Dependencies retain their own licenses.
