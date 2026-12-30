# Data & forms / Данные и формы

Blood UI 0.4 · [native source](data_forms.blood) · [complete, compiled examples and tests](data_forms_tests.blood). All controls use application-owned state. Rendering does not change it.

## Editable virtual grid / Редактируемая таблица

```blood
// s.cells: Vec<str> (row-major), s.order: Vec<u64>, s.grid: bui.GridState
// Once after loading, then again when a query or a source edit changes the match:
s.order = bui.grid_index(2, s.cells, s.grid.query)
// Inside draw:
bui.editable_table(mut v, "grid", ["Name", "Value"], s.cells, s.order,
    s.grid, true, |move e| Msg.Grid(move e))
// In the Msg.Grid(e) handler:
let rebuild = e is .Query || e is .Cell
let _ = bui.apply_grid(mut s.grid, mut s.cells, 2, move e)
if rebuild { s.order = bui.grid_index(2, s.cells, s.grid.query) }
```

Rows keep their source indices across filtering, scrolling and paging. The filter searches every column by substring (case-insensitive ASCII; literal non-ASCII). Each native field edits a specific source cell; edits never write through a *display* index. To support app-specific filters/sorts, supply your own distinct, in-bounds source indices. Inserting, deleting or reordering source rows requires rebuilding the index and remapping/clearing selection. Incomplete trailing rows are ignored, never edited.

`bui.GridState{page_size:200,visible:8}` creates up to eight row subtrees, not 200. Native wheel input, up/down buttons or PageUp/PageDown on a focused row selector move the viewport. The page buttons move between groups of up to 200 rows. Filter changes return to page 1. `grid_window` returns the clamped page, contiguous range and limits without scanning. The stored data and filter index are **in memory**, not fetched lazily; virtualizing means only visible controls are built. Supported viewport size: 1–128 fixed-height rows.

В таблицу передаётся плоский массив по строкам и индекс подходящих строк. Индекс пересчитывается после загрузки, фильтра или правки, но **не** при прокрутке. После удаления/перестановки исходных строк обновите индекс и выбор. При вводе текста обновляется исходная ячейка, а не ячейка с тем же номером на текущей странице. Кнопки страниц, колесо, стрелки прокрутки и PageUp/PageDown на переключателе строки не требуют дополнительных обработчиков приложения, кроме применения `GridEdit`.

## Tree / Дерево

```blood
s.nodes = [bui.TreeNode{label:"Docs",expanded:true},
           bui.TreeNode{label:"Guide",depth:1}, bui.TreeNode{label:"API"}]
bui.tree_view(mut v,"tree",s.nodes,s.selected,true,|e| Msg.Tree(e))
// In update, for a tree rendered inside ui.key("root"):
// .Select(i) => {s.selected=.Some(i); cmds.focus(bui.tree_item_id(ui.key("root"),"tree",i))}
// .Expand{row,open} => s.nodes[row].expanded=open
```

Supply preorder nodes, roots at depth 0, depth increasing by at most one per level. Children of collapsed branches are omitted. Up/Down, Home/End choose visible entries. Right expands or moves to first child; Left collapses or chooses parent. Selection and expansion are separate. Applying the focus command above allows repeated keyboard navigation. TreeView doesn't virtualize an enormous expanded tree; the editable table is the virtual component.

Узлы передаются в прямом обходе: сначала ветка, затем её потомки. Раскрытие и выбор независимы. При выборе переводите фокус на `tree_item_id`, тогда стрелки, Home и End продолжат работу с выбранной строки.

## Date range & time / Диапазон дат и время

```blood
bui.date_range_picker(mut v,"range",s.range,true,|e| Msg.Range(e))
bui.time_picker(mut v,"time",s.time,5,true,|t| Msg.Time(t))
// .Range(e) => s.range=bui.apply_range(s.range,e)
// .Time(t) => s.time=t
```

`DateRange` has inclusive Gregorian `start` and `end` (years 1–9999). Choosing an endpoint beyond the other moves the other endpoint to the selected date. Each calendar's month arrows also move its selected date, as in the original calendar. `ClockTime` uses hours 0–23 and minutes 0–59; hour or minute buttons wrap across midnight. Minute step is clamped to 1–59. Not a time-zone converter or locale-specific date parser.

Границы диапазона включительны: если начало переносится за конец, конец сдвигается на ту же дату (и наоборот). Два календаря используют григорианское летосчисление. Время в 24-часовом формате, шаг минут настраиваемый; 23:58 + 5 минут = 00:03.

## Validation & masks / Валидация и маски

```blood
bui.validated_input(mut v,"mail","Email",s.mail,
    bui.FieldRules{required:true,kind:.Email},true,bui.FormStyle{},
    |move x| Msg.Mail(move x))
bui.masked_input(mut v,"pin","PIN",s.pin,.Pin4,bui.FormStyle{},
    |move x| Msg.Pin(move x))
```

`validate_field` returns a typed `FieldIssue` (.Ok, .Required, .Short, .Long, .Email, .Digits). Length counts Unicode scalar values after trimming outer whitespace; 0 max means unlimited, empty optional values pass. Email checks basic shape only (one @, non-empty local part, dot in domain, no ASCII whitespace); it does not verify addresses. Pass `show_errors:false` until blur/submit, or render your own translated messages from the issue. Raw text is preserved by validated fields. Masks return formatted values; `.Pin4`: 4 digits, `.IsoDate`: YYYY-MM-DD, `.Phone10`: NNN-NNN-NNNN. Only ASCII digits are accepted. Separators appear as you enter the next digit; the mask alone doesn't guarantee a valid calendar date or telephone number.

Валидатор возвращает код ошибки, не меняя исходный текст. Для своих подсказок переведите этот код и скройте стандартное сообщение. Маска, наоборот, нормализует введённое/вставленное значение. В UI маска использует штатный однострочный редактор; она не заменяет проверку действительности даты, телефона или адреса почты.

## Reproduce / Проверка и профиль

```sh
blood test --frozen --engine native -k data_forms --show-output
```

The `profile 100k` test constructs 100,000 rows × 2 columns, filters 50,000, then records 40 headless CPU redraws after 5 warmups with a 12-row viewport. It checks the last visible and first offscreen row on each jump. Outputs measured nanoseconds for filter build, median and p95 draws; no fixed performance threshold, GPU rendering, FPS or cross-machine claims. The other native scene tests perform actual field paste, keyboard navigation, wheel scroll, mouse-equivalent activation, date ordering and edit/selection integrity checks. No system window is opened.

Тест на 100 тыс. строк выводит реальные измерения для своей машины. Время создания индекса указано отдельно; медиана и p95 относятся к головному CPU-проходу без окна и GPU, **не к FPS**. Фиксированный размер сцены в тестах позволяет проверить, что за пределами окна строки действительно не созданы.
