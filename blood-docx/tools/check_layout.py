"""Integration probe: Blood + python-docx + LibreOffice + pypdf (or PyMuPDF).
Run after populating the Blood 0.0.25 dependency cache with blood pkg fetch.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from docx import Document
from docx_pdf import export_pdf


def check():
    package = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="blood-docx-probe-") as name:
        work = Path(name)
        subprocess.run(["git", "init", "-q"], cwd=work, check=True)
        shutil.copytree(package, work / "docx", ignore=shutil.ignore_patterns("tools", "__pycache__", "package.lock"))
        (work / "probe").mkdir()
        (work / "workspace.blood").write_text('Workspace { members:["docx","probe"] }\n')
        (work / "probe" / "package.blood").write_text(
            'Package { name:"docxprobe",entry:"docxprobe.main",caps:[.Fs,.Env,.Process],deps:[Dep { name:"docx" }] }\n')
        shutil.copyfile(package / "tools" / "layout.blood.example", work / "probe" / "main.blood")
        shutil.copyfile(package / "tools" / "pdf_host.blood.example", work / "probe" / "pdf_host.blood")
        subprocess.run(["blood", "pkg", "lock", "--offline"], cwd=work, check=True)
        exe = work / ("probe.exe" if os.name == "nt" else "probe-bin")
        subprocess.run(["blood", "build", "--frozen", "docxprobe.main", "-o", str(exe)], cwd=work, check=True)
        subprocess.run([str(exe)], cwd=work, check=True)
        src = work / "layout.docx"
        report = Document(src)
        assert len(report.sections) == 2
        assert report.sections[0].page_width < report.sections[0].page_height
        assert report.sections[1].page_width > report.sections[1].page_height
        assert report.sections[1].header.is_linked_to_previous
        tb = report.tables[0]
        assert [c.width.twips for c in tb.columns] == [2000, 1200]
        assert not tb.autofit and tb.cell(1, 0).text == "Fox"
        with ZipFile(src) as z:
            xml = ET.fromstring(z.read("word/document.xml"))
            ns = {"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main",
                  "wp":"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"}
            assert xml.find(".//w:tcPr/w:shd", ns).get("{%s}fill" % ns["w"]) == "C6D9EB"
            assert xml.find(".//wp:anchor/wp:wrapSquare", ns) is not None
            assert xml.find(".//wp:positionH/wp:posOffset", ns).text == str(112 * 9525)
        dest = work / "render ed.pdf"
        subprocess.run([str(exe), sys.executable, str(package / "tools" / "docx_pdf.py"), str(src), str(dest)], cwd=work, check=True)
        try:
            from pypdf import PdfReader
            pages = PdfReader(dest).pages
            metrics = [(p.extract_text(), p.mediabox.width, p.mediabox.height) for p in pages]
        except ImportError:
            import fitz
            with fitz.open(dest) as pdf:
                metrics = [(p.get_text(), p.rect.width, p.rect.height) for p in pdf]
        assert len(metrics) == 3, metrics
        for (text, width, height), title, landscape in zip(metrics,
                ("First portrait", "Second portrait", "Third landscape"), (False, False, True)):
            assert title in text and "FIELD REPORT" in text and (width > height) == landscape, (text, width, height)
        original = dest.read_bytes()
        try:
            export_pdf(src, dest)
        except FileExistsError:
            pass
        else:
            raise AssertionError("existing file should be refused")
        assert original == dest.read_bytes()
        print("PASS: native Blood -> DOCX -> python-docx -> LibreOffice -> 3 PDF pages; two orientations, inherited header, grid widths, fill, image wrap, no overwrite")


if __name__ == "__main__":
    check()
