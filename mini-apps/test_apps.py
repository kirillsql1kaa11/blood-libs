"""Black-box tests against compiled mini-apps; no GUI, controller, existing files or network required."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile


def run(exe, args, expected=0):
    result = subprocess.run([str(exe), *map(str, args)], capture_output=True, timeout=60)
    if result.returncode != expected:
        raise RuntimeError(f"{exe.name} returned {result.returncode} (expected {expected})\n"
                           f"{(result.stdout + result.stderr).decode(errors='replace')}")


def require(value, message):
    if not value:
        raise AssertionError(message)


def verify_report(exe):
    run(exe, ["--self-test"])
    with tempfile.TemporaryDirectory(prefix="blood-report-kit-") as temp:
        output = Path(temp, "ready")
        title = "Field notes & <review>"
        args = [output, title, "12", "4", "2"]
        run(exe, args)
        files = sorted(output.iterdir())
        require([f.name for f in files] == ["summary.docx", "work-items.xlsx"], "unexpected output")
        before = {f.name: hashlib.sha256(f.read_bytes()).digest() for f in files}
        with zipfile.ZipFile(files[0]) as doc:
            require(doc.testzip() is None, "DOCX ZIP checksum failure")
            root = ET.fromstring(doc.read("word/document.xml"))
            w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            text = [n.text for n in root.iter(w + "t")]
            require(title in text and "18 items" in text, "missing title or aggregate")
            rows = root.findall(f".//{w}tbl/{w}tr")
            require([[n.text for n in row.iter(w + "t")] for row in rows] ==
                    [["State", "Items"], ["Complete", "12"], ["In review", "4"], ["Open", "2"], ["Total", "18"]], "table mismatch")
        with zipfile.ZipFile(files[1]) as book:
            require(book.testzip() is None, "XLSX ZIP checksum failure")
            ws = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            x = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            cells = {el.get("r"): el for el in ws.iter(x + "c")}
            require(cells["A1"].findtext(f".//{x}t") == title, "wrong spreadsheet title")
            require([float(cells[key].findtext(x + "v")) for key in ["B4", "B5", "B6"]] == [12, 4, 2], "wrong cell values")
            require(cells["B7"].findtext(x + "f") == "SUM(B4:B6)", "missing formula")
        run(exe, [output, "Different", "1", "2", "3"], 4)
        require(all(hashlib.sha256(f.read_bytes()).digest() == before[f.name] for f in files), "existing file changed")
        run(exe, [Path(temp, "invalid"), title, "-3", "1", "1"], 2)
        require(not Path(temp, "invalid").exists(), "validation created output")
    print("Report Kit: templates, independent DOCX + XLSX inspection, invalid input and no-overwrite passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-kit", type=Path)
    parser.add_argument("--input-lab", type=Path)
    a = parser.parse_args()
    if not (a.report_kit or a.input_lab):
        parser.error("Pass at least one compiled executable")
    if a.report_kit:
        verify_report(a.report_kit.resolve())
    if a.input_lab:
        run(a.input_lab.resolve(), ["--self-test"])
        print("Input Lab: headless UI and controller playback passed (no hardware or vibration).")


if __name__ == "__main__":
    main()
