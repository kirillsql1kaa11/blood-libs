# Control variants, density & profiling / Варианты, DPI и профиль

`bui.ControlSet{density:.Compact,dark:true,radius:8.0}` is app-owned. Reuse it across controls; a different density doesn't change their stable keys. Existing APIs retain their defaults.

| Call | Options |
|---|---|
| `button_variant(mut v,key,label,tone,set,enabled,msg)` | Solid, Outline, Quiet, Destructive; Compact, Regular, Roomy |
| `toggle_variant(mut v,key,label,checked,face,set,msg)` | Bare, Tile, Outline; same native accessible switch |
| `progress_variant(mut v,key,value,width,face,set)` | Track (flat), Capsule (rounded), Meter (status thresholds 0.70/0.90) |
| Five existing forms: `bui.FormStyle.variant` | Plain, Outlined, Filled |

**DPI.** `bui.sync_density(mut scene, window)` reads that window's monitor backing scale and host UI zoom through `ui.WindowHost`, sets the scene's pixel scale for scroll physics and returns the two factors. Call on attach and on a monitor or zoom change; headless/unsupported hosts fall back to 1×. Pass the result to `bui.hairline(d)` for a 1-device-pixel rule or `bui.snap_point(x,d)` for crisp alignment. Normal text, controls and hit boxes stay in logical points: never scale them a second time. This does not claim per-monitor support beyond what the platform driver reports.

**Проверка скорости.** Профиль действительно строит нативную таблицу на 10 000 строк, выводя 12 за раз; на каждом кадре сдвигается окно и обновляется пружинная анимация. Перед замерами проходят 12 прогревочных кадров. Отдельно замеряются индексация и CPU-обработка кадров. Это headless-тест, а не FPS физического дисплея.

From the workspace with the pinned Blood toolchain:
```sh
blood build --frozen uiprofile.main -o ui-profile
python tools/ui-profile/profile.py ./ui-profile
```
On Windows, use `ui-profile.exe`. Baselines are machine-specific; the script reports median, P95 and peak node count instead of an arbitrary CI speed threshold.

[Sample Linux run (JSON)](../tools/ui-profile/sample-linux.json): Blood 0.0.25, default native build, headless outline text, three processes. Both the actual row at each new offset and interpolated spring widths are validated. The timings are descriptive, not a graphics benchmark or cross-platform speed comparison.
