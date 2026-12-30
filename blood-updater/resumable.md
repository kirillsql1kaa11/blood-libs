# Resumable and differential updates / Возобновление и дифференциальные обновления

Blood Updater 0.2.0. These APIs work with the same exact Candidate/Pin returned by
`VerifiedManifest.full()` or the signed delta's `candidate/pin`. Authenticate the manifest
with your independently pinned public key first. Never substitute a digest computed
from untrusted downloaded bytes.

## Bounded transfer / Скачивание по частям

```blood
let (candidate,pin)=manifest.full()
let state=updater.begin_resume(candidate,pin)?
// One explicit job/worker call:
let progress=updater.resume_step(mut state,262144)?
// During a pause, no request is started:
updater.resume_pause(mut state)
let saved=updater.resume_checkpoint(state)?
// ...the application can save this record in its private directory...
let continued=updater.resume_restore(candidate,pin,move saved)?
updater.resume_continue(mut continued)
// The owning application chooses when to call the next individual chunk.
// Only after progress.state == .Ready:
let data=updater.resume_finish(move continued)?
updater.stage_signed(absolute_target,catalog,manifest,move data)?
```

The example shows the individual calls made over time, not one uninterrupted function.
`resume_step(mut s,chunk_size)` (needs Process, Digest) requests **at most one**
1–1,048,576-byte portion of the asset. It validates HTTP 206, exact
`Content-Range: bytes start-end/total`, body length and identity coding;
it rejects a missing, repeated, inconsistent or ignored range. Curl validates TLS
and uses the original GitHub-only, single-CDN-redirect policy, with no insecure modes,
custom executables or inherited configuration. Headers are bounded separately.
If a server does not support Range, the caller may explicitly choose the original
full `download(candidate,pin)` instead. A 200 response is never treated as a successful chunk.

Pause prevents **all subsequent requests**, not interruption of an already-running
bounded synchronous request. Each request is capped at 65 seconds; use your
application's worker rather than blocking its UI thread. Run one request per worker
step, observe cancellation/pause before scheduling another. Checkpointing copies the
prefix, including exact release identity, expected full SHA and a locally calculated
prefix SHA to catch damaged saved partial data. No implicit cache, file, timer or
thread is created. The application stores it itself in private state. Restored
transfers remain paused until deliberately continued. The prefix SHA is not a
publisher signature. All bytes remain unusable for installation until the final
full signed target SHA and size are verified. Final digest failure clears the
partial payload and pauses it; after deciding to retry, resume starts from zero.
`resume_finish` rechecks the digest and refuses non-Ready transfers.

`DownloadProgress` contains actual `received`, signed total `total`, and state
(.Downloading, .Paused, .Ready). No attempts to estimate progress from elapsed time.

По-русски: каждый вызов реально запрашивает следующий диапазон по HTTPS, максимум 1 МиБ.
Пауза останавливает запуск следующих запросов; текущий ограничен по времени и объёму.
Контрольная точка содержит префикс, SHA префикса, имя, тег, размер и доверенный SHA целого
файла. При восстановлении снова передаются исходные подписанные Candidate/Pin. После
сбоя конечного SHA префикс очищается, программа не обновляется. Приложение само
управляет записью контрольной точки, рабочим потоком и кнопками; автоматической
установки нет. Если сервер не поддерживает Range, явно выберите обычную загрузку.

## Delta / Дифференциальная загрузка

```blood
let (full,full_pin)=manifest.full()
let patch_info=manifest.delta(catalog.current.tag,catalog.current.sha256)
if patch_info is .Some(d) {
    // base is a bounded caller-owned copy of the exact installed version.
    // patch_bytes have been downloaded and verified against d.pin,
    // either through resume_finish() or download().
    let result=updater.delta_or_full(base,patch_bytes,d.base_sha256,
        d.pin.sha256,full,full_pin)
    // .Some(bytes) can be passed to stage_signed.
    // .None: explicitly offer the user a full download of full/full_pin.
}
```

`build_delta(base,target)` is a release-time helper using unchanged prefix,
suffix and coalesced aligned 4 KiB blocks. It returns .None when the patch is not
smaller than the full file. This is a conservative byte-level format, not a
generic compressed or multi-file patcher. Resumable transfer verifies the signed
patch asset itself; `apply_delta` separately requires the trusted base SHA and
patch SHA, exact declared base and target lengths, an individually bounded record
stream, and the target's independently trusted SHA. Files/paths/scripts are not
expressible in this format. Both inputs and reconstructed output are capped at
64 MiB. `delta_or_full` is a convenience result for explicit fallback; it does not
connect to a server, stage anything, or start a process.

В формате патча только операции копирования байт из проверенной старой версии
и вставки новых байт. SHA старой версии, SHA патча и конечный SHA берутся из
подписанных сведений. Патч не может содержать пути, команды, архивы или запуск файлов.
Если патч не подходит, приложение может предложить полную загрузку с тем же
подписанным pin. Перед заменой используйте `stage_signed`, затем
`apply_signed` из отдельного лаунчера после выхода программы. Это сохраняет
проверяемый каталог версий и резервную копию для rollback_catalog.

### Wire format / Формат патча

Little-endian unsigned values. Exact 8-byte magic `BLDELTA1`, then two u64
lengths: base bytes, target bytes. Records until EOF:

- 0x01 / COPY: u64 source offset, u64 length.
- 0x02 / INSERT: u64 length, then that many literal bytes.

No zero-length or unknown records, maximum 65,536 records; exact output
size and digest required. Sign the manifest containing the resulting patch's size
and SHA-256 separately. A modified/replayed signature or mismatched pinned key is
not repaired or silently bypassed.

## Verification / Проверка

```sh
blood test --frozen --engine native -k resumable -k delta
python blood-updater/smoke/range_local.py
```

The latter is an opt-in loopback TLS fixture using OpenSSL and system curl; its
temporary certificate is explicitly trusted only by the generated test consumer,
never installed or accepted by production transport. It exercises real range
requests and rejects incorrect range metadata, body length, encoding, ignored
Range, and the untrusted test certificate. No external network or real installed
application is contacted. The signed integration test reconstructs a synthetic
binary, stages it, explicitly applies, and rolls it back in a temporary directory.
