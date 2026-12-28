"""סכימת ה-outline (החוזה בין הסוכן לבין ה-builder)."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

LEVELS = ("building_blocks", "orchestration", "agent", "harness")
LEVEL_HE = {
    "opening": "פתיחה",
    "building_blocks": "רמה 1 · אבני בניין",
    "orchestration": "רמה 2 · תזמור",
    "agent": "רמה 3 · סוכן",
    "harness": "רמה 4 · מסגרת עבודה לסוכן",
    "comparison": "השוואה ובחירה",
    "process": "איך המצגת נוצרה",
    "closing": "סיכום ומקורות",
}
Topic = Literal["opening", "building_blocks", "orchestration", "agent",
                "harness", "comparison", "process", "closing"]
Kind = Literal["title", "explain", "code", "result", "table", "diagram", "sources"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Code(Strict):
    source: str = Field(description="קוד Python, עד 15 שורות, עד 62 תווים בשורה")
    input: str = Field(description="הקלט שהדוגמה מקבלת")
    expected_output: str = Field(description="התוצאה הצפויה")
    depends_on: list[str] = Field(default_factory=list,
                                  description="מזהי שקופיות שהקוד שלהן חייב לרוץ קודם")
    runs_locally: bool = Field(description="True רק אם הקוד רץ בלי מודל ובלי רשת")


class Result(Strict):
    output: str = Field(description="הפלט שמוצג בשקופית")
    output_kind: Literal["measured", "illustrative"] = Field(
        description="measured = נמדד בהרצה מקומית; illustrative = המחשה של פלט מודל")
    from_slide: Optional[str] = Field(default=None, description="מזהה שקופית הקוד שיצרה את הפלט")
    limitation: str = Field(description="מגבלה אחת ברורה")
    use_case: str = Field(description="מקרה שימוש מתאים")


class Table(Strict):
    headers: list[str]
    rows: list[list[str]]


class Diagram(Strict):
    nodes: list[str] = Field(description="3-5 תיבות לפי סדר הזרימה. שורה חדשה מפרידה כותרת מהסבר")
    caption: str


class Slide(Strict):
    id: str = Field(pattern=r"^[a-z0-9\-]{2,30}$")
    title: str
    topic: Topic
    kind: Kind
    lead: str = Field(description="משפט אחד שאומר את המסר של השקופית")
    bullets: list[str] = Field(default_factory=list)
    code: Optional[Code] = None
    result: Optional[Result] = None
    table: Optional[Table] = None
    diagram: Optional[Diagram] = None
    notes: str = Field(description="הערות מרצה, 20-60 מילים")
    sources: list[str] = Field(description="מזהים מתוך sources.json")


class Outline(Strict):
    title: str
    scenario: str
    slides: list[Slide]
