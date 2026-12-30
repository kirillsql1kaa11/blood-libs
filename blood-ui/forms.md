# Blood UI · Forms / Формы

Blood 0.0.25 · native `bui` package · [source](forms.blood) · [headless interaction tests](forms_tests.blood)

All five controls accept `bui.FormStyle {}` (plain, dark). Set `variant: .Outlined` for a bordered group or `variant: .Filled` for an inset surface; set `dark: false` for light colors. Changing the appearance does not replace the field, its edit cursor, or the click targets. Use a unique, stable key per control and a human-readable label.

Все пять компонентов используют один стиль: `.Plain` без внешней рамки, `.Outlined` с обводкой и `.Filled` с заливкой. Для светлой темы укажите `dark: false`. Ключ привязан к компоненту, а не к подписи: при переводе или смене оформления менять ключ не нужно.

| Function / Функция | State supplied by the app / Состояние | Message / Событие |
| --- | --- | --- |
| `bui.text_input` | single-line UTF-8 string | edited string, moved to the callback |
| `bui.dropdown` | option labels, `Option<u64>` index, open flag | toggle message or picked index |
| `bui.checkbox` | `ui.kit.CheckState`: `.Unchecked`, `.Checked`, `.Indeterminate` | activation message |
| `bui.radio_group` | options, `.None` or one selected index | picked index |
| `bui.slider` | numeric value and `ui.kit.SliderSpec` | new value from drag or key input |

```blood
namespace form_demo

enum Msg {
    Edit { value: str }
    Open
    Pick { index: u64 }
    Check
    Mode { index: u64 }
    Gain { value: f32 }
}

struct State {
    name: str = ""
    open: bool = false
    output: Option<u64> = .None
    enabled: bool = true
    mode: Option<u64> = .Some(0)
    gain: f32 = 50.0
}

fn draw(s: State, mut v: ui.View<Msg>) {
    let st = bui.FormStyle { variant: .Outlined, dark: true }
    v.col("form", ui.Box { gap: 8.0 }, |mut v| {
        bui.text_input(mut v, "name", "Name", s.name, st, |move value| .Edit { value: move value })
        bui.dropdown(mut v, "output", "Output", "Choose an output", ["Speakers", "Headphones"],
            s.output, s.open, st, .Open, |index| .Pick { index })
        bui.checkbox(mut v, "sound", "Sound enabled", if s.enabled { .Checked } else { .Unchecked }, st, .Check)
        bui.radio_group(mut v, "mode", "Playback", ["Stereo", "Mono"], s.mode, st, |index| .Mode { index })
        bui.slider(mut v, "gain", "Level", s.gain, ui.kit.SliderSpec { min: 0.0, max: 100.0, step: 5.0 },
            st, |value| .Gain { value })
    })
}

fn update(mut s: State, move msg: Msg, move cmds: ui.Cmds<Msg>) -> ui.Cmds<Msg> {
    match msg {
        .Edit { value } => { s.name = value.clone() }
        .Open => { s.open = !s.open }
        .Pick { index } => { s.output = .Some(index); s.open = false }
        .Check => { s.enabled = !s.enabled }
        .Mode { index } => { s.mode = .Some(index) }
        .Gain { value } => { s.gain = value }
    }
    cmds
}
```

**Selection.** An empty dropdown or an out-of-range index displays the placeholder. An empty radio group has no choices. Options use index-based identities; when reordering a list, map your stored selection to the new index. The app closes an open dropdown after accepting a choice. For a three-state checkbox, choose the next state in your update handler.

**Выбор.** При пустом списке или неверном индексе выпадающий список показывает подсказку. В радиогруппе неверный индекс означает, что ничего не выбрано. При перестановке пунктов обновите индекс выбора. За закрытие списка после выбора и за цикл состояний чекбокса отвечает приложение.

**Slider.** The range, step, width and disabled state come from `ui.kit.SliderSpec`. Use arrow keys for one increment, Page Up/Down for ten, Home/End for the bounds, or drag the thumb. Keep the track width within its container. The slider's message type must implement `std.Clone`.

**Слайдер.** Диапазон, шаг, ширина и блокировка задаются в `ui.kit.SliderSpec`. Стрелки меняют значение на один шаг, Page Up/Down на десять шагов, Home/End выбирают границы. Бегунок можно перетаскивать мышью.
