# Blood Libs

Three small libraries for [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), maintained in a single workspace.

| Package | Namespace | What it does |
| --- | --- | --- |
| [blood-docx](blood-docx) | `docx` | Create DOCX documents, extract text and edit text runs in memory |
| [blood-notify](blood-notify) | `notify` | Show and remove Windows x64 notification area icons with balloon messages |
| [blood-ui](blood-ui) | `bui` | Cards, buttons, switches and animated progress bars for Blood UI |

## Quick start

Clone this repository and use [examples/main.blood](examples/main.blood) as a working example. The demo creates `blood-report.docx` in the working directory without overwriting an existing file. It can notify you through the Windows shell.

On Windows x64 install PowerShell 7, Git, Blood 0.0.25 and LLVM-MinGW with Clang 22 on PATH. The first build fetches the locked Blood packages. The desktop demo uses Direct3D 12.

```powershell
git clone https://github.com/kirillsql1kaa11/blood-libs.git
cd blood-libs
pwsh -File build.ps1
pwsh -File test.ps1
.\out\Demo.exe
```

Use `pwsh -File test.ps1 -Notify` in an interactive Windows session to also check shell registration and removal. Windows can suppress banners.

## Using a package

For a standalone project, add the dependency to `deps` in `package.blood`, then run `blood pkg lock` and commit the lockfile. Pick the subfolder with `path`. Use a commit hash in `rev` instead of `branch` for a fixed revision.

```blood
Dep {
    name: "docx"
    source: .Git {
        url: "https://github.com/kirillsql1kaa11/blood-libs.git"
        branch: "main"
        path: "blood-docx"
    }
}
```

For the Windows package use `name: "notify"`, `path: "blood-notify"` and `allow_ffi: true`. For the components use `name: "bui"`, `path: "blood-ui"` and include the official `ui` dependency as in the [demo manifest](examples/package.blood). All application and library source is Blood. Native Windows calls and the official UI backend require FFI.

## License

[MIT](LICENSE). The XML tree code was adapted from [ЕСКДЕШЕР Blood](https://github.com/kirillsql1kaa11/eskdesher-blood). Dependencies retain their own licenses.
