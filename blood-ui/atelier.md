# Atelier · Blood UI 0.6

**EN.** Native controls, not prebuilt application screens. **RU.** Это нативные компоненты и материалы, а не готовые экраны или CSS внутри Windows. Старые Flat, Depth, Glass и Soft и их API сохранены.

## Material / Материал

Choose `bui.Material{house:.Press|.Relay|.Opal,dark:true,motion:true}`. Press pairs editorial typography with crisp rules; Relay adds asymmetric corners, a stepped edge and instrument ticks; Opal uses a rounded translucent-looking prismatic surface. Opal is a painted gradient, not a promise of system backdrop blur. Each house has an independent light and dark palette. `bui.inks(material)` exposes paper/ink/muted/accent/rule/reverse. Use one material across a component, rather than hard-coding theme colors.

```blood
let m = bui.Material{house:.Relay}
bui.atelier_card(mut v,"sample","INSTRUMENT / 02","Signal relay","Sample control",.Pulse,m,|mut v| {
    bui.atelier_field(mut v,"name","Label",s.name,m,|move x| Msg.Name(move x))
    bui.atelier_button(mut v,"action","Send pulse",.Bolt,m,s.engaged,.Pulse)
})
```

**RU.** Press — «типографика», строгие линии и бумага; Relay — приборные шкалы, скошенная клавиша и глубина; Opal — оптическая кромка и мягкий градиент. Значение поля, активацию и состояние кнопки хранит приложение. Параметр `engaged` в примере — текущее контролируемое состояние, не авто-переключатель.

## Icons, motion & instruments / Иконки, движение и приборы

- `bui.glyph(mut v,"icon",.Compass,24.0,bui.inks(m).accent,true)`: 16 native vector marks on a 24-point grid; round strokes scale to the requested 8–128 points. Built-in motion traces a mark or pulses its ink; disable animation per icon or set the scene preference to Instant. Decorative marks are not extra keyboard stops.
- `bui.orbit_dial(mut v,"dial","Intensity",0.62,m,|x| Msg.Value(x))`: 270° rotary control; pointer dragging, arrows and Home/End edit an app-owned ratio. The center dead zone preserves the current value.
- `bui.chapter_rail(mut v,"steps",["Capture","Measure","Compare"],1,m,|i| Msg.Pick(i))`: up to 16 numbered stops with connecting marks, active title, arrow navigation and direct activation. Fewer stops are recommended at narrow widths.
- `bui.cue_value(initial,track,elapsed_ms,reduced)` is a deterministic clock-free timeline. Cues can cut instantly, hold, interpolate linearly, smoothstep, or overshoot with a damped spring-shaped curve. Rewind or seek simply by changing elapsed time. `cue_style` maps the result to opacity/scale with a start delay; pass the host’s reduced-motion choice in the material. `stagger_reveal` instead uses the native scene's reversible spring and supplies stagger/delay by index (up to 16); intended for **decorative content**, not a substitute for mounting/unmounting accessible interactive controls.

**RU.** Круглый регулятор работает мышью и клавиатурой, шкала этапов позволяет переключаться между главами. Плавность не требует фоновых потоков: время передаёт вызывающая сторона или используется пружина сцены. Для отключённого движения передайте `motion:false` и настройте сцену на `.Instant`.

## Block-rich editor / Блочный редактор

```blood
let doc = bui.RichSheet{}
let _ = doc.add_text("A field journal")
let _ = doc.add_list(["Observe","Compare"],true)
let _ = doc.add_link("Project documentation","https://kirillsql1kaa11.github.io/blood-libs/")
let _ = doc.add_table(2,["Marker","Value","A","24"])
bui.rich_sheet(mut v,"doc",doc,bui.Material{},|move e| Msg.Block(move e))
```

Keep the document in **persistent application state** when editing, and forward `BlockEdit` messages to `doc.apply(move e)`. Paragraphs embed the existing real rich editor (grapheme-safe selection and formatting; per-paragraph undo/redo). Numbered/bulleted lists and tables use native editable cells. Use the toolbar to insert text, lists, links and tables; add/remove list items or rows, and remove whole blocks. Host-owned images: `window.upload_image` or `deck.upload_rgba` accepts selected RGBA pixels; pass the resulting image ID, logical size and alt text to `doc.add_image`. Remove nodes before releasing their texture. The Workbench supplies a generated local picture for this demo. It does not open a file chooser or read private images.

`BlockEdit.Open(index)` is a host intent, not navigation; inspect `doc.link(index)` and apply your own policy. The convenience accessor accepts HTTP(S) prefixes without spaces or line breaks; this is **not** an authorization or full URL validator. No network request or shell launch occurs. Limits: 32 blocks, 32 items/list, 12 rows × 6 columns/table, logical image dimensions 1–1024. This block editor does not implement a DOCX layout engine, automatic remote images, rich inline attachments within a paragraph, or document-wide structural undo.

**RU.** Нативные форматируемые абзацы, маркированные и нумерованные списки, редактируемые поля ссылок, настоящие картинки хоста и таблицы с изменяемыми ячейками. Переход по ссылке не выполняется библиотекой; приложение само обрабатывает запрос. История форматирования относится к конкретному абзацу.

## Multiseries explorer / Исследование рядов

```blood
let chart=bui.SeriesPlot.new(["Q1","Q2","Q3","Q4"])
let _=chart.add("Orbit",[21.0f32,18.0,26.0,32.0])
let _=chart.add("Echo",[13.0f32,16.0,13.0,18.0])
bui.series_plot(mut v,"chart",chart,bui.Material{house:.Relay},|e| Msg.Series(e))
```

Forward messages to `chart.apply(e)`; `window()`, `cursor()`, `range()` and `visible(index)` return app state. Wheel-free explicit zoom/pan/fit, legend toggles, cursor readout, click + Shift-click range selection and two keyboard-accessible endpoint sliders. Raw values must be finite and within ±1e9. Up to 4 equal-length series, 256 labels. The canvas draws a bounded 24 segments per series; the axis bounds, hit-testing and readout always use the source data. Zoom to inspect individual points. The existing `editable_chart` continues to provide line/bar/pie and per-point numeric edits.

**RU.** Сравнивайте до четырёх рядов, включайте их через легенду, приближайте участок, смотрите значение под курсором и выделяйте диапазон. Работа без мыши — кнопки и два ползунка границ. Прореживание отображения не меняет исходные значения; это не сглаживание или статистическая агрегация.

## Verify / Проверить

- `blood test blood-ui --frozen --engine native`; filter new suites with `-k bui.atelier`.
- New bilingual routes: [Atelier](https://kirillsql1kaa11.github.io/blood-libs/en/gallery/#atelier) / [RU](https://kirillsql1kaa11.github.io/blood-libs/gallery/#atelier). Web previews are interactive HTML models, not the native runtime.
- Windows x64 `Demo.exe --showcase` opens the actual Atelier; **Rich blocks & data** opens the rich sheet and interactive plot. The Workbench native CI runs the same scenes through real offscreen Windows surfaces, plus synthetic pointer/keyboard input; a hardware desktop test is separate.
