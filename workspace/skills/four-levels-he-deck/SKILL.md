---
name: four-levels-he-deck
description: Create a technical Hebrew presentation (20-24 slides) explaining the four LangChain abstraction levels, with code, sources and validation. Use whenever a full teaching deck about the abstraction levels is requested from a brief.
---
# מצגת ארבע רמות

## מתי להשתמש
כאשר נדרשת מצגת לימודית מלאה על ארבע רמות ההפשטה, על בסיס brief. לא מתאים לשקופית בודדת או למצגת בנושא אחר.

## תהליך
1. קראו את `/brief.json`, `/sources.json` ואת `/sources_text/facts.md`. אלה המקורות היחידים לטענות טכניות.
2. קראו את `/skills/four-levels-he-deck/references/slide-recipes.md` לדוגמת שקופית מכל סוג.
3. כתבו את ה-outline בחלקים עם `save_slides`, 3-6 שקופיות בכל קריאה, לפי הסדר במבנה שלמטה. אם חזרו `problems`, שלחו שוב רק את השקופיות הבעייתיות עם אותו `id`.
4. כשכל השקופיות נשמרו, הפעילו `validate_outline`. תקנו כל שגיאה ובדקו שוב. בשקופית `result` עם `measured`, העתיקו את הפלט מתוך `measured_outputs`.
5. הפעילו `build_deck` עם `spec_path` שהתקבל ועם `output_name` שהמשימה נתנה.
6. סיימו רק אחרי ש-`build_deck` החזיר `status: ok`. אם לא, דווחו מה נכשל. אל תכתבו שהמצגת מוכנה כשיש שגיאות.

## מבנה (22 שקופיות)
| topic | שקופיות | kind לפי הסדר |
|---|---|---|
| opening | 3 | title, explain (הכותרת כוללת "מטרות"), diagram (ארכיטקטורה) |
| building_blocks | 3 | explain, code, result |
| orchestration | 3 | explain, code, result |
| agent | 3 | explain, code, result |
| harness | 3 | explain, code, result |
| comparison | 2 | table, explain |
| process | 3 | explain (Skill), diagram (תהליך), explain (בדיקות) |
| closing | 2 | explain (סיכום), sources |

- אותו תרחיש, אותם נתונים ואותם שמות בכל הרמות: `COURSE_DATA`, `course_lookup`, `AI101`.
- בכל רמה: מה נחסך לעומת הרמה הקודמת ומה עדיין באחריות המפתח. רמה גבוהה אינה הבטחה לאיכות ואינה חובה.
- משפט `lead` אומר את המסר, לא את הנושא.

## קוד ופלט
- `runs_locally: true` רק לקוד שרץ בלי מודל, בלי רשת ובלי קבצים. רמות 1 ו-2 צריכות דוגמה כזו שמדפיסה פלט.
- פלט `measured` הוא מה שנמדד בהרצה. כל פלט של מודל הוא `illustrative`.
- `depends_on` מפנה לשקופית קוד קודמת. אל תחזרו על הגדרות שכבר הופיעו.

## כללי תצוגה
- עברית מימין לשמאל; Python משמאל לימין. ה-builder מטפל בכיוון, בצבעים ובגופנים (Arial לעברית, Courier New לקוד). אל תוסיפו תווי כיווניות.
- כותרת עד 62 תווים, lead עד 120, עד 4 נקודות של 115 תווים (בתרשים עד 2).
- קוד עד 15 שורות ו-62 תווים בשורה. פלט עד 7 שורות. תא בטבלה עד 62 תווים.
- טקסט ארוך מדי: קצרו או פצלו. אין אפשרות להקטין גופן.
- הערות מרצה: 20-60 מילים שמסבירות את הקוד, את המגבלה או את הקשר לשלב הקודם.

## כשל ותיקון
- לאחר הבנייה הראשונה יש לכל היותר שני סבבי תיקון, והתוכנית שמפעילה אתכם מנהלת אותם.
- בסבב תיקון תקבלו דוח שגיאות. שנו רק את השקופיות שבדוח ובנו מחדש עם שם הפלט החדש.
