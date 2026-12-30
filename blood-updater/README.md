# Blood Updater 0.1.0

<img src="../docs/assets/packages/updater.svg" width="48" height="48" alt="">

**RU** · [English](#english)

Обновление одного файла приложения через публичные GitHub Releases. `check` читает релиз, `prepare` скачивает и проверяет его, но не меняет программу. Уже закрытую программу заменяет отдельный вызов `apply` из вашего лаунчера. Библиотека **не запускает скачанный файл**, не повышает привилегии, не регистрирует службы и ничего не делает при импорте.

## Подключение

В потребителе укажите `caps: [.Fs,.Process]` и зависимость `Dep { name:"updater", caps:[.Fs,.Process], allow_ffi:true }` (путь/источник задаёт установщик или workspace). Нужен **Blood 0.0.25**. На Linux нужны системный curl и OpenSSL libcrypto (для линковки на Ubuntu: `libssl-dev`); на Windows x64 используются системные curl и BCrypt, на macOS предусмотрены curl и CommonCrypto. Пути к исполняемому curl фиксированы: `/usr/bin/curl` или `C:\Windows\System32\curl.exe`. Системы с другим расположением Windows пока не поддерживаются. Оболочка, поиск по PATH, пользовательский curlrc, прокси и переменные окружения приложения не используются.

~~~blood
pub fn stage_update(app_path:str,trusted_sha256:str)->bool fails { updater.Error } {
 provide { std.sys.SystemProcess, std.sys.SystemFs, updater.Digest } {
  let src = updater.Source { owner:"acme",repo:"editor",asset:"Editor-x64.exe" }
  let pin = updater.Pin { tag:"v1.4.0",name:"Editor-x64.exe",sha256:trusted_sha256.clone() }
  updater.prepare(src,"1.3.2",pin,app_path)?
 }
}
~~~

`trusted_sha256` должен прийти **из доверенного независимого источника**: например, встроенного в лаунчер списка или проверенного вашей программой подписанного манифеста. Не используйте хеш, рассчитанный по только что скачанному файлу, или непроверенный текст релиза. Сам Updater не проверяет подписи манифестов. При включённых пользователем автообновлениях приложение может проверять релиз при старте; встроенного фонового таймера нет.

1. `check(source,current)` возвращает `.None`, если обновления нет. Для публичного `/releases/latest` проверяются стабильный SemVer (с необязательным `v`), отсутствие draft/prerelease, точное имя единственного загруженного asset и его канонический URL. Неверный ответ, отсутствующий файл и сетевая ошибка не выдаются за отсутствие обновления. Имена asset ограничены безопасным ASCII без пробелов. Нет private repos, prerelease-каналов или тегов с префиксом имени пакета.
2. `prepare` возвращает `true`, только когда проверенные байты лежат по адресу `<target>.blood-next`. Размер проверяется по GitHub, SHA-256 по pin; максимум 64 MiB для asset и 1 MiB для метаданных. TLS проверяет системный curl; разрешён один HTTPS-редирект на конкретные хосты GitHub CDN. Старый файл приложения в этом шаге не меняется.
3. Для восстановления после обрыва питания сохраните результат `installed_checksum(target)` до замены. После выхода основной программы лаунчер вызывает `apply(target,current,pin)` с **тем же доверенным pin**. Хеш проверяется повторно. Рядом сохраняется побайтовая резервная копия `.blood-prev`, затем выполняется атомарная замена. Результат — SHA-256 сохранённой копии. Если Windows держит файл открытым и блокирует замену, получаете ошибку, а не принудительное завершение приложения.
4. `rollback(target,installed_sha,backup_sha)` восстановит копию только при совпадении обоих хешей. Очистка отдельная: `clear_staged(target,pin.sha256)`, `clear_backup(target,backup_sha)`. До очистки старой копии новые данные поверх неё не пишутся; оставшиеся после сбоя файлы можно проверить и использовать повторно.

Целевой файл должен уже существовать; передавайте **абсолютный путь** в приватном каталоге приложения. Приложение само сериализует обновления; совместно доступные для записи и недоверенные каталоги не поддерживаются. Обновляется один обычный файл, не ZIP, каталог, MSI, драйвер или комплект приложения. Максимальный размер предыдущей версии тоже 64 MiB. GitHub-имя asset может отличаться от имени локального файла. Путь не извлекается из ответа сети.

## English

The library checks a public repository's latest stable GitHub Release, selects an exact asset, and can prepare an update during application startup. `prepare` does **not** replace the installed program or launch the asset. A separate trusted launcher calls `apply` after the application has exited. No services, scheduler, elevation, or code execution are installed by this library.

- **Dependencies:** Blood 0.0.25; capability grants `.Fs` and `.Process`, plus `allow_ffi:true` for platform SHA-256 (Windows BCrypt; OpenSSL libcrypto on Linux; CommonCrypto on macOS). The HTTPS transport invokes only system curl, without a shell or inherited environment, at `/usr/bin/curl` or `C:\Windows\System32\curl.exe`. Linux consumers must link libcrypto. Explicit application proxies, non-default Windows locations, private repositories and WASM are not supported.
- **Trust:** provision an independent lower-case SHA-256 pin bound to the exact tag and asset name. For unattended upgrades, your application can validate an authenticated/signed update manifest, then pass the trusted pin; the library itself does not verify manifest signatures. A hash copied from the downloaded binary or untrusted release metadata is not authenticity verification.
- **Selection:** `check(source,current)` compares SemVer precedence, not strings, rejects drafts and prereleases, and returns `.None` if current. Missing/ambiguous assets fail closed. Only bare stable SemVer or `v`-prefixed tags and conservative ASCII asset names are accepted. Size bounds are 1 MiB metadata and 64 MiB for each file.
- **Transport:** system certificate verification, HTTPS/TLS 1.2+, explicitly bounded capture/download, no automatic redirects or credentials. Only one redirect is accepted, to `release-assets.githubusercontent.com` or `objects.githubusercontent.com`.
- **Application lifecycle:** after an explicit opt-in, call `prepare(src,current,pin,absolute_target)`. It returns true when `.blood-next` is ready. Before applying, persist `installed_checksum(target)` alongside the new pin. If power or the launcher fails after the atomic swap, this old digest makes the backup independently verifiable even if `apply` did not return. From a separate launcher call `apply(target,current,pin)` after the original process exits. It rechecks the digest, backs up the old contents into `.blood-prev`, atomically replaces the installed file, and returns the backup SHA-256. To restore, call `rollback(target,installed_sha,backup_sha)`. Retain the trusted pins between launches. After confirming the result call the explicit `clear_staged` and `clear_backup` functions with the expected digests. A differing existing side file is never silently overwritten.
- **Scope:** a single existing file in a private application directory controlled by the caller. Serialize update operations in your application, and do not accept target paths from untrusted input. No support for archives, installers, bundles, writable-by-others directories, running-process termination, or OS package managers.

Public functions also support separate phases: `metadata_url`, `select_release`, `check`, `download`, `verify`, `checksum`, `installed_checksum`, `stage`, `prepare`, `apply`, `rollback`, `clear_staged`, `clear_backup`. All networking and file writes are explicit effects. The native fixture tests use no network and install no applications:

~~~sh
blood test --frozen -k 'updater.' --engine native
~~~

[GitHub Releases API](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [curl options](https://curl.se/docs/manpage.html)

**Opt-in live metadata smoke / необязательная сетевая проверка.** From the repository root, run the command below after the normal dependency fetch, with Blood 0.0.25, Git, Python and direct HTTPS access. It builds a temporary consumer with an offline lock. It makes a single unauthenticated GET to the public `kirillsql1kaa11/blood-libs` latest release and verifies the returned `Demo.exe` asset metadata. It neither downloads nor starts the executable, and does not touch the installed application or clipboard. A nonzero exit can also mean GitHub is unreachable or rate limited. This command is separate from the deterministic tests.

~~~sh
python blood-updater/smoke/github_release.py
~~~
