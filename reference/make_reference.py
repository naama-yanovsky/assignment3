"""outline ייחוס שהוכן מראש, לבדיקת ה-builder בלבד.

הוא אינו נוצר מה-brief ואינו התוצר להגשה. הסוכן אינו רואה אותו (הוא מחוץ ל-workspace).
"""
import json
from pathlib import Path


def slide(id, topic, kind, title, lead, notes, sources, **kw):
    return dict(id=id, topic=topic, kind=kind, title=title, lead=lead, notes=notes, sources=sources, **kw)


L1_CODE = '''from langchain_core.tools import tool

COURSE_DATA = {
    "AI101": {"name": "AI Engineering",
              "prerequisite": "Python"},
    "DB201": {"name": "Databases", "prerequisite": "SQL"},
}

@tool
def course_lookup(code: str) -> dict:
    """Look up a course in the local catalog."""
    missing = {"error": "Unknown course"}
    return COURSE_DATA.get(code.upper(), missing)

print(course_lookup.invoke({"code": "AI101"}))'''
L2_CODE = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    code: str
    facts: dict

def lookup(state):
    return {"facts": course_lookup.invoke(state["code"])}

builder = StateGraph(State)
builder.add_node("lookup", lookup)
builder.add_edge(START, "lookup")
builder.add_edge("lookup", END)
print(builder.compile().invoke({"code": "AI101"}))'''
L3_CODE = '''from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

agent = create_agent(
    model=llm,
    tools=[course_lookup],
    system_prompt="Answer in Hebrew. Use course_lookup.",
    checkpointer=InMemorySaver(),
)
config = {"configurable": {"thread_id": "student-1"}}
question = "What do I need before AI101?"
result = agent.invoke(
    {"messages": [("user", question)]}, config)
print(result["messages"][-1].content)'''
L4_CODE = '''from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend

backend = FilesystemBackend(
    root_dir=str(workdir), virtual_mode=True)
guide_agent = create_deep_agent(
    model=llm,
    tools=[course_lookup],
    backend=backend,
    skills=["/skills/"],
    system_prompt="Plan first, then write the guide.",
)
task = "Write a study guide for AI101 to /guide.md"
guide_agent.invoke({"messages": [("user", task)]})
print((workdir / "guide.md").is_file())'''

S = [
 slide("cover", "opening", "title", "ארבע רמות הפשטה, עוזר קורס אחד",
  "אותה שאלה על AI101, בכל פעם עם פחות קוד חיבור ועם אחריות שנשארת אצלנו.",
  "פותחים בשאלה אחת שתלווה את כל המצגת: מה צריך לדעת לפני AI101. נענה עליה ארבע פעמים, ובכל פעם נשים לב מה כתבנו בעצמנו, מה קיבלנו מוכן ומה עדיין צריך לבדוק.", ["lab1", "lab4"]),
 slide("goals", "opening", "explain", "מטרות הלימוד", "בסוף תדעו לבחור רמה לפי הצורך, ולא לפי מה שנשמע מתקדם.",
  "המטרות מנוסחות כפעולות שאפשר לבדוק. בסיום אפשר לבקש מהכיתה לקחת בעיה קטנה, לבחור רמה ולהסביר מה ייבדק בקוד ולא יישאר להחלטת המודל.", ["lab1", "lab2", "lab3", "lab4"],
  bullets=["להסביר מה המודל מחזיר ומי מפעיל את הכלי בפועל.", "לקרוא גרף קטן: מצב, צמתים, קשתות וניתוב.", "להבין מה create_agent חוסך ואילו גבולות צריך להוסיף לו.", "לזהות מתי משימה באמת צריכה תכנון, קבצים ו־Skills."]),
 slide("architecture", "opening", "diagram", "כל רמה נשענת על הרמה שלפניה", "עולים רמה כשקוד החיבור חוזר על עצמו, לא כי חייבים.",
  "קוראים את התרשים מימין לשמאל. הרמות אינן מתחרות: סוכן הוא גרף, וגרף מפעיל מודל וכלים. לכן אפשר לשלב ביניהן באותו יישום ולרדת רמה כשצריך שליטה מדויקת יותר.", ["doc-graph", "doc-agents", "lab4"],
  diagram=dict(nodes=["אבני בניין\nמודל, הודעות, @tool", "תזמור\nStateGraph", "סוכן\ncreate_agent", "מסגרת עבודה\ncreate_deep_agent"], caption="מימין לשמאל: פחות קוד חיבור, יותר החלטות מוכנות מראש."),
  bullets=["הקטלוג COURSE_DATA והכלי course_lookup זהים בכל ארבע הרמות.", "הרשאות, בדיקות ותקציב נשארים באחריות המפתח בכל רמה."]),
 slide("blocks-idea", "building_blocks", "explain", "המודל מבקש, הקוד שלנו מפעיל", "קריאה למודל מחזירה הודעה; בקשת כלי היא רק בקשה.",
  "זו ההבחנה החשובה ביותר ברמה הראשונה. כשמופיע tool_calls בתשובה עדיין לא קרה כלום. הקוד בודק את השם והארגומנטים, מפעיל את הפונקציה ומחזיר את התוצאה עם אותו מזהה.", ["lab1", "doc-tools"],
  bullets=["ChatOpenAI מקבל רשימת הודעות ומחזיר AIMessage, לא מחרוזת.", "@tool בונה שם, תיאור וסכימת קלט מתוך הפונקציה עצמה.", "bind_tools מפרסם את הכלי; המודל מחזיר tool_calls עם שם, ארגומנטים ומזהה.", "הקוד מפעיל ומחזיר ToolMessage עם אותו tool_call_id."]),
 slide("blocks-code", "building_blocks", "code", "כלי אחד שקורא את הקטלוג", "בודקים את הכלי לבד, לפני שמכניסים מודל לתמונה.",
  "הדוגמה רצה בלי מפתח ובלי רשת. שם הפונקציה, הטיפוס של הפרמטר והתיאור הם מה שהמודל יראה בהמשך. קורס שאינו קיים מחזיר שגיאה מפורשת במקום תשובה מומצאת.", ["lab1", "doc-tools"],
  code=dict(source=L1_CODE, input='{"code": "AI101"}', expected_output="AI Engineering, Python", depends_on=[], runs_locally=True)),
 slide("blocks-result", "building_blocks", "result", "התוצאה מגיעה מהקטלוג, לא מהמודל", "פלט קבוע שאפשר לבדוק ב־assert רגיל.",
  "הפלט הזה נמדד בהרצה מקומית ולכן הוא זהה בכל פעם. זה היתרון של כלי דטרמיניסטי: אם התשובה הסופית שגויה, אפשר לדעת אם הבעיה בנתונים או בניסוח של המודל.", ["lab1"],
  result=dict(output="{'name': 'AI Engineering', 'prerequisite': 'Python'}", output_kind="measured", from_slide="blocks-code", limitation="אין זיכרון ואין לולאה: כל סבב נוסף של כלי דורש קוד שלנו.", use_case="קריאה אחת או שתיים, או כשצריך שליטה מלאה בכל הודעה.")),
 slide("graph-idea", "orchestration", "explain", "גרף הופך את סדר הפעולות לגלוי", "State מחזיק נתונים, צמתים עובדים, קשתות מחליטות מה הבא.",
  "עוברים מקוד רציף למבנה שאפשר לצייר ולבדוק. שימו לב שצומת לא מחזיר את כל המצב אלא רק את מה שהשתנה. מי שלא מגדיר כלל שילוב מקבל דריסה של הערך הקודם.", ["lab2", "doc-graph"],
  bullets=["צומת הוא פונקציה: מקבל state ומחזיר עדכון חלקי.", "קשת רגילה קבועה; קשת מותנית בוחרת מסלול לפי המצב.", "Reducer קובע איך עדכונים משתלבים; בלעדיו ערך חדש דורס.", "StateGraph מחבר הכול, ו־compile מחזיר גרף שאפשר להריץ."]),
 slide("graph-code", "orchestration", "code", "אותו כלי בתוך StateGraph", "הכלי לא השתנה; הוספנו מצב וסדר מפורש.",
  "הקוד ממשיך את השקופית שבה הוגדר course_lookup, ולכן התלות רשומה בצד. גם כאן אין מודל: קודם מוודאים שהגרף מעביר נתונים נכון, ורק אחר כך מוסיפים צומת שקורא למודל.", ["lab2", "doc-graph"],
  code=dict(source=L2_CODE, input='{"code": "AI101"}', expected_output="code ו־facts באותו state", depends_on=["blocks-code"], runs_locally=True)),
 slide("graph-result", "orchestration", "result", "המצב הסופי כולל קלט ועובדות", "רואים מה נכנס, מה נוסף, ומאיזה צומת.",
  "השדה code נשאר מהקלט והשדה facts נוסף על ידי הצומת. אם נרצה לטפל בקורס חסר, נוסיף קשת מותנית לצומת אחר. זו שליטה מדויקת, והמחיר שלה הוא יותר קוד לתחזק.", ["lab2"],
  result=dict(output="{'code': 'AI101', 'facts': {'name': 'AI Engineering', 'prerequisite': 'Python'}}", output_kind="measured", from_slide="graph-code", limitation="צריך לתכנן מראש צמתים, ניתוב ותנאי עצירה, וגם לתחזק אותם.", use_case="תהליך עם שלבים ידועים, ענפים, אישור אנושי או מצב שנשמר.")),
 slide("agent-idea", "agent", "explain", "create_agent נותן לולאה מוכנה", "אותה לולאת מודל וכלים, בלי לחבר צמתים ביד.",
  "ברמה הקודמת היינו מחברים צומת מודל, צומת כלים וקשת מותנית. כאן מקבלים את זה בקריאה אחת. מה שנשאר שלנו: אילו כלים לתת, מה ההנחיה, כמה קריאות מותר ומה נחשב תשובה טובה.", ["lab3", "doc-agents"],
  bullets=["מגדירים מודל, כלים והנחיה; מקבלים גרף מוכן להרצה.", "checkpointer עם thread_id שומר הקשר בתוך אותה שיחה.", "Middleware מתערב בלולאה: הגבלת קריאות, אישור אנושי, ניסיון חוזר.", "בלי מגבלה מפורשת, הלולאה יכולה להימשך הרבה מעבר לרצוי."]),
 slide("agent-code", "agent", "code", "עוזר הקורס כסוכן עם זיכרון", "הכלי והקטלוג זהים; הלולאה והזיכרון מוכנים.",
  "הדוגמה דורשת מודל שהוגדר מראש במשתנה llm ומפתח מקומי. המזהה student-1 מפריד בין שיחות: שאלת המשך באותו מזהה תקבל הקשר, ומזהה חדש יתחיל שיחה נקייה.", ["lab3", "doc-agents"],
  code=dict(source=L3_CODE, input="What do I need before AI101?", expected_output="תשובה בעברית שמבוססת על Python", depends_on=["blocks-code"], runs_locally=False)),
 slide("agent-result", "agent", "result", "תשובה בשפה טבעית, עובדה מהכלי", "הניסוח משתנה בין הרצות; העובדה צריכה להישאר Python.",
  "זה פלט להמחשה, לא מדידה. בבדיקה לא משווים משפט מדויק אלא מוודאים שהופיעה הודעת כלי ושהתשובה תואמת לה. כך מבדילים בין תשובה נכונה לבין ניחוש שנשמע טוב.", ["lab3"],
  result=dict(output="user:  What do I need before AI101?\ntool:  course_lookup(AI101) -> prerequisite: Python\nagent: Before AI101 you need Python.", output_kind="illustrative", from_slide=None, limitation="המודל מחליט מתי לקרוא לכלי, ולכן צריך לבדוק שקרא לו.", use_case="שיחה עם כמה כלים, כשהסדר משתנה לפי השאלה.")),
 slide("deep-idea", "harness", "explain", "Deep Agent מוסיף סביבת עבודה", "לא רק לענות, אלא לתכנן, לכתוב קבצים ולהאציל.",
  "ברמה הרביעית התרחיש גדל: עוזר הקורס כותב מדריך לימוד לקובץ. זה מוצדק כי יש תוצר, חומר ביניים והנחיות ארוכות. לשאלה בודדת על דרישת קדם הרמה הזאת מיותרת.", ["lab4", "doc-skills", "doc-backends"],
  bullets=["תכנון: create_deep_agent מפרק משימה ארוכה ועוקב אחריה.", "קבצים: backend קובע איפה נשמרים חומרי ביניים ותוצרים.", "Skill נטען בשלבים: תחילה שם ותיאור, ההוראות המלאות לפי צורך.", "סוכן משנה מותאם אינו יורש Skills; מגדירים לו אותם במפורש."]),
 slide("deep-code", "harness", "code", "אותו עוזר כותב מדריך לימוד", "course_lookup נשאר; נוספו תיקייה, Skills ותוצר.",
  "המשתנים llm ו־workdir מוגדרים בהכנה. virtual_mode ממפה את הנתיב guide.md לתוך התיקייה. שורת הסיום בודקת שהקובץ קיים בדיסק, כי משפט של הסוכן שהקובץ נשמר אינו ראיה.", ["lab4", "doc-backends"],
  code=dict(source=L4_CODE, input="בקשה למדריך לימוד ל־AI101", expected_output="הקובץ guide.md קיים בתיקיית העבודה", depends_on=["blocks-code"], runs_locally=False)),
 slide("deep-result", "harness", "result", "תוצר בדיסק הוא הראיה", "פותחים את הקובץ ובודקים תוכן, לא רק את הודעת הסיום.",
  "גם זה פלט להמחשה. חשוב לזכור שהכלים שכתבנו בעצמנו אינם מוגבלים על ידי ה־backend, ולכן הם צריכים לבדוק נתיבים בעצמם. כך עשינו בכלי שבנה את המצגת הזאת.", ["lab4", "doc-backends"],
  result=dict(output="write_todos  -> 3 steps\ncourse_lookup -> prerequisite: Python\nwrite_file   -> /guide.md\nTrue", output_kind="illustrative", from_slide=None, limitation="יותר קריאות מודל, יותר זמן ועלות, ועדיין צריך לבדוק את התוצר.", use_case="משימה רב־שלבית עם קבצים, הנחיות ארוכות או מומחי משנה.")),
 slide("compare-table", "comparison", "table", "השוואה: מה מקבלים ומה נשאר לנו", "בכל רמה משהו נחסך, ומשהו עדיין שלנו.",
  "קוראים את הטבלה לפי שורות. העמודה האחרונה היא החשובה: האחריות לא נעלמת כשעולים רמה, היא רק משנה צורה. בכל הרמות אנחנו קובעים הרשאות, בדיקות ותנאי עצירה.", ["lab1", "lab2", "lab3", "lab4"],
  table=dict(headers=["רמה", "API מרכזי", "מה נחסך", "מה נשאר באחריותנו"], rows=[
   ["אבני בניין", "ChatOpenAI, @tool", "פורמט הודעות וסכימת כלי", "הפעלת הכלי, לולאה וזיכרון"],
   ["תזמור", "StateGraph", "ניהול מצב ומעבר בין שלבים", "תכנון הצמתים, הניתוב והעצירה"],
   ["סוכן", "create_agent", "לולאת מודל וכלים", "בחירת כלים, מגבלות ובדיקת תשובה"],
   ["מסגרת עבודה", "create_deep_agent", "תכנון, קבצים, Skills והאצלה", "גבולות גישה, תקציב ובדיקת תוצר"]])),
 slide("choose", "comparison", "explain", "איך בוחרים רמה", "מתחילים ברמה הנמוכה שמספיקה, ועולים כשיש סיבה.",
  "אין כאן סולם שצריך לטפס בו. צוות יכול להריץ גרף ידני בתשלום ורגע אחר כך סוכן מוכן לשאלות כלליות. מחברים לדיון: איזו רמה מתאימה לבדיקת זכאות עם אישור מנהל.", ["doc-graph", "doc-agents", "lab4"],
  bullets=["תשובה אחת או שליפה אחת: אבני בניין.", "סדר קבוע, ענפים או אישור אנושי: StateGraph.", "שיחה פתוחה עם כמה כלים: create_agent.", "תוצר בקבצים והנחיות ארוכות: create_deep_agent."]),
 slide("skill-used", "process", "explain", "ה־Skill שמנחה את בניית המצגת", "ידע מקצועי בקובץ אחד, ייצור טכני בקוד אחר.",
  "ב־Lab 4 ה־Skill הורה על שקופית אחת והכלי יצר מצגת חדשה בכל קריאה. הרחבנו את שניהם. שינוי הכלי בלבד לא היה מספיק, כי הסוכן היה ממשיך לתכנן שקופית אחת.", ["fleet-skill", "slide-kit", "doc-skills"],
  bullets=["SKILL.md מגדיר מבנה, צפיפות, כללי קוד ומקורות.", "הסוכן קורא אותו דרך ה־backend מתוך התיקייה skills.", "הכלי המקורי יצר מצגת בת שקופית אחת ודרס את הקודמת.", "הכלי החדש יוצר מצגת אחת, מוסיף את כל השקופיות ושומר פעם אחת."]),
 slide("pipeline", "process", "diagram", "מ־brief לקובץ שנבדק", "הקוד מנהל את הגבולות; הסוכן כותב את התוכן.",
  "מימין לשמאל: brief קצר נכנס, הסוכן כותב outline בחלקים, הבדיקות מחזירות שגיאות, ורק spec תקין נבנה. אחרי הבנייה יש לכל היותר שני תיקונים, ואז מוחזר סטטוס מפורש גם אם נותרו ליקויים.", ["lab4", "slide-kit"],
  diagram=dict(nodes=["brief\nקהל, מטרות, תרחיש", "outline\nנכתב בידי הסוכן", "בדיקת spec\nכיסוי, קוד, צפיפות", "build_deck\nמצגת אחת, שמירה אחת", "בדיקת קובץ\nפתיחה מחדש ו־PDF"], caption="כשל בבדיקה מחזיר דוח לסוכן, עד שני סבבי תיקון."),
  bullets=["לכל סבב שם קובץ חדש, ונשמר גם ה־spec שממנו נבנה.", "מגבלת קריאות מודל מוגדרת מראש ונרשמת בדוח."]),
 slide("checks", "process", "explain", "מה נבדק בקוד ולא בשיפוט מודל", "קובץ תקין מוכיחים בפתיחה, לא במשפט הצלחה.",
  "הבדיקות קוראות את הקובץ מהדיסק ולא את תשובת הסוכן. בנוסף מדגימים שלושה כשלים יזומים. בדיקת גבולות אינה מגלה כל חיתוך טקסט, ולכן עוברים גם בעין על כל השקופיות אחרי הרינדור.", ["slide-kit", "doc-backends"],
  bullets=["כיסוי: 20 עד 24 שקופיות, ארבע רמות, קוד, קלט, פלט ומגבלה.", "קוד: תחביר תקין, והרצה של כל דוגמה שאינה דורשת מודל.", "קובץ: נפתח מחדש, ומשווים כותרות, הערות ומספר שקופיות.", "פריסה: גבולות, חפיפות, RTL לעברית, LTR לקוד וגודל גופן."]),
 slide("summary", "closing", "explain", "מה לקחת הלאה", "הרמה משתנה; האחריות לבדוק נשארת.",
  "סוגרים את המעגל עם השאלה מהפתיחה. בכל ארבע הרמות התשובה הייתה Python והיא הגיעה מאותו קטלוג. מה שהשתנה הוא כמות הקוד שלנו, גמישות הזרימה והתוצר שאפשר לקבל.", ["lab1", "lab2", "lab3", "lab4"],
  bullets=["בקשת כלי אינה הפעלת כלי.", "גרף נותן שליטה; סוכן נותן גמישות; מסגרת עבודה נותנת תוצרים.", "בוחרים את הרמה הפשוטה ביותר שפותרת את הבעיה.", "בודקים מצב, כלים וקבצים, ולא רק ניסוח."]),
 slide("sources", "closing", "sources", "מקורות", "כל מקור נפתח ונקרא בתאריך הרשום ב־sources.json.",
  "המקורות מחולקים לשלושה סוגים: מחברות הקורס, קוד מקור ברישיון MIT ותיעוד רשמי. בהערות של כל שקופית מופיע הקישור המדויק, כך שאפשר לבדוק כל טענה בלי לחפש.", ["lab1", "lab2", "lab3", "lab4", "slide-kit"]),
]
if __name__ == "__main__":
    out = Path(__file__).with_name("outline.reference.json")
    out.write_text(json.dumps({"title": "ארבע רמות הפשטה, עוזר קורס אחד", "scenario": "עוזר קורס שקורא קטלוג מקומי", "slides": S}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(out, len(S))
