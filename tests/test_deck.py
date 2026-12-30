import copy
import json
from datetime import datetime

import pytest
from pptx import Presentation

from deckgen import builder, checks, paths, pipeline
from deckgen.tools import build_from_spec, load_sources, make_tools
from tests.scripted_model import ScriptedModel, steps_for

REF = json.loads((paths.ROOT / "reference" / "outline.reference.json").read_text(encoding="utf-8"))


@pytest.fixture
def ref():
    return copy.deepcopy(REF)


@pytest.fixture
def ws(tmp_path, monkeypatch):
    import shutil
    shutil.copy(paths.WORKSPACE / "sources.json", tmp_path)
    brief = json.loads((paths.WORKSPACE / "brief.json").read_text(encoding="utf-8"))
    brief["scenario"]["names"]["tool"] = "course_lookup"          # התרחיש של outline הייחוס
    (tmp_path / "brief.json").write_text(json.dumps(brief, ensure_ascii=False), encoding="utf-8")
    shutil.copytree(paths.WORKSPACE / "skills", tmp_path / "skills")
    monkeypatch.setattr(paths, "WORKSPACE", tmp_path)
    monkeypatch.setattr(paths, "ROOT", tmp_path)
    return tmp_path


def errors_of(data):
    outline, errs = checks.parse_outline(data)
    return errs or checks.check_outline(outline, load_sources())


def build(ws, data, name="deck"):
    (ws / "spec.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return build_from_spec("/spec.json", name, ws)


def test_reference_passes_and_builds_one_full_deck(ws, ref):
    r = build(ws, ref)
    assert r["status"] == "ok", r["errors"]
    assert len(Presentation(str(ws / "deck.pptx")).slides) == 22 == r["slide_count"]


def test_second_build_never_overwrites(ws, ref):
    build(ws, ref)
    before = (ws / "deck.pptx").read_bytes()
    assert build(ws, ref)["status"] == "failed"
    assert (ws / "deck.pptx").read_bytes() == before


@pytest.mark.parametrize("name", ["../evil", "/tmp/evil.pptx", r"C:\evil", "a/b", "..", ""])
def test_output_name_outside_is_rejected(ws, ref, name):
    r = build(ws, ref, name)
    assert r["status"] == "failed" and r["errors"][0]["check"] == "path"


@pytest.mark.parametrize("p", ["../../etc/passwd", "/../x.json", r"C:\x.json", "//host/x"])
def test_spec_path_outside_is_rejected(ws, p):
    assert build_from_spec(p, "deck", ws)["errors"][0]["check"] == "path"


def test_symlink_escape_is_rejected(ws, tmp_path_factory):
    out = tmp_path_factory.mktemp("outside")
    try:
        (ws / "link").symlink_to(out, target_is_directory=True)
    except OSError:
        pytest.skip("אין הרשאה ליצור symlink במערכת הזאת")
    with pytest.raises(paths.PathRejected):
        paths.resolve_inside("/link/x.json", ws)


def test_missing_level(ref):
    ref["slides"] = [s for s in ref["slides"] if s["topic"] != "agent"]
    assert any(e["where"] == "agent" and e["check"] == "coverage" for e in errors_of(ref))


@pytest.mark.parametrize("mutate,check", [
    (lambda s: s[4]["code"].__setitem__("source", "x = '" + "a" * 90 + "'"), "layout"),
    (lambda s: s[4]["code"].__setitem__("source", "def broken(:"), "syntax"),
    (lambda s: s[3].__setitem__("title", "כותרת " * 20), "layout"),
    (lambda s: s[3].__setitem__("notes", "קצר מדי"), "notes"),
    (lambda s: s[3].__setitem__("sources", ["unknown"]), "sources"),
    (lambda s: s[3].__setitem__("lead", "TODO להשלים"), "placeholder"),
    (lambda s: s[3].__setitem__("id", s[4]["id"]), "coverage"),
    (lambda s: s[5]["result"].__setitem__("limitation", " "), "coverage"),
])
def test_bad_slides_are_caught(ref, mutate, check):
    mutate(ref["slides"])
    assert check in {e["check"] for e in errors_of(ref)}


def test_measured_output_is_really_measured(ref):
    ref["slides"][5]["result"]["output"] = "{'name': 'Invented'}"
    outline, _ = checks.parse_outline(ref)
    assert any(e["check"] == "evidence" for e in checks.run_local_examples(outline)[1])


@pytest.mark.parametrize("src", ["import os\nprint(os.getcwd())", "open('x')", "().__class__"])
def test_unsafe_example_is_not_executed(ref, src):
    ref["slides"][4]["code"]["source"] = src
    outline, _ = checks.parse_outline(ref)
    assert any(e["check"] == "local_run" for e in checks.run_local_examples(outline)[1])


def test_pptx_check_reads_the_file_not_the_claim(ws, ref):
    build(ws, ref)
    outline, _ = checks.parse_outline(ref)
    prs = Presentation(str(ws / "deck.pptx"))
    shapes = {s.name: s for s in prs.slides[3].shapes}
    shapes["title"].text_frame.text = "כותרת אחרת"
    shapes["body-bullet0"].left = prs.slide_width
    prs.save(str(ws / "changed.pptx"))
    found = {e["check"] for e in checks.check_pptx(ws / "changed.pptx", outline)}
    assert {"file", "layout"} <= found
    (ws / "bad.pptx").write_bytes(b"not a deck")
    assert checks.check_pptx(ws / "bad.pptx", outline)[0]["check"] == "file"


def test_bidi_keeps_latin_tokens_together():
    m = builder.LRM
    assert builder.bidi("הכלי @tool עובד") == f"הכלי {m}@tool{m} עובד"
    assert builder.bidi("(ראו Python)") == f"(ראו {m}Python{m})"
    assert builder.bidi("only english") == "only english"


def test_agent_wiring_with_repair(ws, ref, monkeypatch):
    """הסוכן האמיתי של deepagents עם מודל מתוסרט: נכשל, מקבל דוח, מתקן ומצליח."""
    class Fixed(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 1, 1)
    monkeypatch.setattr(pipeline, "datetime", Fixed)
    monkeypatch.setattr(pipeline, "export_pdf", lambda p: (None, "skipped"))
    monkeypatch.setattr(pipeline, "check_pdf", lambda p, n: [])
    r = pipeline.run(ScriptedModel(steps=steps_for(ref, "/runs/offline_20260101_000000", break_first=True)), mode="offline")
    assert r["status"] == "ok", r["remaining_errors"]
    assert r["skill_read_by_agent"] and len(r["rounds"]) == 2
    saved = json.loads((ws / r["run_dir"] / "outline.json").read_text(encoding="utf-8"))
    assert [s["id"] for s in saved["slides"]] == [s["id"] for s in ref["slides"]]   # התיקון חזר למקומו
    assert r["rounds"][0]["errors"] and r["rounds"][1]["fixed_since_last"]


def test_agent_that_only_claims_success_fails(ws):
    r = pipeline.run(ScriptedModel(steps=["המצגת מוכנה!"] * 10), mode="offline")
    assert r["status"] == "stopped_repair_limit" and len(r["rounds"]) == 3 and r["remaining_errors"]


def test_save_slides_reports_problems_to_the_agent(ws, ref):
    run = ws / "runs" / "x"
    run.mkdir(parents=True)
    save = make_tools(run)[0]
    bad = ref["slides"][3] | {"title": "א" * 90}
    out = save.invoke({"deck_title": "t", "scenario": "s", "slides": [bad]})
    assert out["problems"] and out["total_slides"] == 1
