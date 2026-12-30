"""Build a real Blood consumer; verify an imported workbook and new OOXML features independently.
Requires Blood 0.0.25, its native toolchain, openpyxl and Pillow. Never writes to the checkout.
"""
from pathlib import Path
import os, shutil, subprocess, tempfile, zipfile
import openpyxl
from openpyxl.chart import BarChart, LineChart
from openpyxl.drawing.image import Image as SheetImage
from openpyxl.styles import Font
from PIL import Image


def run(cwd, *argv):
    subprocess.run(argv, cwd=cwd, check=True)


def main():
    here = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="blood-xlsx-interop-") as temp:
        root = Path(temp)
        run(root, "git", "init", "-q")
        x = root / "xlsx"
        x.mkdir()
        for f in here.parent.glob("*.blood"):
            shutil.copyfile(f, x / f.name)
        app = root / "probe"
        app.mkdir()
        (root / "workspace.blood").write_text('Workspace { members: ["xlsx", "probe"] }\n')
        (app / "package.blood").write_text('Package { name:"sheetprobe", entry:"sheetprobe.main", caps:[.Fs], deps:[Dep { name:"xlsx" }] }\n')
        shutil.copyfile(here / "interop_main.txt", app / "main.blood")
        run(root, "blood", "pkg", "lock")
        run(root, "blood", "pkg", "fetch", "--frozen")
        exe = root / ("probe.exe" if os.name == "nt" else "probe-bin")
        run(root, "blood", "build", "sheetprobe.main", "--frozen", "-o", str(exe))
        png = root / "pixel.png"
        Image.new("RGB", (6, 4), "red").save(png)
        book = openpyxl.Workbook()
        foreign = book.active
        foreign.title = "Untouched"
        foreign["A1"] = "foreign"
        foreign["A1"].font = Font(name="Arial", italic=True)
        foreign.add_image(SheetImage(png), "D5")
        inp = root / "input.xlsx"
        book.save(inp)
        with zipfile.ZipFile(inp, "a") as z:
            z.writestr("custom/preserve.bin", b"opaque\0payload")
        run(root, str(exe))
        output = root / "output.xlsx"
        with zipfile.ZipFile(inp) as before, zipfile.ZipFile(output) as after:
            for name in before.namelist():
                if name not in {"xl/workbook.xml", "[Content_Types].xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml"}:
                    assert before.read(name) == after.read(name), name
        result = openpyxl.load_workbook(output)
        assert result["Untouched"]["A1"].font.italic and len(result["Untouched"]._images) == 1
        s = result["O'Brien"]
        assert s["A1"].value == "Totals & <notes>" and "A1:D1" in s.merged_cells
        assert s.freeze_panes == "B3" and s.auto_filter.ref == "A2:B4"
        assert s.row_dimensions[3].height == 26.5 and s.column_dimensions["A"].width == 22
        assert [s[a].value for a in ("A3", "B3", "A4", "B4")] == ["first", .23, "second", .77]
        v = s["B4"]
        assert v.number_format == "0.00%" and v.font.name == "Aptos" and v.font.sz == 15 and v.font.italic and v.font.bold
        assert v.fill.fgColor.rgb == "FFFFF099" and v.font.color.rgb == "FF1234AB" and v.border.left.color.rgb == "FFAABBCC"
        assert len(s._images) == 1 and s._images[0]._data() == png.read_bytes()
        assert len(s._charts) == 2 and isinstance(s._charts[0], BarChart) and isinstance(s._charts[1], LineChart)
        series = s._charts[0].series[0]
        assert series.val.numRef.f == "'O''Brien'!$B$3:$B$4" and series.cat.strRef.f == "'O''Brien'!$A$3:$A$4"
        assert [p.v for p in series.val.numRef.numCache.pt] == [.23, .77]
        assert [p.v for p in series.cat.strRef.strCache.pt] == ["first", "second"]
        print("openpyxl verified both chart types, caches, drawing, image bytes, styles, structure, data order and untouched package parts")


if __name__ == "__main__":
    main()
