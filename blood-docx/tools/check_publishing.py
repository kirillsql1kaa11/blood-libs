"""Build the native HTML / OMML / notes probe; check its content with independent readers."""
import os
import posixpath
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W, "m": M}
WA = lambda name: "{%s}%s" % (W, name)


def check_objects(src):
    with ZipFile(src) as z:
        rels = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        root = ET.fromstring(z.read("word/document.xml"))
        eqs = root.findall(".//m:oMath", NS)
        assert len(eqs) == 1
        eq = eqs[0]
        assert eq.find(".//m:f/m:num", NS) is not None
        assert eq.find(".//m:f/m:den/m:rad/m:e", NS) is not None
        assert eq.find(".//m:sSubSup", NS) is not None
        assert "π" in "".join(eq.itertext())
        for kind, texts, pindices in [
            ("footnote", ["precision to one decimal", "follow-up measurement"], [1, 1]),
            ("endnote", ["independently checked"], [0]),
        ]:
            link, = [r for r in rels if r.get("Type") == R + "/" + kind + "s"]
            target = posixpath.normpath(posixpath.join("word", link.get("Target"))).lstrip("/")
            part = ET.fromstring(z.read(target))
            notes = {n.get(WA("id")): "".join(n.itertext()) for n in part if n.get(WA("type"), "normal") == "normal"}
            anchor = []
            paras = root.findall("w:body/w:p", NS)
            for i, p in enumerate(paras):
                for ref in p.findall(".//w:" + kind + "Reference", NS):
                    anchor.append((i, ref.get(WA("id"))))
            assert [i for i, _ in anchor] == pindices
            assert len(notes) == len(texts)
            for (_, ident), text in zip(anchor, texts):
                assert text in notes[ident], (notes, ident, text)
        assert not any(n.get("TargetMode") == "External" and n.get("Type") != R + "/hyperlink" for n in rels)


def main():
    package = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="docx-publishing-") as tmp:
        work = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=work, check=True)
        shutil.copytree(package, work/"docx", ignore=shutil.ignore_patterns("tools", "__pycache__", "package.lock"))
        (work/"probe").mkdir()
        (work/"workspace.blood").write_text('Workspace { members:["docx","probe"] }\n')
        (work/"probe/package.blood").write_text('Package { name:"publishingprobe",entry:"publishingprobe.main",caps:[.Fs],deps:[Dep { name:"docx" }] }\n')
        shutil.copyfile(package/"tools/publishing.blood.example", work/"probe/main.blood")
        subprocess.run(["blood","pkg","lock","--offline"],cwd=work,check=True)
        exe=work/("probe.exe" if os.name=="nt" else "probe-bin")
        subprocess.run(["blood","build","--frozen","publishingprobe.main","-o",str(exe)],cwd=work,check=True)
        subprocess.run([str(exe)],cwd=work,check=True)
        src=work/"publishing.docx"
        report=Document(src)
        assert report.paragraphs[0].text=="Lab results"
        assert report.tables[0].rows[1].cells[0].text=="12"
        p=report.paragraphs[1]
        assert any(r.bold and r.text.strip()=="blue" for r in p.runs)
        assert any(r.italic and r.text.strip()=="green" for r in p.runs)
        assert any(str(r.font.color.rgb).lower()=="29486b" and r.font.size.pt==12 for r in p.runs)
        check_objects(src)
        engine=shutil.which("soffice") or shutil.which("libreoffice")
        if not engine:
            raise RuntimeError("Install LibreOffice Writer for independent Office import/export checks.")
        out=work/"writer"; out.mkdir()
        subprocess.run([engine,"-env:UserInstallation="+(work/"lo-profile").as_uri(),"--headless",
                        "--convert-to","docx:Office Open XML Text","--outdir",str(out),str(src)],cwd=work,timeout=90,check=True)
        check_objects(out/src.name)
        print("PASS: python-docx retained HTML styles and table; a native fraction, radical, scripts, two anchored footnotes and one endnote survived independent LibreOffice import and re-export.")


if __name__=="__main__":
    main()
