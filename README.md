# מטלה 3: מצגת לימודית באמצעות Deep Agent ו־Skill

המערכת מקבלת brief קצר, וסוכן Deep Agent כותב ממנו outline לפי Skill, מפעיל את `build_deck`, ומתקן לפי דוח בדיקות. התוצר: מצגת עברית של 20–24 שקופיות על ארבע רמות ההפשטה.

## התקנה

Python 3.12 או 3.13, מתוך התיקייה `assignment3`:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Mac / Linux
pip install -r requirements.txt
```

ל־PDF נדרש LibreOffice, או PowerPoint ב־Windows. בלי אחד מהם הסטטוס יהיה `ok_without_pdf`, ומייצאים ידנית מ־PowerPoint.

## משתני סביבה

מעתיקים את `.env.example` לקובץ `.env`:

| משתנה | תפקיד |
|---|---|
| `MODEL_PROVIDER` | `openai` (ברירת מחדל), `anthropic` או `google_genai` |
| `MODEL_NAME` | שם מודל שזמין בחשבון שלך ותומך בקריאות כלים |
| `OPENAI_API_KEY` | המפתח של הספק שנבחר |

## שתי דרכי הרצה

**1. בנייה ובדיקה מה־spec, בלי מודל ובלי מפתח** (מספיק כדי לבדוק את ההגשה):

```bash
python build_local.py --spec submission/outline.json
python -m pytest -q
python failure_demos.py
```

**2. תהליך הסוכן המלא, קריאות מודל בתשלום:**

```bash
python run_agent.py --publish
```

`--publish` מעתיק ל־`submission/` רק ריצה אמיתית שהצליחה ושבה הסוכן קרא את ה־Skill. אותו רצף מופיע ב־`assignment_03.ipynb`. כברירת מחדל המחברת מציגה את הריצה השמורה, בלי תשלום. להרצת הסוכן מתוכה משנים ל־`RUN_AGENT = True`.

## מבנה

| קובץ | תפקיד |
|---|---|
| `workspace/brief.json`, `sources.json`, `sources_text/` | הקלט של הסוכן |
| `workspace/skills/four-levels-he-deck/` | ה־Skill ודוגמאות מבנה |
| `deckgen/spec.py` | סכימת ה־outline |
| `deckgen/checks.py` | בדיקות הקבלה והספים |
| `deckgen/builder.py` | `add_slide` ו־`build_deck_file`: מצגת אחת, שמירה אחת |
| `deckgen/tools.py` | הכלים של הסוכן ואכיפת התיקייה |
| `deckgen/pipeline.py` | הסוכן, גבולות הלולאה, הדוחות וה־trace |
| `reference/` | outline שהוכן מראש לבדיקת ה־builder בלבד. אינו התוצר ואינו גלוי לסוכן |
| `submission/` | PPTX, PDF, outline, trace ודוחות של ריצת הסוכן |
| `evidence/failure_demos.json` | שלושת הכשלים היזומים |

## גבולות הריצה

45 קריאות מודל בסבב, שני סבבי תיקון אחרי הבנייה הראשונה, ולא מתחילים סבב חדש אחרי 25 דקות. בסיום המגבלה מוחזר סטטוס מפורש עם הליקויים שנותרו. אין evaluator, ולכן `evaluator_model_calls` הוא 0.

## מגבלות ידועות

- בדיקת הגבולות אינה מוכיחה שאין חיתוך טקסט, ולכן עוברים בעין על כל השקופיות.
- הגופן Consolas מגיע עם Windows. במחשב אחר התצוגה תחליף אותו בגופן מונוספייס זמין.
- דוגמאות הקוד המקומיות רצות עם רשימת היתרים מצומצמת. זו הגנה בסיסית ולא sandbox מלא.
- הבדיקות אינן שופטות את איכות ההסבר.
- אותו brief יכול להפיק ניסוח שונה בכל ריצה. ה־outline השמור מאפשר לשחזר את המצגת שהוגשה.

## ייחוס

ההרחבה מבוססת על Lab 4 במאגר [ed-donner/agents](https://github.com/ed-donner/agents/tree/f940128bf4bd671159a85ff9cdecb18faebbe300/4_langchain_langgraph), ברישיון MIT, Copyright (c) 2025 Ed Donner. עזרי תיבות הטקסט הותאמו מ־`slide_kit.py`. הסכימה, הבדיקות, ה־Skill, התמיכה ב־RTL והתהליך הם הרחבות שנוספו במטלה הזאת.
