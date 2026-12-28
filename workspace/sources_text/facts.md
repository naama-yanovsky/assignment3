# עובדות שנאספו מראש מהמקורות (סיכום במילים שלנו)

כל עובדה מסומנת במזהה המקור מתוך sources.json. אין להוסיף טענות טכניות שאינן כאן או במקורות.

## רמה 1 - אבני בניין
- `ChatOpenAI(...).invoke(messages)` מקבל רשימת הודעות ומחזיר `AIMessage`, לא מחרוזת. [lab1]
- `@tool` הופך פונקציה לכלי: השם משם הפונקציה, התיאור מה-docstring, וסכימת הקלט מה-type hints. [doc-tools]
- `llm.bind_tools([...])` מפרסם למודל את הכלים. המודל מחזיר בקשה ב-`tool_calls` עם name, args ו-id; הפונקציה עדיין לא רצה. [lab1]
- הקוד שלנו מפעיל את הכלי ומחזיר `ToolMessage` עם אותו `tool_call_id`. [lab1]
- אין זיכרון בין קריאות. [lab1]

## רמה 2 - תזמור
- State הוא חוזה הנתונים. צומת הוא פונקציה שמקבלת state ומחזירה עדכון חלקי. [doc-graph]
- ברירת המחדל לעדכון שדה היא דריסה; reducer מגדיר שילוב אחר, למשל `add_messages`. [doc-graph]
- קשת רגילה קבועה; קשת מותנית בוחרת צומת לפי state. חובה `compile()` לפני `invoke`. [doc-graph]
- `ToolNode` ו-`tools_condition` בונים לולאת מודל וכלים. [lab2]

## רמה 3 - סוכן
- `create_agent(model, tools, system_prompt, ...)` מחזיר גרף מוכן שמריץ לולאת מודל וכלים. [doc-agents]
- זיכרון שיחה: `checkpointer` יחד עם `thread_id`. [lab3]
- Middleware מתערב בלולאה, למשל הגבלת קריאות או אישור אנושי. [doc-agents]
- בלי מגבלה מפורשת התקרה היא recursion limit גבוה מאוד, ולכן מגדירים `ModelCallLimitMiddleware` או `recursion_limit`. [doc-agents]

## רמה 4 - מסגרת עבודה לסוכן
- `create_deep_agent` מוסיף תכנון, קבצים, Skills והאצלה לסוכני משנה. [lab4]
- `FilesystemBackend(root_dir=..., virtual_mode=True)` ממפה נתיבים וירטואליים לתיקייה וחוסם יציאה ממנה. [doc-backends]
- הכלים המותאמים שלנו אינם עוברים דרך ה-backend, ולכן הם חייבים לבדוק נתיבים בעצמם. [lab4]
- Skill הוא תיקייה עם SKILL.md. בהתחלה נטענים רק name ו-description; ההוראות המלאות נקראות כשצריך. [doc-skills]
- סוכן משנה מותאם אינו יורש Skills; צריך להגדיר לו `skills` בעצמו. [doc-skills]

## ההרחבה של המטלה
- `build_slide` המקורי יוצר Presentation חדש ושומר בכל קריאה, ולכן קריאה חוזרת דורסת. [slide-kit]
- ה-Skill המקורי מורה על שקופית אחת בלבד. [fleet-skill]
