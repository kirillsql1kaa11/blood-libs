# Blood XLSX 0.1.0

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

### Совместимость и ограничения / Compatibility and limits

- Поддерживаются динамические связи листов, общие и встроенные строки, включая форматированные фрагменты (возвращаются простым текстом). Неизменённые части ZIP, например стили, темы и диаграммы, сохраняются; неизменённые листы не сериализуются заново. Запись текста заменяет старое посимвольное форматирование только в этой ячейке. / Worksheet relationships, shared strings and inline strings are supported; rich-text runs are read as plain text. Untouched ZIP entries, including styles, themes and charts, are retained. Unchanged sheets are not reserialized. Replacing a cell's text replaces rich formatting within that cell only.
- Это редактор значений, не полный Excel: нет вычислителя формул, редактора диаграмм или стилей, вставки строк и корректировки внешних ссылок. Существующие объединения сохраняются; записывайте значения объединённой области в её верхнюю левую ячейку. / This is a cell-value editor, not a full spreadsheet engine. No formula calculation, chart/style editor, row insertion or external link updates. Existing merges are retained; write to the top-left cell of a merged range.
- Обычный переходный SpreadsheetML с `xl/workbook.xml`, стандартным пространством имён по умолчанию, связями листов `r:id` и явными адресами в возрастающем порядке. Строгий OOXML, макросы, листы диаграмм вместо обычных листов, зашифрованные, подписанные и защищённые книги не поддерживаются. Для листов с групповыми, массивными или табличными формулами редактирование отклоняется. / Standard transitional SpreadsheetML, conventional workbook path/default namespace and `r:id`, explicitly addressed cells in ascending order. Strict OOXML, macro-enabled workbooks, chart sheets, encrypted, signed and protected workbooks are not supported. Sheets containing shared, array or data-table formulas cannot be edited.
- Ограничения чтения / Read limits: 256 sheets; 64 MiB archive and declared aggregate uncompressed size; 16 MiB per archive entry; 8 MiB per parsed XML part; 200,000 XML nodes per parsed part; 500,000 total book/sheet/shared-string tree nodes. Sheet names: 31 UTF-16 code units; text: 32,767; formulas: 8,192.

### Проверка / Verification

`blood test --frozen -k 'xlsx.' --engine native` runs native XLSX tests. The package was also exercised against independently generated openpyxl (inline strings) and XlsxWriter (shared strings) inputs: Blood edited both, kept styles and formulas, and openpyxl reopened the outputs. Excel's desktop UI is not part of this test.
