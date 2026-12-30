# Navigation and overlays / Навигация и оверлеи

`namespace bui` · Blood 0.0.25 · native desktop controls, not web views. Each control takes a stable key and the application’s typed messages. The host draws the current state; its update handler changes the state before the next frame.

| Call after `mut v` | Native options | Interaction |
| --- | --- | --- |
| `modal(key, open, title, variant, dark, close, body)` | `.Center`, `.Sheet` | The centered dialog or bottom sheet blocks the content behind it. Escape and backdrop activation send `close`. Render a visible close or confirm button in `body`. |
| `tabs(key, labels, active, variant, dark, pick)` | `.Underline`, `.Pill` | Each button sends its zero-based index to `pick`. Only the active index is marked selected. Stable ordering preserves identities; empty lists emit nothing. |
| `side_nav(key, open, title, labels, active, variant, dark, close, pick)` | `.Left`, `.Right` | Scrollable navigation with selected state, heading and close button. Selecting a link calls `pick`; Escape, the backdrop and the close button send `close`. |
| `drag_pair(key, item_label, target_label, second, variant, dark, on_transfer)` | `.Across`, `.Down` | One item moves between two slots. Release over the other slot to transfer. An outside release or cancelled drag does nothing. Click the empty slot or focus a slot and activate it to move without dragging. |
| `page(page_key, reduced_motion, body)` | Native fade or immediate | Give each destination a different, stable key. The entering and leaving pages fade using the scene clock. Passing `true` disables the transition; the host can also run the entire scene in instant motion mode. |

Put modals and navigation drawers last inside a viewport-sized stack, outside scrolling content. Make the host close other overlays before opening a new one. The app owns open/selected/position state and can restore keyboard focus to the launcher after dismissal. Dragging here transfers an item **within the application**; it does not accept desktop files or export to other applications.

## Пример / Example

```blood
namespace demo_nav

@derive(Copy, Eq)
enum Msg { Choose { index: u64 }, Transfer, Close }

@derive(Copy)
struct Model {
    active: u64 = 0
    second: bool = false
    nav_open: bool = false
    reduce_motion: bool = false
}

fn draw(s: Model, mut v: ui.View<Msg>) {
    let host = v.open_stack("root", ui.Box.fill())
    let main = v.open_col("main", ui.Box.fill())
    bui.tabs(mut v, "sections", ["Overview", "Files"], s.active, .Underline, true,
        |i| Msg.Choose { index: i })
    bui.page(mut v, if s.active == 0 { "overview" } else { "files" }, s.reduce_motion, |mut v| {
        if s.active == 0 {
            v.text("intro", "Overview", ui.StyleId.none())
        } else {
            bui.drag_pair(mut v, "transfer", "Draft", "Move here", s.second, .Across, true, .Transfer)
        }
    })
    v.end(move main)
    bui.side_nav(mut v, "drawer", s.nav_open, "Sections", ["Overview", "Files"], s.active,
        .Left, true, .Close, |i| Msg.Choose { index: i })
    v.end(move host)
}

fn update(mut s: Model, move msg: Msg, move cmds: ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    match msg {
        .Choose { index } => { s.active = index; s.nav_open = false }
        .Close => s.nav_open = false
        .Transfer => s.second = !s.second
    }
    cmds
}
```

**По-русски.** Открытое окно, выбранную вкладку и позицию перетаскиваемого элемента хранит приложение, а не библиотека. Передайте сообщения закрытия и выбора в обработчик модели. Для модального окна есть центральный диалог и нижняя панель; для боковой навигации выбирается левый или правый край. Обе панели закрываются по Escape или нажатию на фон. У вкладок два оформления: подчёркивание и выделение плашкой. Чтобы страницы плавно сменяли друг друга, передавайте каждой собственный постоянный ключ в `bui.page`; для пользователя с отключённой анимацией задайте `reduced_motion: true`. Перетаскивание работает в обе стороны внутри приложения, по горизонтали или по вертикали. Файлы с рабочего стола не поддерживаются; тот же перенос доступен с клавиатуры или по нажатию на пустую ячейку.
