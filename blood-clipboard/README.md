# Blood Clipboard 0.1.0

<img src="../docs/assets/packages/clipboard.svg" width="48" height="48" alt="">

Буфер обмена Windows x64 для Blood 0.0.25: текст Unicode, список путей к файлам и растровые изображения. Чтение и запись выполняются только по вызову приложения. Библиотека не следит за буфером в фоне, не открывает перечисленные файлы и не отправляет их куда-либо.

**Как использовать.** Пакет называется `clipboard`; в зависимости включите `allow_ffi:true`. Для записи передайте действительный HWND окна вашего приложения; для чтения можно передать 0. Предоставьте `clipboard.Win` в корневой функции приложения. Вызывайте из обработчиков **Копировать** и **Вставить**, а не при запуске.

```blood
fn copy_selection(hwnd:u64,text:str) needs { clipboard.Win } fails { clipboard.Error } {
    clipboard.write_text(hwnd,text)?
}

fn paste_image(hwnd:u64)->clipboard.Image needs { clipboard.Win } fails { clipboard.Error } {
    clipboard.read_image(hwnd)?
}
```

| Формат / format | Чтение / read | Запись / write |
| --- | --- | --- |
| CF_UNICODETEXT | `read_text(hwnd) -> str` | `write_text(hwnd, value)` |
| CF_HDROP | `read_files(hwnd) -> Vec<str>` | `write_files(hwnd, paths)` |
| CF_DIB | `read_image(hwnd) -> Image` | `write_image(hwnd, image)` |

- `available(.Text)`, `available(.Files)`, `available(.Image)` проверяют наличие формата без чтения содержимого. Состояние может измениться до вставки: обрабатывайте ошибку чтения.
- Текст записывается в UTF-16LE с переносами CRLF и нулём в конце; чтение сохраняет имеющиеся переносы. Пустая строка допустима; встроенный ноль и непарные суррогаты не допускаются.
- Файлы: непустой список полных путей Windows (в том числе UNC), до 4096 путей. Зависимые от текущего каталога пути и пространство устройств `\\.\` не принимаются. Только Unicode DROPFILES; не копирует содержимое файлов.
- `Image { width, height, rgba }`: плотно упакованные байты RGBA, строки сверху вниз. Чтение: стандартный 40-байтовый заголовок, BI_RGB, 24/32 бита, без палитры; строки в обоих направлениях. Запись: совместимый 24-битный DIB. Альфа при записи отбрасывается, при чтении равна 255. Не PNG, не DIBV5. Ограничения: 16 МиБ для текста/путей, 64 МиБ для блока изображения, до 16384 по каждой стороне.
- Каждая операция записи заменяет предыдущее содержимое одним форматом. Если другая программа удерживает буфер, возвращается `.OpenFailed`: текущее содержимое не меняется. При `.SetFailed` буфер уже мог быть очищен. `.CloseAfterWrite` означает, что Windows приняла данные, но не подтвердила закрытие; не повторяйте такую запись вслепую.
- Чистые функции `encode_text/decode_text`, `encode_files/decode_files`, `encode_image/decode_image` работают с байтами без доступа к ОС.

## English

Windows x64 clipboard bindings for Blood 0.0.25. Supply `clipboard.Win` at the application root, and pass an HWND owned by your app for writes (zero is accepted for reads). Call only on explicit copy/paste actions. No background monitoring, file opening or network access.

The table above lists the public read/write pairs. Text uses UTF-16LE; writes normalize newlines to CRLF. Files are Unicode DROPFILES lists of fully qualified Windows paths, not file contents. Images use top-down, tightly packed RGBA8 in Blood: 24- and 32-bit uncompressed BI_RGB with a 40-byte header are accepted; writes emit 24-bit padded BGR. Alpha is discarded on write and returned opaque on read. Palette/bitfield/compressed/DIBV5 and ANSI file drops are not supported. The library rejects oversized blocks and malformed fields; limits are 16 MiB for text/file lists, 64 MiB for images, 4096 paths and 16384 pixels per dimension.

`available(format)` checks for presence only; handle races and failures on the read itself. Writes prepare owned movable memory before opening or clearing the clipboard, transfer ownership only after Windows accepts the handle, and free it on earlier failures. `.OpenFailed` leaves existing contents intact; `.SetFailed` can leave the clipboard empty; `.CloseAfterWrite` means the data has already been accepted. Each write replaces all previous clipboard formats. Pure codecs can operate without Windows or clipboard permission.

## Verification

- `blood test -k 'clipboard.' --engine native`: pure byte-format fixtures; no clipboard access.
- `python blood-clipboard/qa/run_fixture.py` (Linux): calls the public Blood API through a native in-memory Win32 test double, checking handle ownership, Unicode, file/image round trips, rejected writes and cleanup.
- `python blood-clipboard/qa/check_windows.py`: builds a fresh external Blood consumer. On Linux it compiles Windows x64 COFF objects; on Windows with LLVM-MinGW it links and runs a no-operation executable. Neither test reads or changes a system clipboard. A separate interactive routine in the probe is disabled by default; its explicit opt-in replaces clipboard contents with synthetic sample data.

[Microsoft: clipboard ownership](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setclipboarddata) · [DROPFILES](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/ns-shlobj_core-dropfiles) · [BITMAPINFOHEADER](https://learn.microsoft.com/en-us/windows/win32/api/wingdi/ns-wingdi-bitmapinfoheader)
