# Blood Notify 0.3.0

<img src="../docs/assets/packages/notify.svg" width="48" height="48" alt="">

[Русская документация](README.ru.md)

Send desktop notifications from a Blood 0.0.25 process. The modern API needs **no application window**. A logged-in desktop session and OS notification permission still matter: an accepted send is not proof that a person saw the banner.

```blood
fn finished() needs { std.sys.Process } fails { notify.NoticeError } {
    let n = notify.Notice {
        app_id: "Example.Export", title: "Export complete", body: "Three sheets saved."
    }
    let receipt = notify.send(n)?
}
```

Grant the package `Dep { name:"notify", caps:[.Process], allow_ffi:true }` and use `provide { std.sys.SystemProcess }` at the native entry point. The package uses fixed OS helpers, not a downloaded executable. On Windows replace the example ID with **your installed application's registered AUMID**, not another program's ID.

## Features by desktop

| | Windows 10/11 | Linux desktop | macOS |
|---|---|---|---|
| Basic notification | WinRT ToastGeneric | freedesktop D-Bus Notify | Notification Center via osascript |
| Custom icon and hero image | Local file URIs | Local file URI hints; server decides which to show | Unsupported |
| Actions | Up to 5; launch app-owned protocol | `send_wait_linux` returns chosen ID | Unsupported |
| Duration, sound | Short/long OS hint; default, chime, silent | Expiry and sound hints | Default duration; optional Glass sound; forced silence unsupported |
| Progress and replacing | Matching tag/group replaces the notification | ID replacement; numeric value hint plus visible text | Unsupported |
| Quiet delivery (no popup) | Notification Center only, with audio muted | Unsupported | Unsupported |
| Grouping | Group and tag | No explicit portable grouping | Unsupported |
| Deferred delivery | OS scheduling or in-process queue | In-process queue | In-process queue |

`capabilities()` describes the **compiled backend**, not current permission, system settings or a server's feature set. Unsupported combinations fail with `.Unsupported` rather than silently pretending to work. A Windows focus mode or Linux daemon may still suppress a banner or ignore hints. `.Silent` suppresses requested notification audio, not the banner; the system's Do Not Disturb setting is never changed.

### Windows: images, actions, progress, history

```blood
let n = notify.Notice {
    app_id:"Example.Export", title:"Export", body:"Writing workbook",
    tag:"export", group:"files", duration:.Long, sound:.Silent,
    icon_uri:"file:///C:/Example/icon.png", image_uri:"file:///C:/Example/hero.png",
    scheme:"blood-export", actions:[notify.Action { id:"view", label:"Open export" }],
    progress:.Some(notify.Progress { percent:25, status:"Writing" })
}
let shown = notify.send(n)?
n.progress = .Some(notify.Progress { percent:100, status:"Done" })
let updated = notify.replace(shown,n)?
```

- **Prerequisite:** use your own registered desktop app identity. For classic unpackaged protocol activation, install a Start Menu shortcut with your AUMID and toast CLSID and register your `blood-…` URI handler as part of your app's installation. The library never modifies the registry, claims a scheme, or fabricates identity. Without registration, delivery or activation can fail. The Windows bridge uses the system Windows PowerShell under `C:\Windows`, with a fixed script and separate data; user text is never interpolated into executable code.
- **Click routing:** the body launches `blood-export://notify/open`; the example button launches `blood-export://notify/view`. In your registered app, pass the **single URI argument** to `notify.activation_action(n, uri)` and switch on the returned allowlisted ID. Unknown/malformed routes or query strings return `.None`. This is protocol activation, not an in-process event handler. Never execute URI input as a command.
- **Quiet delivery:** `quiet:true` writes to Notification Center without a popup or sound; `sound:.Silent` alone only mutes a regular banner. A requested chime conflicts with quiet delivery. Linux and macOS explicitly reject `quiet:true`.
- **Timing:** `.Short` and `.Long` request Windows durations, not a guaranteed number of seconds. `schedule_windows(n, after_seconds)` requests delivery in 1 second–30 days using the OS scheduler; Windows may still drop overdue notifications. An interactive app window is unnecessary.
- **Updates:** use the returned receipt and the same nonempty tag and group (if set). Replacing submits a new toast with the same identity and suppressed popup; it can recreate a history entry if the user cleared it. This is not a guarantee of update-only-if-still-visible.
- **Inputs:** local `file:///` image URIs only (encode spaces as `%20`); 256 UTF-8 bytes for title, 2,048 for body, up to 5 uniquely identified actions, 0–100 progress, 16 ASCII characters for tag/group. Rich input is XML-escaped. `windows_xml(n)` provides a pure inspectable preview on any OS.
- [Microsoft: desktop toast prerequisites](https://learn.microsoft.com/en-us/windows/win32/shell/quickstart-sending-desktop-toast) · [images](https://learn.microsoft.com/en-us/uwp/schemas/tiles/toastschema/element-image) · [scheduling](https://learn.microsoft.com/en-us/windows/apps/design/shell/tiles-and-notifications/scheduled-toast).

### Linux / macOS

Linux delivery uses `/usr/bin/gdbus`, the current graphical session's D-Bus and a notification server. `send` returns the assigned ID; `replace` uses that ID. Do not retain IDs across daemon/session restarts. A progress status is also printed as text when the desktop has no visual progress bar. Desktop servers choose image, sound, and expiry support. No window is created.

For interactive Linux buttons use a separate `Notice` with `actions`, **no Windows tag/group/scheme**, and call `send_wait_linux(n, 30)?` on a worker, not the UI thread. This uses `/usr/bin/notify-send` with libnotify 0.8+, an action-capable daemon and a 1–300 second bound. The return is the selected ID, or `.None` if dismissed without a selection; an expired process budget returns `.TimedOut`. Standard `send` deliberately refuses Linux actions: a fire-and-forget gdbus client cannot receive a later click. [Desktop Notifications Specification](https://specifications.freedesktop.org/notification/latest-single/).

macOS uses a fixed AppleScript with separate title and body arguments in `/usr/bin/osascript`. It can display a basic notification (and optional Glass sound); macOS attributes it to the script host and controls its presentation. It rejects explicit `.Silent`: omitting a sound request is not a guarantee of silence. It does not impersonate a signed bundle or support custom buttons/images, replacement, progress, or duration. [Apple: displaying notifications](https://developer.apple.com/library/archive/documentation/LanguagesUtilities/Conceptual/MacAutomationScriptingGuide/DisplayNotifications.html).

### Queue and delayed dispatch

```blood
let q = notify.Queue {}
let ticket = q.enqueue(notify.Notice { app_id:"Example.Export",title:"Ready" }, due_ms)?
// From your event loop, using the same clock for both values:
let maybe_receipt = q.deliver_one(now_ms)?
```

The queue holds up to 256 notices in memory, ordered by deadline then insertion order. `cancel(ticket)` removes one; `take_due(now_ms)` lets a caller own transport. `deliver_one` removes the due item only after a successful send. After a timeout, do not blindly retry: a helper may already have handed off the notification. Queued items disappear on application exit; this is **not** a background daemon. Use the Windows scheduler if delivery after exit is necessary.

### Legacy Windows tray balloons

`show(hwnd,id,title,body,kind)` and `remove(hwnd,id)` are unchanged for 0.1.0 callers. Provide `notify.Shell` at the root and a valid HWND owned by your process. Kinds: `.Info`, `.Warning`, `.Error`; title/body limits 63/255 UTF-16 code units. Remove before destroying the window. Legacy balloons are not modern toasts.

### Checks

Native package tests exercise input limits, XML, command/data separation, action allowlisting, platform payloads, and queue failure semantics. A Windows-only test constructs actual WinRT objects without posting to a desktop. `python3 blood-notify/qa/linux_bus.py` from the repository root builds a clean external Blood consumer and tests send/replace against an **isolated D-Bus test server**, not the user's desktop. Requires Blood, Clang, gdbus, dbus-run-session and system Python with PyGObject. For end-to-end UI acceptance, use your own registered Windows app, a Linux desktop, and a logged-in Mac; banners and clicks depend on their settings.

## 0.3: one template API and explicit in-app navigation

```blood
let spec = notify.download_template("Example.Export","report.xlsx",5,10)?
spec.scheme = "blood-export"  // an app-owned scheme installed by the app on Windows
spec.destination = .Some(notify.Destination {screen:"downloads",argument:"report-42"})
spec.action_label = "View downloads"
let result = notify.present_template(spec,.Strict,["downloads"],30)?
```

Other templates: `Template.Message {sender,preview}`, `Template.SystemEvent {title,details}` and `Template.Download {file,percent,status}` in a `TemplateSpec`. Text is application-supplied for localization. `download_template` handles u64 byte counts and rejects zero totals and overrun. Set a destination only if you want interaction.

- `probe(app_id)` checks the user's current backend without posting: Windows queries WinRT's per-app notification setting; Linux calls the session daemon's GetCapabilities and verifies an action-capable notify-send is available; macOS checks the fixed script host, **not** per-app notification permission. No probe can guarantee that the OS will display a banner.
- `prepare_template(spec,support,policy,allowed_screens)` returns a pure inspectable Notice. `present_template` probes, prepares and sends it. Strict refuses an unsupported feature rather than silently dropping it. TextOnly permits the **specific unavailable part** to be downgraded: macOS gets percentage text, and a backend without actions may omit navigation. Delivered reports `used_fallback`. Linux progress always has readable text; whether the daemon shows a visual bar remains a desktop choice.
- Windows body/button activation is a canonical app-owned URI. Pass the single URI from the **registered** app to `resolve_template_uri(spec,uri,["downloads"])`; it resolves only an exact match to the original notification and a known screen. If you have the prepared Notice, use `resolve_uri`. A returned destination is plain data: switch explicitly on the screen and interpret the optional argument as an ID (never as an executable, path or URL). The application owns protocol registration and must retain the matching spec if it needs cold-start navigation. An app with many notices should use unique opaque argument IDs and remember their specs; URI matching is not a substitute for application authorization.
- On Linux an interactive call waits on notify-send (1–300 seconds, run off the UI thread) and returns Activated with the same typed destination, Dismissed, or a timeout error. Fire-and-forget delivery does not promise a later event. macOS does not implement click routing via osascript.
- Screen IDs: up to 40 ASCII identifier characters starting with a letter. Arguments: at most 64 ASCII letters, digits, hyphens and underscores; paths, commands, query injection and arbitrary external protocol URLs are not accepted. The library never executes route arguments.
