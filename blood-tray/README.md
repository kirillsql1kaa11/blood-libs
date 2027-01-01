# Blood Tray 0.2.0

<img src="../docs/assets/packages/tray.svg" width="48" height="48" alt="">

Иконка в области уведомлений Windows и штатное контекстное меню. Для **Windows x64**, Blood 0.0.25. Пакет `tray` напрямую вызывает Shell32 и User32; отдельная DLL не нужна. [English](#english)

## Подключение

В потребляющем пакете разрешите FFI для зависимости `tray`: `allow_ffi: true`. В точке входа предоставьте `provide { tray.Win32 } { ... }`. Пример ниже предполагает, что приложение уже создало своё окно, получает сообщения для него и вызывает функции на его UI-потоке. Библиотека не создаёт второе окно и не перехватывает цикл сообщений.

```blood
namespace app

fn start_icon(hwnd: u64) -> tray.Icon needs { tray.Win32 } fails { tray.Error } {
    let key = tray.Icon { hwnd, id: 1 }
    tray.add(key, tray.default_icon()?, "Blood: работает")?
    key
}

fn on_message(key: tray.Icon, message: u32, lparam: u64) -> u16 needs { tray.Win32 } fails { tray.Error } {
    let choices: [tray.MenuItem; 3] = [
        tray.item(1, "Открыть", true, false),
        .Separator,
        tray.item(2, "Выход", true, false)
    ]
    match tray.event(key, message, lparam) {
        .Some(.ContextMenu) => match tray.menu(key, choices)? {
            .Some(command) => command.id,
            .None => 0
        },
        .Some(.Activate) => 1,
        .None => 0
    }
}
```

- При создании окна вызовите `start_icon(hwnd)?` и сохраните ключ. Из обработчика его окна передавайте `message` и `lParam` в `on_message`. В примере код 1 означает «открыть», 2 означает «выйти», 0 не требует действия. Обычная обработка остальных сообщений остаётся за приложением.
- В `tray.item(id, label, enabled, checked)` первые два параметра задают уникальную команду (1–65535) и подпись; остальные управляют доступностью и галочкой. Unicode и разделители поддерживаются. Для обычного амперсанда в подписи используйте `&&`, как в системном меню. Допустимо 1–256 пунктов, хотя бы один не разделитель.
- `tray.update(key, hicon, "Готово")?` меняет иконку и подсказку. Можно передать собственный действительный `HICON` вместо `tray.default_icon()?`. Дескриптор остаётся за вызывающим кодом; стандартный общий значок освобождать не нужно. Подсказка: до 127 единиц UTF-16, без встроенного NUL.
- Когда окно закрывается, вызовите `tray.remove(key)?` **до** уничтожения HWND. После перезапуска Explorer заново вызовите `tray.add`, когда вашему обычному верхнеуровневому окну придёт сообщение, зарегистрированное через `tray.taskbar_created()?`. Используйте разные ID для иконок одного окна. Резервный номер сообщения `tray.CALLBACK` = `0x8031`; свой номер допускается из диапазона `WM_APP` (`0x8000..0xBFFF`).
- Табличка меню автоматически привязывается к границе иконки; если координаты недоступны, берётся позиция курсора. Для явных экранных координат: `tray.menu_at(key, tray.Point { x, y }, choices)?`. Закрытие без выбора возвращает `.None` (Win32 также возвращает ноль, если сама операция отслеживания не состоялась). Построение меню, некорректные данные и отказ Shell имеют отдельные ошибки. Авто-показ, группировкой и областью скрытых значков управляет Windows, не библиотека.

## English

**Blood 0.0.25 / Windows x64.** Native notification-area icons, mouse/keyboard activation and Unicode popup menus. The external package requires `allow_ffi: true`; provide `tray.Win32` at the application root. The example above is a pair of integration functions, not a standalone host. Your app owns the HWND, UI thread and message loop.

1. Once the window exists, create a `tray.Icon` key, call `tray.add(key, tray.default_icon()?, "Ready")?`, and retain the key. To show several icons under one HWND, give each a separate 16-bit ID. You may supply a borrowed custom HICON instead; its lifetime is yours. Do not destroy the library's shared default icon.
2. Forward messages received for that HWND to `tray.event(key, message, lparam)`. On `.Activate`, perform the default action; on `.ContextMenu`, call `tray.menu(key, choices)?`. Handle the returned command ID yourself. `tray.item(id, label, enabled, checked)` builds an item; `.Separator` adds a divider. IDs must be unique and nonzero. Escape literal ampersands as `&&`. Win32 returns zero both on dismissal and on failure to track the menu; both yield `.None`. Setup failures raise `tray.Error`. Menu handles are destroyed on all normal/error exits.
3. Refresh via `tray.update` and remove via `tray.remove` **before** destroying the owner window. On Explorer restart, re-add the icon on the registered `tray.taskbar_created()` message (requires a top-level window receiving broadcasts). Each successful addition negotiates version 4; if negotiation fails the package requests removal. Windows chooses whether to place the icon in overflow.
4. `tray.anchor` uses the real notification icon rectangle, falling back to the cursor. `tray.menu_at` accepts explicit screen coordinates. UTF-16 tooltips are at most 127 code units. The default application callback message is `0x8031`; pick another value in `0x8000..0xBFFF` when needed.

### Checks / Проверки

`blood test -k 'tray.' --engine native` from the workspace. Tests cover record sizes, Unicode boundaries, version-4 message decoding and menu validation. On Windows the platform test loads a shared icon, registers the Explorer-restart message and builds a real HMENU without showing an interactive popup. On other hosts it checks the explicit unsupported-platform error instead. For manual integration on a Windows desktop: open the menu by mouse and keyboard, select a command, cancel with Escape, and close the app; the icon should disappear. The Linux tests are not a visual Windows test.

Win32 references: [NOTIFYICONDATAW](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/ns-shellapi-notifyicondataw), [Shell_NotifyIconW](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shell_notifyiconw), [TrackPopupMenu](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-trackpopupmenu).

## 0.2: nested menus and animated shell badges / Вложенные меню и иконки

```blood
let menu = tray.MenuTree { nodes:[
    tray.submenu(0,20,"Notifications"),
    tray.command_node(20,1,"Quiet",true,false),
    tray.divider(0),
    tray.command_node(0,2,"Quit",true,false)
] }
let _ = menu.checked(1,true)
let command = tray.show_tree(key,menu)?
```

The root parent is 0. Declare a submenu before its children, with a unique, nonzero ID shared across submenus and commands. You can rebuild the tree on each context event, alter its nodes, or use `checked`/`enable` on an existing tree. Disabled ancestors block selection. Up to 256 nodes and eight submenu levels plus a leaf; empty submenus, ambiguous IDs and malformed labels are rejected. The real Win32 HMENU hierarchy is built from current values, owns its children and is destroyed on dismissal. Keyboard input and dismissal work the same as the plain menu. No callback or application code is run automatically.

```blood
tray.add_badge(key,.Progress {percent:0},0,"Starting")?
// Call on changes or tick from your existing UI timer.
tray.update_badge(key,.Busy,300,"Loading")?
tray.update_badge(key,.Count {value:42},900,"42 unread")?
tray.update_badge(key,.Status {health:.Ready},900,"Ready")?
```

Progress 0–100 fills a striped bar; Busy rotates in eight steps; Ready/Paused/Error use different glyphs; counters show 0–99 or 99+. The status lamp pulses with elapsed time. Supply a constant timestamp for reduced motion. The renderer produces 16×16 ARGB pixels and a valid 32-bit Windows icon resource with alpha/mask. Use `badge_pixels` or `badge_resource` for preview even outside Windows. Windows may scale the small icon for display DPI. `add_badge` and `update_badge` create temporary HICONs, submit them to Shell, then destroy them; the library starts no animation thread or timer.

По-русски: динамически соберите дерево из подменю, галочек и разделителей, затем откройте его по событию и обработайте возвращённый ID. Для кадров анимации передавайте миллисекунды из своего UI-таймера. Очистка значка по-прежнему через `tray.remove`. Как выглядит иконка в живом трее, зависит от Windows Explorer и настроек пользователя.

Independent check: `python blood-tray/qa/check_badges.py` (Blood + Pillow). It compiles a fresh public client and decodes the rendered “42” as an actual ICO, including pixel orientation and alpha. With `--cc /path/to/x86_64-w64-mingw32-clang` the script cross-links instead of executing. The Windows native unit test separately inspects the actual submenu/check mark and HICON; no interactive popup is shown in CI.
