# Blood GeoIP 0.1.0

<img src="../docs/assets/packages/geoip.svg" width="48" height="48" alt="">

**RU** · Офлайн-библиотека для поиска примерного географического региона по IPv4/IPv6 в базе формата MaxMind DB (`.mmdb`). Библиотека написана на Blood и принимает уже загруженный пользователем массив байтов. Она не читает сетевые настройки, не определяет IP устройства, не делает запросов в интернет и не передаёт адреса третьим лицам.

**EN** · Offline IPv4/IPv6 lookup of approximate geographical information from a caller-owned MaxMind DB (`.mmdb`) file. Pure Blood, no FFI or capabilities; the caller handles the file, licensing and authenticity. No external API, automatic IP discovery, network requests or tracking.

## Пример / Example

```blood
// Supply bytes from your own verified, appropriately licensed local MMDB database.
fn find_location(move bytes:Vec<u8>, ip:str)->Option<geoip.Location> fails { geoip.Error } {
    let db=geoip.Database.open(move bytes)?
    db.lookup(ip)?
}
```

Сохраняйте `Database` для повторных запросов; вызовы не изменяют её. Никакая база не поставляется с библиотекой. / Reuse the immutable database for multiple lookups. No database or geographical dataset is bundled.

| API | Поведение / Behaviour |
| --- | --- |
| `Database.open(move bytes:Vec<u8>)` | Проверяет метаданные и границы, принимает файл во владение / Validates metadata, separator and boundaries, owns supplied bytes. |
| `db.metadata()` | `database_type`, `major`, `minor`, `ip_version`, `record_size`, `node_count`, `build_epoch`. |
| `db.lookup(ip)` | Поиск с английскими названиями / English-language lookup. |
| `db.lookup_in(ip, locale)` | Названия по коду локали, при отсутствии выбранного языка используется `en`, если и его нет — `.None` / Exact locale then English fallback; no invented translation. |

Результат / Result:

```blood
match db.lookup_in(ip,"ru")? {
 .Some(loc) => {
    let country = loc.country_code  // Option<str>
    let name = loc.country_name     // Option<str>
    let city = loc.city             // Option<str>
    let regions = loc.subdivisions  // Vec<geoip.Subdivision>: optional code and name
    let lat = loc.latitude          // Option<f64>
    let lon = loc.longitude         // Option<f64>
 },
 .None => {},
}
```

`.None` indicates no matching network in the file. `.Some(location)` can contain just some fields or no geography if the matched record has none. Names, ISO codes, and coordinates are optional; the reader does not guess values from unrelated fields. Coordinates are accepted only as finite floating-point values in the valid latitude/longitude ranges. IP geolocation is approximate, often reflects an ISP/VPN gateway, and cannot locate a specific person, address, household or device.

`.None` означает отсутствие соответствующей сети. При наличии записи отдельные поля могут быть пустыми, в том числе в базе без географических данных. Данные не позволяют установить местоположение конкретного человека, его домашний адрес или точные координаты устройства.

## Формат и границы / Format and boundaries

- MMDB binary format major version 2; 24-, 28-, 32-bit search trees; IPv4 and IPv6; direct records and all four relative data-pointer widths; UTF-8 data, numbers, arrays, maps, doubles/floats and booleans. Deprecated or unknown value/record types are refused. Standard IPv4 in an IPv6 database follows the 96-bit zero prefix. IPv4-mapped IPv6 (`::ffff:…`) is normalized to IPv4 first. No country database heuristics (e.g. registered country), DNS lookups, network access or alias substitution for Teredo or 6to4.
- Адреса только в числовой форме, без портов, зоны интерфейса, пути и CIDR. Частные, loopback, link-local, multicast, документационные и ряд иных специальных диапазонов отклоняются до поиска. / Accepts literal IP strings only. Rejects common non-global/special-use IPv4/IPv6 blocks before inspecting the search tree. This is a conservative filter, not an up-to-date IANA registry classifier.
- Ограничения / Limits: file ≤256 MiB, metadata marker within the final 128 KiB, at most 16,777,216 nodes, tree traversal ≤128 bits with cycle rejection, nested decode depth ≤40, ≤8,192 decoded occurrences/work units, ≤512 entries per array/map, ≤2 MiB scalar payload per lookup. Text fields ≤64 KiB, map keys ≤256 bytes, projected strings ≤1,024 bytes. These limits can reject oversized but otherwise legitimate records.
- Checking a selected path/record does not imply a full-file integrity audit. Verify the source and integrity of your local file separately. Malformed bounds/records, duplicate map keys, invalid UTF-8, dangling and nested pointers, recursive graphs and excessive work are rejected. A country/city map's content is whatever the database creator supplied.
- Errors: `InvalidDatabase`, `UnsupportedFormat`, `CorruptRecord`, `Limit`, `InvalidAddress`, `NonPublicAddress`, `InvalidLocale`. `.None` is not an error. Verify license and authenticity before using data. Do not redistribute proprietary databases without authorization.

Format reference: [MaxMind DB binary specification](https://maxmind.github.io/MaxMind-DB/). Independent library test uses MaxMind's Python reader; Blood GeoIP does not depend on it at runtime and doesn't include its database files.

## Проверка / Verification

- `blood test --engine native` runs the deterministic native tests (record widths, compressed/mapped IPv6, localization, float/double coordinates, missing fields, prefix sentinels, private addresses, invalid inputs, malformed records, pointer cycles and expansion budget).
- `python blood-geoip/qa/interop.py` generates artificial MMDB fixtures and builds a separate Blood consumer for twelve searches, including all four pointer widths. The optional `maxminddb` Python package enables independent cross-checking; when absent the integration test still runs all Blood assertions. All geography in the test fixtures is fictional and intentionally does not assert real-world locations of the sample addresses.
