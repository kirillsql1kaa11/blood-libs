import argparse
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://github.com/kirillsql1kaa11/blood-libs"
RU = {
    'New native visual materials, icon library, block-rich editing, multiple-series plots, motion and distinctive interactive controls. Expanded bilingual gallery.': 'Новые нативные визуальные материалы, иконки, блоковое форматирование текста, мультисерийные графики, анимации и выразительные интерактивные компоненты. Расширена галерея на двух языках.',
    'Import styled HTML as editable Word content without external fetching; editable OMML equations, footnotes and endnotes.': 'Импорт HTML со стилями в редактируемое содержимое Word без сетевых загрузок; редактируемые формулы OMML, обычные и концевые сноски.',
    'Bounded native formula calculation with dependency-aware recalculation, native Excel sparklines and explicit JSON column mapping.': 'Нативное вычисление поддерживаемых формул с пересчётом зависимостей, настоящие спарклайны Excel и сопоставление колонок при обмене JSON.',
    'Notification templates, allowlisted screen destinations and explicit cross-platform capability negotiation with optional text-only fallback.': 'Шаблоны уведомлений, переходы на разрешённые экраны и проверка возможностей разных ОС с явно выбранным текстовым режимом.',
    'Nested dynamic Windows menus with checks and dividers; animated progress, status and count icons.': 'Вложенные динамические меню Windows с галочками и разделителями; анимированные значки прогресса, состояния и счётчика.',
    'Configurable XInput button and axis profiles and a four-controller event hub.': 'Настраиваемые профили кнопок и осей XInput и события для четырёх контроллеров.',
    'Live CPU/memory, disk and network counter samples, optional GPU and dedicated VRAM information, selectable local JSON diagnostics.': 'Замеры CPU и памяти, счётчиков диска и сети, сведения о GPU и выделенной видеопамяти при наличии, настраиваемая локальная JSON-диагностика.',
    'Interactive own-window area selection, explicit one-shot approval and accept/discard preview.': 'Интерактивный выбор области собственного окна, явное разрешение одного снимка и предпросмотр с принятием или отменой.',
    'Typed local RPC with bounded timeouts, version and peer validation, plus typed publish/subscribe.': 'Типизированный локальный RPC с ограниченными тайм-аутами, проверкой версии и участника соединения, а также типизированная подписка и публикация.',
    'Monitor change detection, optional refresh/HDR/color details and DPI-aware own-window placement profiles.': 'Обнаружение изменений мониторов, сведения о частоте, HDR и цвете при наличии и DPI-профили размещения собственных окон.',
    'Compact bilingual documentation catalog with separate guides and release histories for each of the fifteen libraries.': 'Компактный двуязычный каталог с отдельными руководствами и историями релизов каждой из пятнадцати библиотек.',

    "Request stable synchronization of verified backup bytes and POSIX parent directories before replacement; preserve ordinary executable permissions and document Windows filesystem durability limits.": "Стабильная синхронизация проверенной резервной копии и каталогов POSIX до замены, сохранение обычных прав выполнения и документированные ограничения долговечности Windows.",
    "Native rich text editing, interactive line, bar and pie charts, independent window lifecycles, and distinct visual variants across the component catalog.": "Нативный редактор форматированного текста, интерактивные линейные, столбчатые и круговые диаграммы, независимый жизненный цикл окон и разные варианты оформления компонентов.",
    "Event-driven update panel with explicit confirmation and a native showcase for the new controls.": "Панель обновления с событиями и явным подтверждением, нативная витрина новых компонентов.",
    "Editable Word charts with embedded Excel workbooks and caches, vector drawing shapes, configurable paragraph and heading styles with outline levels.": "Редактируемые диаграммы Word со встроенными книгами Excel и кэшами, векторные фигуры, настраиваемые стили абзацев и заголовков с уровнями структуры.",
    "Batch generation of independently serialized DOCX documents from a template and records or table rows.": "Пакетная генерация самостоятельных файлов DOCX из шаблона и записей или строк таблицы.",
    "Native conditional formatting, differential styles, validation and dropdowns, and worksheet/cell edit protection (not encryption).": "Нативное условное форматирование, дифференциальные стили, проверка данных, выпадающие списки и защита редактирования листов и ячеек (не шифрование).",
    "Native PivotTables with cache definitions and records and Sum, Count and Average aggregations.": "Нативные сводные таблицы с определениями и записями кэша, агрегатами суммы, количества и среднего.",
    "Stable, beta and nightly release channels with authenticated P-256 signed manifests, caller-provisioned trusted keys and anti-replay sequence checks.": "Каналы stable, beta и nightly с манифестами, подписанными P-256, доверенным ключом приложения и проверкой последовательности против повтора.",
    "Bounded range downloads with pause, resume, progress and verified checkpoints; hash-verified differential updates, version catalogs and explicit rollback.": "Загрузка ограниченными диапазонами с паузой, возобновлением, прогрессом и проверенными контрольными точками; дельты с проверкой хешей, каталог версий и явный откат.",
    "Blood Workbench: a native Windows x64 demo combining all fifteen independently versioned packages in one application.": "Blood Workbench: нативное демо Windows x64, объединяющее все пятнадцать независимо версионируемых пакетов в одном приложении.",
    "Real Word and Excel exports, on-demand diagnostics and desktop tools, native graphics, local IPC and clearly labeled offline GeoIP and update examples.": "Настоящий экспорт Word и Excel, диагностика по запросу, инструменты рабочего стола, нативная графика, локальный IPC и явно обозначенные офлайн-примеры GeoIP и обновлений.",
    "A noninteractive integrated self-test, native offscreen preview rendering, and explicit consent for own-window capture and clipboard replacement.": "Неинтерактивная интеграционная проверка, нативный внеэкранный рендер предпросмотра, явное подтверждение снимка своего окна и замены буфера обмена.",
    "The default Demo.exe is Workbench; the original sample remains available as ClassicDemo.exe when built from source and in its original release.": "По умолчанию Demo.exe запускает Workbench; прежний пример доступен как ClassicDemo.exe при сборке из исходников и в первоначальном релизе.",
    "Bounded Windows GDI offscreen rendering of lines, rectangles, ellipses and text into caller-owned RGBA pixels; no desktop or window access.": "Ограниченное внеэкранное GDI-рисование линий, прямоугольников, эллипсов и текста в RGBA-буфер; без доступа к рабочему столу или окнам.",
    "Capability-free offline MaxMind-compatible MMDB reader for caller-supplied databases, IPv4/IPv6 lookup and optional region, city and coordinate data; no network lookups.": "Офлайн-чтение переданных MMDB-баз без capabilities, IPv4/IPv6-поиск и опциональные данные региона, города и координат; без сетевых запросов.",
    'Native editable grids with virtual rows, tree navigation, date ranges, time picker, input masks and validation.': 'Редактируемые виртуальные таблицы, дерево, диапазоны дат, выбор времени, маски и валидация.',
    'In-app toasts, cards, empty states, adjustable and dockable panels, and native syntax editor with selection and undo/redo.': 'Внутренние тосты, карточки, пустые состояния, изменяемые и плавающие панели, нативный редактор с выделением, подсветкой и undo/redo.',
    'Variants of buttons, toggles and progress, density and DPI helpers, 41 bilingual interactive gallery sections and a reproducible headless profile.': 'Варианты кнопок, переключателей и прогресса, плотность и DPI, 41 двуязычный раздел галереи и воспроизводимый профиль без GPU.',
    'Table and cell styles, column widths, page and section breaks, and positioned floating images.': 'Оформление таблиц и ячеек, ширина колонок, разрывы страниц и разделов, позиционирование плавающих изображений.',
    'Optional real DOCX to PDF conversion with LibreOffice and a separate Blood host adapter.': 'Опциональная настоящая конвертация DOCX в PDF через LibreOffice и отдельный адаптер приложения Blood.',
    'Reusable cell styles, merged ranges, row heights, column widths, freeze panes, auto-filter and stable row sorting.': 'Переиспользуемые стили, объединённые диапазоны, размеры строк и колонок, закрепление, автофильтр и устойчивая сортировка.',
    'CSV import/export, column and line charts and embedded PNG images in actual OOXML workbooks.': 'Импорт и экспорт CSV, столбчатые и линейные диаграммы и встроенные PNG в настоящих книгах OOXML.',
    'Read-only native CPU sampling, RAM, filesystem capacity and optional battery data, with platform-aware unavailable values.': 'Нативное чтение CPU, RAM, свободного места и батареи с опциональными значениями для недоступных метрик.',
    'Pure Blood .lnk codec and native Windows Shell Link creation with no-overwrite file helpers; no target execution.': 'Чистый Blood-кодек .lnk, нативное создание Windows Shell Link и запись без перезаписи; цель не запускается.',
    'One-shot user-confirmed capture of the caller-owned active Windows client window; portable RGBA, crop and PNG.': 'Разовый подтверждённый снимок клиентской области собственного активного окна Windows; переносимые RGBA, кадрирование и PNG.',
    'Bounded local text and binary messages over same-user Unix sockets and Windows named pipes, deadlines and delivery receipt.': 'Ограниченные текстовые и бинарные сообщения между процессами одного пользователя через Unix-сокеты и Windows named pipes, таймауты и квитанция пересылки.',
    'Read-only Windows monitor bounds, work area, modes, rotation and UI scale, with point and nearest monitor helpers.': 'Чтение координат мониторов Windows, рабочей области, режима, ориентации и UI-масштаба, поиск монитора по точке.',
    'Native context menus, tooltips, calendar, RGB color picker, sortable tables, search field, avatars, badges, accordions, skeleton loading, command palette and toolbar.': 'Нативные контекстные меню, подсказки, календарь, выбор RGB-цвета, сортируемые таблицы, поиск, аватары, бейджи, аккордеоны, скелетоны, командная палитра и панель инструментов.',
    'Custom app-owned palettes, system appearance detection, reduced motion policy, spring values and interactive hover and press feedback.': 'Пользовательские палитры, определение темы ОС, уменьшенная анимация, пружинные переходы и реакция на наведение и нажатие.',
    'Bilingual expanded interactive gallery and standalone mini-app examples: Xbox Input Lab and Report Kit.': 'Расширенная двуязычная галерея и отдельные мини-приложения Xbox Input Lab и Report Kit.',
    'Distinct package logos and bilingual contributor guide.': 'Отдельные логотипы пакетов и двуязычный гайд для контрибьюторов.',
    'Windowless desktop notification API with Windows ToastGeneric, Linux freedesktop notifications and basic macOS Notification Center delivery.': 'API уведомлений без окна: Windows ToastGeneric, Linux freedesktop и базовые уведомления macOS.',
    'Windows local images, protocol actions, duration and audio options, progress, tagged replacement, groups and native scheduling; Linux capability-based notification actions and replacement.': 'В Windows — локальные изображения, действия через протокол, длительность и звук, прогресс, замена по тегу, группы и планировщик; в Linux — действия и замена с учётом возможностей системы.',
    'Validated payloads, portable in-process notification queue and delayed delivery, with explicit unsupported-platform errors and legacy tray API compatibility.': 'Валидация данных, переносимая очередь и отложенные уведомления в процессе, явные ошибки неподдерживаемых возможностей и совместимость со старым API трея.',
    'Native rich text, merged table cells, embedded PNG/JPEG images and image extraction, bullets and numbered lists.': 'Форматированный текст, объединение ячеек таблиц, вставка и извлечение PNG/JPEG, маркированные и нумерованные списки.',
    'Page margins and orientation, headers and footers, PAGE and TOC fields, hyperlinks and watermarks.': 'Поля и ориентация страниц, колонтитулы, поля PAGE и TOC, гиперссылки и водяные знаки.',
    'Cross-run text replacement, template values, supported document merging and Markdown conversion; legacy API preserved.': 'Замена текста между фрагментами, шаблоны, объединение поддерживаемых документов и преобразование Markdown; старый API сохранён.',
    'Create, open, edit and serialize real XLSX workbooks with multiple worksheets, typed cells and stored formulas.': 'Создание, открытие, редактирование и сохранение настоящих XLSX с несколькими листами, типизированными ячейками и формулами.',
    'Preserve untouched workbook parts and cell styles; formula recalculation belongs to Excel or another spreadsheet application.': 'Сохранение нетронутых частей книги и стилей ячеек; пересчёт формул выполняет Excel или другое табличное приложение.',
    'Native Win32 tray icon lifecycle, Unicode tooltip, activation events, Explorer restart handling and context menu commands.': 'Нативный жизненный цикл значка Win32, Unicode-подсказка, активация, перезапуск Explorer и команды контекстного меню.',
    'Native Windows clipboard text, Unicode file paths and bitmap image formats with validated codecs and memory ownership.': 'Текст, Unicode-пути к файлам и растровые изображения в буфере Windows с проверкой форматов и владением памятью.',
    'Native XInput for four controller slots with button edges, stick dead zones, triggers, connection state and explicit vibration.': 'Нативный XInput для четырёх контроллеров: нажатия кнопок, мёртвые зоны стиков, курки, подключение и явное управление вибрацией.',
    'Public GitHub Release checks, stable version comparison, HTTPS transport and asset verification using a trusted SHA-256 pin.': 'Проверка публичных GitHub Releases, сравнение стабильных версий, HTTPS и проверка файла по доверенному SHA-256.',
    'Explicit staging, atomic replacement of a stopped application file, verified backup and rollback.': 'Явная подготовка, атомарная замена файла остановленного приложения, проверяемая резервная копия и откат.',

    "Native text inputs, dropdowns, checkboxes, radio groups and sliders with plain, outlined and filled variants.": "Нативные поля ввода, выпадающие списки, чекбоксы, радиогруппы и слайдеры в трёх вариантах оформления.",
    "Native modal dialogs, bottom sheets, tabs, left/right navigation drawers and in-app drag-and-drop with keyboard activation.": "Нативные модальные окна, нижние панели, вкладки, боковая навигация слева и справа, перетаскивание внутри приложения с управлением клавиатурой.",
    "Six animated loading indicators, configurable gradients, shadows, rounded surfaces and glass-style materials; reduced-motion support and keyed page transitions.": "Шесть анимированных индикаторов, настраиваемые градиенты, тени, скругления и стеклянные материалы; уменьшенная анимация и плавные переходы страниц.",
    "Expanded interactive browser gallery on both documentation languages and a native Windows UI showcase.": "Расширенная браузерная галерея на двух языках и нативная витрина UI для Windows.",
    "Independent blood-ui version and installer release selection; blood-docx and blood-notify stay at 0.1.0.": "Независимая версия blood-ui и выбор релиза в установщике; blood-docx и blood-notify остаются на 0.1.0.",
    "GitHub Actions exercises the new native component tests and expanded browser gallery alongside existing checks.": "GitHub Actions проверяет новые нативные компоненты и расширенную галерею вместе с существующими тестами.",
    "A documentation site for GitHub Pages covering all three libraries.": "Сайт документации GitHub Pages для всех трёх библиотек.",
    "This changelog, with release tags and a comparison link for changes since the latest release.": "Журнал изменений с тегами релизов и ссылкой для сравнения версий.",
    "Dedicated Russian and English changelog pages generated from the repository history.": "Отдельные страницы истории изменений на русском и английском языках, сформированные из журнала репозитория.",
    "An interactive RU/EN gallery for the four existing blood-ui components, with adjustable parameters and copyable Blood calls.": "Интерактивная галерея четырёх компонентов blood-ui на двух языках с настройкой параметров и копированием вызовов Blood.",
    "GitHub Actions for the Windows x64 build and headless checks, with benchmark JSON artifacts.": "GitHub Actions для сборки Windows x64 и автоматических проверок, с JSON-артефактами бенчмарков.",
    "Reproducible native DOCX benchmarks for document creation, opening, replacement, and serialization.": "Воспроизводимые нативные замеры создания, открытия, замены текста и сериализации DOCX.",
    "GitHub issue forms for bug reports and feature requests, with a pull request testing checklist.": "Формы Issues для ошибок и предложений, чек-лист тестирования Pull Request.",
    "A unified CLI installer with package selection, pinned versions, dry-run, and transactional manifest/lockfile updates.": "Единый CLI-установщик с выбором пакетов, закреплёнными версиями, предварительным просмотром и безопасным обновлением манифеста и lock-файла.",
    "Restyled the documentation site with a dark, red-accented, monospaced visual language inspired by Blood.": "Документация оформлена в чёрно-красном моноширинном стиле Blood.",
    "**blood-docx:** Create DOCX files in memory, add headings and paragraphs, extract text, and replace text within individual Word text elements.": "**blood-docx:** создание DOCX в памяти, добавление заголовков и абзацев, извлечение и замена текста в отдельных текстовых элементах Word.",
    "**blood-notify:** Show, update, and remove Windows x64 notification area icons with balloon messages.": "**blood-notify:** показ, обновление и удаление значков Windows x64 с всплывающими уведомлениями.",
    "**blood-ui:** Build light and dark interfaces with cards, primary buttons, switches, and animated progress bars.": "**blood-ui:** светлые и тёмные интерфейсы с карточками, кнопками, переключателями и анимированными индикаторами прогресса.",
    "A Windows desktop demo that combines the three packages: switch themes, export a report, and send a notification.": "Демо Windows объединяет три пакета: переключает тему, экспортирует отчёт и отправляет уведомление.",
    "PowerShell scripts to build the workspace and test DOCX output, overwrite protection, and (optionally) Windows notification registration.": "PowerShell-скрипты сборки и проверки DOCX, защиты от перезаписи и, опционально, регистрации уведомлений Windows.",
}
CATEGORIES = {"Added": "Добавлено", "Changed": "Изменено", "Fixed": "Исправлено", "Removed": "Удалено", "Deprecated": "Устарело", "Security": "Безопасность"}


def parse(source):
    sections = []
    links = {}
    release = category = None
    for line in source.splitlines():
        if m := re.fullmatch(r"## \[([^\]]+)\](?: - (\d{4}-\d{2}-\d{2}))?", line):
            release = {"version": m[1], "date": m[2], "groups": []}
            sections.append(release)
            category = None
        elif m := re.fullmatch(r"### (.+)", line):
            if release is None:
                raise ValueError(f"Unscoped category: {line}")
            category = {"title": m[1], "entries": []}
            release["groups"].append(category)
        elif line.startswith("- "):
            if category is None:
                raise ValueError(f"Unscoped entry: {line}")
            category["entries"].append(line[2:])
        elif m := re.fullmatch(r"\[([^\]]+)\]: (https://[^\s]+)", line):
            links[m[1]] = m[2]
        elif not line or line == "# Changelog" or line == "Notable changes to the Blood Libs workspace are listed here.":
            continue
        else:
            raise ValueError(f"Unsupported changelog line: {line}")
    if not sections or any(release["version"] not in links for release in sections):
        raise ValueError("Changelog is missing a release section or link")
    return sections, links


def inline(text):
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(text))


def render(sections, links, ru):
    a = "../assets" if ru else "../../assets"
    other = "../en/changelog/" if ru else "../../changelog/"
    t = lambda x, y: x if ru else y
    title = t("История изменений", "Changelog")
    items = []
    for section in sections:
        version = section["version"]
        unreleased = version == "Unreleased"
        identifier = "unreleased" if unreleased else version if version.startswith("blood-") else "v" + version
        package_tag = re.fullmatch(r"blood-([a-z]+)-(v[\d.]+)", version)
        if unreleased:
            label = t("В разработке", "Unreleased")
        elif package_tag:
            key, number = package_tag.groups()
            names = {"ui": "UI", "docx": "DOCX", "xlsx": "XLSX"}
            label = f"Blood {names.get(key, key.capitalize())} {number}"
        else:
            label = "v" + version
        date = t("Ещё не выпущено отдельным релизом", "Not released separately yet") if unreleased else section["date"]
        groups = []
        for group in section["groups"]:
            entries = []
            for entry in group["entries"]:
                translated = RU.get(entry) if ru else None
                fallback = ' lang="en"' if ru and translated is None else ""
                entries.append(f"<li{fallback}>{inline(translated or entry)}</li>")
            category = CATEGORIES.get(group["title"], group["title"]) if ru else group["title"]
            groups.append(f'<h3>{html.escape(category)}</h3><ul class="detail-list">{"".join(entries)}</ul>')
        action = t("Сравнить изменения", "Compare changes") if unreleased else t("Открыть релиз", "Open release")
        items.append(f'<section class="change-entry" id="{html.escape(identifier)}"><div><div class="sectnum">{t("Текущая разработка","Work in progress") if unreleased else t("Релиз","Release")}</div><h2>{html.escape(label)}</h2><p>{html.escape(date or "")}</p><a class="textlink" href="{html.escape(links[version])}">{action} ↗</a></div><div>{"".join(groups)}</div></section>')
    lang = t("ru", "en")
    return f'''<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0d0d0d"><title>{title} · Blood Libs</title><link rel="icon" href="{a}/logo.svg" type="image/svg+xml"><link rel="stylesheet" href="{a}/site.css"><link rel="stylesheet" href="{a}/changelog.css"></head>
<body><a class="skip" href="#history">{t("К истории","Skip to history")}</a><header><div class="wrap bar"><a class="brand" href="../index.html"><img src="{a}/logo.svg" alt="" width="34" height="34">Blood Libs</a><nav aria-label="{t("Главное меню","Main navigation")}"><a href="../index.html">{t("Документация","Docs")}</a><a href="{BASE}/releases" class="longnav">{t("Релизы","Releases")}</a><a class="locale" href="{other}" hreflang="{t("en","ru")}">{t("EN","RU")}</a></nav></div></header>
<main class="wrap change"><div class="change-intro"><div class="over">Blood Libs / releases</div><h1>{title}</h1><p>{t("От первого релиза до текущей разработки. Здесь перечислены изменения из официального CHANGELOG.md нашего репозитория.","From the first release to current development. Changes from the repository’s canonical CHANGELOG.md.")}</p><a class="textlink" href="{BASE}/blob/main/CHANGELOG.md">{t("Исходный CHANGELOG.md","Source CHANGELOG.md")} ↗</a></div><div id="history">{"".join(items)}</div></main><footer><div class="wrap foot"><b>Blood Libs</b><a href="../index.html">{t("Документация","Documentation")}</a><a href="{BASE}">GitHub ↗</a></div></footer></body></html>
'''


def main():
    parser = argparse.ArgumentParser(description="Generate the website changelog from CHANGELOG.md")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sections, links = parse((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    for ru, output in [(True, "docs/changelog/index.html"), (False, "docs/en/changelog/index.html")]:
        path = ROOT / output
        expected = render(sections, links, ru)
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                parser.error(f"{output} is stale; run python scripts/docs/changelog.py")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected, encoding="utf-8")


if __name__ == "__main__":
    main()
