# Blood DOCX 0.3.0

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

## Layout and PDF (0.3)

```blood
d.table(2, 2, ["Year", "Units", "2026", "18"], [])?
d.style_table(0, [2300u64, 1700], docx.TableStyle {
    align:.Center, border:.Double, border_color:"304050", border_eighth_pt:8,
    left:180, right:180
})?
d.style_cell(0, 0, 0, docx.CellStyle { fill:"C6D9EB", vertical:.Center })?
d.page_break()
d.paragraph("Still in portrait.")
d.section_break(.NextPage, docx.PageLayout { landscape:true, left:1440 })?
d.anchored_image(.Png, pngBytes, 96, 48, "Site plan", docx.ImagePosition {
    wrap:.Square, horizontal:.Margin, vertical:.Paragraph, x_px:24, y_px:4, gap_px:6
})?
```

- **Tables:** index, row and column start at zero. Supply one positive width per grid column (twips, 1440/inch, total ≤ 31680); widths include merged spans. Fixed layout, alignment, all six table borders and four default cell paddings are set together. Border `.None/.Single/.Double/.Dotted/.Dashed`, RGB without `#`, thickness 2–96 eighths of a point. Cell fills and vertical alignment target physical cells; a column inside a horizontal merge addresses its anchor. Style each row separately for a vertically merged range. Existing individual cell borders/margins may override table defaults in Word.
- **Page and section breaks:** `page_break()` inserts an actual manual break. `section_break(kind, layout)?` starts a new section; choose `.NextPage/.OddPage/.EvenPage/.Continuous`. Earlier geometry and headers are retained, and new sections inherit previous headers/footers until explicitly set. A renderer may paginate a continuous break when geometry changes.
- **Floating images:** positive/negative 96-dpi pixel offsets from the chosen origin; horizontal `.Page/.Margin/.Column`, vertical `.Page/.Margin/.Paragraph`. `.Square` wraps on both sides; `.TopBottom` reserves a band; `.BehindText/.InFrontOfText` layer without text wrapping. `image()` stays inline. No contour editor or auto-layout engine.
- **Real PDF, optional:** save DOCX bytes, then run `python blood-docx/tools/docx_pdf.py report.docx report.pdf` from the repository. This separate host adapter invokes LibreOffice Writer headlessly, without Word automation, a shell, or an online service. Install Python 3.8+ and LibreOffice only for PDF; pass `--soffice /absolute/path/to/soffice` if it is not on PATH. The adapter can also be imported as `export_pdf(source, destination)`. Requires a writable output directory on a filesystem supporting hard links. An existing PDF is never replaced, even on a race; no partial PDF is published. Missing renderer/failed conversion is an error. Use trusted documents only: a private temporary profile is **not** a sandbox. Fonts and LibreOffice's layout engine determine pagination, not Word.
- **Independent integration check:** `python blood-docx/tools/check_layout.py` builds a native Blood fixture, opens it with python-docx, renders via LibreOffice, and reads all three pages with pypdf or PyMuPDF. Requires the Blood compiler/cache and test-only tools above.

From a Blood desktop app, copy [the tested optional host adapter](tools/pdf_host.blood.example) into your app namespace, grant the app `.Process`, and call `export_pdf_file(absolutePython, absoluteAdapterScript, absoluteDocx, absolutePdf)?`. This passes arguments directly to Python; it never constructs a shell command.
