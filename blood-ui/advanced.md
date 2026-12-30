# Blood UI · Catalog controls / Компоненты каталога

Native `bui` views for Blood 0.0.25. [API source](advanced.blood) · [native interaction tests](advanced_tests.blood) · [runnable Studio example](../examples/ui_showcase.blood)

**English.** In Studio, open **Advanced**, type `documents` to narrow the package table, select a column heading to sort, then press **Ctrl+K** (**Cmd+K** on macOS) and type `transfer` to navigate. The calendar and RGB picker below the table edit the selected date and color. The gallery is a browser preview; these controls build a native `ui.View` without HTML or JavaScript.

**Русский.** Откройте **Advanced** в нативном Studio. Введите `documents`, чтобы оставить в таблице только библиотеки для документов. Нажмите заголовок колонки для сортировки. Через **Ctrl+K** (на macOS **Cmd+K**) введите `transfer` и нажмите Enter, чтобы перейти в другой раздел. Дата и цвет меняются под таблицей. В браузере доступно превью, а приведённые ниже функции работают в самом приложении Blood.

| API | Input / Ввод | Result / Результат |
| --- | --- | --- |
| `context_menu` | Secondary click, trigger activation or focused **Shift+F10** | Emits `show`; **Esc** emits `close`; choosing a menu item returns its original index. |
| `tooltip` | Hover the trigger, or activate it to toggle the passed `pinned` state | Shows the help text. The trigger exposes the hint to accessibility clients. |
| `calendar` | Previous/next month; activate a day | Returns the selected `CalendarDate`. Month navigation **changes the date**, clamping the day to the end of the destination month. |
| `color_picker` | Three RGB sliders; drag, arrows, Home/End | Emits an `RgbEdit` for exactly one channel, in 0–255. Apply it to the latest color with `apply_rgb`. |
| `sort_table` | Activate a column heading | Returns `TableSort`; render the same rows with that state. Clicking the active heading reverses it. |
| `search_bar` | Type/paste, or activate the clear button | Emits a new owned UTF-8 string or the separate clear message. The app decides what to filter. |
| `avatar`, `badge` | Initials or registered `ui.ImageId`; status text | Circle/rounded avatar; badge tones Neutral, Accent, Ok, Warn, Danger, Link. Does not download images. |
| `accordion` | Activate its title | Emits toggle; the body exists only while expanded. Pass separate state to allow more than one open. |
| `skeleton` | `.Article` or `.Profile` | A static multiline placeholder, with an avatar slot in Profile. For an animated placeholder see [the existing Skeleton loader](effects.md). |
| `command_palette` | Ctrl/Cmd+K; type, Enter on the query, or activate a result; Esc | Opens a modal, filters command labels and returns the **original command index**. On opening, focus its field as shown below. |
| `toolbar` | Activate an action; optionally supply an active index | Emits the selected index. Pass `.None` if actions are independent, not selectable modes. |

**Модель состояния.** Укажите устойчивый ключ для каждого виджета. Обработчик приложения хранит выбор, текст и флаги открытия; виджеты отдают сообщения. Правый клик и Shift+F10 действуют на видимую кнопку контекстного меню. Выбор команды закрывает меню или палитру в обработчике приложения. Подсказка появляется при наведении; с клавиатуры её можно закрепить нажатием. Форму аватара, тон бейджа и тип заглушки выбирает приложение.

### Example: independent edits to an RGB value / Цвет по каналам

```blood
namespace color_example

enum Msg { Edit(bui.RgbEdit) }
struct Model { rgb:bui.RgbValue=bui.RgbValue {r:185,g:30,b:65} }

fn draw(s:Model,mut v:ui.View<Msg>) {
    bui.color_picker(mut v,"accent",s.rgb,true,|edit| Msg.Edit(edit))
}

fn update(mut s:Model,move msg:Msg,move cmds:ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    match msg { .Edit(edit) => s.rgb=bui.apply_rgb(s.rgb,edit) }
    move cmds
}
```

### Data contracts / Правила работы с данными

- **Calendar.** Gregorian years 1–9999, Monday-first; no timezone or system clock. Invalid dates are clamped by `calendar_date`. Previous/next are disabled at the outer month limits. **Календарь:** переход с 31 января на февраль выбирает 28-е либо 29-е число; дни и кнопки доступны с клавиатуры.
- **Table.** Supply headers and a flat row-major list: `["UI","Interface","DOCX","Documents"]` with two headers is two rows. A trailing incomplete row is ignored. Zero columns yield no rows; an invalid sort index preserves input order. Sorting is stable, textual, and case-sensitive, not numerical or locale-aware. **Таблица:** значение «10» сортируется как текст, не число. Для числовой или локализованной сортировки подготовьте данные в модели приложения и отрисуйте собственное представление.
- **Filtering.** `search_matches` ignores case for ASCII letters and compares other UTF-8 bytes exactly; it does not transliterate or normalize Unicode. **Поиск:** «DOCX» совпадает с «docx»; регистр кириллицы автоматически не меняется.
- **Command palette.** Render it as the last active overlay in a window-sized stack. In the open-message handler clear the query, set the open flag and call `cmds.focus(bui.command_query_id(ui.key("root"),"palette"))`, substituting your actual surrounding scope and palette key. Any focused result can be activated directly by keyboard. **Палитра:** Enter в поле поиска выбирает первое совпадение, Escape закрывает окно, выбор возвращает индекс в исходном списке. Действия выполняет приложение, не библиотека.

Run the suite / Проверка:

```sh
blood test --frozen -k 'bui advanced' --engine native
blood test --frozen -k 'native component studio' --engine native
```
