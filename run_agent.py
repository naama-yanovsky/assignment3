"""הריצה המלאה עם הסוכן. דורשת .env עם מפתח.   python run_agent.py [--publish]

--publish מעתיק ריצה שהצליחה אל submission/ (הקבצים שמגישים).
"""
import json
import shutil
import sys

from deckgen import paths
from deckgen.pipeline import run


def publish(report: dict) -> None:
    if report["mode"] != "agent" or not report["status"].startswith("ok") or not report["skill_read_by_agent"]:
        raise SystemExit("לא מפרסמים: נדרשת ריצת סוכן אמיתית שהצליחה וקראה את ה-Skill")
    run_dir, dst = paths.ROOT / report["run_dir"], paths.ROOT / "submission"
    dst.mkdir(exist_ok=True)
    for old in dst.glob("report_r*.json"):      # דוחות של ריצה קודמת
        old.unlink()
    last = report["rounds"][-1]["output"].removesuffix(".pptx")
    names = {f"{last}.pptx": "four_levels.pptx", f"{last}.pdf": "four_levels.pdf",
             "outline.json": "outline.json", "trace.jsonl": "trace.jsonl", "final_report.json": "final_report.json"}
    for r in report["rounds"]:
        names[f"report_r{r['round']}.json"] = f"report_r{r['round']}.json"
    for src, target in names.items():
        if (run_dir / src).is_file():
            shutil.copy(run_dir / src, dst / target)
    print("הועתק אל", dst)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    result = run()
    print(json.dumps({k: v for k, v in result.items() if k != "limits"}, ensure_ascii=False, indent=2))
    if "--publish" in sys.argv:
        publish(result)
    raise SystemExit(0 if result["status"].startswith("ok") else 1)
