# blood-display · 0.1.0

<img src="../docs/assets/packages/display.svg" width="48" height="48" alt="">

[Русский](README.ru.md) · [Runnable consumer](qa/usage.blood.in)

Read the current Windows desktop layout to place a palette on the right monitor or choose the correct pixel size for an app preview. This library never captures a screen, moves a window, or changes the screen mode, brightness or DPI awareness of your process. No display names, serials or device handles are returned.

Use native Blood 0.0.25, Windows 8.1+ and `Dep { name:"display", allow_ffi:true }` for a workspace that includes the package. `provide {display.Host}` grants the enumeration effect. Linux/macOS return `Error.UnsupportedPlatform`: there is no fabricated single-monitor fallback. Layout geometry helpers run on any platform.

```blood
provide {display.Host} {
    let screens = display.monitors()?
    let main = display.primary(screens.view_of())
    let toolbox = display.nearest(screens.view_of(), -250, 140)
}
```

| Field / function | Interpretation |
|---|---|
| `monitors()` | Current OS snapshot; not a persistent ordering or stable IDs. An empty successful list means the OS enumerated no monitors. Failed reads, unsupported platforms and the 256-monitor safety limit raise distinct errors. Read again following a display change. |
| `bounds`, `work_area`, `primary` | Signed virtual desktop coordinates from `GetMonitorInfoW`. Work area excludes reserved desktop UI. Right and bottom are exclusive; a display to the left/above the primary has negative coordinates. Coordinates are interpreted in the caller's existing DPI context. |
| `mode` | Physical pixel dimensions from `EnumDisplaySettingsW`, plus optional integer refresh rate, bit depth, and orientation (0/90/180/270°). Missing mode details and a driver reporting its default rate are not reported as zero/1 Hz. Not an EDID panel-size reading, variable-refresh-rate stream, or list of supported modes. |
| `scale_percent`, `ui_dpi()` | [Windows-reported monitor scaling](https://learn.microsoft.com/en-us/windows/win32/api/shellscalingapi/nf-shellscalingapi-getscalefactorformonitor). At 150%, logical UI DPI is `96 × 1.5 = 144`. This is not a measurement of physical pixel density. Unavailable data returns `None`. |
| `at_point`, `nearest`, `primary`, `desktop_bounds` | Look up a monitor from a snapshot. `at_point` returns `None` in gaps; `nearest` uses the closest addressable pixel. The bounding rectangle may include gaps. Equal distances favor the primary monitor, then OS order. No monitor yields `None`. |

**Test:** `blood test --frozen --engine native -k 'display.'`. From the monorepo, `python blood-display/qa/check_windows.py` builds and runs a real Windows x64 probe for Display + SysInfo using the same LLVM-MinGW linker as the project. On Linux supply `--cc /path/to/x86_64-w64-mingw32-clang` to cross-link without claiming a Windows runtime test. Test machines may be headless or use a virtual display; a mixed-DPI physical setup is a separate manual test.
