# Blood XLSX 0.4.0

<img src="../docs/assets/packages/xlsx.svg" width="48" height="48" alt="">

**RU** · Нативная библиотека Blood для создания и редактирования обычных книг Excel `.xlsx`. Работает с реальными ZIP/XML-пакетами, без Excel, COM, FFI или доступа к файловой системе. Чтение и запись файла остаются за приложением.

**EN** · A pure Blood library for creating and editing ordinary Excel `.xlsx` workbooks. It reads and writes real ZIP/XML packages. No Excel installation, COM, FFI or filesystem capability is required by the library; the caller handles file I/O.

## Пример / Example

```blood
let book = xlsx.Workbook.new("Расходы")?
let summary = book.add_sheet("Итого")?
book.set_text(0, "A1", "Такси")?
book.set_number(0, "B1", 350.5)?
book.set_bool(0, "C1", true)?
book.set_formula(summary, "A1", "SUM('Расходы'!B1:B10)")?

let file = book.bytes()?
let edited = xlsx.Workbook.open(file)?
let expenses = edited.sheet_index("Расходы")?
edited.set_number(expenses, "B1", 400.0)?
let value = edited.cell(expenses, "B1")?
let updated = edited.bytes()?
```

В программе с `std.sys.Fs` / When the host has `std.sys.Fs`:

```blood
let input = std.sys.Fs.read("report.xlsx")?
let book = xlsx.Workbook.open(input)?
book.set_text(0, "A1", "Updated")?
std.sys.Fs.write("report-edited.xlsx", book.bytes()?)?
```

### API

| Метод / Method | Результат / Behaviour |
| --- | --- |
| `Workbook.new(first_sheet)`, `Workbook.open(bytes)` | Новая книга с одним листом либо открытие существующей / Create a one-sheet book or open an existing package. |
| `sheet_count()`, `sheet_name(index)`, `sheet_index(name)`, `add_sheet(name)` | Индексы с нуля; имена уникальны без учёта регистра / Zero-based indices; names must be unique ignoring case. |
| `cell(sheet, address)` | `Cell.Empty`, `.Text`, `.Number`, `.Boolean`, `.Formula`, `.DateIso`, `.ErrorValue`. Число возвращается строкой в исходной десятичной записи, дата с числовым форматом остаётся числом / Numeric results retain their decimal representation; date-formatted numbers remain numbers. |
| `set_text`, `set_number`, `set_bool`, `set_formula`, `clear` | Изменяют содержимое одной ячейки, не снимая стиль / Replace the cell content, not the existing style. |
| `bytes()` | Сериализация в `Vec<u8>` / Serialize to XLSX bytes. |

Адреса от `A1` до `XFD1048576`. Текст, начинающийся с `=`, остаётся текстом; формулы задаются отдельно, **без ведущего `=`**, в синтаксисе OOXML (английские имена функций). Для вычисления поддерживаемых формул см. раздел 0.4 ниже. Исправленная книга помечается для пересчёта приложением, устаревшая цепочка вычислений удаляется. Не записывайте непроверенный пользовательский ввод через `set_formula`.

Addresses range from `A1` to `XFD1048576`. Text starting with `=` stays text. Supply formulas **without a leading `=`**, in OOXML syntax with English function names. Use the optional Blood engine below to calculate supported formulas. After edits the workbook requests recalculation in the spreadsheet application, and any old calculation chain is discarded. Do not pass untrusted text to `set_formula`.

### Оформление и данные / Formatting and data

```blood
let w = xlsx.Workbook.from_csv("Monthly", "Month,Label\r\nJan,A\r\nFeb,B", ",")?
w.set_number(0, "B2", 12.5)?
w.set_number(0, "B3", 9.0)?
let money = w.add_style(xlsx.CellStyle { font_name:"Aptos", size:12.0,
    bold:true, font_rgb:"553311", fill_rgb:"FFF4DC", border_rgb:"B88739",
    number_format:"#,##0.00" })?
w.set_style(0, "B2", money)?
w.set_style(0, "B3", money)?
w.auto_filter(0, "A1", "B3")?
w.sort_rows(0, "A2", "B3", 2, false)?  // B, ascending, header excluded
w.freeze_panes(0, 1, 0)?
w.add_chart(0, "D1", .Column, "Sales", "A2", "A3", "B2", "B3")?
```

| Метод / Method | Поведение / Behaviour |
| --- | --- |
| `add_style(CellStyle)`, `set_style(sheet, address, index)` | Переиспользуемый стиль: шрифт, размер, жирный/курсив, RGB, заливка, тонкая рамка, числовая маска Excel. / Reusable whole-cell style; optional six-digit RGB (`RRGGBB`), solid fill, four thin borders and a custom Excel number format. Existing unrelated styles retain their indices. |
| `merge_cells(sheet, start, end)` | Не затирает соседние значения. Пересечение объединений или непустая ячейка кроме верхней левой отклоняются. / Refuses overlap or nonempty subordinate cells. |
| `set_row_height(sheet, row, points)`, `set_column_width(sheet, col, width)` | Нумерация с 1; высота в пунктах, ширина в единицах Excel, не в пикселях. / One-based row and column; points and character-width units. Editing one column of an imported grouped column definition is refused. |
| `freeze_panes(sheet, rows, cols)`, `auto_filter(sheet, start, end)` | Число закреплённых строк/столбцов; `0,0` снимает закрепление. Фильтр включает стрелки для диапазона с заголовком. / Freeze counts (0,0 unfreezes); filter defines the header range, not a row predicate. |
| `sort_rows(sheet, start, end, key_col, descending)` | Реальная устойчивая сортировка ячеек со стилями; заголовок не включать. / Stable data sort, not filter metadata. Absolute one-based key column, numeric order for numbers, ordinal text order, blanks last. No formula relocation. Refuses merges in the range, formulas there, or sheets with table/hyperlink/validation/conditional-format/legacy drawing structures. Maximum 4,096 rows / 25,000 cells. |
| `Workbook.from_csv(sheet_name, input, delimiter)`, `to_csv(sheet, start, end, delimiter)` | CSV UTF-8: запятая, `;` или табуляция; кавычки, `""`, многострочные поля и начальный BOM. Импортирует в новую книгу как текст, сохраняя `001`. / UTF-8, strict quoting and empty fields; all input is text. Export writes CRLF, quotes every field and outputs formula **source** (not a result). CSV itself has no text type: spreadsheet apps may execute formula-looking CSV; do not treat quoting as sanitization. Limit 25,000 fields, 2 MiB input, 16 MiB output. |
| `add_chart(sheet, at, .Column/.Line, title, cat_start, cat_end, val_start, val_end)` | Настоящая диаграмма с одной серией; подписи и числа из двух вертикальных диапазонов одинаковой длины до 4,096 точек. / Real column or line chart with cell references and point caches generated at creation, not live recalculated by Blood. Empty numeric points become gaps. Source data must be on the same sheet; formulas are not evaluated. |
| `add_png(sheet, at, png_bytes, width_px, height_px)` | Встраивает PNG в ZIP, не ссылку на внешний файл. / Embeds the original PNG bytes as a drawing, up to 8 MiB, dimensions 1–16,384 px. Checks the PNG container, not every pixel or CRC. |

Создание рисунков проверяет существующие связи и не перезаписывает старые изображения и диаграммы. Необычные пространства имён/отношения явно отклоняются. / Drawing additions allocate free names and relationship IDs and preserve existing drawing objects; unsupported layouts or namespace bindings are refused rather than overwritten.

### Правила, сводные таблицы и защита / Rules, PivotTables and protection (0.3.0)

```blood
let w = xlsx.Workbook.new("Sales")?
w.set_text(0,"A1","Region")?
w.set_text(0,"B1","Revenue")?
w.set_text(0,"A2","North")?
w.set_number(0,"B2",120.0)?
w.set_text(0,"A3","North")?
w.set_number(0,"B3",90.0)?
w.conditional_number(0,"B2","B100",.GreaterOrEqual,100.0,.None,
    xlsx.DifferentialStyle { bold:true, font_rgb:"19623D", fill_rgb:"E8F8EA" })?
w.validate_numbers(0,"B2","B100",.GreaterOrEqual,0.0,.None,false,false)?
w.validate_list(0,"C2","C100",["New","Confirmed","Closed"],true)?
let pivot = w.add_sheet("Summary")?
let pivot_name = w.add_pivot(0,"A1","B3",1,2,pivot,"A1",.Sum)?
w.set_locked(0,"B2",false)?
w.protect_sheet(0,"")? // lock cells except explicitly unlocked input; Excel edit protection only
let file = w.bytes()?
```

| Метод / Method | Поведение / Behaviour |
| --- | --- |
| `conditional_number(sheet,start,end,comparison,first,second,style)` | Настоящие правила `cellIs` с DXF: цвет текста, жирный/курсив, заливка, тонкая рамка. / Real OOXML numeric `cellIs` comparison with differential style. `.Less`, `.LessOrEqual`, `.Greater`, `.GreaterOrEqual`, `.Equal`, `.NotEqual`, `.Between`, `.NotBetween`; second argument is `.Some(number)` only for the two range operators, otherwise `.None`. |
| `conditional_scale(sheet,start,end,low_rgb,high_rgb)` | Двухцветная шкала от минимума до максимума диапазона. / Native two-color minimum/maximum color scale. |
| `validate_numbers(sheet,start,end,comparison,first,second,whole,allow_blank)` | Проверка целых или десятичных чисел, остановка неверного ввода. / Excel whole/decimal validation with Stop error and optional blanks; does not evaluate formulas or validate programmatic writes. |
| `validate_list(sheet,start,end,items,allow_blank)` | Выпадающий список из строк; суммарно до 255 UTF-16 единиц с разделителями и кавычками. / Literal inline dropdown, forbids commas, quote characters, empty entries and control separators; range formula is not accepted as arbitrary input. |
| `validate_list_range(sheet,start,end,source_start,source_end,allow_blank)` | Список берётся из одной строки/столбца этого же листа, отдельно от целевого диапазона. / Dropdown from a single row/column on the same worksheet. Supports longer lists and values that contain commas. Overlapping validation ranges are refused instead of replacing existing rules. |
| `set_locked(sheet,address,locked)` | Клонирует формат ячейки и устанавливает разрешённость изменения в Excel, сохраняя оформление. / Clones the cell's XF and changes protection while retaining other style fields; ambiguous inherited non-default row/column styles are refused. |
| `protect_sheet(sheet,password)`, `sheet_protected(sheet)` | Защита редактирования листа. Пустая строка без пароля или до 15 печатных ASCII символов для старого Excel-верификатора. / Enables edit restrictions. This is **not encryption or confidentiality**; optional legacy 16-bit sheet password is weak. Configure unlocked cells before enabling. Blood does not bypass the protected worksheet or implement removing its protection. |
| `add_pivot(source,start,end,row_column,value_column,destination,at,operation)` | Нативная сводная таблица: настоящий `pivotTableDefinition`, `pivotCacheDefinition`, `pivotCacheRecords` и связи, первоначально вычисленная витрина. / Real refreshable, editable Excel PivotTable with one textual row-label field and one measure. `.Sum`, `.Count` (nonempty entries), `.Average`; absolute one-based column numbers; source starts with a unique, nonempty text-header row. Returns generated pivot name. |

**Ограничения сводных / Pivot limits:** 2–32 source columns; up to 2,048 data rows, 25,000 source cells, 512 unique text groups and 1 MiB source text. A distinct empty destination worksheet is required. Sum and average accept numbers and blanks; average requires at least one number in each group. Count accepts nonempty text, numbers and booleans. Source formulas/errors/ISO dates are rejected rather than evaluated. Existing pivot sheets remain untouched and read-only inside Blood; a spreadsheet application may modify the PivotTable. Newly created caches are marked for refresh on load; after editing source data, the saved display/cache may remain stale until Excel/Calc refreshes. Blood's current API does not rearrange existing PivotTables, support OLAP/external caches or implement multiple axis/data fields and custom calculated measures.

**Защита / Protection:** защита листа ограничивает изменение в Excel, но не скрывает содержимое ZIP. Библиотека открывает защищённые листы для чтения и запрещает любые изменения их ячеек (включая те, что разрешены для изменения пользователю в Excel). Сторонние приложения могут игнорировать слабые ограничения. / Sheet protection restricts editing in Excel but does not hide ZIP data. Blood refuses all modifications to protected sheets; unlocked cells are editable in a supporting spreadsheet application. Other tools may ignore edit protection.

### Формулы, JSON и спарклайны / Calculation, JSON and sparklines (0.4.0)

```blood
let w=xlsx.Workbook.from_json_rows("Sales",r#"[{"name":"Q1","amount":7},{"name":"Q2","amount":12}]"#,
    [xlsx.JsonColumn {key:"name",header:"Quarter"},xlsx.JsonColumn {key:"amount",header:"Revenue"}])?
let summary=w.add_sheet("Summary")?
w.set_formula(summary,"A1","SUM(Sales!B2:B3)")?
w.auto_calculate(true)
w.add_sparkline(summary,"B1",0,"B2","B3",.Line,"B51C3B")?
let total=w.calculated_value(summary,"A1")? // Cell.Number; cell() still returns the formula source
let file=w.bytes()? // embeds current Excel-compatible formula result caches
let json=w.to_json_rows(0,"A1","B3",[xlsx.JsonColumn {key:"sales",header:"Revenue"}])?
```

**RU.** `calculated_value` считает значение без Excel; `precedents` возвращает прямые ссылки и интервалы с номерами листов. `recalculate_formulas()` записывает типизированные кэши только после успешного расчёта всей книги. `auto_calculate(true)` включает пересчёт при сохранении; после изменения исходных ячеек пересчитываются только затронутые формулы и их зависимые. `last_recalculated()` показывает число фактически вычисленных формул последнего прохода. По умолчанию пересчёт при сохранении выключен: сторонние книги с неизвестными функциями можно открывать и сохранять без подмены результатов. При чтении защищённого листа значение доступно, но его XML-кэш не перезаписывается.

**EN.** `calculated_value(sheet, address)` evaluates the current result; `cell()` still exposes formula source. `precedents(sheet,address)` returns direct references and rectangular ranges, including both branches of IF. `recalculate_formulas()` commits typed XLSX result caches only after all formula evaluations succeed and returns the total formula count. Enable `auto_calculate(true)` to run it on save (opt in for compatibility with unsupported Excel formulas). Changes invalidate the edited cell and transitive dependents, including previously empty cells inside referenced ranges. Subsequent reads never use stale Blood memoized values. `last_recalculated()` counts actual evaluations in the last cache-writing pass. Rectangular sorting conservatively resets the graph. Protected/pivot sheets are not rewritten; their existing disk caches may still need recalculation by Excel.

- Supported / Поддержано: A1 and absolute/mixed refs, one-sheet rectangles, other worksheets including quoted names (`'O''Brien'!$A$1`), numbers, strings and booleans, parentheses, unary +/−, %, + − * / ^, comparison and text concatenation. Functions: SUM, AVERAGE, MIN, MAX, COUNT, lazy IF, COUNTIF (one range and comparison or literal criterion), and exact first-match XLOOKUP (one vertical or horizontal lookup vector, same-shaped return vector, optional not-found argument). Use OOXML `_xlfn.XLOOKUP(...)` for interoperability. Errors such as division by zero propagate as Excel error values. COUNTIF supports empty/nonempty criteria and exact text equality; ambiguous numeric/text coercions (such as the text product code `"01"` versus numerical `1`) are refused, not silently counted. Rejected active cycles: `xlsx.Error.CircularReference`. Not a complete Excel engine: no volatile/external/spill/array/shared formulas, wildcard criteria, locale-aware coercion, date serial arithmetic, error literals or XLOOKUP match/search modes. Unsupported expressions fail instead of inventing a numeric result. A recalculation failure does not partly update prior Excel caches.
- Limits per pass: 4,096 formula vertices, 25,000 cells per referenced rectangle, 1,024 tokens and 64 function arguments per expression, bounded nesting and 100,000 evaluation steps. Above 100,000 direct reference-cell memberships the pass still calculates subject to other limits, but does not retain an incremental index. Large workbooks or full Excel fidelity should use a spreadsheet application.
- `add_sparkline(sheet, at, source_sheet, start, end, kind, rgb)`: genuine x14 line, column or win/loss sparkline, not a PNG or cell font. One row or column (up to 4,096 values); native `.Line/.Column/.WinLoss`, six-digit RGB. References may point to a different worksheet. Duplicate targets and conflicting namespace layouts are rejected. Unrelated extensions are preserved. Modern Excel supports the extension; some editors discard it on resave.
- `from_json_rows(sheet, input, columns)`: JSON array of flat objects, explicit `JsonColumn {key,header}` order, header labels in row 1. Text stays literal, including strings beginning with `=`; JSON booleans and numbers become typed cells, selected null/missing fields are blank. Unknown fields ignored; duplicate selected keys and nested values in selected fields are errors. Numeric values use finite binary64; keep long IDs or decimals requiring exact textual precision as strings. `to_json_rows(sheet,start,end,columns)` resolves the mapped headers inside the first row of the rectangle, returns one object per following row, and writes current formula values (error/unsupported formulas refuse). Max 128 columns, 25,000 mapped cells, 2 MiB input, 16 MiB output. / Импорт не исполняет строки как формулы; соответствие ключей JSON и заголовков явное, пустым ячейкам соответствует null.

### Совместимость и ограничения / Compatibility and limits

- Поддерживаются динамические связи листов, общие и встроенные строки, включая форматированные фрагменты (возвращаются простым текстом). Неизменённые части ZIP, например стили, темы и диаграммы, сохраняются; неизменённые листы не сериализуются заново. Запись текста заменяет старое посимвольное форматирование только в этой ячейке. / Worksheet relationships, shared strings and inline strings are supported; rich-text runs are read as plain text. Untouched ZIP entries, including styles, themes and charts, are retained. Unchanged sheets are not reserialized. Replacing a cell's text replaces rich formatting within that cell only.
- Вычислитель поддерживает указанное ниже подмножество формул. Нет вставки строк, переноса адресов формул или редактирования старых диаграмм. / The calculation engine supports the documented subset below. Row insertion, formula translation and editing existing chart definitions are not supported.
- Обычный переходный SpreadsheetML с `xl/workbook.xml`, стандартным пространством имён по умолчанию, связями листов `r:id` и явными адресами в возрастающем порядке. Строгий OOXML, макросы, листы диаграмм вместо обычных листов, зашифрованные, подписанные и книги с защитой структуры не поддерживаются. Уже защищённые листы и листы со сводными таблицами открываются только для чтения; редактирование значений листов с групповыми, массивными или табличными формулами отклоняется. / Standard transitional SpreadsheetML, conventional workbook path/default namespace and `r:id`, explicitly addressed cells in ascending order. Strict OOXML, macro-enabled workbooks, chart sheets, encrypted, signed and structure-protected workbooks are not supported. Protected and PivotTable destination sheets are readable and preserved but are not edited by Blood. Cell-value edits on sheets containing shared, array or data-table formulas are refused.
- Ограничения чтения / Read limits: 256 sheets; 64 MiB archive and declared aggregate uncompressed size; 16 MiB per archive entry; 8 MiB per parsed XML part; 200,000 XML nodes per parsed part; 500,000 total book/sheet/shared-string tree nodes. Sheet names: 31 UTF-16 code units; text: 32,767; formulas: 8,192.

### Проверка / Verification

`blood test --frozen -k 'xlsx.' --engine native` runs native XLSX tests. The package was also exercised against independently generated openpyxl (inline strings) and XlsxWriter (shared strings) inputs: Blood edited both, kept styles and formulas, and openpyxl reopened the outputs. Excel's desktop UI is not part of this test.

Проверка совместимости / Interoperability: `python3 blood-xlsx/qa/verify_openpyxl.py` builds an isolated Blood consumer, edits a workbook generated in openpyxl, verifies untouched part bytes, and opens and inspects the resulting styles, data order, two charts, point caches and embedded PNG. Requires openpyxl, Pillow and the native Blood toolchain.

Проверка 0.3 / Verification: `python3 blood-xlsx/qa/verify_advanced.py` builds a separate Blood consumer, checks new rules, real cache records, native Sum/Count/Average PivotTables, dropdowns and locked/unlocked states with openpyxl, and optionally performs a LibreOffice headless import/export to verify that the native PivotTables remain intact. Microsoft Excel desktop testing is not claimed.

Проверка 0.4 / Verification: `python3 blood-xlsx/qa/verify_calculation.py` builds an independent consumer, checks cached results and typed JSON with openpyxl, compares all three native x14 sparkline definitions to XlsxWriter, and checks recalculation with LibreOffice when available. Requires openpyxl and XlsxWriter in addition to the native toolchain. Excel desktop UI is not part of this test.
