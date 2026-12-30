# Loading indicators & surfaces / Загрузка и оформление

These widgets use Blood UI 0.0.25's native canvas and box styles, not HTML or image assets. A loading indicator is indeterminate: it says that work is in progress, not how much is done. Use the existing `bui.progress` when you know the fraction.

Все индикаторы рисуются нативно. Они показывают ожидание, а не процент готовности. Если известен прогресс операции, используйте `bui.progress`.

## Loaders / Индикаторы

```blood
bui.loader(mut v, "saving", bui.LoaderSpec {
    kind: .Dots, size: 24.0, animate: true
}, dark)
v.text("saving-label", "Saving…", v.style(ui.Style {}))
```

| `LoaderKind` | Native appearance / Что видно |
| --- | --- |
| `.Spinner` | Rotating open arc / вращающаяся дуга |
| `.Dots` | Three softly breathing dots / три плавно пульсирующие точки |
| `.Bars` | Short columns rising at different speeds / три растущих столбика |
| `.PulseRing` | Ring filling over a stationary track / заполняющееся кольцо |
| `.Skeleton` | Three pulsing placeholder lines / три пульсирующие строки |
| `.Sweep` | A short segment crossing a quiet track / бегущая полоска |

`size` controls the height in points (default 24; positive finite inputs clamp to 8–256). Dots, Skeleton and Sweep are wider than tall. Set `ink: .Some(ui.Color.from_rgb(0xe22946u32, 1.0))` to replace the theme accent. Stable keys keep the layout steady; native paint time advances the motion without a timer or repeated application messages.

`animate: false`, `ui.MotionPref.Reduced` and `.Instant` produce a static silhouette. The glyph is decorative: pair it with localized status text and, if useful, call `v.describe_live_polite()` immediately after that text. Announce real state changes, not animation frames.

Размер задаётся в точках. Цвет меняется через `ink`. При уменьшенной анимации (`.Reduced`, `.Instant`) или `animate: false` индикатор неподвижен. Рядом разместите понятный текст: одна анимация не объясняет экранному диктору, что происходит.

## Surfaces / Поверхности

```blood
bui.surface(mut v, "summary", bui.SurfaceSpec {
    kind: .Gradient, radius: 16.0,
    from_color: .Some(ui.Color.from_rgb(0x532132u32, 1.0)),
    to_color: .Some(ui.Color.from_rgb(0x211c22u32, 1.0)),
    vertical: false, shadow: 0.25, shadow_blur: 14.0, shadow_dy: 4.0
}, dark) { mut v =>
    v.text("title", "Release notes", v.style(ui.Style {}))
}
```

- **Solid:** a themed fill and border. **Gradient:** two real color stops, horizontal or vertical. **Glass:** an inline translucent tint and contrasting rim by default.
- `radius` sets all four corners. `radii: .Some(ui.CornerRadii.new(12.0, 12.0, 2.0, 2.0))` overrides them clockwise from the top left. `pad` and `gap` adjust spacing. `shadow` is opacity from 0 to 1; `shadow_blur` and signed `shadow_dy` are points.
- `bui.surface_style(spec, dark)` returns a native `ui.Style` for your own containers. `bui.surface` puts that style on a content-height column. For a page change, use `bui.page` with a different stable page key.
- To opt in to a nonblocking **macOS overlay**, set `kind: .Glass, frost: 0.7`. The macOS host can blur the backdrop of that overlay; Windows and Linux retain the inline tint/rim and do **not** simulate backdrop blur. Keep `frost: 0.0` for consistent inline ordering across hosts.

`.Solid` задаёт однотонную поверхность, `.Gradient` плавно смешивает два цвета, `.Glass` использует полупрозрачную заливку и обводку. Скругление настраивается сразу для панели или отдельно для каждого угла; положение, размытие и непрозрачность тени задаются независимо. Настоящее размытие фона (`frost > 0`) доступно на поддерживаемом оверлее macOS. На Windows и Linux это **прозрачная поверхность без размытия фона**. Со значением `frost: 0.0` поверхность остаётся в обычном потоке на всех платформах.

## Application appearance and motion

Resolve preferences once at startup and again when the app regains focus or the OS signals a preference change. Store the resolved value in app state, not inside a per-frame paint loop. Taking an injected snapshot makes tests, previews and multi-window apps deterministic.

```blood
namespace demo

pub fn app_skin() -> bui.ResolvedAppearance needs { bui.AppearanceHost } {
    let prefs = bui.Appearance {
        mode: .System, fallback_dark: true, radius: 12.0,
        accent: .Some(ui.Color.from_rgb(0xe22946u32,1.0))
    }
    bui.resolve_appearance(prefs,bui.detect_appearance())
}
```

- `.System` follows a known OS colour preference; `.Light` or `.Dark` overrides it. Missing information uses `fallback_dark` (default: light). Supply `light_palette`/`dark_palette` for fully custom colours; a separate accent override wins. Themes are immutable values: one set per app or window, no hidden singleton. `skin.palette.theme()` returns a native `ui.Theme`.
- Windows reads AppsUseLightTheme and the client-area animations setting; macOS reads the global defaults and NSWorkspace's Reduce Motion setting. Linux queries the XDG desktop portal, then GNOME's colour scheme/animation preferences when available. No subprocess, display server, or particular theme service is required. An unsupported/headless host returns unknown options rather than inventing preferences. This is a snapshot API, not an OS notification subscriber.
- App or system reduced motion wins. On startup and after settings changes, call `bui.apply_appearance(mut scene, skin)` to disable animation across the scene, including existing pages and loaders. To install your own policy (for example `ui.MotionPref.Reduced`), use `scene.prefer` instead. For pre-0.3 widgets pass `skin.dark`; their legacy dark/light colours do **not** silently adopt a custom palette.
- `bui.themed_surface(mut v, key, skin, spec, body)` uses the resolved palette and radius with existing solid, gradient, shadow and glass options. Per-corner radii in `spec.radii` still override the shared radius. No unsupported-platform background blur is implied.
- `bui.appear(mut v, key, skin, body)` animates entry/exit of a keyed group. `bui.page(mut v, page_key, skin.reduce_motion, body)` crossfades existing page content. Draw conditional content with stable, distinct keys. `bui.spring_value(mut v, key, target, skin)` returns a native, retargetable spring sample; use it for scale/width/paint. Its first sample is the target; motion-disabled scenes snap.
- `bui.motion_button(mut v,key,label,skin,move msg)`: hover fades, pressed feedback is immediate, Enter/Space activate. For **animated press and release**, use `bui.press_button(mut v,key,label,held,skin,|gesture| AppMsg.Button(gesture))`. Keep `held` in app state: set it on `.Held`, clear it on `.Released { activate }` or `.Cancelled` (also when unmounting/disabling the control). Execute the action only on `.Released { activate: true }` or keyboard/accessibility `.Activate`. The two activation paths are mutually exclusive.

## Настройки оформления

Храните один `bui.Appearance` в состоянии приложения. Выберите `.System`, `.Light` или `.Dark`, задайте свои палитры, акцент и скругление. `bui.detect_appearance()` читает реальные настройки ОС при наличии сервиса; для снимка без информации используется `fallback_dark`. Не вызывайте его при каждой отрисовке: достаточно при запуске и при изменении настроек/возврате фокуса. Для всего окна примените `bui.apply_appearance(mut scene, skin)`: системный или пользовательский запрет анимаций имеет приоритет. Старые компоненты с параметром `dark: bool` сохраняют свои цвета; новую палитру принимают `themed_surface` и анимированные кнопки. У `press_button` уход указателя за границу перед отпусканием не вызывает нажатие. На Linux и Windows стеклянная поверхность остаётся полупрозрачной, без обещания размытия фона.
