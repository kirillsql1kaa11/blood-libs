# Blood DOCX 0.2.0

<img src="../docs/assets/packages/docx.svg" width="48" height="48" alt="">

Create, edit and combine ordinary Word documents entirely in memory. The library produces real OOXML ZIP parts, not HTML renamed to `.docx`. No Word, network, filesystem capability or native FFI is needed. [Русская документация](README.ru.md).

```blood
fn report() -> Vec<u8> fails { docx.Error } {
    let d = docx.Document.from_markdown("# Field notes\n\n**Summary** for {{Name}}.")?
    d.rich_paragraph([
        docx.Run { text:"Status: " },
        docx.Run { text:"reviewed", style:docx.RunStyle {
            font:"Calibri", half_points:24, color:"276346", bold:true
        } }
    ])?
    d.table(2, 2, ["Area", "", "North", "Ready"],
        [docx.CellMerge { row:0, column:0, columns:2 }])?
    d.list(.Bullets, ["Inspect the site", "File the report"])?
    d.footer("Page ", true)?
    d.table_of_contents(3)?
    let filled = d.fill_template([docx.TemplateValue { key:"Name", value:"Alex" }])?
    d.bytes()?
}
```

| Operation | Native API |
| --- | --- |
| Start, load, save | `Document.new()?`, `Document.open(bytes)?`, `d.bytes()?` |
| Paragraphs and headings | `d.paragraph(text)`, `d.heading(text, level)?` (1–9), `d.text()` |
| Character styles | `d.rich_paragraph(runs)?`; each run accepts font, size in half-points (24 = 12 pt), 6-digit RGB without `#`, bold, italic, single underline, strike |
| Tables and merges | `d.table(rows, columns, rowMajorText, merges)?`; `d.merge_cells(tableIndex, rect)?` edits an existing top-level table. Coordinates start at 0. Rectangles can span rows and columns; content folds into the top-left cell. Overlapping existing spans are refused. |
| Lists | `d.list(.Bullets, items)?`, `d.list(.Numbered, items)?`; every call starts a separate list |
| Page setup | `d.page_layout(docx.PageLayout { landscape:true, left:1440 })?`; all sizes and margins are in twips (1440 = 1 inch). New files use A4. |
| Sections and fields | `d.header(text)?`, `d.footer(prefix, pageNumber)?`, `d.table_of_contents(levels)?`, `d.watermark(text)?`. Header/footer methods append to the last section's default story. |
| Links and media | `d.hyperlink(label, url)?`; `d.image(.Png, pngBytes, widthPx, heightPx, altText)?` (also `.Jpeg`, 96 dpi); `d.images()?` returns `EmbeddedImage { path, bytes }` for ZIP entries in `word/media/`. It writes nothing to disk. |
| Search & replace | `d.find_text(old)` counts literal, non-overlapping matches; `d.replace_text(old, new)` returns replaced matches. Legacy `d.replace(old, new)` returns changed text nodes, not occurrences. |
| Templates | `d.fill_template([docx.TemplateValue { key:"Date", value:"2026-12-30" }])?`. Names are case-sensitive; unknown keys stay intact. Inserted values are literal and do not expand further. |
| Merge documents | `let combined = first.merged(second)?`; returns a new document with a section break. Chain calls to merge more. Remaps list IDs, hyperlinks, media, header/footer references and main drawing IDs. |
| Markdown | `docx.Document.from_markdown(markdown)?`; the official Blood CommonMark reader converts headings, paragraphs, emphasis, links, ordered and bullet lists, block quotes, rules, inline and fenced code. Markdown images become alt text; nothing is fetched. |

**Interoperability and limits**

- Page numbers and final TOC pagination are Word fields, not guessed page numbers. New TOCs cache heading titles when serialized and request a field update. An editor may require **Update field / F9**. The diagonal text watermark is a VML shape in the default header; viewer support varies.
- Search/templates operate in the main document and inside its tables. A match can span adjacent differently formatted runs but not paragraphs, links' boundaries, drawings or explicit breaks. Replacement inherits formatting at the start; unaffected text keeps its style. No header/footer or tracked-change editing API.
- Creation supports PNG/JPEG. The caller supplies dimensions and image bytes; the library checks format signatures, not decoded pixel integrity. Inserted images are limited to 32 MiB. No external image reads, macros or resource fetches.
- A structural merge keeps the first file's metadata and settings and appends the second body. It supports compatible style/theme/font tables, ordinary lists, default header/footer stories, supported embedded raster media and HTTP(S)/mailto hyperlinks. Unbound custom XML, optional style-effects and web settings are not copied from the second package. Conflicting style/theme sets, external images, restricted relationship paths, bookmarks, comments, notes, data-bound controls and unsupported parts return `UnsupportedMerge` instead of silently breaking references. A failed merge leaves the original content intact. Existing body edits retain unrelated ZIP entries.
- Transitional, unencrypted DOCX using the conventional `w:` and `r:` prefixes; XML depth limit 256, Blood ZIP limits apply. Serialization changes XML byte representation and invalidates digital signatures. Always save to a separate copy. Errors: `Archive`, `InvalidXml`, `InvalidArgument`, `UnsupportedMerge`.
- Tests: `blood test --frozen -k docx.checks --engine native` from the workspace. They verify the ZIP/XML, editing across formatting, templates, field cache, link/numbering/media remapping, rejection paths, Markdown and table edits. A separate interop check reopened and rendered a two-section document built from an independent Python/OOXML fixture in LibreOffice; this is not a Microsoft Word UI test.
