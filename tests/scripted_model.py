"""מודל מתוסרט לבדיקת החיווט בלבד. אינו מודל שפה ואינו ראיה ליצירה מתוך brief."""
import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class ScriptedModel(BaseChatModel):
    steps: list[Any]
    cursor: int = 0

    @property
    def _llm_type(self):
        return "scripted-offline"

    def bind_tools(self, tools, **kw):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kw):
        step = self.steps[self.cursor] if self.cursor < len(self.steps) else "done"
        self.cursor += 1
        msg = AIMessage(content=step) if isinstance(step, str) else AIMessage(
            content="", tool_calls=[{"name": step[0], "args": step[1], "id": f"call_{self.cursor}"}])
        return ChatResult(generations=[ChatGeneration(message=msg)])


def steps_for(outline: dict, run_hint: str, *, break_first: bool = False):
    """קורא Skill, brief ומקורות, כותב בחלקים, מאמת ובונה. אפשר לשתול כשל בסבב הראשון."""
    slides = outline["slides"]
    out = [("read_file", {"file_path": "/skills/four-levels-he-deck/SKILL.md"}),
           ("read_file", {"file_path": "/brief.json"}), ("read_file", {"file_path": "/sources.json"})]
    first = json.loads(json.dumps(slides))
    if break_first:
        first = [s for s in first if s["id"] != "graph-result"]
    for i in range(0, len(first), 6):
        out.append(("save_slides", {"deck_title": outline["title"], "scenario": outline["scenario"], "slides": first[i:i + 6]}))
    out += [("validate_outline", {}), ("build_deck", {"spec_path": f"{run_hint}/outline.json", "output_name": "deck_r0"}), "סיום סבב"]
    if break_first:
        out += [("save_slides", {"deck_title": outline["title"], "scenario": outline["scenario"],
                                 "slides": [s for s in slides if s["id"] == "graph-result"]}),
                ("validate_outline", {}),
                ("build_deck", {"spec_path": f"{run_hint}/outline.json", "output_name": "deck_r1"}), "סיום סבב"]
    return out
