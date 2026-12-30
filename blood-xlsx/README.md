# Blood XLSX 0.2.0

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

Адреса от `A1` до `XFD1048576`. Текст, начинающийся с `=`, остаётся текстом; формулы задаются отдельно, **без ведущего `=`**, в синтаксисе OOXML (английские имена функций). Библиотека не вычисляет формулы. Исправленная книга помечается для пересчёта приложением, устаревшая цепочка вычислений удаляется. Не записывайте непроверенный пользовательский ввод через `set_formula`.

Addresses range from `A1` to `XFD1048576`. Text starting with `=` stays text. Supply formulas **without a leading `=`**, in OOXML syntax with English function names. Formulas are not evaluated. After edits the workbook requests recalculation in the spreadsheet application, and any old calculation chain is discarded. Do not pass untrusted text to `set_formula`.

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

### Совместимость и ограничения / Compatibility and limits

- Поддерживаются динамические связи листов, общие и встроенные строки, включая форматированные фрагменты (возвращаются простым текстом). Неизменённые части ZIP, например стили, темы и диаграммы, сохраняются; неизменённые листы не сериализуются заново. Запись текста заменяет старое посимвольное форматирование только в этой ячейке. / Worksheet relationships, shared strings and inline strings are supported; rich-text runs are read as plain text. Untouched ZIP entries, including styles, themes and charts, are retained. Unchanged sheets are not reserialized. Replacing a cell's text replaces rich formatting within that cell only.
- Это не вычислитель формул. Нет вставки строк, переноса адресов формул или редактирования старых диаграмм. / Not a calculation engine. Row insertion, formula translation and editing existing chart definitions are not supported.
- Обычный переходный SpreadsheetML с `xl/workbook.xml`, стандартным пространством имён по умолчанию, связями листов `r:id` и явными адресами в возрастающем порядке. Строгий OOXML, макросы, листы диаграмм вместо обычных листов, зашифрованные, подписанные и защищённые книги не поддерживаются. Для листов с групповыми, массивными или табличными формулами редактирование отклоняется. / Standard transitional SpreadsheetML, conventional workbook path/default namespace and `r:id`, explicitly addressed cells in ascending order. Strict OOXML, macro-enabled workbooks, chart sheets, encrypted, signed and protected workbooks are not supported. Sheets containing shared, array or data-table formulas cannot be edited.
- Ограничения чтения / Read limits: 256 sheets; 64 MiB archive and declared aggregate uncompressed size; 16 MiB per archive entry; 8 MiB per parsed XML part; 200,000 XML nodes per parsed part; 500,000 total book/sheet/shared-string tree nodes. Sheet names: 31 UTF-16 code units; text: 32,767; formulas: 8,192.

### Проверка / Verification

`blood test --frozen -k 'xlsx.' --engine native` runs native XLSX tests. The package was also exercised against independently generated openpyxl (inline strings) and XlsxWriter (shared strings) inputs: Blood edited both, kept styles and formulas, and openpyxl reopened the outputs. Excel's desktop UI is not part of this test.

Проверка совместимости / Interoperability: `python3 blood-xlsx/qa/verify_openpyxl.py` builds an isolated Blood consumer, edits a workbook generated in openpyxl, verifies untouched part bytes, and opens and inspects the resulting styles, data order, two charts, point caches and embedded PNG. Requires openpyxl, Pillow and the native Blood toolchain.
