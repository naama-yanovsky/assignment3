"""שלושה כשלים יזומים: מה הוזן, מה הבדיקה גילתה, ואיך טופל.   python failure_demos.py"""
import copy
import json
import sys
import tempfile
from pathlib import Path

from deckgen import paths
from deckgen.tools import build_from_spec


def attempt(base, data, label, name):
    folder = base / label
    folder.mkdir()
    (folder / "outline.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    r = build_from_spec(f"/{label}/outline.json", name, base)
    return {"status": r["status"], "file_created": any(folder.glob("*.pptx")), "errors": r["errors"][:4]}


def main():
    good = json.loads((paths.ROOT / "reference" / "outline.reference.json").read_text(encoding="utf-8"))
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        no_level = copy.deepcopy(good)
        no_level["slides"] = [s for s in good["slides"] if s["topic"] != "agent"]
        out.append({"case": "רמה חסרה", "injected": "נמחקו שלוש שקופיות הסוכן",
                    "detected": attempt(base, no_level, "missing", "deck"),
                    "handling": "הבנייה נעצרה לפני יצירת קובץ; השקופיות הוחזרו ל-outline",
                    "after_fix": attempt(base, good, "missing_fixed", "deck")})
        out.append({"case": "נתיב פלט מחוץ לתיקייה", "injected": "output_name = ../../outside",
                    "detected": attempt(base, good, "escape", "../../outside"),
                    "handling": "הכלי דחה את השם; נבנה מחדש עם שם קובץ פשוט",
                    "after_fix": attempt(base, good, "escape_fixed", "inside")})
        wide = copy.deepcopy(good)
        slide = next(s for s in wide["slides"] if s["id"] == "blocks-code")
        slide["code"]["source"] += "\nprint('" + "x" * 80 + "')"
        out.append({"case": "חריגה מאילוץ פריסה", "injected": "שורת קוד באורך 89 תווים",
                    "detected": attempt(base, wide, "layout", "deck"),
                    "handling": "השורה קוצרה ב-spec, בלי להקטין גופן",
                    "after_fix": attempt(base, good, "layout_fixed", "deck")})
    target = paths.ROOT / "evidence" / "failure_demos.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for d in out:
        print(f"\n== {d['case']} ==\nהוזן: {d['injected']}\nזוהה: {d['detected']['status']} | נוצר קובץ: {d['detected']['file_created']}")
        for e in d["detected"]["errors"]:
            print("   -", e["check"], "|", e["message"])
        print("טיפול:", d["handling"], "\nאחרי התיקון:", d["after_fix"]["status"])
    ok = all(d["detected"]["status"] != "ok" and not d["detected"]["file_created"] and d["after_fix"]["status"] == "ok" for d in out)
    print("\nכל שלושת הכשלים זוהו ותוקנו:", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
