# blood-notify

Windows x64 notification area messages through `Shell_NotifyIconW`. Use a valid window owned by your process. Reserve a unique numeric ID for each icon.

```blood
fn announce(hwnd: u64) needs { notify.Shell } fails { notify.Error } {
    notify.show(hwnd, 707, "Export", "Document saved", .Info)?
}
```

Provide `notify.Shell` at the application root. Call `notify.remove(hwnd, 707)` before destroying the window. Keep the application running long enough for the user to see the message. Reusing the same ID updates the icon.

Kinds are `.Info`, `.Warning` and `.Error`. Title and body limits are 63 and 255 UTF-16 code units. Empty strings and embedded NULs are rejected. Success means the shell accepted the request. Notification settings and Focus mode control visibility. This API does not provide Action Center history or interactive toast buttons.
