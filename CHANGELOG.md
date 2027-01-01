# Changelog

Notable changes to the Blood Libs workspace are listed here.

## [Unreleased]

### Added

- A documentation site for GitHub Pages covering all three libraries.
- This changelog, with release tags and a comparison link for changes since the latest release.
- Dedicated Russian and English changelog pages generated from the repository history.
- An interactive RU/EN gallery for the four existing blood-ui components, with adjustable parameters and copyable Blood calls.
- GitHub Actions for the Windows x64 build and headless checks, with benchmark JSON artifacts.
- Reproducible native DOCX benchmarks for document creation, opening, replacement, and serialization.
- GitHub issue forms for bug reports and feature requests, with a pull request testing checklist.
- A unified CLI installer with package selection, pinned versions, dry-run, and transactional manifest/lockfile updates.

### Changed

- Compact bilingual documentation catalog with separate guides and release histories for each of the fifteen libraries.
- Restyled the documentation site with a dark, red-accented, monospaced visual language inspired by Blood.

## [blood-ui-v0.6.0] - 2027-01-01

### Added

- New native visual materials, icon library, block-rich editing, multiple-series plots, motion and distinctive interactive controls. Expanded bilingual gallery.

## [blood-docx-v0.5.0] - 2027-01-01

### Added

- Import styled HTML as editable Word content without external fetching; editable OMML equations, footnotes and endnotes.

## [blood-xlsx-v0.4.0] - 2027-01-01

### Added

- Bounded native formula calculation with dependency-aware recalculation, native Excel sparklines and explicit JSON column mapping.

## [blood-notify-v0.3.0] - 2027-01-01

### Added

- Notification templates, allowlisted screen destinations and explicit cross-platform capability negotiation with optional text-only fallback.

## [blood-tray-v0.2.0] - 2027-01-01

### Added

- Nested dynamic Windows menus with checks and dividers; animated progress, status and count icons.

## [blood-gamepad-v0.2.0] - 2027-01-01

### Added

- Configurable XInput button and axis profiles and a four-controller event hub.

## [blood-sysinfo-v0.2.0] - 2027-01-01

### Added

- Live CPU/memory, disk and network counter samples, optional GPU and dedicated VRAM information, selectable local JSON diagnostics.

## [blood-capture-v0.2.0] - 2027-01-01

### Added

- Interactive own-window area selection, explicit one-shot approval and accept/discard preview.

## [blood-ipc-v0.2.0] - 2027-01-01

### Added

- Typed local RPC with bounded timeouts, version and peer validation, plus typed publish/subscribe.

## [blood-display-v0.2.0] - 2027-01-01

### Added

- Monitor change detection, optional refresh/HDR/color details and DPI-aware own-window placement profiles.

## [blood-ui-v0.5.0] - 2026-12-30

### Added

- Native rich text editing, interactive line, bar and pie charts, independent window lifecycles, and distinct visual variants across the component catalog.
- Event-driven update panel with explicit confirmation and a native showcase for the new controls.

## [blood-docx-v0.4.0] - 2026-12-30

### Added

- Editable Word charts with embedded Excel workbooks and caches, vector drawing shapes, configurable paragraph and heading styles with outline levels.
- Batch generation of independently serialized DOCX documents from a template and records or table rows.

## [blood-xlsx-v0.3.0] - 2026-12-30

### Added

- Native conditional formatting, differential styles, validation and dropdowns, and worksheet/cell edit protection (not encryption).
- Native PivotTables with cache definitions and records and Sum, Count and Average aggregations.

## [blood-updater-v0.2.0] - 2026-12-30

### Added

- Stable, beta and nightly release channels with authenticated P-256 signed manifests, caller-provisioned trusted keys and anti-replay sequence checks.
- Bounded range downloads with pause, resume, progress and verified checkpoints; hash-verified differential updates, version catalogs and explicit rollback.

### Fixed

- Request stable synchronization of verified backup bytes and POSIX parent directories before replacement; preserve ordinary executable permissions and document Windows filesystem durability limits.

## [0.2.0] - 2026-12-30

### Added

- Blood Workbench: a native Windows x64 demo combining all fifteen independently versioned packages in one application.
- Real Word and Excel exports, on-demand diagnostics and desktop tools, native graphics, local IPC and clearly labeled offline GeoIP and update examples.
- A noninteractive integrated self-test, native offscreen preview rendering, and explicit consent for own-window capture and clipboard replacement.

### Changed

- The default Demo.exe is Workbench; the original sample remains available as ClassicDemo.exe when built from source and in its original release.

## [blood-ui-v0.4.0] - 2026-12-30

### Added

- Native editable grids with virtual rows, tree navigation, date ranges, time picker, input masks and validation.
- In-app toasts, cards, empty states, adjustable and dockable panels, and native syntax editor with selection and undo/redo.
- Variants of buttons, toggles and progress, density and DPI helpers, 41 bilingual interactive gallery sections and a reproducible headless profile.

## [blood-docx-v0.3.0] - 2026-12-30

### Added

- Table and cell styles, column widths, page and section breaks, and positioned floating images.
- Optional real DOCX to PDF conversion with LibreOffice and a separate Blood host adapter.

## [blood-xlsx-v0.2.0] - 2026-12-30

### Added

- Reusable cell styles, merged ranges, row heights, column widths, freeze panes, auto-filter and stable row sorting.
- CSV import/export, column and line charts and embedded PNG images in actual OOXML workbooks.

## [blood-sysinfo-v0.1.0] - 2026-12-30

### Added

- Read-only native CPU sampling, RAM, filesystem capacity and optional battery data, with platform-aware unavailable values.

## [blood-shortcut-v0.1.0] - 2026-12-30

### Added

- Pure Blood .lnk codec and native Windows Shell Link creation with no-overwrite file helpers; no target execution.

## [blood-capture-v0.1.0] - 2026-12-30

### Added

- One-shot user-confirmed capture of the caller-owned active Windows client window; portable RGBA, crop and PNG.

## [blood-ipc-v0.1.0] - 2026-12-30

### Added

- Bounded local text and binary messages over same-user Unix sockets and Windows named pipes, deadlines and delivery receipt.

## [blood-gdi-v0.1.0] - 2026-12-30

### Added

- Bounded Windows GDI offscreen rendering of lines, rectangles, ellipses and text into caller-owned RGBA pixels; no desktop or window access.

## [blood-geoip-v0.1.0] - 2026-12-30

### Added

- Capability-free offline MaxMind-compatible MMDB reader for caller-supplied databases, IPv4/IPv6 lookup and optional region, city and coordinate data; no network lookups.

## [blood-display-v0.1.0] - 2026-12-30

### Added

- Read-only Windows monitor bounds, work area, modes, rotation and UI scale, with point and nearest monitor helpers.

## [blood-ui-v0.3.0] - 2026-12-30

### Added

- Native context menus, tooltips, calendar, RGB color picker, sortable tables, search field, avatars, badges, accordions, skeleton loading, command palette and toolbar.
- Custom app-owned palettes, system appearance detection, reduced motion policy, spring values and interactive hover and press feedback.
- Bilingual expanded interactive gallery and standalone mini-app examples: Xbox Input Lab and Report Kit.
- Distinct package logos and bilingual contributor guide.

## [blood-notify-v0.2.0] - 2026-12-30

### Added

- Windowless desktop notification API with Windows ToastGeneric, Linux freedesktop notifications and basic macOS Notification Center delivery.
- Windows local images, protocol actions, duration and audio options, progress, tagged replacement, groups and native scheduling; Linux capability-based notification actions and replacement.
- Validated payloads, portable in-process notification queue and delayed delivery, with explicit unsupported-platform errors and legacy tray API compatibility.

## [blood-docx-v0.2.0] - 2026-12-30

### Added

- Native rich text, merged table cells, embedded PNG/JPEG images and image extraction, bullets and numbered lists.
- Page margins and orientation, headers and footers, PAGE and TOC fields, hyperlinks and watermarks.
- Cross-run text replacement, template values, supported document merging and Markdown conversion; legacy API preserved.

## [blood-xlsx-v0.1.0] - 2026-12-30

### Added

- Create, open, edit and serialize real XLSX workbooks with multiple worksheets, typed cells and stored formulas.
- Preserve untouched workbook parts and cell styles; formula recalculation belongs to Excel or another spreadsheet application.

## [blood-tray-v0.1.0] - 2026-12-30

### Added

- Native Win32 tray icon lifecycle, Unicode tooltip, activation events, Explorer restart handling and context menu commands.

## [blood-clipboard-v0.1.0] - 2026-12-30

### Added

- Native Windows clipboard text, Unicode file paths and bitmap image formats with validated codecs and memory ownership.

## [blood-gamepad-v0.1.0] - 2026-12-30

### Added

- Native XInput for four controller slots with button edges, stick dead zones, triggers, connection state and explicit vibration.

## [blood-updater-v0.1.0] - 2026-12-30

### Added

- Public GitHub Release checks, stable version comparison, HTTPS transport and asset verification using a trusted SHA-256 pin.
- Explicit staging, atomic replacement of a stopped application file, verified backup and rollback.

## [blood-ui-v0.2.0] - 2026-12-30

### Added

- Native text inputs, dropdowns, checkboxes, radio groups and sliders with plain, outlined and filled variants.
- Native modal dialogs, bottom sheets, tabs, left/right navigation drawers and in-app drag-and-drop with keyboard activation.
- Six animated loading indicators, configurable gradients, shadows, rounded surfaces and glass-style materials; reduced-motion support and keyed page transitions.
- Expanded interactive browser gallery on both documentation languages and a native Windows UI showcase.
- Independent blood-ui version and installer release selection; blood-docx and blood-notify stay at 0.1.0.

### Changed

- GitHub Actions exercises the new native component tests and expanded browser gallery alongside existing checks.

## [0.1.0] - 2026-12-30

### Added

- **blood-docx:** Create DOCX files in memory, add headings and paragraphs, extract text, and replace text within individual Word text elements.
- **blood-notify:** Show, update, and remove Windows x64 notification area icons with balloon messages.
- **blood-ui:** Build light and dark interfaces with cards, primary buttons, switches, and animated progress bars.
- A Windows desktop demo that combines the three packages: switch themes, export a report, and send a notification.
- PowerShell scripts to build the workspace and test DOCX output, overwrite protection, and (optionally) Windows notification registration.

[Unreleased]: https://github.com/kirillsql1kaa11/blood-libs/compare/v0.2.0...HEAD
[blood-ui-v0.6.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.6.0
[blood-docx-v0.5.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-docx-v0.5.0
[blood-xlsx-v0.4.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-xlsx-v0.4.0
[blood-notify-v0.3.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-notify-v0.3.0
[blood-tray-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-tray-v0.2.0
[blood-gamepad-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-gamepad-v0.2.0
[blood-sysinfo-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-sysinfo-v0.2.0
[blood-capture-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-capture-v0.2.0
[blood-ipc-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ipc-v0.2.0
[blood-display-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-display-v0.2.0
[blood-ui-v0.5.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.5.0
[blood-docx-v0.4.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-docx-v0.4.0
[blood-xlsx-v0.3.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-xlsx-v0.3.0
[blood-updater-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-updater-v0.2.0
[0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/v0.2.0
[blood-ui-v0.4.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.4.0
[blood-docx-v0.3.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-docx-v0.3.0
[blood-xlsx-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-xlsx-v0.2.0
[blood-sysinfo-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-sysinfo-v0.1.0
[blood-shortcut-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-shortcut-v0.1.0
[blood-capture-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-capture-v0.1.0
[blood-ipc-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ipc-v0.1.0
[blood-gdi-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-gdi-v0.1.0
[blood-geoip-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-geoip-v0.1.0
[blood-display-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-display-v0.1.0
[blood-ui-v0.3.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.3.0
[blood-notify-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-notify-v0.2.0
[blood-docx-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-docx-v0.2.0
[blood-xlsx-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-xlsx-v0.1.0
[blood-tray-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-tray-v0.1.0
[blood-clipboard-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-clipboard-v0.1.0
[blood-gamepad-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-gamepad-v0.1.0
[blood-updater-v0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-updater-v0.1.0
[blood-ui-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.2.0
[0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/v0.1.0
