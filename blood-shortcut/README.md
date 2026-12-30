# Blood Shortcut 0.1.0

<img src="../docs/assets/packages/shortcut.svg" width="48" height="48" alt="">

Create real local Windows `.lnk` files and inspect their stored target and
metadata without launching a process, running a shell, resolving links, loading
icons, or contacting the network. The binary codec also runs on Linux/macOS.
[Русский](README.ru.md).

```blood
fn make_shortcut() needs { std.sys.Fs } fails { shortcut.Error } {
    let link = shortcut.Shortcut {
        target:"C:\\Apps\\Report Studio.exe",
        arguments:["--open", "C:\\Reports\\Year One.xlsx"],
        description:"Open the yearly report",
        working_directory:"C:\\Reports",
        icon:"C:\\Apps\\report.ico"
    }
    shortcut.save_new("Yearly report.lnk", link)?
    let saved = shortcut.read("Yearly report.lnk")?
    assert saved.target == link.target
}
```

- **In memory:** `shortcut.encode(spec)? -> Vec<u8>`; `shortcut.decode(bytes)? -> LinkInfo`. No host capabilities. `LinkInfo.argument_line` is the stored command-line string; independently created shortcuts may use another quoting convention. We do not guess their argv.
- **File I/O:** `save_new(path,spec)?` and `read(path)?` need an explicit filename and `.Fs` (`Dep { name:"shortcut", caps:[.Fs] }` plus the same capability in the application). Saving opens the output exclusively, never replaces an existing link, and never creates directories. A mid-write storage failure can leave an incomplete **new** file. No implied Desktop/Start Menu or startup registration.
- **Windows target:** use an absolute drive-qualified path. Optional fields: description, argument vector, working directory, icon path, signed icon index, `directory:true` for folders. Titles and paths support Unicode; target paths use Unicode LinkInfo and an ASCII compatibility representation. Arguments use Windows C-runtime quoting (empty values, embedded quotes and trailing backslashes supported), **not** escaping for commands interpreted by another shell. File attributes, volume serial, size and timestamps are not probed.
- **Compatibility:** [MS-SHLLINK](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-shllink/) local LinkInfo; the reader may skip an ID list and bounds-check extra blocks but does not unpack or preserve them. Handles Unicode strings or ASCII-only legacy paths. Rejects UNC/network, virtual-shell-only, advertised/MSI and environment-target links instead of resolving them. Inspection reports the stored local target, not a guarantee of how Explorer will resolve a moved file. Limit: 1 MiB per link. The library does not write macOS aliases or Linux launchers.
- **Tests:** `blood test --frozen -k shortcut.checks --engine native`; `python blood-shortcut/qa/interop.py` builds an independent consuming project, verifies file I/O and no-clobber behavior, and on Windows cross-checks both directions using WScript.Shell COM. On Unix it recognizes the output using `file(1)`. Pass an optional .lnk copied from [Microsoft's §3.1 reference hex dump](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-shllink/4d25bbad-09b7-4322-8c0a-521d268481bb) to check that fixture too.
