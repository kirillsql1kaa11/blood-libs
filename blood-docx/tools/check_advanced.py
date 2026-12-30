"""Native Blood -> real Word OOXML; independent python-docx/openpyxl and
LibreOffice editable-object roundtrip. Requires installed Python packages
python-docx, openpyxl, LibreOffice Writer, and a cached Blood toolchain.
"""
import io
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from docx import Document
from openpyxl import load_workbook
from docx_pdf import export_pdf

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
V = "urn:schemas-microsoft-com:vml"
NS = {"w": W, "c": C, "wps": WPS, "r": R, "a": A, "pr": PR, "v": V}


def verify_chart(z, i, chart_kind, rows):
    part = f"word/charts/chart{i}.xml"
    xml = ET.fromstring(z.read(part))
    assert xml.find(f".//c:{chart_kind}", NS) is not None
    rel = ET.fromstring(z.read(f"word/charts/_rels/chart{i}.xml.rels"))
    link = xml.find("c:externalData", NS).get(f"{{{R}}}id")
    target = next(x for x in rel if x.get("Id") == link)
    assert target.get("Type") == R + "/package"
    assert target.get("Target") == f"../embeddings/chart-data{i}.xlsx"
    workbook = load_workbook(io.BytesIO(z.read(f"word/embeddings/chart-data{i}.xlsx")))
    assert list(workbook["Data"].values) == rows
    for j, series in enumerate(xml.findall(".//c:ser", NS), 1):
        strings = [v.text for v in series.findall("c:cat/c:strRef/c:strCache/c:pt/c:v", NS)]
        numbers = [float(v.text) for v in series.findall("c:val/c:numRef/c:numCache/c:pt/c:v", NS)]
        assert strings == [r[0] for r in rows[1:]]
        assert numbers == [r[j] for r in rows[1:]]
        label = series.find("c:tx/c:strRef/c:strCache/c:pt/c:v", NS)
        assert label.text == rows[0][j]
        assert series.find("c:val/c:numRef/c:f", NS).text == f"Data!${chr(65+j)}$2:${chr(65+j)}${len(rows)}"


def check():
    package = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="blood-docx-advanced-") as name:
        work = Path(name)
        subprocess.run(["git", "init", "-q"], cwd=work, check=True)
        shutil.copytree(package, work / "docx", ignore=shutil.ignore_patterns("tools", "__pycache__", "package.lock"))
        (work / "probe").mkdir()
        (work / "workspace.blood").write_text('Workspace { members:["docx","probe"] }\n')
        (work / "probe" / "package.blood").write_text(
            'Package { name:"docxprobe",entry:"docxprobe.main",caps:[.Fs],deps:[Dep { name:"docx" }] }\n')
        shutil.copyfile(package / "tools" / "advanced.blood.example", work / "probe" / "main.blood")
        subprocess.run(["blood", "pkg", "lock", "--offline"], cwd=work, check=True)
        exe = work / ("probe.exe" if os.name == "nt" else "probe-bin")
        subprocess.run(["blood", "build", "--frozen", "docxprobe.main", "-o", str(exe)], cwd=work, check=True)
        subprocess.run([str(exe)], cwd=work, check=True)
        src = work / "advanced.docx"
        report = Document(src)
        other = Document(work / "second.docx")
        assert report.paragraphs[0].text == "Quarterly review - Ada"
        assert other.paragraphs[0].text == "Quarterly review - Юлия"
        assert report.paragraphs[1].text == "Reporting date: 2027-01-03"
        assert other.paragraphs[1].text == "Reporting date: 2027-02-01"
        assert report.paragraphs[0].style.style_id == "ReportTitle"
        assert report.styles["Report title"].font.size.pt == 21
        assert report.styles["Report body"].font.name == "Arial"
        with ZipFile(src) as z:
            main = ET.fromstring(z.read("word/document.xml"))
            assert len(main.findall(".//c:chart", NS)) == 3
            assert len(main.findall(".//wps:wsp", NS)) == 2
            assert {x.get("prst") for x in main.findall(".//wps:spPr/a:prstGeom", NS)} == {"roundRect","ellipse"}
            assert not any(n.startswith("word/media/") for n in z.namelist())
            verify_chart(z, 1, "barChart", [
                ("Category","2026","2027"),("North",11,14),("South",12,15),("East",13,16)])
            verify_chart(z, 2, "lineChart", [("Category","Change"),("Jan",-2),("Feb",5),("Mar",7)])
            verify_chart(z, 3, "pieChart", [("Category","Share"),("A",20),("B",30),("C",50)])
        # LibreOffice imports and re-exports these as editable native objects.
        engine = shutil.which("soffice") or shutil.which("libreoffice")
        if not engine:
            raise RuntimeError("LibreOffice Writer required for editable-object roundtrip")
        out = work/"lo-roundtrip"; out.mkdir()
        subprocess.run([engine,"-env:UserInstallation="+(work/"lo-profile").as_uri(),
                        "--headless","--convert-to","docx:Office Open XML Text",
                        "--outdir",str(out),str(src)],check=True,timeout=90)
        converted = out / src.name
        with ZipFile(converted) as z:
            main = ET.fromstring(z.read("word/document.xml"))
            chart_parts = [n for n in z.namelist() if n.startswith("word/charts/chart") and n.endswith(".xml")]
            # Some Writer versions retain the modern WPS branch, others use
            # its editable VML vector representation. Count independent
            # drawing runs, never count a raster image or both MC branches.
            editable_shapes = []
            for run in main.findall(".//w:r", NS):
                modern = run.findall(".//wps:wsp/wps:spPr/a:prstGeom", NS)
                modern += run.findall(".//wps:wsp/wps:spPr/a:custGeom", NS)
                legacy = []
                for tag in ("rect", "roundrect", "oval", "line", "shape"):
                    legacy.extend(x for x in run.findall(".//v:" + tag, NS)
                                  if x.find(".//v:imagedata", NS) is None)
                if modern or legacy:
                    editable_shapes.append(run)
            assert len(chart_parts)==3 and len(editable_shapes)>=2, (chart_parts,len(editable_shapes))
            for part in chart_parts:
                chart = ET.fromstring(z.read(part))
                assert chart.find(".//c:ser",NS) is not None
        pdf = work/"advanced.pdf"; export_pdf(src,pdf)
        assert pdf.stat().st_size>10000 and pdf.read_bytes()[:5]==b"%PDF-"
        print("PASS: native three editable charts + embedded workbooks/cache, two editable vector shapes, named styles and two batch reports; LibreOffice retained three native charts/two shapes and rendered PDF")
if __name__ == "__main__":
    check()
