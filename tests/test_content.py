"""בדיקות תוכן: קוד שנראה נכון אבל אינו קיים, תרחיש שנעלם, וכתיב מעורב."""
import copy
import json
import re

import pytest

from deckgen import checks, paths
from deckgen.tools import load_sources

REF = json.loads((paths.ROOT / "reference" / "outline.reference.json").read_text(encoding="utf-8"))
API = paths.ROOT / "workspace" / "skills" / "four-levels-he-deck" / "references" / "api-reference.md"


def errors(data, tool="course_lookup"):
    outline, errs = checks.parse_outline(data)
    return errs or checks.check_outline(outline, load_sources(), tool)


def with_code(topic, source):
    data = copy.deepcopy(REF)
    next(s for s in data["slides"] if s["topic"] == topic and s["kind"] == "code")["code"]["source"] = source
    return [e["message"] for e in errors(data) if e["check"] == "api"]


def test_reference_still_passes():
    assert errors(copy.deepcopy(REF)) == []


@pytest.mark.parametrize("topic,source,part", [
    ("building_blocks", "from langchain.chat_models import ChatOpenAI\nprint(ChatOpenAI)", "אינו קיים"),
    ("orchestration", "from langchain.graph import Graph\nprint(Graph)", "אינו קיים"),
    ("harness", "from langchain.backends import FilesystemBackend\nprint(FilesystemBackend)", "אינו קיים"),
    ("orchestration", "state = GraphState()\nprint(state)", "GraphState"),
    ("agent", "from langchain.agents import create_agent\nagent = create_agent(model=llm, tools=[course_lookup])\nagent.invoke('hi')", "messages"),
    ("agent", "print('hello')", "create_agent"),
])
def test_invented_api_is_caught(topic, source, part):
    assert any(part in m for m in with_code(topic, source))


def test_scenario_tool_must_appear_in_every_level():
    assert {e["where"] for e in errors(copy.deepcopy(REF), "organelle_lookup")} == {"blocks-code", "graph-code", "agent-code", "deep-code"}


def test_mixed_hebrew_hyphen_and_literal_newline():
    fixed = checks.normalize({"title": "שימוש ב-LangChain", "diagram": {"nodes": ["קלט\\nהודעות"]}, "code": {"source": "a-b"}})
    assert fixed == {"title": "שימוש ב\u05beLangChain", "diagram": {"nodes": ["קלט\nהודעות"]}, "code": {"source": "a-b"}}


@pytest.mark.parametrize("topic,kind,change,part", [
    ("building_blocks", "code", lambda s: s["code"].update(source=s["code"]["source"].replace("AI Engineering", "First item")), "placeholder"),
    ("comparison", "table", lambda s: s["table"]["rows"][1].__setitem__(1, "graph"), "API אמיתי"),
    ("process", "diagram", lambda s: s["diagram"].update(nodes=["Skill טוען", "Skills מתעדכן", "משגר הוראות"]), "השלבים האמיתיים"),
    ("agent", "explain", lambda s: s["bullets"].__setitem__(0, "מודל יכול לרוץ ללא מגבלת recursion."), "שגוי"),
])
def test_weak_content_is_caught(topic, kind, change, part):
    data = copy.deepcopy(REF)
    change(next(s for s in data["slides"] if s["topic"] == topic and s["kind"] == kind))
    assert any(part in e["message"] for e in errors(data))


def test_expected_output_must_match_the_run():
    data = copy.deepcopy(REF)
    next(s for s in data["slides"] if s["id"] == "blocks-code")["code"]["expected_output"] = "{'name': 'Other'}"
    outline, _ = checks.parse_outline(data)
    assert [e["where"] for e in checks.run_local_examples(outline)[1]] == ["blocks-code"]


def test_wide_output_is_wrapped_and_still_matches():
    wide = "{'code': 'MITO', 'facts': {'name': 'Mitochondria', 'function': 'Energy production (ATP)'}}"
    out = checks.normalize({"result": {"output": wide}})["result"]["output"]
    assert max(map(len, out.split("\n"))) <= checks.LIMITS["output_cols"] and " ".join(out.split()) == wide


def test_level_code_without_dependency_is_caught():
    data = copy.deepcopy(REF)
    next(s for s in data["slides"] if s["id"] == "deep-code")["code"]["depends_on"] = []
    assert any(e["check"] == "dependency" and e["where"] == "deep-code" for e in errors(data))


def test_broken_outline_file_does_not_stop_the_agent(tmp_path, monkeypatch):
    """הסוכן ערך את outline.json ישירות ושבר אותו. הכלים חוזרים לשמירה האחרונה."""
    from deckgen import tools
    sources = load_sources()
    monkeypatch.setattr(paths, "WORKSPACE", tmp_path)
    monkeypatch.setattr(tools, "load_sources", lambda: sources)
    monkeypatch.setattr(tools, "scenario_tool", lambda: "course_lookup")
    save, validate, _ = tools.make_tools(tmp_path)
    args = {"deck_title": REF["title"], "scenario": REF["scenario"]}
    save.invoke(args | {"slides": REF["slides"]})
    (tmp_path / "outline.json").write_text('{"title": "שבור', encoding="utf-8")
    assert save.invoke(args | {"slides": REF["slides"][:1]})["total_slides"] == len(REF["slides"])
    (tmp_path / "outline.json").write_text("{", encoding="utf-8")
    assert validate.invoke({})["valid"] is True


def test_api_reference_is_correct():
    """הדוגמאות שהסוכן מעתיק מהן חייבות להיות נכונות בעצמן, בכל שם כלי שמופיע בהן."""
    blocks = re.findall(r"```python\n(.*?)```", API.read_text(encoding="utf-8"), re.S)
    tool = re.search(r"@tool\s+def (\w+)", blocks[0]).group(1)
    data = copy.deepcopy(REF)
    for topic, source in zip(checks.LEVELS, blocks, strict=True):
        next(s for s in data["slides"] if s["topic"] == topic and s["kind"] == "code")["code"]["source"] = source
    assert [e for e in errors(data, tool) if e["check"] in ("api", "layout", "syntax")] == []
    outline, _ = checks.parse_outline(data)
    measured, _ = checks.run_local_examples(outline)
    for where in ("blocks-code", "graph-code"):
        assert measured[where].strip() and "Unknown" not in measured[where]
