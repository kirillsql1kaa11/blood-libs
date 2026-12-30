# Blood UI workbench / Рабочая область Blood UI

Native `bui` components for desktop applications. They render through Blood's retained UI scene, with no HTML engine. / Компоненты рисуются нативной сценой Blood, без браузера.

## Editor / Редактор

Create the model once, keep it in your app state and forward the messages from the view. / Создайте модель один раз и передавайте ей сообщения представления.

```blood
namespace editor_demo

enum Msg { Edit(bui.EditorAction) }
struct Model { code:bui.EditorState }

fn init() -> Model { Model {code:bui.EditorState.new("fn main() {\n    true\n}")} }

fn draw(s:Model,mut v:ui.View<Msg>) {
    bui.code_editor(mut v,"source",s.code,"blood",true,|move a| Msg.Edit(move a))
}
fn on(mut s:Model,move msg:Msg,move cmds:ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    match move msg { .Edit(a) => s.code.apply(move a) }
    move cmds
}
```

- **Selection and input.** Click to position the caret, drag or Shift+click to select, or hold Shift while navigating. Arrows, Home/End, Enter, Space, Backspace/Delete and platform select-all/undo/redo shortcuts operate on the document. Unicode and committed IME text arrive as real input events. Set a range explicitly with `.Select(ui.doc.Selection {anchor:0,caret:2})`; offsets are UTF-8 bytes snapped to grapheme boundaries.
- **Highlighting and history.** The same native surface draws the caret, selected text and tokens. The official `syntax` lexer preserves state across lines: e.g. `"blood"`, `"rust"`, `"typescript"`, `"json"`, `"python"`; unknown language names use plain text. `state.document.text()` borrows the text, `.to_str()` returns an owned copy. `ui.doc` bounds history by counted edits and bytes (defaults: 64 edits, 1 MiB).
- **Limits.** This is a fixed 10-row, 80-grapheme viewport for code snippets, not a full IDE. Wheel scrolls vertically, keyboard navigation reveals the caret, and a tab displays as four spaces. No wrapping, file access, system clipboard integration or inline IME preedit; committed IME text is supported. Long prefixes are re-lexed to preserve tokenization; this release does not promise constant-time rendering at arbitrary offsets in huge files.

**По-русски.** Щелчок ставит курсор, перетаскивание и Shift расширяют выделение. Стрелки, Home/End, Enter, удаление, выделение всего текста, отмена и повтор работают в самом редакторе. Смещения в `selection` байтовые (UTF-8); эмодзи и комбинируемые символы не разрезаются посередине. Цветные токены не отдельный предпросмотр: выделение, ввод и подсветка находятся в одном поле. Окно для фрагментов кода показывает 10 строк по 80 графем, прокручивается колёсиком и следует за курсором. Встроенного обмена с системным буфером, переноса строк и отображения незавершённой IME-композиции нет.

## Panels / Панели

```blood
// Keep dock in the application model. / Храните dock в состоянии приложения.
let dock = bui.DockState {}
bui.dock_workspace(mut v,"work",dock,520.0,240.0,true,|a| Msg.Dock(a),
    |mut v| { v.label("Inspector") }, |mut v| { v.label("Document") })
// on .Dock(a): state.dock.apply(a)
```

- `dock_workspace`: dock one panel at inline start/end or bottom; undock into a floating pane **inside the same window**. The four named toolbar buttons select positions; the same app-owned content is rendered in each. Docked dividers follow the pointer during a drag. Drag the floating pane's top grip to move it; the lower grip resizes its width. Arrow keys move/resize focused grips. Floating height is 75% of the workspace. The component doesn't create OS windows or a full multi-panel docking tree.
- `split_view(mut v,key,axis,total,cross,first,dark,resize,first_body,second_body)`: simple controlled pair, committed on release or arrow key. `live_split_view(mut v,key,axis,total,cross,split_state,dark,send,first_body,second_body)`: continuous resizing, with `SplitState.apply(action)` in the update function. Axes: `.Across` / `.Down`; inputs are logical points. Both panes retain a 48 pt minimum if space permits. Give each split the actual width/height of the containing panel, not the whole window when nested.
- **По-русски.** Панель можно прикрепить к началу, концу или низу рабочей области либо открепить внутри того же окна. Потяните верхнюю ручку плавающей панели, чтобы переместить её, или нижнюю, чтобы изменить ширину. Границу панелей можно двигать клавишами. Для простого разделителя `split_view` размер фиксируется при отпускании; для непрерывного изменения используйте `live_split_view` или `dock_workspace`. Системные окна не создаются.

## Feedback / Уведомления и состояния

```blood
// In the model: a bounded FIFO queue; not an OS notification.
let queue = ui.kit.ToastQueue.new()
let id = queue.push(.Success,"Saved","report.xlsx",4000u32,true)
// In the view:
bui.toast_region(mut v,"notices",queue,true,|id| Msg.Dismiss(id))
bui.content_card(mut v,"file","Report","Saved locally",.Elevated,true,
    |mut v| { v.label("report.xlsx") })
bui.empty_state(mut v,"empty","No files","Create a file to begin","New file",true,Msg.New)
```

- Mount the toast region after the normal content inside a stack. On Dismiss call `queue.dismiss(id)`; advance `queue.tick(elapsed_ms)` from your app timer. A TTL of zero is sticky, and the default queue retains up to five. Native system banners are a separate package, Blood Notify. Card tones: `.Default`, `.Outlined`, `.Subtle`, `.Elevated`. Empty states accept an optional action: supply an empty button label to hide it.
- **По-русски.** Тосты показываются внутри приложения. Разместите слой уведомлений поверх основного содержимого, в обработчике закрытия вызовите `queue.dismiss(id)`, а из таймера вызывайте `queue.tick(elapsed_ms)`. Нулевой срок жизни оставляет тост до закрытия. Карточка принимает произвольное содержимое и один из четырёх вариантов оформления. У пустого состояния можно скрыть кнопку, передав пустую строку вместо подписи.

## Verification / Проверка

```sh
blood test blood-ui --frozen -k "bui layout" --engine native
```

Headless tests use actual scene input for dismissal, creation, splitter drag and keys, docking, floating movement, Unicode typing, selection, undo and redo. / Тесты посылают события в нативную сцену, а не только проверяют модель.
