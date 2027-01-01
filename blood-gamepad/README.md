# Blood Gamepad 0.2.0

<img src="../docs/assets/packages/gamepad.svg" width="48" height="48" alt="">

**Xbox-контроллеры в Windows x64 через XInput.** Одна функция опрашивает выбранный слот, другая по явному вызову управляет двумя вибромоторами. Пакет не создаёт фоновых потоков, не меняет состояние игры и ничего не отправляет контроллеру при чтении.

## Быстрый старт

Добавьте пакет `gamepad` с разрешением `allow_ffi: true`, затем предоставьте `gamepad.XInput` в корне приложения. Вызывайте `poll` в своём игровом цикле. Слот `.One` соответствует индексу XInput 0, `.Four` — индексу 3; `Slot.from_index` отвергает значения вне этого диапазона.

```blood
namespace pad_demo

pub fn main() -> u8 {
    provide { gamepad.XInput } {
        let result = try gamepad.poll(.One, gamepad.DeadZones {})
        match result {
            .Ok(.Some(s)) => { if s.down(.A) { 1 } else { 0 } },
            .Ok(.None) => 2,
            .Err(_) => 3
        }
    }
}
```

`.Some(state)` означает, что контроллер сейчас подключён. `.None` — что он отключён или не был подключён; следующий опрос того же слота обнаружит повторное подключение. Ошибки ОС сохраняют код в `Error.System { code }`. Вне Windows живые вызовы возвращают `Error.UnsupportedPlatform`; обработка записанных значений через `normalize` не зависит от ОС.

### Управление

- `state.down(.A)` проверяет кнопку; `state.just_pressed(previous, .A)` и `state.just_released(previous, .A)` сравнивают два отсчёта **одного** контроллера. Сбрасывайте предыдущий отсчёт при отключении. Поддерживаются A/B/X/Y, крестовина, Start/Back, LB/RB и нажатие обоих стиков.
- `state.left.x/y` и `state.right.x/y` дают векторы единичного диска: вправо и вверх положительно. Мёртвая зона круглая, после неё ход плавно растягивается до единицы. Курки `state.left_trigger/right_trigger` независимы, от 0 до 1. `state.raw` содержит исходные целые числа и счётчик `packet`.
- `DeadZones {}` задаёт пороги 7849/8689 для стиков и 30 для обоих курков, в единицах XInput. `DeadZones { left: 0, right: 0, trigger: 0 }` выключает фильтрацию. Порог стика ≥32767 или курков 255 отключает соответствующий нормализованный канал, но сохраняет сырые значения.
- `vibrate(.One, 20000, 8000)?`: левый низкочастотный и правый высокочастотный моторы, значения `u16` (0–65535). Результат `true` означает, что драйвер принял команду; `false` — контроллер не подключён. Перед паузой или выходом явно вызовите `vibrate(.One, 0, 0)?`. Автоматического таймера нет.

## English

Poll one of four Xbox-compatible XInput controllers on Windows x64. Grant the direct `gamepad` dependency `allow_ffi: true` and provide `gamepad.XInput` at the application root. The example above exits with 0 for connected and A up, 1 for A down, 2 for disconnected, or 3 for a backend error.

`poll(slot, zones)` gives `.Some(State)` for a connected slot and `.None` when unplugged. A subsequent poll sees a reconnect; discard your previous sample when a slot disconnects. Other Windows errors retain their native code. Portable `normalize(Raw, DeadZones)` works on any target; off Windows the live calls return `UnsupportedPlatform`, not “disconnected”.

Use `down`, `just_pressed` and `just_released` for the 14 documented digital buttons. Compare successive samples from the **same** controller. The two sticks are radial, direction-preserving vectors of length ≤1 (right/up positive); triggers are independent 0–1 values. The unfiltered packet, buttons and axes remain in `state.raw`. Default raw thresholds are left 7849, right 8689 and triggers 30. Zero removes the dead zone; a stick threshold ≥32767 or trigger threshold of 255 silences that normalized channel.

`vibrate(slot, left, right)` drives the low/high-frequency motors with 16-bit speeds. It returns false for a disconnected slot, or true when Windows accepts the request, not proof of physical movement. Call it with zero speeds on pause/exit. Polling alone never vibrates. Uses the system XInput 9.1.0 import library (`xinput9_1_0`); no extra distributed DLL or DirectInput/SDL backend. The Xbox Guide/Home and Share buttons are not exposed by this API.

**Test / Проверка:** `blood test --frozen -k 'gamepad.' --engine native`. Tests exercise recorded state layout, thresholds, button edges and errors. On Windows the smoke test polls all four slots without sending vibration; if none is connected it verifies the disconnected path. To verify actual button inputs and motor operation, run your app on a Windows machine with a controller.

[Microsoft: XINPUT_GAMEPAD](https://learn.microsoft.com/en-us/windows/win32/api/xinput/ns-xinput-xinput_gamepad) · [GetState](https://learn.microsoft.com/en-us/windows/win32/api/xinput/nf-xinput-xinputgetstate) · [SetState](https://learn.microsoft.com/en-us/windows/win32/api/xinput/nf-xinput-xinputsetstate)

## 0.2: profiles and four-controller events / Профили и события

```blood
let pilot = gamepad.Profile { zones:gamepad.DeadZones {right:4000} }
pilot.bind_button(.A,.RightShoulder)
pilot.bind_axis(.RightY, gamepad.AxisBinding {source:.RightY,inverted:true,curve:.Gentle,gain_percent:90})
let hub = gamepad.Hub {}
// Retain the hub across game-loop frames. Every slot can have a different profile.
let events = hub.poll_all([pilot,gamepad.Profile {},gamepad.Profile {},gamepad.Profile {}])?
for event in events {
    if event is .Pressed {slot:.One,button:.A} { /* confirm */ }
}
```

A profile maps each of 14 logical buttons and six logical axes to a physical input. The default profile is identity. Dead zones are applied first; each axis then uses linear, quadratic (Gentle), or cubic (Fine) response, gain (0–255 percent, clipped to one), and optional sign inversion. An inverted trigger is negative; mapping an axis does not impose a new trigger range. Multiple logical controls can share a physical source. Use `apply_profile(raw,profile)` without device access.

`Hub.poll_all` reads the four XInput 9.1.0 slots once, then publishes a complete frame. If an OS poll fails, the previous hub state stays intact. A newly connected device emits Connected and sets its baseline even when a button is held; unplugging emits Disconnected, not phantom release/press events. Changes in later frames yield Pressed, Released, AxisMoved tagged with slot. Movement accumulates against the last reported axis value (threshold 0.005), and return to exactly zero is reported. `hub.state(slot)` retains precise values. For replay and deterministic tests call `hub.sample(slot, optional_raw, profile)`. A slot is not a permanent physical ID; XInput polling cannot detect a press/release pair entirely between samples.

По-русски: задайте отдельный профиль для каждого игрока, храните один Hub между кадрами и опрашивайте все четыре слота за вызов. События подключения, отключения, кнопок и осей всегда содержат слот. Проверки без физического геймпада используют записанные состояния: они не проверяют реальную вибрацию или переподключение железа.
