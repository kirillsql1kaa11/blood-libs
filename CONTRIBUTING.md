# Contributing to Blood Libs

[English](#english) · [Русский](#русский) · [Commands / Команды](#commands--команды)

## English

**Start small.** Pick the package you use and reproduce the problem on the version in its `package.blood`. [Open an issue](https://github.com/kirillsql1kaa11/blood-libs/issues/new/choose) for a bug or feature: include the package, version, OS, Blood version, expected result and the smallest example that shows the actual result. For a larger API change, explain the use case before designing the API.

**Make the change.** Work in a branch based on `main`. Keep the library API and tests together in its `blood-*` directory. Follow the surrounding Blood naming and layout; keep native calls behind explicit capabilities and declare new FFI symbols in the manifest. A new platform needs tested behavior or a clear unsupported result. Preserve existing behavior unless the change is explicitly breaking. Use generated test data, not real documents, clipboard contents or credentials.

**Check and submit.** Run the relevant commands below, add a regression test that fails on the previous behavior, and try the public entry point your change affects. Update the package reference and both documentation languages when the public API changes. For user-visible changes add an entry under `Unreleased` in [CHANGELOG.md](CHANGELOG.md), add its Russian translation to [the generator](scripts/docs/changelog.py), and regenerate the site changelog. Open a PR using the [checklist](.github/pull_request_template.md); list actual test results and anything not tested (for example, real Xbox hardware). Do not include generated executables or temporary files.

**Release boundary.** Contributors do not need to publish anything. Maintainers version each changed package independently. They test the intended source commit before tagging it `blood-<package>-vX.Y.Z`, then update the [installer](installer/blood_libs.py) with its exact tag/revision and test installation in a fresh consumer. Existing release tags stay in place.

**Private security reports.** Do not put credentials, private files or sensitive vulnerability details in a public issue or PR. If GitHub shows **Report a vulnerability** in the repository’s Security tab, use that private channel. Otherwise ask the maintainer for a private reporting channel without sharing the details publicly.

## Русский

**Начните с примера.** Проверьте проблему на версии из `package.blood` нужной библиотеки. В [форме Issue](https://github.com/kirillsql1kaa11/blood-libs/issues/new/choose) укажите пакет и его версию, ОС, версию Blood, ожидаемый и фактический результат. Приложите минимальный воспроизводимый пример. Для нового большого API сначала опишите задачу пользователя.

**Внесите изменение.** Создайте ветку от `main`. Код библиотеки и её тесты держите в соответствующей папке `blood-*`. Следуйте стилю соседних функций. Доступ к ОС оформляйте через явные capabilities, новые FFI-символы объявляйте в манифесте. Если платформа не поддерживает функцию, верните явный результат вместо имитации успеха. Сохраняйте совместимость, если не планируете ломающий релиз. Для тестов создавайте искусственные данные, не используйте личные документы, содержимое буфера обмена или токены.

**Проверьте и откройте PR.** Запустите подходящие проверки ниже и добавьте тест, который воспроизводит исходную ошибку. Проверьте публичный API в приложении-потребителе. При изменении API обновите README пакета и документацию на двух языках. Добавьте заметное пользователю изменение в раздел `Unreleased` файла [CHANGELOG.md](CHANGELOG.md), переведите строку в [генераторе](scripts/docs/changelog.py) и пересоберите страницы истории. Заполните [шаблон PR](.github/pull_request_template.md): укажите команды, результаты и то, что не проверяли, например настоящий контроллер. Не включайте в коммит бинарники и временные файлы.

**Релизы.** Автору PR не нужно ничего публиковать. Мейнтейнер выпускает только изменившиеся пакеты: проверяет конкретный коммит, ставит отдельный тег `blood-<пакет>-vX.Y.Z`, обновляет тег и ревизию в [установщике](installer/blood_libs.py) и проверяет установку в чистый проект. Уже опубликованные теги не перемещают.

**Безопасность.** Не публикуйте секреты, личные данные или чувствительные подробности уязвимости в Issue или PR. Если GitHub показывает **Report a vulnerability** во вкладке Security, используйте закрытую форму. Если её нет, попросите мейнтейнера указать приватный канал, не раскрывая подробности публично.

## Commands / Команды

Run from the repository root / Запускайте из корня репозитория.

**Windows x64.** PowerShell 7, Git, Blood 0.0.25, LLVM-MinGW (Clang 22). The interactive demo needs Direct3D 12 / Для интерактивного демо необходим Direct3D 12.

```powershell
pwsh -File build.ps1
pwsh -File test.ps1
pwsh -File mini-apps/build.ps1 -Test
.\out\Demo.exe --showcase
```

**Linux x64.** Use the toolchain pinned in [CI](.github/workflows/ci.yml): Blood 0.0.25, Clang/LLD 19 and OpenSSL development headers. Put the compiler and Clang on PATH / Добавьте компилятор и Clang в PATH.

```sh
blood pkg fetch
blood pkg fetch --frozen
blood check --frozen
blood test --frozen -k 'bui.' --engine native
python3 scripts/ci/test-libraries.py blood-docx
```

**Installer / Установщик.** Fast, deterministic tests / Быстрые воспроизводимые тесты:

```sh
python3 -m unittest discover -s installer/tests -v
```

**Docs and gallery / Сайт и галерея.** The changelog generator uses Python 3.8+. For the browser tests, use a Python environment with Playwright and its Chromium build as configured in [CI](.github/workflows/ci.yml). / Генератору нужен Python 3.8+; для браузерных тестов установите Playwright и Chromium его версии, как в CI.

```sh
python3 scripts/docs/changelog.py
python3 scripts/docs/changelog.py --check
python3 tests/documentation.py
python3 tests/gallery.py
python3 tests/gallery_expanded.py
python3 tests/gallery_snippets.py
```

**Benchmarks / Замеры.** Run on a quiet machine and compare like-for-like workloads; retain the raw report in `out/benchmark-results.json`. / Сравнивайте одинаковую нагрузку на одной машине; сохраняйте исходный JSON с условиями замера.

```powershell
pwsh -File benchmark.ps1 -Warmup 2 -Samples 7
```
