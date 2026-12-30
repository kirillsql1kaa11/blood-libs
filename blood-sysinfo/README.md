# blood-sysinfo · 0.1.0

<img src="../docs/assets/packages/sysinfo.svg" width="48" height="48" alt="">

[Русский](README.ru.md) · [Runnable Blood example](qa/usage.blood.in)

Read CPU utilization, memory, filesystem space and power for a dashboard or status bar. No accounts, serial numbers, process lists or file contents. No background polling, configuration changes or administrator privileges. Requires Blood 0.0.25’s native engine and `Dep { name:"sysinfo", allow_ffi:true }` in a workspace using this package.

```blood
provide {sysinfo.Host} {
    let now = sysinfo.snapshot()
    if now.memory is .Some(m) { /* m.available_bytes, m.total_bytes */ }
    let project_volume = sysinfo.volume(".")
}
```

| API | Meaning |
|---|---|
| `snapshot().cpu` | Process architecture; optional number of online logical processors and aggregate `CpuTime { total, idle }`. |
| `busy_percent(before, after)` | CPU busy as `Option<f64>` from 0 to 100. Take two CPU samples on the same host, e.g. 250 ms apart. A single sample is not a percentage. A zero interval, nonmonotonic counters or inconsistent deltas yield `None`. |
| `snapshot().memory` | Physical RAM `Capacity { total_bytes, available_bytes }`; the available figure is an OS estimate, not the sum of free and used by processes. |
| `snapshot().storage`, `volume(existing_directory)` | Space on the current filesystem, or the one holding your UTF-8 path. Available space respects quota/reserved blocks as reported by the OS. Does not enumerate disks, scan directories or contact arbitrary volumes. An explicitly supplied path can be on a network mount; do not query remote paths on the UI thread. |
| `snapshot().battery` | Optional `Battery { present, percent, charging, on_ac }`. Missing sensors are `None`, not zero charge. An installed battery, no battery, and unavailable information are distinct. |

Windows uses Kernel32. All-group CPU counts remain available on multi-group systems, but their aggregate time is **unavailable** because [GetSystemTimes](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getsystemtimes) only samples one group. Linux reads the aggregate `/proc/stat` line, `MemAvailable` from `/proc/meminfo`, and system batteries through sysfs; iowait is counted as idle and guest ticks aren't counted twice. Host and container resource quotas are not interchangeable. macOS uses Mach CPU/VM counters, hardware memory size, and [IOKit power-source state](https://github.com/apple-oss-distributions/IOKitUser/blob/main/ps.subproj/IOPSKeys.h). Its available-memory estimate is free + inactive pages; it is not the memory-pressure indicator. On Linux/macOS, percentage is unknown with more than one system battery rather than incorrectly averaging incomparable capacities. The API does not expose a process list, CPU model name, temperature, or per-core load.

From the monorepo: `blood test --frozen --engine native -k 'sysinfo.'`. On Linux: `python3 blood-sysinfo/qa/test_linux.py` additionally checks real and fixture procfs/sysfs data and a UTF-8 volume path. Copy the [example](qa/usage.blood.in) into an app whose manifest permits `.Stdio` and `.Clock` to print actual readings. All data stays local unless your app explicitly exports it.
