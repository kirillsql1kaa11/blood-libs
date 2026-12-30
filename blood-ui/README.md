# blood-ui

Four typed components for the official [Blood UI](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/ui) view. Pass stable keys, the current theme and your own messages. The application owns the state.

```blood
@derive(Copy, Eq) enum Msg { Theme, Export }

fn drawPanel(mut v: ui.View<Msg>, dark: bool) {
    bui.card(mut v, "file", "Report", "Ready to export", dark)
    bui.progress(mut v, "progress", 0.75, 280.0, dark)
    bui.toggle(mut v, "theme", "Dark mode", dark, dark, .Theme)
    bui.primary(mut v, "export", "Export", dark, true, .Export)
}
```

The progress value is clamped to 0–1 with a spring transition. Width is in layout points. The last boolean on `primary` enables the button. The first boolean on `toggle` is the checked state. See the [complete app](../examples/main.blood).
