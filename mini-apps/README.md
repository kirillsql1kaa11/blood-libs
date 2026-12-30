# Blood Libs / Field tools

[Русский](#русский) · [English](#english)

## Русский

Две самостоятельные программы на Blood. Они не заменяют классический Demo.exe и не требуют сети во время запуска.

| Пример | Состав | Запуск |
| --- | --- | --- |
| **Xbox Input Lab** | Blood Gamepad + Blood UI | `InputLab.exe`: выберите один из четырёх слотов XInput. Видны оба стика (сырые числа и отфильтрованные оси), оба курка и нажатие/отпускание всех 14 кнопок. Можно выключить мёртвые зоны. |
| **Report Kit** | Blood DOCX + Blood XLSX | `ReportKit.exe first-run "Отчёт проекта" 12 4 2` создаёт папку с документом Word и таблицей Excel. Числа: завершено, на проверке, открыто. |

**Windows x64, из корня репозитория**: установите те же Blood 0.0.25 и LLVM-MinGW/Clang, что для [сборки демо](../build.ps1). В PowerShell:

```powershell
.\mini-apps\build.ps1 -Test
.\out\mini-apps\InputLab.exe
.\out\mini-apps\InputLab.exe --fixture
.\out\mini-apps\ReportKit.exe first-run "Отчёт проекта" 12 4 2
```

**Input Lab.** На графике тонкое кольцо обозначает направление и амплитуду до применения мёртвой зоны (диагональ ограничена единичным кругом), цветная точка показывает результат. Положительные оси направлены вправо и вверх. Для проверки без контроллера запустите `--fixture` и нажимайте **Next fixture frame**: отключено → центр → мёртвая зона слева и A → Y → отпускание A → центр → отключено. В этом режиме XInput не вызывается. В обычном режиме мотор включается только кнопкой **Test vibration** (150 мс, затем явный вызов остановки; подтверждение драйвера не гарантирует механическую вибрацию). После отключения или смены слота история кнопок сбрасывается.

**Report Kit.** В новой папке появятся `summary.docx` (заголовок, итог, таблица и нумерация страниц) и `work-items.xlsx` (числовые ячейки и формула суммы). Имя и три числа задаёт пользователь; пример не читает личные файлы и не отправляет данные. Родительская папка должна существовать. Существующую папку программа отвергает, а не перезаписывает. Заголовок: до 120 байт UTF-8 без управляющих символов; каждое число: 0–1 000 000. Формулу пересчитывает Excel/LibreOffice.

## English

**Xbox Input Lab** is an independent Windows GUI built with Blood Gamepad and Blood UI. Select an XInput slot; compare the two stick plots, raw integers, filtered percentages, both triggers and the most recent digital-button edges. Right/up are positive. Raw rings have no radial dead zone and are clipped to the unit circle at the diagonals. Turn filtering on/off to compare. Reconnecting establishes a fresh baseline rather than inventing button presses. The bounded 150 ms low-amplitude motor test requires a deliberate UI action; it explicitly requests zero before returning (forced process termination or hardware errors are outside the app's control). Fixture mode uses deterministic synthetic samples and never touches XInput.

**Report Kit** builds a Word summary and a spreadsheet from one project title and three whole counts. It writes real OOXML, not renamed text files. A new output directory is mandatory; both files use exclusive creation. Use a fresh directory after a partial disk failure. The XLSX total is a formula, not a precomputed Excel result. Use `--self-test` for an entirely in-memory check.

Use the PowerShell commands above on Windows. The Report Kit CLI also builds on Linux with Blood 0.0.25 and the compiler's compatible Clang; from the workspace root:

```sh
blood pkg fetch
blood build reportkit.main --frozen -o /tmp/ReportKit
/tmp/ReportKit field-notes "Demo project" 12 4 2
python3 mini-apps/test_apps.py --report-kit /tmp/ReportKit
```

`build.ps1 -Test` executes both actual binaries. The Report Kit black-box test parses both outputs with Python's ZIP/XML readers, verifies the counts and formula, and checks existing outputs remain byte-identical after a second run. Input Lab's headless test exercises the actual UI button and controller state transitions with no window, hardware, or vibration. These tests are not a physical controller test: for that, connect a real Xbox-compatible pad, move both axes, try both triggers and buttons, then unplug/reconnect and, optionally, press the vibration button.
