"""הכלים שהסוכן מקבל. כל כלי אוכף בעצמו את גבולות התיקייה."""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import tool

from . import paths
from .builder import build_deck_file
from .checks import check_outline, check_pptx, check_slide, normalize, parse_outline, run_local_examples
from .spec import LEVEL_HE, LEVELS, Slide


def load_sources() -> list[dict]:
    return json.loads((paths.WORKSPACE / "sources.json").read_text(encoding="utf-8"))["sources"]


def scenario_tool() -> str | None:
    """שם הכלי שמופיע ב-brief. הוא חייב לחזור בכל ארבע הרמות."""
    brief = json.loads((paths.WORKSPACE / "brief.json").read_text(encoding="utf-8"))
    return brief.get("scenario", {}).get("names", {}).get("tool")


def build_from_spec(spec_path: str, output_name: str, base: Path | None = None, tool_name: str | None = None) -> dict:
    """הליבה המשותפת: משמשת את הסוכן, את ההרצה המקומית ואת הבדיקות."""
    base = base or paths.WORKSPACE
    result = {"status": "failed", "path": None, "slide_count": 0, "errors": []}
    try:
        spec_file = paths.resolve_inside(spec_path, base)
        name = paths.safe_output_name(output_name)
        data = json.loads(spec_file.read_text(encoding="utf-8"), strict=False)
    except paths.PathRejected as exc:
        return result | {"errors": [{"check": "path", "where": "build_deck", "message": str(exc)}]}
    except (OSError, json.JSONDecodeError) as exc:
        return result | {"errors": [{"check": "file", "where": spec_path, "message": f"לא ניתן לקרוא spec: {exc}"}]}
    outline, errors = parse_outline(data)
    if outline:
        sources = load_sources()
        errors = check_outline(outline, sources, tool_name) + run_local_examples(outline)[1]
    if errors:
        return result | {"status": "spec_rejected", "errors": errors}
    target = spec_file.parent / name
    if not target.resolve().is_relative_to(base.resolve()):
        return result | {"errors": [{"check": "path", "where": name, "message": "יעד מחוץ לתיקיית העבודה"}]}
    try:
        build_deck_file(outline, sources, target)
    except FileExistsError as exc:
        return result | {"errors": [{"check": "file", "where": name, "message": str(exc)}]}
    (target.with_suffix(".spec.json")).write_text(
        json.dumps(outline.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    errors = check_pptx(target, outline)
    return {"status": "ok" if not errors else "built_with_errors",
            "path": "/" + target.resolve().relative_to(base.resolve()).as_posix(),
            "slide_count": len(outline.slides), "errors": errors}


def make_tools(run_dir: Path):
    """כלים שקשורים לתיקיית ריצה אחת. המודל אינו בוחר לאן נכתבים קבצים."""
    outline_file = run_dir / "outline.json"
    virtual = "/" + outline_file.relative_to(paths.WORKSPACE).as_posix()
    last_good: dict = {}

    def load_doc() -> dict | None:
        """קורא את ה-outline. אם עריכה ישירה שברה את ה-JSON, חוזרים לשמירה התקינה האחרונה במקום לקרוס."""
        if not outline_file.is_file():
            return None
        try:
            return json.loads(outline_file.read_text(encoding="utf-8"), strict=False)
        except json.JSONDecodeError:
            if not last_good:
                return None
            outline_file.write_text(json.dumps(last_good, ensure_ascii=False, indent=2), encoding="utf-8")
            return json.loads(json.dumps(last_good))

    @tool
    def save_slides(deck_title: str, scenario: str, slides: list[Slide]) -> dict:
        """Add or replace slides in outline.json. Send 3-6 slides per call, in deck order.

        A slide whose id already exists is replaced in place. New ids are appended.
        Returns the problems found in the slides you sent, so fix them right away.
        """
        doc = {"title": deck_title, "scenario": scenario, "slides": []}
        if saved := load_doc():
            doc = saved | {"title": deck_title, "scenario": scenario}
        index = {s["id"]: i for i, s in enumerate(doc["slides"])}
        known = {s["id"] for s in load_sources()}
        problems = []
        for s in slides:
            problems += check_slide(Slide.model_validate(normalize(s.model_dump())), known, scenario_tool())
            if s.id in index:
                doc["slides"][index[s.id]] = s.model_dump()
            else:
                index[s.id] = len(doc["slides"])
                doc["slides"].append(s.model_dump())
        # סדר יציב: שקופית שנוספה בתיקון חוזרת למקומה בפרק ולא נדחפת לסוף
        topics, kinds = list(LEVEL_HE), ["explain", "diagram", "code", "result"]
        doc["slides"].sort(key=lambda s: (topics.index(s["topic"]),
                                          kinds.index(s["kind"]) if s["topic"] in LEVELS and s["kind"] in kinds else 0))
        outline_file.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        last_good.clear()
        last_good.update(doc)
        return {"saved": [s.id for s in slides], "total_slides": len(doc["slides"]),
                "spec_path": virtual, "problems": problems}

    @tool
    def validate_outline() -> dict:
        """Check the whole outline.json: coverage, sources, syntax, local examples and layout limits."""
        doc = load_doc()
        if doc is None:
            return {"valid": False, "errors": [{"check": "file", "where": virtual, "message": "outline.json עוד לא נכתב"}]}
        outline, errors = parse_outline(doc)
        measured = {}
        if outline:
            errors = check_outline(outline, load_sources(), scenario_tool())
            measured, more = run_local_examples(outline)
            errors += more
        return {"valid": not errors, "slide_count": len(outline.slides) if outline else 0,
                "errors": errors[:25], "measured_outputs": measured}

    @tool
    def build_deck(spec_path: str, output_name: str) -> dict:
        """Build one complete deck from a validated JSON spec, save it once and reopen it to verify.

        spec_path is the path returned by save_slides. output_name is a plain file name.
        """
        return build_from_spec(spec_path, output_name, tool_name=scenario_tool())

    return [save_slides, validate_outline, build_deck]
