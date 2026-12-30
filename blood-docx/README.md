# blood-docx

Create a document or open existing ZIP bytes. No file system access or Word installation required.

```blood
fn example() -> Vec<u8> fails { docx.Error } {
    let report = docx.Document.new()?
    report.heading("Field notes", 1)?
    report.paragraph("Sample <A> & sample B")
    let bytes = report.bytes()?
    let copy = docx.Document.open(bytes)?
    let changed = copy.replace("sample B", "sample C")
    let text = copy.text()
    copy.bytes()?
}
```

- New files use A4. Heading levels range from 1 to 9.
- `text()` returns main-document text with a newline after each paragraph.
- `replace()` is case-sensitive and returns the number of changed `w:t` elements. Matches cannot span runs. Other archive parts remain in the ZIP.
- Only ordinary unencrypted DOCX with the `w:` namespace prefix are supported. XML nesting is limited to 256 levels. Blood ZIP defaults apply. Rewriting changes XML serialization and invalidates document signatures. Save a separate copy.
- Errors are `Archive`, `InvalidXml` or `InvalidArgument`.
