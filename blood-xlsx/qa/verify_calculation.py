"""Build the real Blood consumer, then check formulas, typed caches, JSON and native x14
sparklines using openpyxl, stdlib XML/JSON and independently serialized XlsxWriter output.
The optional LibreOffice pass checks formula evaluation, not preservation of x14 features.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import warnings
import re
import zipfile
import xml.etree.ElementTree as ET
import openpyxl
import xlsxwriter

M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
S = "http://schemas.microsoft.com/office/spreadsheetml/2009/9/main"
X = "http://schemas.microsoft.com/office/excel/2006/main"
EXT = "{05C60535-1F16-4FD2-B633-F4F36F0B64E0}"
def sparklines(path):
    with zipfile.ZipFile(path) as z:
        worksheet=ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
    groups=[]
    for ext in worksheet.findall(f"{{{M}}}extLst/{{{M}}}ext"):
        if ext.get("uri","").upper()!=EXT: continue
        for g in ext.findall(f"{{{S}}}sparklineGroups/{{{S}}}sparklineGroup"):
            color=g.find(f"{{{S}}}colorSeries").attrib["rgb"]
            for line in g.findall(f"{{{S}}}sparklines/{{{S}}}sparkline"):
                ref=line.findtext(f"{{{X}}}f")
                groups.append((g.get("type","line"),color,ref.replace("$",""),line.findtext(f"{{{X}}}sqref")))
    return groups

def main():
    here=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="blood-xlsx-calc-") as tmp:
        cwd=Path(tmp); lib=cwd/"xlsx";lib.mkdir(); app=cwd/"probe";app.mkdir()
        def run(*cmd): subprocess.run(cmd,cwd=cwd,check=True,timeout=240)
        run("git","init","-q")
        for f in here.parent.glob("*.blood"): shutil.copyfile(f,lib/f.name)
        (cwd/"workspace.blood").write_text('Workspace {members:["xlsx","probe"]}')
        (app/"package.blood").write_text('Package {name:"calcprobe",entry:"calcprobe.main",caps:[.Fs],deps:[Dep {name:"xlsx"}]}')
        shutil.copyfile(here/"calculation_probe.txt",app/"main.blood")
        run("blood","pkg","lock");run("blood","pkg","fetch","--frozen")
        exe=cwd/("probe.exe" if os.name=="nt" else "probe-bin");run("blood","build","calcprobe.main","--frozen","-o",str(exe))
        b=openpyxl.Workbook();w=b.active;w.title="Sales 1"
        for row in [("Item","Amount"),("red",3),("green",2),("blue",7)]:w.append(row)
        b.save(cwd/"input.xlsx")
        with zipfile.ZipFile(cwd/"input.xlsx","a") as z:z.writestr("custom/keep.bin",b"keep\0")
        rows=[{"id":"001","val":3.5,"done":True},{"id":"=1+1","val":None,"done":False},{"id":"Привет","val":-4,"done":None}]
        (cwd/"rows.json").write_text(json.dumps(rows,ensure_ascii=False),encoding="utf-8")
        run(str(exe))
        assert json.loads((cwd/"export.json").read_text(encoding="utf-8"))==rows
        record=openpyxl.load_workbook(cwd/"records.xlsx").active
        assert record["A3"].data_type=="s" and record["A3"].value=="=1+1" and record["C2"].value is True and record["B3"].value is None
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore",message=".*Sparkline Group extension.*")
            bs=openpyxl.load_workbook(cwd/"result.xlsx");vals=openpyxl.load_workbook(cwd/"result.xlsx",data_only=True)["Metrics"]
        assert bs["Metrics"]["B4"].value.startswith("=_xlfn.XLOOKUP")
        expect=[18,36,2,8,'36 units',True,"#DIV/0!"]
        assert [vals[f"B{i}"].value for i in range(1,8)]==expect,[vals[f"B{i}"].value for i in range(1,8)]
        assert vals["B7"].data_type=="e"
        ref=cwd/"reference.xlsx"
        with xlsxwriter.Workbook(ref) as other:
            other.add_worksheet("Sales 1");s=other.add_worksheet("Metrics")
            for row,kind,color in [(2,"line","#AA1748"),(3,"column","#336699"),(4,"win_loss","#448811")]:
                s.add_sparkline(f"D{row}",{"range":"'Sales 1'!B2:B4","type":kind,"series_color":color})
        assert sorted(sparklines(cwd/"result.xlsx"))==sorted(sparklines(ref))
        assert len(sparklines(ref))==3
        with zipfile.ZipFile(cwd/"result.xlsx") as z:assert z.read("custom/keep.bin")==b"keep\0"
        print("Verified native formula caches including bool/text/error, typed mapped JSON, preserved ZIP part, and three Excel sparkline models against XlsxWriter.")
        if (office:=shutil.which("soffice") or shutil.which("libreoffice")):
            out=cwd/"office";out.mkdir()
            # A spreadsheet application can trust valid precomputed caches. Remove the
            # formula value elements only in a separate oracle copy to force evaluation.
            oracle=cwd/"uncached.xlsx"
            with zipfile.ZipFile(cwd/"result.xlsx") as src,zipfile.ZipFile(oracle,"w") as dst:
                for part in src.infolist():
                    raw=src.read(part)
                    if part.filename=="xl/worksheets/sheet2.xml":
                        raw,n=re.subn(rb"(</f>)<v>[^<]*</v>",rb"\1<v></v>",raw)
                        assert n==7,n
                    dst.writestr(part,raw)
            env=dict(os.environ,MAX_CONCURRENCY="1",SAL_DISABLE_OPENCL="1",OMP_NUM_THREADS="1")
            subprocess.run([office,"-env:UserInstallation="+(cwd/"lo-profile").as_uri(),"--headless","--convert-to","xlsx","--outdir",str(out),str(oracle)],cwd=cwd,check=True,timeout=240,env=env)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore");calc=openpyxl.load_workbook(out/"uncached.xlsx",data_only=True)["Metrics"]
            # Older Calc may not implement XLOOKUP; the independently verified Blood cache and
            # XLOOKUP formula remain covered above. Normal Excel arithmetic is checked here.
            assert [calc[f"B{i}"].value for i in [1,2,3,5,6,7]]==[expect[i-1] for i in [1,2,3,5,6,7]]
            print("LibreOffice independently recalculated the aggregate, conditional, criterion, text, boolean and error results.")
if __name__=="__main__":main()
