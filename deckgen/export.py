"""ייצוא PDF ותמונות לסקירה. LibreOffice אם מותקן; ב-Windows גם PowerPoint."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def _soffice() -> str | None:
    for c in ("soffice", "libreoffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice",
              r"C:\Program Files\LibreOffice\program\soffice.exe"):
        found = shutil.which(c) or (c if os.path.isfile(c) else None)
        if found:
            return found
    return None


def export_pdf(pptx: Path) -> tuple[Path | None, str]:
    """מחזיר (נתיב, הדרך שבה נוצר) או (None, הסבר)."""
    pptx, pdf = pptx.resolve(), pptx.resolve().with_suffix(".pdf")
    if exe := _soffice():
        with tempfile.TemporaryDirectory() as profile:
            subprocess.run([exe, f"-env:UserInstallation={Path(profile).as_uri()}", "--headless",
                            "--convert-to", "pdf", "--outdir", str(pptx.parent), str(pptx)],
                           capture_output=True, timeout=240, check=False)
        if pdf.is_file():
            return pdf, "LibreOffice"
    if os.name == "nt":
        script = ("$p=New-Object -ComObject PowerPoint.Application;"
                  f"$d=$p.Presentations.Open('{pptx}',$true,$false,$false);"
                  f"$d.SaveAs('{pdf}',32);$d.Close();$p.Quit()")
        subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, timeout=240, check=False)
        if pdf.is_file():
            return pdf, "PowerPoint"
    return None, "לא נמצאו LibreOffice או PowerPoint. פתחי את ה-PPTX, בחרי ייצוא ל-PDF, ותעדי ב-changes.md"


def check_pdf(pdf: Path | None, expected_pages: int) -> list[dict]:
    from pypdf import PdfReader
    if pdf is None or not pdf.is_file():
        return [{"check": "pdf", "where": "deck", "message": "אין PDF"}]
    pages = len(PdfReader(str(pdf)).pages)
    if pages != expected_pages:
        return [{"check": "pdf", "where": "deck", "message": f"{pages} עמודים ב-PDF, {expected_pages} שקופיות"}]
    return []
