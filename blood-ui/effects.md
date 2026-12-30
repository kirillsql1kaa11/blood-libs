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
