"""Compile a real Blood consumer; verify native PivotTables, validations, DXF and edit controls.
Requires Blood, a native compiler, openpyxl; optional LibreOffice headless roundtrip for an independent spreadsheet engine.
"""
from pathlib import Path
import os, shutil, subprocess, tempfile, zipfile
import openpyxl
from openpyxl.styles import Font
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils.protection import hash_password


def run(cwd, *argv):
    subprocess.run(argv, cwd=cwd, check=True, timeout=120)


def check_book(path, *, full=True):
    w = openpyxl.load_workbook(path)
    assert w["Untouched"]["A1"].value == "Keep" and w["Untouched"]["A1"].font.italic
    for sheet, op, start, expected in [("Pivot Sum", "sum", "C4", 8), ("Pivot Average", "average", "E5", 4), ("Pivot Count", "count", "B2", 2)]:
        ws = w[sheet]
        assert len(ws._pivots) == 1, (sheet, len(ws._pivots))
        table = ws._pivots[0]
        assert table.dataFields[0].subtotal == op, (sheet,table.dataFields[0].subtotal)
        assert table.cache.cacheSource.worksheetSource.ref.replace('$','') == "A1:C4"
        assert table.cache.cacheSource.worksheetSource.sheet == "Source"
        assert len(table.cache.cacheFields) == 3
        assert table.cache.cacheFields[0].name == "Group"
        assert table.cache.cacheFields[1].name == "Amount"
        assert ws[start].value == expected, (sheet, start, ws[start].value)
        if full:
            assert table.cache.recordCount == 3 and table.cache.records.count == 3
            assert table.rowFields[0].x == 0 and table.dataFields[0].fld == 1
    source = w["Source"]
    found = [rule for c in source.conditional_formatting for rule in source.conditional_formatting[c]]
    assert len(found) == 3 and any(r.type == "colorScale" for r in found)
    rule = next(r for r in found if r.type == "cellIs" and r.operator == "greaterThan")
    assert rule.dxf.font.bold and rule.dxf.font.color.rgb == "FF991111" and rule.dxf.fill.fgColor.rgb == "FFFFF4DC"
    validation = source.data_validations.dataValidation
    assert len(validation) == 3
    assert any(v.type == "whole" and v.operator == "between" and float(v.formula1) == 0 and float(v.formula2) == 100 for v in validation)
    assert any(v.type == "list" and v.formula1 == '"Open,In progress,Готово"' and not v.showDropDown for v in validation)
    assert any(v.type == "list" and v.formula1 == "$F$1:$F$2" and not v.showDropDown for v in validation)
    protected = w["Protected"]
    assert protected.protection.sheet and protected.protection.password == hash_password("Demo123")
    assert not protected["B2"].protection.locked and protected["B2"].font.bold and protected["B2"].fill.fgColor.rgb == "FFFFF4DC"
    assert protected["C2"].protection.locked
    print("openpyxl verified genuine PivotTables, cache records, grouped values, differential rules, dropdowns, numeric constraints, and edit locks")


def main():
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="blood-xlsx-advanced-") as temp:
        work = Path(temp)
        run(work, "git", "init", "-q")
        lib, app = work / "xlsx", work / "probe"
        lib.mkdir(); app.mkdir()
        for f in here.parent.glob("*.blood"): shutil.copyfile(f, lib / f.name)
        (work / "workspace.blood").write_text('Workspace { members:["xlsx","probe"] }')
        (app / "package.blood").write_text('Package { name:"advancedprobe",entry:"advancedprobe.main",caps:[.Fs],deps:[Dep { name:"xlsx" }] }')
        shutil.copyfile(here / "advanced_probe.txt", app / "main.blood")
        run(work, "blood", "pkg", "lock")
        run(work, "blood", "pkg", "fetch", "--frozen")
        exe = work / ("probe.exe" if os.name == "nt" else "probe-bin")
        run(work, "blood", "build", "advancedprobe.main", "--frozen", "-o", str(exe))
        book = openpyxl.Workbook()
        s = book.active; s.title = "Source"
        for row in [("Group", "Amount", "Active"),("North",3,True),("South",9,None),("North",5,False)]: s.append(row)
        s.conditional_formatting.add("C2:C4", CellIsRule(operator="equal", formula=["1"], font=Font(italic=True)))
        u = book.create_sheet("Untouched"); u["A1"] = "Keep"; u["A1"].font=Font(italic=True)
        inp = work / "input.xlsx"; book.save(inp)
        with zipfile.ZipFile(inp,"a") as z: z.writestr("custom/preserve.bin",b"untouched\x00payload")
        run(work, str(exe))
        output = work / "output.xlsx"
        with zipfile.ZipFile(inp) as before, zipfile.ZipFile(output) as after:
            for name in ("xl/worksheets/sheet2.xml", "custom/preserve.bin"):
                assert before.read(name) == after.read(name)
        check_book(output)
        if not (office := shutil.which("soffice") or shutil.which("libreoffice")):
            print("LibreOffice unavailable; independent spreadsheet-engine roundtrip skipped.")
        else:
            dest=work / "lo"; dest.mkdir()
            run(work, office,"--headless","--convert-to","xlsx","--outdir",str(dest),str(output))
            roundtrip=dest / "output.xlsx"
            assert roundtrip.is_file()
            rr=openpyxl.load_workbook(roundtrip)
            for sheet, expected, coord in [("Pivot Sum",8,"C4"),("Pivot Average",4,"E5"),("Pivot Count",2,"B2")]:
                assert rr[sheet][coord].value == expected
                assert len(rr[sheet]._pivots) == 1, f"LibreOffice removed native pivot from {sheet}"
            print("LibreOffice independently imported and resaved all three native PivotTables with cached aggregates intact")

if __name__ == "__main__": main()
