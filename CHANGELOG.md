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

- Restyled the documentation site with a dark, red-accented, monospaced visual language inspired by Blood.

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

[Unreleased]: https://github.com/kirillsql1kaa11/blood-libs/compare/v0.1.0...HEAD
[blood-ui-v0.2.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/blood-ui-v0.2.0
[0.1.0]: https://github.com/kirillsql1kaa11/blood-libs/releases/tag/v0.1.0
