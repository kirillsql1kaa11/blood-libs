"""Optional LibreOffice Writer PDF exporter for trusted DOCX reports.

Python 3.8+; no Python dependencies. The pure Blood docx package never starts
a renderer. This module can also be called directly from a host application.
"""
import argparse
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import zipfile


class ExportError(Exception):
    pass


def export_pdf(source, destination, *, soffice=None, timeout=90):
    """Render a trusted DOCX to a NEW PDF. Return its absolute path."""
    src, dest = Path(source).absolute(), Path(destination).absolute()
    if timeout <= 0 or timeout > 600:
        raise ExportError("timeout must be in (0, 600] seconds")
    if src.suffix.lower() != ".docx" or dest.suffix.lower() != ".pdf":
        raise ExportError("expected an input .docx and output .pdf")
    if not src.is_file() or not dest.parent.is_dir():
        raise ExportError("missing input file or output directory")
    if os.path.lexists(dest):
        raise FileExistsError(str(dest))
    if soffice:
        engine = Path(soffice)
        if not engine.is_absolute() or not engine.is_file():
            raise ExportError("--soffice must name an absolute path to the executable")
    else:
        executable = shutil.which("soffice") or shutil.which("libreoffice")
        if not executable:
            raise ExportError("LibreOffice Writer not found; install it or pass --soffice")
        engine = Path(executable).absolute()
    with tempfile.TemporaryDirectory(prefix=".blood-docx-", dir=dest.parent) as tmp:
        work = Path(tmp)
        local = work / "report.docx"
        shutil.copyfile(src, local)
        with zipfile.ZipFile(local) as package:
            package.getinfo("word/document.xml")
            if any(name.lower().endswith("vbaproject.bin") for name in package.namelist()):
                raise ExportError("macro-enabled inputs are unsupported")
        profile = (work / "profile").as_uri()
        args = [str(engine), "-env:UserInstallation=" + profile, "--headless",
                "--nologo", "--nodefault", "--norestore", "--convert-to",
                "pdf:writer_pdf_Export", "--outdir", str(work), str(local)]
        # No shell, no interpolation of filenames into filter arguments, and
        # no interference with a running interactive LibreOffice instance.
        proc = subprocess.Popen(args, cwd=work, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=(os.name == "posix"))
        try:
            status = proc.wait(timeout)
        except subprocess.TimeoutExpired as exc:
            if os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                proc.kill()
            proc.wait()
            raise ExportError("LibreOffice timed out") from exc
        result = work / "report.pdf"
        if status != 0 or not result.is_file():
            raise ExportError("LibreOffice did not produce a PDF (exit %s)" % status)
        with result.open("rb") as f:
            if f.read(5) != b"%PDF-":
                raise ExportError("renderer output was not a PDF")
        # Hard-link a closed, complete file. This is atomic and refuses even
        # a destination created during rendering. Fail on unsupported FS.
        os.link(result, dest)
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    parser.add_argument("--soffice", help="absolute path to LibreOffice executable")
    parser.add_argument("--timeout", type=int, default=90, metavar="SECONDS")
    args = parser.parse_args()
    try:
        print(export_pdf(args.source, args.destination, soffice=args.soffice,
                         timeout=args.timeout))
    except (OSError, KeyError, zipfile.BadZipFile, ExportError) as exc:
        parser.exit(1, "docx-pdf: %s\n" % exc)


if __name__ == "__main__":
    main()
