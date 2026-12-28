"""כל הנתיבים, ובדיקת containment אחת שכולם משתמשים בה."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "workspace"
SKILL_VIRTUAL = "/skills/four-levels-he-deck/SKILL.md"
SKILL_FILE = WORKSPACE / "skills" / "four-levels-he-deck" / "SKILL.md"

_SAFE_NAME = re.compile(r"^[A-Za-z0-9_\-]{1,60}(\.pptx)?$")


class PathRejected(ValueError):
    """הנתיב המבוקש יוצא מתיקיית העבודה או אינו חוקי."""


def resolve_inside(user_path: str, base: Path = WORKSPACE) -> Path:
    """ממיר נתיב וירטואלי ('/outline.json') לנתיב אמיתי, ודוחה כל יציאה מ-base.

    הבדיקה נעשית אחרי resolve(), ולכן תופסת גם '..' וגם symlink.
    """
    raw = str(user_path).replace("\\", "/").strip()
    if not raw or "\x00" in raw:
        raise PathRejected("נתיב ריק או לא חוקי")
    if re.match(r"^[A-Za-z]:", raw) or raw.startswith("//"):
        raise PathRejected(f"נתיב מוחלט אינו מותר: {user_path}")
    base = base.resolve()
    target = (base / raw.lstrip("/")).resolve()
    if not target.is_relative_to(base):
        raise PathRejected(f"הנתיב יוצא מתיקיית העבודה: {user_path}")
    return target


def safe_output_name(name: str) -> str:
    """output_name הוא שם קובץ בלבד: בלי תיקיות, בלי '..', בלי נתיב מוחלט."""
    if not _SAFE_NAME.match(str(name)):
        raise PathRejected(f"output_name חייב להיות שם קובץ פשוט באנגלית: {name!r}")
    return name if name.endswith(".pptx") else f"{name}.pptx"
