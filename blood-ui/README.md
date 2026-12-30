# blood-ui

<img src="../docs/assets/packages/ui.svg" width="48" height="48" alt="">

Native, typed components for the official [Blood UI](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui) view. Blood UI 0.4.0 adds native editable data grids, input validation, tree and date/time controls, docking, a multiline editor and additional control variants. Pass stable keys, the current appearance and your own typed messages; the application owns state.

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

Blood UI 0.4.0 uses Blood 0.0.25. Prior tags remain available. The current standalone release tag is `blood-ui-v0.4.0`.

Using the Blood Libs installer from a checkout:

```shell
python installer/blood_libs.py install blood-ui --project ../my-app
```

The installer resolves the official `ui` dependency with the required FFI and callback. See the [root instructions](../README.md#using-a-package) for installation and version selection.

## Native showcase

Build the Windows demo from the repository root and open its native studio:

```powershell
pwsh -File build.ps1
.\\out\\Demo.exe --showcase
```

The [showcase source](../examples/ui_showcase.blood) exercises forms, overlays, navigation, motion, materials an Advanced catalog and a Workbench with editable records, native code editing and visual button variants in the real UI. The new advanced widgets have native Blood APIs and tests. The web gallery uses HTML previews; it does not execute the Blood runtime. In-app drag and drop is not operating-system file import. Glass effects depend on the host; see the native material reference.
