# Blood UI 0.5.0

**0.6 · Atelier:** [art-directed materials, vector marks, motion, structured rich text and multiseries charts / новые компоненты](atelier.md).

<img src="../docs/assets/packages/ui.svg" width="48" height="48" alt="">

Native, typed components for the official [Blood UI](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui) view. Blood UI 0.5.0 adds native rich text editing, interactive charts, independent windows, distinct control looks and an update panel, on top of editable data grids, form validation, docking and the existing native components. Pass stable keys, the current appearance and your own typed messages; the application owns state.

[Interactive component gallery](https://kirillsql1kaa11.github.io/blood-libs/gallery/) · [Русская документация](https://kirillsql1kaa11.github.io/blood-libs/) · [English documentation](https://kirillsql1kaa11.github.io/blood-libs/en/)

## Components

| Group | Components |
| --- | --- |
| Basics | `card`, `primary`, `toggle`, `progress` |
| [Form controls](forms.md) | `text_input`, `dropdown`, `checkbox`, `radio_group`, `slider` — plain, outlined and filled variants |
| [Navigation and overlays](navigation.md) | `modal`, `tabs`, `side_nav`, `drag_pair`, `page` |
| [Advanced native controls](advanced.md) | `context_menu`, `tooltip`, `calendar`, `color_picker`, `sort_table`, `search_bar`, `avatar`, `badge`, `accordion`, `skeleton`, `command_palette`, `toolbar` |
| [Data and forms](data_forms.md) | Editable virtual grid, selection, filtering, paging, tree, date range, time, validation and masks |
| [Layout and editor](layout_editor.md) | Toast region, cards, empty states, split panes, docking, native text editor |
| [Variants and DPI](variants.md) | Button, toggle and progress variants, logical density and native backing scale |
| [Motion and materials](effects.md) | `loader` (six variants), `surface`, `surface_style` (solid, gradient and tinted glass), configurable rounding/shadow, app palettes, system theme, springs and press/hover feedback |
| [Rich text, charts and windows](next-components.md) | Rich text with formatting runs, undo/redo; editable line, bar and pie charts; independent native window decks |
| [Four visual looks](visual_variants.md) | Flat, Depth, Glass and Soft variants for buttons, inputs, cards, toggles, checks, radios, selects, sliders and loaders |
| [Updater panel](updater_panel.md) | Event-driven channel, progress, pause/resume and explicit verified-install confirmation |

## Original API

The four 0.1.0 functions remain compatible:

```blood
@derive(Copy, Eq) enum Msg { Theme, Export }

fn drawPanel(mut v: ui.View<Msg>, dark: bool) {
    bui.card(mut v, "file", "Report", "Ready to export", dark)
    bui.progress(mut v, "progress", 0.75, 280.0, dark)
    bui.toggle(mut v, "theme", "Dark mode", dark, dark, .Theme)
    bui.primary(mut v, "export", "Export", dark, true, .Export)
}
```

The progress value is clamped to 0–1 with a spring transition. Width is in layout points. The last boolean on `primary` enables the button; the first boolean on `toggle` is the checked state.

## Independent version and installation

Blood UI 0.5.0 uses Blood 0.0.25. Prior tags remain available. The current standalone release tag is `blood-ui-v0.5.0`.

Using the Blood Libs installer from a checkout:

```shell
python installer/blood_libs.py install blood-ui --project ../my-app
```

The installer resolves the official `ui` dependency with the required FFI and callback. See the [root instructions](../README.md#using-a-package) for installation and version selection.

## Native showcase

<img src="../assets/ui05-preview.png" width="880" alt="Actual Blood UI 0.5 native Windows showcase">

Build the Windows demo from the repository root and open its native studio:

```powershell
pwsh -File build.ps1
.\out\Demo.exe --showcase
```

The [0.5 showcase source](../mini-apps/workbench/ui05_lab.blood) exercises rich text, interactive charts, distinct visual variants and a separate native inspector window. The [older showcase](../examples/ui_showcase.blood) can still be launched with `ClassicDemo.exe --showcase` after building the repository. The web gallery uses HTML previews; it does not execute the Blood runtime. The native library provides the corresponding components. Glass and fonts depend on the host; see the native material reference. The updater panel displays state provided by the caller and never performs networking or installation on its own.

## Русский

Blood UI 0.5.0 добавляет нативный редактор форматированного текста с историей изменений, интерактивные диаграммы и независимые окна, четыре различных варианта базовых контролов и панель обновления. Подробные примеры и ограничения на русском и английском: [новые компоненты](next-components.md), [варианты оформления](visual_variants.md), [Updater UI](updater_panel.md). [Галерея](https://kirillsql1kaa11.github.io/blood-libs/gallery/) моделирует нативное поведение в HTML; исполняемый пример доступен на Windows.
