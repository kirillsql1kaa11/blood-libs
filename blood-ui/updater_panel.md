# Updater Panel / Панель обновлений

Blood UI's native, controlled component for applications using Blood Updater.
No Update dependency or networking is imported by the UI. Rendering does not
check the network, start a worker, change a file or install any update.

```blood
// App state:
bui.UpdaterPanelState{
    current:"1.2.0",channel:.Stable,title:"Application updates",
    status:.Downloading,available:"1.3.0",received:262144,total:1048576
}
// Drawing:
bui.updater_panel(mut v,"updates",s.updates,true,|a| Msg.Update(a))
```

The available channels are .Stable, .Beta and .Nightly. Their controls send
`UpdaterAction.SelectChannel`; the application maps them to corresponding actual
`updater.Channel` values before requesting and authenticating release metadata.
Use `updater_transition(mut state,action)` if wanted for local state transitions
after accepting an action. It refuses incompatible events. Progress is supplied
by the application; `updater_fraction` clamps misleading/invalid counts for display,
but the Ready gate never infers verification from the progress bar.

| Status / Состояние | Action / Действие |
| --- | --- |
| Idle, Current, Failed | Check (explicitly start metadata retrieval or retry) |
| Available | Download, Cancel |
| Downloading | Pause, Cancel |
| Paused | Resume, Cancel |
| Ready | ConfirmApply request, then separately ApplyNow or Cancel |
| Applying | status only; no unsafe mid-apply interruption |

The app must recheck the signed manifest and stage the full verified target
before setting `status:.Ready, verified:true`. The UI also requires
`total>0, received==total` and a target version. A first "Review and apply"
activation sends only ConfirmApply, which opens the second affirmative
confirmation via `confirm_apply:true`. The separate ApplyNow activation is
the only apply request. It is not installation permission for a hidden timer or
another release; revalidate the exact verified candidate in the application and
perform replacement through the trusted launcher after exit.

## Bind to Blood Updater / Пример связи

Actual Updater integration, called by the owning application's worker rather
than by the UI drawing callback:

```blood
// Authenticate exact manifest bytes with an independently pinned key.
let verified=updater.verify_signed_manifest(manifest_bytes,signature,key,source,
    current,channel,catalog.high_water)?
let (candidate,pin)=verified.full()
let transfer=updater.begin_resume(candidate,pin)?
// .Download starts a job. Each explicitly scheduled worker step:
let p=updater.resume_step(mut transfer,262144)?
panel.received=p.received
panel.total=p.total
panel.status=if p.state is .Paused {.Paused} else {.Downloading}
// .Pause => stop scheduling new steps and updater.resume_pause(mut transfer).
// .Resume => updater.resume_continue(mut transfer) and schedule next step.
// Once p.state is .Ready (after full size and SHA verification):
let data=updater.resume_finish(move transfer)?
updater.stage_signed(absolute_target,catalog,verified,move data)?
panel.verified=true
panel.status=.Ready
// ApplyNow: the owning app stores a trusted catalog/plan and exits;
// its separate trusted launcher calls apply_signed.
```

Example fragments illustrate distinct events, not an automatic download loop.
The native component tests use synthetic app state and actual user-equivalent
keyboard/click events. They do not download an update. Full signed Updater
integration and loopback TLS tests live in [Blood Updater](../blood-updater/resumable.md).

**RU.** Панель показывает выбранный канал, текущую и доступную версию, статус и
фактический прогресс. Для проверки, скачивания, паузы и продолжения она посылает
события приложению, а не вызывает Интернет внутри отрисовки. Приложение
самостоятельно проверяет цифровую подпись, SHA и каталог версий. Кнопка
применения появляется только после полной верификации, затем требуется второе
явное подтверждение. Закрытие подтверждения не запускает обновление. Смена
канала сбрасывает предыдущую локальную информацию; переходы, которые нельзя
безопасно выполнить в текущем состоянии, блокируются. Приложение решает,
сохранять ли контрольную точку и когда остановить рабочий поток.

```sh
blood test --frozen --engine native -k updater_panel
```
