# דוגמה לכל סוג שקופית

הדוגמאות מראות את המבנה בלבד, ובנושא אחר. אל תעתיקו את התוכן שלהן.

## explain
{"id":"loops-idea","title":"לולאה חוזרת על פעולה","topic":"opening","kind":"explain","lead":"כותבים פעם אחת ומריצים על כל איבר.","bullets":["הלולאה עוברת על הרשימה לפי הסדר.","הגוף מקבל בכל סבב איבר אחד."],"notes":"כאן 20 עד 60 מילים שמסבירות למה זה חשוב ואיך זה מתחבר לשקופית הקודמת.","sources":["lab1"]}

## code
{"kind":"code","code":{"source":"total = 0\nfor n in [1, 2]:\n    total += n\nprint(total)","input":"[1, 2]","expected_output":"3","depends_on":[],"runs_locally":true}}

## result
{"kind":"result","result":{"output":"3","output_kind":"measured","from_slide":"loops-code","limitation":"משפט אחד על מה זה לא עושה.","use_case":"משפט אחד על מתי זה מתאים."}}

## diagram
{"kind":"diagram","diagram":{"nodes":["קלט\nרשימה","עיבוד\nלולאה","פלט\nסכום"],"caption":"הזרימה מימין לשמאל."},"bullets":["נקודה אחת או שתיים."]}

## table
{"kind":"table","table":{"headers":["רמה","מה מקבלים"],"rows":[["ראשונה","הסבר קצר"]]}}

## sources
{"kind":"sources","lead":"כל המקורות נבדקו לפני הבנייה."}
ה-builder ממלא את הרשימה מתוך sources.json. שדה sources עדיין חייב לפחות מזהה אחד.
