# Blood UI 0.5: rich text, charts, native windows / Редактор, графики и нативные окна

These components render with Blood's actual native UI scene. The browser gallery is a separate interactive preview; the executable showcase exercises the real implementation.

## Rich text editor / Форматируемый редактор

```blood
namespace editor_demo

enum Msg { Edit(bui.RichAction) }
struct Model { rich:bui.RichText }

fn init() -> Model { Model {rich:bui.RichText.new("Title\nEditable text")} }
fn draw(s:Model,mut v:ui.View<Msg>) {
    let root=v.open_col("root",ui.Box.fill())
    bui.rich_text_editor(mut v,"rich",s.rich,true,|move a| Msg.Edit(move a))
    v.end(move root)
}
fn on(mut s:Model,move msg:Msg,move cmds:ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    match move msg {
        .Edit(a) => {
            if a is .Toggle(_) {cmds.focus(bui.rich_input_id(ui.key("root"),"rich"))}
            s.rich.apply(move a)
        }
    }
    move cmds
}
```

This example places the editor beneath a container keyed `root`; pass its actual parent ID to `rich_input_id`. This restores editing focus after a toolbar button.

- Click/drag, Shift+arrows, Ctrl/Cmd+A select Unicode text; type or commit IME text, delete characters, use Ctrl/Cmd+B/I/U to toggle formatting. The toolbar also sends native formatting, undo and redo actions.
- `RichText.text()` exposes a borrowed UTF-8 string, `selection()` returns directional byte offsets, and `spans()` returns exhaustive disjoint half-open byte ranges plus style flags. Ranges stay on grapheme boundaries even when combining sequences join after an edit.
- Formatting is actual state, not a string decoration or mirrored HTML. Bold, italic and underline are independent. Formatting a nonempty selection adds the style to all selected clusters or removes it if every selected cluster already has it. At a collapsed caret it controls subsequent inserted text. Undo/redo restores text, formatting and selection; each stack stores up to 32 snapshots and at most 1 MiB of text + formatting bytes.
- Native italic uses real font slots; register caller-selected italic and bold-italic font files using `bui.rich_fonts(mut window, bui.RichFaces {}, italic_path, bold_italic_path)` before rendering (defaults: slots 16, 17). Windows Workbench uses the system's Segoe UI italic files. Failed registration means the model still retains italic ranges, but visual italic depends on the host's available font; the demo reports that condition. Change `rich.faces` if custom slots conflict.
- Limits: ten lines / up to 80 visible graphemes per row, wheel scroll + caret-follow. This is a lightweight native editor, not a WYSIWYG word processor; no page wrapping, image embedding, HTML, external-file opening, system clipboard integration or inline IME preedit. Input is committed UTF-8; formatted ranges are exportable through `spans()`.

**Русский:** Выделение мышью и клавиатурой, набор Unicode, жирное/курсивное/подчёркнутое оформление, история изменений текста и самих диапазонов. `RichText.spans()` возвращает диапазоны в байтах UTF-8, ограниченные границами графем. UI рисует реальные нативные узлы, включая линию подчёркивания. Для настоящего курсива зарегистрируйте два файла шрифта в слотах с помощью `bui.rich_fonts`; Workbench делает это для Segoe UI. Если шрифт недоступен, диапазоны сохраняются в модели, но визуальный курсив не гарантируется. До 32 снимков и 1 МиБ истории в каждом направлении. Редактор рассчитан на фрагменты: 10 видимых строк, до 80 графем в строке. Нет HTML, переносов по ширине страницы, изображений или доступа к системному буферу.

## Charts / Графики

```blood
let chart = bui.ChartState.new(.Bar, ["Draft","Review","Ready"], [12.0f32, 27.0, 40.0])
bui.editable_chart(mut v,"chart",chart,true,|move a| Msg.Chart(move a))
// In application's update handler: chart.apply(move action)
```

- `bui.chart(mut v,key,kind,labels,values,selected,dark,send)` is a controlled clickable chart; the caller owns the selection. `editable_chart` adds buttons for line/bar/pie, hovering readout, selection, and a numeric editing field + Apply. The tooltip readout below the native canvas reports the hovered or selected label/value.
- Pointer interaction is geometric on the actual native canvas. Each observation also has a focusable legend control for keyboard activation. Chart shapes are generated with native GPU strokes and triangles, not image assets.
- Line and bar retain negative values with a zero baseline. Pie uses only positive proportions; no-positive-value series shows an empty chart rather than invented slices. Up to 24 label/value pairs; nonfinite or out-of-range (>1e9 absolute) inputs normalize to zero on construction. Editing rejects invalid numbers without replacing the selected value. `ChartState.value(index)` reads back the authoritative data.
- **Русский:** Реальные нативные линейные, столбчатые и круговые диаграммы; наведение, выбор и изменение числа с последующей отрисовкой. Подсказка появляется в строке под графиком. Легенда доступна с клавиатуры. До 24 пар; отрицательные значения есть в линейном/столбчатом графике, круг строится по положительным долям. Некорректный ввод не портит исходное число.

## Multi-window / Несколько окон

```blood
// App and Msg are your own types. Requires ui.WindowHost at the program root.
let main = bui.WindowDeck.open<App,Msg>(11, 900.0, 680.0, "Main", App {}, true)
let inspector = bui.WindowDeck.open<App,Msg>(12, 420.0, 320.0, "Inspector", App {}, true)
defer { main.close(); inspector.close() }
loop {
    if !main.poll(8u64, draw, on) { break }
    if inspector.is_open() { let _ = inspector.poll(0u64, draw, on) }
}
```

- Each `WindowDeck<S,Msg>` owns a **distinct underlying native window, scene, independently mutable state and keyboard/pointer routing**. Use unique IDs, pump all open decks on their owning UI thread, and close every remaining deck on shutdown. `host_handle()` is an opaque Blood host handle, never an HWND. `show`, `title`, `font`, `invalidate` manage only that deck. Focus stays with the real OS window manager (not a fabricated popup and never global focus stealing). A native close or application quit closes that deck without touching siblings.
- Tests use `WindowDeck.headless` for deterministic independent state and lifecycle. `WindowDeck.offscreen` opens a genuine native GPU host without showing a desktop window; `render`, `read_pixels` and `pixel_size` support native render checks. Headless/hidden rendering is not a claim that physical desktop interactions were manually tested.
- **Русский:** Каждый `WindowDeck` владеет отдельным системным окном, сценой, состоянием и обработкой ввода. Цикл вызывает `poll` для каждого окна; закрытие одного не затрагивает остальные. Уникальные идентификаторы обязательны. Фокусом управляет ОС. `headless` подходит для моделирования событий, `offscreen` создаёт реальную нативную поверхность для проверок рендеринга.

## Verification / Проверка

```sh
blood test blood-ui --frozen -k "bui next" --engine native
```

The native tests cover Unicode formatting boundaries, formatting and text history, actual toolbar actions/selection, editable chart pointer/field actions, and independently routed window scene state. On Windows, Workbench's new `--showcase` entry opens the interactive native application, including an independently closable inspector; the noninteractive `--test-ui05` entry creates two distinct native offscreen hosts. The `--render-ui05` entry creates a new native GPU-rendered `workbench-ui05.png` in the current folder without reading screen pixels or overwriting an existing file.
