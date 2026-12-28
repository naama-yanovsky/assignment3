"""בניית מצגת אחת מ-outline מאומת.

ההפרדה בין add_slide(prs, slide) לבין build_deck_file(outline) היא לב ההרחבה
לעומת slide_kit.py של Lab 4: שם כל קריאה יצרה Presentation חדש ודרסה את הקובץ.
כאן נוצר Presentation אחד, כל השקופיות נוספות אליו, והשמירה מתבצעת פעם אחת.

עזרי תיבת הטקסט מבוססים על slide_kit.py מתוך ed-donner/agents (MIT),
commit f940128bf4bd671159a85ff9cdecb18faebbe300, והותאמו לעברית RTL.
"""
from __future__ import annotations

import re
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from .spec import LEVEL_HE, Outline, Slide

INK = RGBColor(0x12, 0x1A, 0x2B)
MUTED = RGBColor(0x55, 0x5F, 0x73)
PAPER = RGBColor(0xFF, 0xFF, 0xFF)
CODE_BG = RGBColor(0x15, 0x1C, 0x2E)
CODE_INK = RGBColor(0xEE, 0xF2, 0xFA)
SOFT = RGBColor(0xF1, 0xF3, 0xF8)
TOPIC_COLOR = {
    "opening": RGBColor(0x12, 0x1A, 0x2B), "building_blocks": RGBColor(0x0B, 0x6E, 0x99),
    "orchestration": RGBColor(0x8A, 0x3F, 0xA0), "agent": RGBColor(0xB8, 0x4A, 0x0E),
    "harness": RGBColor(0x1E, 0x7A, 0x4C), "comparison": RGBColor(0x3B, 0x4A, 0x8C),
    "process": RGBColor(0x8C, 0x2F, 0x4B), "closing": RGBColor(0x12, 0x1A, 0x2B),
}
FONT, MONO = "Arial", "Courier New"
LRM = "\u200e"
# רצף לועזי בתוך עברית (כמו @tool או f(x)) נעטף ב-LRM כדי שסימנים לא יקפצו לצד השני
_LATIN = re.compile(r"[@/._\-\[({]*[A-Za-z][A-Za-z0-9_@./:=+\-()\[\]{}#*]*")
_BIDI_HE = re.compile(r"[\u0590-\u05FF]")


def bidi(text: str) -> str:
    if not _BIDI_HE.search(text):
        return text

    def wrap(m):
        t = m.group(0)
        tail = ""
        while t and t[-1] in ".:-":           # פיסוק סוף משפט שייך לעברית
            tail, t = t[-1] + tail, t[:-1]
        for a, b in ("()", "[]"):              # סוגר שאין לו פותח בתוך הרצף שייך לעברית
            while t.endswith(b) and t.count(b) > t.count(a):
                t, tail = t[:-1], b + tail
        lead = ""
        while t[:1] in "([" and t.count(t[0]) > t.count({"(": ")", "[": "]"}[t[0]]):
            lead, t = lead + t[0], t[1:]
        return f"{lead}{LRM}{t}{LRM}{tail}"
    return _LATIN.sub(wrap, text)


def _paragraph(p, text, size, color, *, bold=False, rtl=True, mono=False, center=False, space=0):
    run = p.add_run()
    run.text = bidi(text) if rtl else text
    f = run.font
    f.size, f.bold, f.color.rgb, f.name = Pt(size), bold, color, MONO if mono else FONT
    rpr = run._r.get_or_add_rPr()
    rpr.set("lang", "he-IL" if rtl else "en-US")
    cs = rpr.makeelement(qn("a:cs"), {"typeface": MONO if mono else FONT})
    rpr.append(cs)
    ppr = p._p.get_or_add_pPr()
    ppr.set("algn", "ctr" if center else ("r" if rtl else "l"))
    ppr.set("rtl", "1" if rtl else "0")
    if space:
        p.space_after = Pt(space)


def _box(slide, name, x, y, w, h, fill=None, shape=MSO_SHAPE.RECTANGLE, anchor=MSO_ANCHOR.TOP, pad=0.0):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.name = name
    style = s._element.find(qn("p:style"))     # בלי צל וצבעים שמגיעים מערכת הנושא
    if style is not None:
        s._element.remove(style)
    s.line.fill.background()
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    tf = s.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = Inches(pad)
    tf.margin_top = tf.margin_bottom = Inches(pad * 0.7)
    return s


def _text(slide, name, x, y, w, h, lines, size, color, **kw):
    fill, pad, anchor = kw.pop("fill", None), kw.pop("pad", 0.0), kw.pop("anchor", MSO_ANCHOR.TOP)
    s = _box(slide, name, x, y, w, h, fill, anchor=anchor, pad=pad)
    lines = [lines] if isinstance(lines, str) else lines
    for i, line in enumerate(lines):
        p = s.text_frame.paragraphs[0] if i == 0 else s.text_frame.add_paragraph()
        _paragraph(p, line, size, color, **kw)
    return s


def _labelled(slide, name, label, text, x, y, w, h, color, *, ltr=False):
    """תווית קטנה ומתחתיה ערך, על רקע בהיר."""
    s = _box(slide, name, x, y, w, h, SOFT, pad=0.16)
    _paragraph(s.text_frame.paragraphs[0], label, 16, color, bold=True, space=3)
    for line in text.split("\n"):
        # קלט או פלט שכולם לועזית מוצגים משמאל לימין
        rtl = bool(_BIDI_HE.search(line)) or not ltr
        _paragraph(s.text_frame.add_paragraph(), line, 16, INK, rtl=rtl, mono=ltr and not rtl)


def _frame(slide, spec: Slide, number: int, total: int):
    color = TOPIC_COLOR[spec.topic]
    _box(slide, "band", 0, 0, 13.333, 0.16, color)
    _text(slide, "label-topic", 7.33, 0.36, 5.4, 0.36, LEVEL_HE[spec.topic], 14, color, bold=True)
    _text(slide, "title", 0.6, 0.72, 12.13, 0.72, spec.title, 30, INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _text(slide, "lead", 0.6, 1.46, 12.13, 0.7, spec.lead, 19, MUTED)
    src = " · ".join(spec.sources)
    _text(slide, "label-sources", 0.6, 7.02, 9.5, 0.32, f"Sources: {src}", 12, MUTED, rtl=False)
    _text(slide, "label-number", 11.73, 7.02, 1.0, 0.32, f"{number} / {total}", 12, MUTED, rtl=False)


def _bullets(slide, bullets, y, h, size=20):
    """כל נקודה בשורה משלה, כך שהשקופית מתמלאת באותו קצב גם עם שתי נקודות."""
    gap = 0.12
    row = min((h - gap * (len(bullets) - 1)) / max(len(bullets), 1), 1.05)
    for i, b in enumerate(bullets):
        _text(slide, f"body-bullet{i}", 0.6, y + i * (row + gap), 12.13, row, b, size, INK,
              fill=SOFT, anchor=MSO_ANCHOR.MIDDLE, pad=0.25)


def _title_slide(slide, spec, number, total):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = INK
    _text(slide, "title", 0.9, 1.9, 11.53, 1.3, spec.title, 44, PAPER, bold=True, anchor=MSO_ANCHOR.BOTTOM)
    _text(slide, "lead", 0.9, 3.35, 11.53, 0.9, spec.lead, 22, RGBColor(0xC9, 0xD2, 0xE3))
    names = [LEVEL_HE[t].split("· ")[1] for t in ("building_blocks", "orchestration", "agent", "harness")]
    for i, (n, t) in enumerate(zip(names, ("building_blocks", "orchestration", "agent", "harness"))):
        _text(slide, f"body-level{i}", 9.55 - i * 2.9, 4.9, 2.75, 0.85, n, 18, PAPER, bold=True,
              fill=TOPIC_COLOR[t], anchor=MSO_ANCHOR.MIDDLE, center=True, pad=0.08)
    _text(slide, "label-sources", 0.9, 6.95, 9.5, 0.32, "Sources: " + " · ".join(spec.sources), 12,
          RGBColor(0xC9, 0xD2, 0xE3), rtl=False)


def add_slide(prs, spec: Slide, number: int, total: int, sources: dict[str, dict]) -> None:
    """מוסיף שקופית אחת למצגת קיימת. אינו יוצר Presentation ואינו שומר."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    color = TOPIC_COLOR[spec.topic]
    if spec.kind == "title":
        _title_slide(slide, spec, number, total)
    else:
        _frame(slide, spec, number, total)
    top = 2.3
    if spec.kind == "explain":
        _bullets(slide, spec.bullets, top, 4.56, 22)
    elif spec.kind == "code":
        c = spec.code
        s = _box(slide, "body-code", 0.6, top, 7.75, 4.55, CODE_BG, pad=0.2)
        for i, line in enumerate(c.source.rstrip().split("\n")):
            p = s.text_frame.paragraphs[0] if i == 0 else s.text_frame.add_paragraph()
            _paragraph(p, line or " ", 14, CODE_INK, rtl=False, mono=True)
        _labelled(slide, "body-input", "קלט", c.input, 8.55, top, 4.18, 1.3, color, ltr=True)
        _labelled(slide, "body-expected", "תוצאה צפויה", c.expected_output, 8.55, top + 1.42, 4.18, 1.3, color, ltr=True)
        how = "רצה מקומית, בלי מודל" if c.runs_locally else "דורשת מודל ומפתח API"
        dep = ("ממשיכה את: " + ", ".join(c.depends_on)) if c.depends_on else "עומדת בפני עצמה"
        _labelled(slide, "body-how", "איך מריצים", f"{how}\n{dep}", 8.55, top + 2.84, 4.18, 1.3, color)
    elif spec.kind == "result":
        r = spec.result
        tag = "פלט שנמדד בהרצה מקומית" if r.output_kind == "measured" else "פלט להמחשה; ניסוח המודל משתנה בין הרצות"
        _text(slide, "label-kind", 0.6, top, 12.13, 0.36, tag, 14, color, bold=True)
        s = _box(slide, "body-code-output", 0.6, top + 0.42, 12.13, 2.15, CODE_BG, pad=0.2)
        for i, line in enumerate(r.output.rstrip().split("\n")):
            p = s.text_frame.paragraphs[0] if i == 0 else s.text_frame.add_paragraph()
            _paragraph(p, line or " ", 16, CODE_INK, rtl=False, mono=True)
        _labelled(slide, "body-limit", "מגבלה", r.limitation, 6.77, top + 2.77, 5.96, 1.75, color)
        _labelled(slide, "body-use", "מתי זה מתאים", r.use_case, 0.6, top + 2.77, 5.96, 1.75, color)
    elif spec.kind == "table":
        t = spec.table
        rows, cols = len(t.rows) + 1, len(t.headers)
        gf = slide.shapes.add_table(rows, cols, Inches(0.6), Inches(top), Inches(12.13), Inches(0.72 * rows))
        gf.name = "body-table"
        tbl = gf.table
        first = Emu(int(Inches(12.13) * 0.17))
        for j, col in enumerate(tbl.columns):
            # הסדר הפיזי הפוך: העמודה הראשונה בצד ימין בכל תוכנה, בלי להסתמך על tblPr/rtl
            col.width = first if j == cols - 1 else Emu(int((Inches(12.13) - first) / (cols - 1)))
        for i, row in enumerate([t.headers, *t.rows]):
            for j, value in enumerate(row):
                cell = tbl.cell(i, cols - 1 - j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = color if i == 0 else (SOFT if i % 2 else PAPER)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                _paragraph(cell.text_frame.paragraphs[0], value, 16, PAPER if i == 0 else INK,
                           bold=i == 0 or j == 0)
    elif spec.kind == "diagram":
        n = len(spec.diagram.nodes)
        gap = 0.5
        w = (12.13 - gap * (n - 1)) / n
        for i, node in enumerate(spec.diagram.nodes):
            x = 12.73 - w - i * (w + gap)      # מתחילים מימין
            head, *rest = node.split("\n")
            s = _box(slide, f"body-node{i}", x, top + 0.2, w, 1.9, color, MSO_SHAPE.ROUNDED_RECTANGLE,
                     MSO_ANCHOR.MIDDLE, pad=0.1)
            s.adjustments[0] = 0.08
            _paragraph(s.text_frame.paragraphs[0], head, 18, PAPER, bold=True, center=True, space=4)
            for line in rest:
                _paragraph(s.text_frame.add_paragraph(), line, 16, PAPER, center=True)
            if i < n - 1:
                _box(slide, f"arrow{i}", x - gap + 0.08, top + 1.0, gap - 0.16, 0.3, MUTED, MSO_SHAPE.LEFT_ARROW)
        _text(slide, "body-caption", 0.6, top + 2.25, 12.13, 0.5, spec.diagram.caption, 17, MUTED)
        _bullets(slide, spec.bullets, top + 2.9, 1.66, 18)
    elif spec.kind == "sources":
        s = _box(slide, "body-sources", 0.6, top - 0.1, 12.13, 4.75)
        for i, src in enumerate(sources.values()):
            p = s.text_frame.paragraphs[0] if i == 0 else s.text_frame.add_paragraph()
            _paragraph(p, f"{src['id']}  |  {src['title']}", 16, INK, rtl=False, space=2)
            run = p.runs[0]
            run.hyperlink.address = src["url"]
    slide.notes_slide.notes_text_frame.text = (
        spec.notes.strip() + "\n\nמקורות:\n"
        + "\n".join(f"{i}: {sources[i]['url']}" for i in spec.sources if i in sources))


def build_deck_file(outline: Outline, sources: list[dict], target: Path) -> Path:
    prs = Presentation()                                   # Presentation אחד לכל המצגת
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.title = outline.title
    prs.core_properties.language = "he-IL"
    index = {s["id"]: s for s in sources}
    for i, s in enumerate(outline.slides, 1):
        add_slide(prs, s, i, len(outline.slides), index)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"{target.name} כבר קיים; כל גרסה מקבלת שם משלה")
    prs.save(str(target))                                  # שמירה אחת בסוף
    return target
