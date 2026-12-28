"""בדיקות קבלה דטרמיניסטיות. שום בדיקה כאן אינה שואלת מודל."""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

from pptx import Presentation
from pydantic import ValidationError

from .spec import LEVELS, Outline

# ספי הפריסה נקבעים כאן מראש, לפני הריצה, וה-Skill מפנה אליהם.
LIMITS = {
    "slides_min": 20, "slides_max": 24,
    "title_chars": 62, "lead_chars": 120,
    "bullets_max": 4, "bullets_max_diagram": 2, "bullet_chars": 115,
    "code_lines": 15, "code_cols": 62,
    "io_chars": 130, "io_lines": 3,
    "output_lines": 7, "output_cols": 84,
    "table_cols": 5, "table_rows": 6, "cell_chars": 62,
    "node_chars": 62, "nodes_min": 3, "nodes_max": 5,
    "notes_words_min": 20, "notes_words_max": 60,
    "font_min_text": 16, "font_min_code": 14, "font_min_label": 12,
}
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|lorem ipsum|placeholder|xxx)\b|<[^<>\n]*(?:להשלים|fill in)[^<>\n]*>", re.I)
HEBREW = re.compile(r"[\u0590-\u05FF]")
MARKS = re.compile("[\u200e\u200f\u2066-\u2069]")


def err(check: str, where: str, message: str) -> dict[str, str]:
    return {"check": check, "where": where, "message": message}


# ---------------------------------------------------------------- spec
def parse_outline(data: Any) -> tuple[Outline | None, list[dict]]:
    try:
        return Outline.model_validate(data), []
    except ValidationError as exc:
        return None, [err("schema", ".".join(map(str, e["loc"])), e["msg"]) for e in exc.errors()]


def check_slide(s, known_sources: set[str]) -> list[dict]:
    """כללים של שקופית בודדת. משמש גם את כלי הכתיבה, כדי שהסוכן יקבל משוב מיד."""
    L, out = LIMITS, []

    def add(check, msg):
        out.append(err(check, s.id, msg))

    if len(s.title) > L["title_chars"]:
        add("layout", f"כותרת באורך {len(s.title)}, המותר {L['title_chars']}")
    if len(s.lead) > L["lead_chars"]:
        add("layout", f"משפט מוביל באורך {len(s.lead)}, המותר {L['lead_chars']}")
    if not HEBREW.search(s.title + s.lead):
        add("language", "השקופית אינה בעברית")
    if len(s.bullets) > L["bullets_max"]:
        add("layout", f"{len(s.bullets)} נקודות, המותר {L['bullets_max']}")
    if s.kind == "diagram" and len(s.bullets) > L["bullets_max_diagram"]:
        add("layout", "בשקופית תרשים יש מקום לשתי נקודות בלבד")
    for b in s.bullets:
        if len(b) > L["bullet_chars"]:
            add("layout", f"נקודה באורך {len(b)}, המותר {L['bullet_chars']}: {b[:30]}")
    need = {"explain": "bullets", "code": "code", "result": "result", "table": "table",
            "diagram": "diagram"}.get(s.kind)
    if need and not getattr(s, need):
        add("coverage", f"שקופית מסוג {s.kind} חייבת שדה {need}")
    if s.code:
        lines = s.code.source.rstrip().split("\n")
        if len(lines) > L["code_lines"]:
            add("layout", f"{len(lines)} שורות קוד, המותר {L['code_lines']}")
        widest = max(map(len, lines))
        if widest > L["code_cols"]:
            add("layout", f"שורת קוד באורך {widest}, המותר {L['code_cols']}")
        try:
            ast.parse(s.code.source)
        except SyntaxError as exc:
            add("syntax", f"קוד לא תקין בשורה {exc.lineno}: {exc.msg}")
        for name in ("input", "expected_output"):
            v = getattr(s.code, name)
            if not v.strip():
                add("coverage", f"חסר {name}")
            if len(v) > L["io_chars"] or v.count("\n") + 1 > L["io_lines"]:
                add("layout", f"{name} ארוך מדי (עד {L['io_chars']} תווים ו-{L['io_lines']} שורות)")
    if s.result:
        lines = s.result.output.rstrip().split("\n")
        if len(lines) > L["output_lines"] or max(map(len, lines)) > L["output_cols"]:
            add("layout", f"הפלט חורג מ-{L['output_lines']} שורות או {L['output_cols']} תווים")
        for name in ("limitation", "use_case"):
            v = getattr(s.result, name)
            if not v.strip():
                add("coverage", f"חסר {name}")
            if len(v) > L["bullet_chars"]:
                add("layout", f"{name} באורך {len(v)}, המותר {L['bullet_chars']}")
    if s.table:
        t = s.table
        if not 2 <= len(t.headers) <= L["table_cols"] or not 1 <= len(t.rows) <= L["table_rows"]:
            add("layout", f"טבלה: 2-{L['table_cols']} עמודות ועד {L['table_rows']} שורות")
        if any(len(r) != len(t.headers) for r in t.rows):
            add("schema", "שורה בטבלה עם מספר תאים שונה מהכותרת")
        if any(len(c) > L["cell_chars"] for r in t.rows for c in r):
            add("layout", f"תא ארוך מ-{L['cell_chars']} תווים")
    if s.diagram:
        n = s.diagram.nodes
        if not L["nodes_min"] <= len(n) <= L["nodes_max"] or any(len(x) > L["node_chars"] for x in n):
            add("layout", f"תרשים: {L['nodes_min']}-{L['nodes_max']} תיבות, עד {L['node_chars']} תווים בתיבה")
    words = len(s.notes.split())
    if not L["notes_words_min"] <= words <= L["notes_words_max"]:
        add("notes", f"הערות מרצה: {words} מילים, הטווח {L['notes_words_min']}-{L['notes_words_max']}")
    if not s.sources:
        add("sources", "אין מזהה מקור")
    for src in s.sources:
        if src not in known_sources:
            add("sources", f"המקור {src} אינו ב-sources.json")
    if PLACEHOLDER.search(json.dumps(s.model_dump(), ensure_ascii=False)):
        add("placeholder", "נשאר TODO או placeholder")
    return out


def check_outline(outline: Outline, sources: list[dict]) -> list[dict]:
    known = {s["id"] for s in sources}
    out: list[dict] = []
    slides = outline.slides
    if not LIMITS["slides_min"] <= len(slides) <= LIMITS["slides_max"]:
        out.append(err("coverage", "deck", f"{len(slides)} שקופיות, נדרש 20-24"))
    for sid, n in Counter(s.id for s in slides).items():
        if n > 1:
            out.append(err("coverage", sid, "מזהה שקופית כפול"))
    for level in LEVELS:
        mine = [s for s in slides if s.topic == level]
        kinds = {s.kind for s in mine}
        if len(mine) < 3:
            out.append(err("coverage", level, f"רק {len(mine)} שקופיות תוכן לרמה, נדרשות 3"))
        if not kinds & {"explain", "diagram"}:
            out.append(err("coverage", level, "חסרה שקופית מנגנון ו-API"))
        if "code" not in kinds:
            out.append(err("coverage", level, "חסרה שקופית קוד עם קלט"))
        if "result" not in kinds:
            out.append(err("coverage", level, "חסרה שקופית תוצאה, מגבלה ומקרה שימוש"))
    if not any(s.kind == "diagram" and s.topic in ("opening", "comparison") for s in slides):
        out.append(err("coverage", "deck", "חסר תרשים ארכיטקטורה בפתיחה"))
    if not any(s.kind == "table" and s.topic == "comparison" for s in slides):
        out.append(err("coverage", "deck", "חסרה טבלת השוואה בין הרמות"))
    if not any(s.topic == "process" for s in slides):
        out.append(err("coverage", "deck", "חסר תיאור תהליך היצירה"))
    if not any(s.kind == "sources" for s in slides):
        out.append(err("coverage", "deck", "חסרה שקופית מקורות"))
    if not any("מטר" in s.title for s in slides if s.topic == "opening"):
        out.append(err("coverage", "deck", "חסרה שקופית מטרות לימוד"))
    order = {s.id: i for i, s in enumerate(slides)}
    for i, s in enumerate(slides):
        out += check_slide(s, known)
        for d in (s.code.depends_on if s.code else []):
            if order.get(d, 10**9) >= i or not slides[order[d]].code:
                out.append(err("dependency", s.id, f"תלות בשקופית קוד שאינה קודמת: {d}"))
        if s.result and s.result.output_kind == "measured":
            src = s.result.from_slide
            if src not in order or not slides[order[src]].code or not slides[order[src]].code.runs_locally:
                out.append(err("evidence", s.id, "פלט measured חייב להפנות לשקופית קוד שרצה מקומית"))
    return out


# ---------------------------------------------------------------- run local examples
ALLOWED_IMPORTS = {"json", "typing", "operator", "dataclasses", "langchain_core", "langgraph", "pydantic"}
BANNED = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "getattr", "setattr", "breakpoint"}


def unsafe_reason(source: str) -> str | None:
    """קוד שמודל כתב רץ רק אם הוא עובר רשימת היתרים מצומצמת."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for n in names:
                if n.split(".")[0] not in ALLOWED_IMPORTS:
                    return f"import אסור בדוגמה מקומית: {n}"
        if isinstance(node, ast.Name) and node.id in BANNED:
            return f"פונקציה אסורה: {node.id}"
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return f"גישה אסורה: {node.attr}"
    return None


def run_local_examples(outline: Outline) -> tuple[dict[str, str], list[dict]]:
    """מריץ כל דוגמה עם runs_locally=True ומשווה לפלט שהוצהר כ-measured."""
    by_id = {s.id: s for s in outline.slides}
    measured, errors = {}, []

    def gather(sid, seen):
        parts = []
        for d in by_id[sid].code.depends_on:
            if d in by_id and by_id[d].code and d not in seen:
                seen.add(d)
                parts += gather(d, seen)
        return parts + [(sid, by_id[sid].code.source)]

    for s in outline.slides:
        if not (s.code and s.code.runs_locally):
            continue
        parts = gather(s.id, {s.id})
        try:
            reason = next((r for _, src in parts if (r := unsafe_reason(src))), None)
        except SyntaxError:
            continue  # כבר דווח בבדיקת התחביר
        if reason:
            errors.append(err("local_run", s.id, reason))
            continue
        # הפלט של דוגמאות קודמות מושתק; נמדד רק הפלט של השקופית הזאת
        prog = ["import io as _io, contextlib as _c"]
        for sid, src in parts[:-1]:
            prog.append(f"with _c.redirect_stdout(_io.StringIO()):\n    exec({src!r}, globals())")
        prog.append(f"exec({parts[-1][1]!r}, globals())")
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "example.py"
            script.write_text("\n".join(prog), encoding="utf-8")
            import os
            env = {k: v for k, v in os.environ.items()
                   if not re.search(r"KEY|TOKEN|SECRET|PASSWORD", k, re.I)}
            env |= {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "LANGSMITH_TRACING": "false"}
            try:
                r = subprocess.run([sys.executable, str(script)], cwd=tmp, env=env, timeout=60,
                                   capture_output=True, text=True, encoding="utf-8")
            except subprocess.TimeoutExpired:
                errors.append(err("local_run", s.id, "הדוגמה לא הסתיימה תוך 60 שניות"))
                continue
        if r.returncode:
            errors.append(err("local_run", s.id, "הדוגמה נכשלה: " + r.stderr.strip().split("\n")[-1][:200]))
            continue
        measured[s.id] = r.stdout.strip()
    for s in outline.slides:
        if s.result and s.result.output_kind == "measured" and s.result.from_slide in measured:
            real = measured[s.result.from_slide]
            if " ".join(real.split()) != " ".join(s.result.output.split()):
                errors.append(err("evidence", s.id,
                                  f"הפלט המוצהר שונה מהפלט שנמדד. נמדד: {real[:200]}"))
    return measured, errors


# ---------------------------------------------------------------- PPTX
def check_pptx(path: Path, outline: Outline) -> list[dict]:
    """פותח מחדש את הקובץ מהדיסק ובודק מה באמת נכתב בו."""
    out: list[dict] = []
    if not path.is_file():
        return [err("file", path.name, "הקובץ לא נוצר")]
    try:
        prs = Presentation(str(path))
    except Exception as exc:  # קובץ פגום יכול להיכשל בכמה דרכים
        return [err("file", path.name, f"הקובץ אינו נפתח: {exc}")]
    if len(prs.slides) != len(outline.slides):
        out.append(err("file", path.name, f"{len(prs.slides)} שקופיות בקובץ, {len(outline.slides)} ב-outline"))
    W, H = prs.slide_width, prs.slide_height
    for spec, slide in zip(outline.slides, prs.slides):
        shapes = {sh.name: sh for sh in slide.shapes}
        title = MARKS.sub("", shapes["title"].text_frame.text) if "title" in shapes else ""
        if title != spec.title:
            out.append(err("file", spec.id, f"כותרת בקובץ שונה: {title!r}"))
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        if spec.notes.strip() not in MARKS.sub("", notes):
            out.append(err("file", spec.id, "הערות המרצה לא נכתבו"))
        boxes = []
        for sh in slide.shapes:
            if sh.left < 0 or sh.top < 0 or sh.left + sh.width > W or sh.top + sh.height > H:
                out.append(err("layout", spec.id, f"הרכיב {sh.name} חורג מגבולות השקופית"))
            if sh.name.startswith("body"):
                boxes.append(sh)
            frames = []
            if sh.has_text_frame:
                frames = [sh.text_frame]
            elif getattr(sh, "has_table", False) and sh.has_table:
                frames = [c.text_frame for r in sh.table.rows for c in r.cells]
            is_code = sh.name.startswith("body-code")
            for tf in frames:
                for p in tf.paragraphs:
                    if not p.text.strip():
                        continue
                    ppr = p._p.pPr
                    rtl = ppr is not None and ppr.get("rtl") == "1"
                    if is_code:
                        if rtl or ppr.get("algn") != "l":
                            out.append(err("direction", spec.id, "קוד אינו מוגדר LTR"))
                        if any(r.font.name != "Courier New" for r in p.runs):
                            out.append(err("direction", spec.id, "קוד אינו בגופן מונוספייס"))
                    elif HEBREW.search(p.text) and (not rtl or ppr.get("algn") not in ("r", "ctr")):
                        out.append(err("direction", spec.id, f"פסקה עברית אינה RTL: {p.text[:30]}"))
                    floor = LIMITS["font_min_code"] if is_code else (
                        LIMITS["font_min_label"] if sh.name.startswith("label") else LIMITS["font_min_text"])
                    for r in p.runs:
                        if r.font.size is None or r.font.size.pt < floor:
                            out.append(err("layout", spec.id, f"גופן קטן מ-{floor} ב-{sh.name}"))
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                if (a.left < b.left + b.width and b.left < a.left + a.width
                        and a.top < b.top + b.height and b.top < a.top + a.height):
                    out.append(err("layout", spec.id, f"חפיפה בין {a.name} לבין {b.name}"))
    return out
