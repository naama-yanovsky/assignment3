"""בנייה ובדיקה מקומית מ-spec קיים, בלי מודל ובלי מפתח API.

    python build_local.py                                   # outline הייחוס
    python build_local.py --spec submission/outline.json    # ה-outline שהוגש
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from deckgen import paths
from deckgen.export import check_pdf, export_pdf
from deckgen.tools import build_from_spec, scenario_tool


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default="reference/outline.reference.json")
    ap.add_argument("--name", default="four_levels_local")
    args = ap.parse_args()
    run = paths.WORKSPACE / "runs" / datetime.now().strftime("local_%Y%m%d_%H%M%S")
    run.mkdir(parents=True)
    shutil.copy(args.spec, run / "outline.json")
    report = build_from_spec("/" + (run / "outline.json").relative_to(paths.WORKSPACE).as_posix(), args.name,
                             tool_name=None if "reference" in args.spec else scenario_tool())
    if report["path"]:
        pdf, how = export_pdf(paths.resolve_inside(report["path"]))
        report |= {"pdf": pdf.name if pdf else None, "pdf_exporter": how}
        report["errors"] += check_pdf(pdf, report["slide_count"])
    (run / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("תיקיית הפלט:", run)
    return 0 if report["status"] == "ok" and not report["errors"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
