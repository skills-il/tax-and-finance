# First-year obligations: the detail behind SKILL.md Step 5

Each block below is the full rule the script applies. Sources are in evidence.json.

**Who must file online (31 May, not 30 April).** Under section 131(b2) of the Income Tax Ordinance
an individual with business or salary income files the annual return online, and section 132 then
gives until 31 May. The exemption regulations release him only if his own income from business,
salary and section 2(8) sources is up to 95,820 NIS, his total taxable income is up to 95,820 NIS,
his spouse's such income is up to 95,820 NIS, and the couple's total taxable income is up to
191,640 NIS (the 2026 figures, set from 1 January 2026 by the update notice in Kovetz Takanot
12173 and unchanged from 2025; an update notice sets them each January), or if he and his spouse have reached retirement age (67 for men, 62 to 65 for women by
birth date). The script applies the age exemption too: user and spouse both at retirement age, or
no spouse (`has_spouse: false`): 30 April. User at retirement age and the spouse's age or
retirement status unknown: both dates with the condition. So: estimate the user's income for
the opening year (business profit for the months open plus salary for the whole year). Above the
threshold: required, 31 May. Below it and the spouse's income is known and also below: 30 April.
Below it with the spouse's income unknown: give both dates with the condition. For 2026 the
skill has the year's own figures, so above them is "required". For a later year the figures are
set in that January's notice and are not in the skill, so only income more than 5% above the 2026
figures gets 31 May alone; just above them (within 5%) the pack gives "30 April, or 31 May if you
are required to file online (threshold X, the 2026 figure, updated each January)" and both
calendar rows.
The script asks for the spouse's income only when it can change the answer, and for the spouse's
age only when the user is at retirement age. The Tax Authority usually extends both dates each
year, so check that year's announcement. The pack prints this block, and the
same bookkeeping rules, for each path it shows.

**Micro-business track (עסק זעיר), for patur AND murshe.** A micro-business is not necessarily a
patur: a murshe can also be one. Conditions: turnover up to the patur ceiling, no employees, no
income from the dealer's own employer, not more than 25% of income from a relative or an employer
of the last three tax years (Kol Zchut also lists income not from personal exertion, income from a
transparent entity, inadmissible books and a controlling shareholder in a חברת מעטים). A patur is
registered automatically (section 87C) and may ask to cancel; a new murshe who qualifies applies
online. The track deducts 30% of turnover as expenses instead of actual expenses, so compare
turnover less 30% with turnover less real expenses: above 30% real expenses, the regular track is
better. The script shows this comparison and builds the micro calendar for a patur by default and
for a murshe with `micro_business: true`.

**Mandatory pension deposit.** A self-employed person aged 21 to 60, registered as a VAT dealer for
at least 6 months of the tax year (a business opened by the end of June), deposits by the end of
the tax year: 4.45% of income up to 82,614 NIS and 12.55% of the rest up to 165,228 NIS (2026
figures); nothing is required above that. Someone also salaried deposits only the shortfall below
the payslip deposits. A business opened from July starts the next year. Not depositing, with income
above 77,326.2 NIS (2026): a notice, then a 500 NIS fine if the shortfall is not deposited within
90 days. The calendar has a row on 31 December of the first year the duty applies.

**Employees (`employees: true`).** One short block, not payroll: the user becomes an employer.
Open a withholding (ניכויים) file with income tax; report each employee to Bituach Leumi when the
work starts and transfer the contributions deducted from pay by the 15th of each month; report and
pay the withholding every month, due on the 16th as the base date, on the date in the withholding column of the
published table (2026 and 2027; computed from 2028, marked as such); insure every employee in a
pension plan with deposits by employee and employer. The calendar has a withholding row per month.
Payroll, payslips and contracts: the catalog skills `israeli-payroll-calculator` and
`israeli-employment-contracts`. A business with employees is not a micro-business.

## בעברית

אותם כללים, בנוסח של SKILL_HE.md.

**מי חייב בהגשה מקוונת (31 במאי ולא 30 באפריל).** לפי סעיף 131(ב2) לפקודת מס הכנסה, יחיד שיש לו
הכנסה מעסק או ממשכורת מגיש את הדוח השנתי באופן מקוון, וסעיף 132 נותן לו עד 31 במאי. תקנות
הפטור משחררות אותו רק אם ההכנסה שלו מעסק, ממשכורת וממקורות סעיף 2(8) עד 95,820 ₪, סך ההכנסה
החייבת שלו עד 95,820 ₪, ההכנסה כזו של בן או בת הזוג עד 95,820 ₪, וסך ההכנסה החייבת של שניהם עד
191,640 ₪ (נתוני 2026, שנקבעו מ-1 בינואר 2026 בהודעת העדכון בקובץ התקנות 12173, ללא שינוי
מ-2025; הודעת עדכון קובעת אותם בכל ינואר), או אם
הוא ובן או בת הזוג הגיעו לגיל פרישה (67 לגברים, 62 עד 65 לנשים לפי תאריך הלידה). הסקריפט מפעיל
גם את הפטור הזה: המשתמש ובן או בת הזוג שניהם בגיל פרישה, או שאין בן או בת זוג (`has_spouse: false`):
30 באפריל. המשתמש בגיל פרישה, והגיל של בן או בת הזוג לא ידוע: שני המועדים עם התנאי. לכן: מעריכים את ההכנסה בשנת הפתיחה (רווח העסק בחודשים שהוא
פתוח, ועוד המשכורת של כל השנה). מעל הסף: חייבים, 31 במאי. מתחת לסף, וגם ההכנסה של בן או בת הזוג
ידועה ומתחת: 30 באפריל. מתחת לסף כשההכנסה של בן או בת הזוג לא ידועה: נותנים את שני המועדים עם
התנאי. לשנת 2026 יש בסקיל
את הנתונים של אותה שנה, ולכן מעליהם "חייבים". לשנה מאוחרת יותר הנתונים נקבעים בהודעה של אותו ינואר
ואינם בסקיל, ולכן רק הכנסה שגבוהה ביותר מ-5% מנתוני 2026 מקבלת 31 במאי לבד; קצת מעליהם (עד 5%)
החבילה כותבת "30 באפריל, או 31 במאי אם אתם חייבים בהגשה מקוונת (סף X, נתון 2026, מתעדכן בכל
ינואר)" ושתי שורות ביומן. הסקריפט שואל על ההכנסה של בן או
בת הזוג רק כשהיא יכולה לשנות את התשובה, ועל הגיל שלהם רק כשהמשתמש בגיל פרישה. רשות המסים נוהגת
להאריך את שני המועדים בכל שנה, ולכן בודקים את ההודעה של אותה שנה. החבילה מדפיסה את הבלוק הזה, ואת
כללי הקבלות והחשבוניות, לכל מסלול שהיא מציגה.

**מסלול עסק זעיר, לפטור וגם למורשה.** עסק זעיר הוא לא בהכרח עוסק פטור: גם עוסק מורשה יכול להיות
כזה. התנאים: מחזור עד תקרת עוסק פטור, בלי עובדים, בלי הכנסה מהמעסיק של העוסק, ולא יותר מ-25%
מההכנסות מקרוב משפחה או ממי שהעסיק אותו בשלוש שנות המס האחרונות (כל זכות מונה גם הכנסה שלא
מיגיעה אישית, הכנסה מתאגיד שקוף, פנקסים לא קבילים ובעל שליטה בחברת מעטים). עוסק פטור נרשם אוטומטית
(סעיף 87ג) ויכול לבקש לבטל; עוסק מורשה חדש שעומד בתנאים מגיש בקשה מקוונת. במסלול מנכים 30%
מהמחזור כהוצאות במקום ההוצאות בפועל, ולכן משווים בין המחזור פחות 30% לבין המחזור פחות ההוצאות
האמיתיות: אם ההוצאות האמיתיות מעל 30%, המסלול הרגיל עדיף. הסקריפט מראה את ההשוואה, ובונה את
יומן העסק הזעיר לעוסק פטור כברירת מחדל ולעוסק מורשה עם `micro_business: true`.

**הפקדת חובה לפנסיה.** עצמאי בגילאי 21 עד 60, שרשום כעוסק במע"מ לפחות 6 חודשים בשנת המס (עסק
שנפתח עד סוף יוני), מפקיד עד סוף שנת המס: 4.45% מההכנסה עד 82,614 ₪, ו-12.55% מהיתרה עד 165,228
₪ (נתוני 2026); מעל זה אין חובה. מי שגם שכיר מפקיד רק את ההפרש מתחת להפקדות שבתלוש. עסק שנפתח
מיולי מתחיל בשנה הבאה. מי שלא הפקיד והכנסתו מעל 77,326.2 ₪ (2026): התראה, ואז קנס של 500 ₪ אם
לא השלים תוך 90 יום. ביומן יש שורה ב-31 בדצמבר של השנה הראשונה שבה החובה חלה.

**עובדים (`employees: true`).** בלוק קצר אחד, לא חישוב שכר: המשתמש הופך למעסיק. פותחים תיק ניכויים
במס הכנסה; מדווחים לביטוח לאומי על כל עובד עם תחילת העבודה ומעבירים את דמי הביטוח שנוכו מהשכר עד
ה-15 בכל חודש; מדווחים ומשלמים ניכויים כל חודש, מועד הבסיס ב-16 בחודש, במועד שבעמודת הניכויים בלוח
שפורסם (2026 ו-2027; מ-2028 מחושב ומסומן); מבטחים כל עובד בביטוח פנסיוני, בהפרשות של העובד ושל
המעסיק. ביומן יש שורת ניכויים לכל חודש. חישוב שכר, תלושים וחוזים: הסקילים
`israeli-payroll-calculator` ו-`israeli-employment-contracts` בקטלוג. עסק עם עובדים הוא לא עסק זעיר.
