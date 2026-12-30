# Visual variants / Варианты внешнего вида

Native Blood UI 0.5.0. All the control functions below emit native scene nodes and typed messages; the website models them in HTML rather than executing the desktop runtime.

Выберите общий стиль для контролов или задайте стиль индивидуально. Их форма, геометрия, тени и состояния меняются, а не только цвет.

| Look | Native treatment |
|---|---|
| Flat | Sharp edges, flat button, underline-only field, thumb switch, square slider handle |
| Depth | Elevated lighting/shadow and sprung press, recessed input, mechanical switch/key, thicker slider |
| Glass | Translucent tinted surface, gradient rim, rocker, rounded slider handle |
| Soft | Pill-style action + field, selected chips, segmented radios, wide rounded slider track |

`Glass` is a translucent native material on every supported desktop target, not a promise of Windows backdrop blur. For macOS overlay frost see [native surface effects](effects.md). All methods accept `VisualSpec{look,dark,density,radius,animate}`; density is Compact/Regular/Roomy. Flat uses sharp edges and Soft derives its capsule radius from the height; Depth and Glass honor a bounded custom radius.

```blood
let style = bui.VisualSpec {look:.Depth, density:.Regular, animate:true}
bui.visual_button(mut v,"send","Submit",.Solid,style,true,.Save)
bui.visual_input(mut v,"name","Name",state.name,style,|move value| Msg.Input(move value))
bui.visual_toggle(mut v,"sync","Sync",state.synced,style,.Toggle)
bui.visual_check(mut v,"all","Choose all",.Indeterminate,style,.Check)
bui.visual_radio(mut v,"mode",["Local","Online"],.Some(0),style,|i| Msg.Pick(i))
bui.visual_select(mut v,"location","Choose",["North","South"],.None,false,style,.ToggleMenu,|i| Msg.Pick(i))
bui.visual_slider(mut v,"gain","Gain",0.75,ui.kit.SliderSpec{},style,|x| Msg.Slide(x))
bui.visual_card(mut v,"card","Workspace","3 local files",style,|mut v| {v.label("Report")})
bui.visual_loader(mut v,"loading",.Orbit,32.0,style)
```

All inputs send changes to the caller. The caller owns selection, active values, text, menu open state, and actions. Select navigates with Up/Down plus Escape and normal native activation. Sliders preserve finite clamping, stepping, drag and keyboard navigation. Four loader faces are Minimal (spinner), Orbit (ring), Blocks (bars), and Panel (skeleton); reduce motion snaps or freezes presentation without disabling operation.

For a real physical-looking press with a spring shadow and a button face that compresses, use the separate gesture API:

```blood
bui.visual_press_button(mut v,"press","Press",.Solid,style,state.held,|g| Msg.Gesture(g))
```

In the update handler, set held on Held, clear it on Cancelled or Released, and commit only on Activate or Released {activate:true}. This avoids false clicks when a pointer leaves the action. Keyboard users can activate normally. If the scene uses reduced motion or animate=false, the press reaches its final style immediately.

Варианты не заменяют прежние API; они работают рядом с ними. Поля остаются нативными, метки и состояния доступны для клавиатуры и средств чтения с экрана. Эффекты нажатия и загрузки уважают настройки движения самого интерфейса.

Tested with the pinned Blood toolchain:

```sh
blood test --frozen --engine native -k 'bui visual'
```
