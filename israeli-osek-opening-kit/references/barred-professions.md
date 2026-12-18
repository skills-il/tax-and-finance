# Occupations that must register as osek murshe (regulation 13)

Source: תקנות מס ערך מוסף (רישום), תשל"ו-1976, regulation 13, as published on Hebrew Wikisource
(https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף_%28רישום%29). The Tax Authority's online patur
service is only for businesses not on this list (filing it declares that), and its new-dealer guide gives "רופא, אדריכל, טכנאי,
טוען רבני ומנהל חשבונות" as examples. A business on the list registers as osek murshe whatever its
turnover.

## The list (verbatim Hebrew, English gloss)

| Group | Hebrew text (regulation 13) | English gloss |
|-------|-----------------------------|---------------|
| (1) Liberal professions | אגרונום, אדריכל, הנדסאי, חוקר פרטי, טוען רבני, טכנאי, טכנאי שיניים, יועץ לארגון, יועץ לניהול, יועץ מדעי, יועץ מס, כלכלן, מהנדס, מודד, מנהל חשבונות, מתורגמן, סוכן ביטוח, עורך דין, רואה חשבון או שמאי, בעל מעבדה כימית או רפואית | agronomist, architect, practical engineer, private investigator, rabbinical pleader, technician, dental technician, organisation consultant, management consultant, scientific consultant, tax consultant, economist, engineer, surveyor, bookkeeper, interpreter, insurance agent, lawyer, accountant or appraiser, owner of a chemical or medical lab |
| (1) continued | וכן עוסקים שעיסוקם מתן שירותים מהסוגים המפורטים בתקנה 6א ... ולגבי אותם שירותים בלבד | also dealers whose business is giving the services listed in regulation 6A(a)(1), for those services only (see the regulation 6A section below: the skill sends every such activity to the VAT office before patur) |
| (2) Medicine | רופא, לרבות פסיכולוג, פיזיותרפיסט, רופא וטרינר, רופא שיניים או מרפא שיניים | doctor, including psychologist, physiotherapist, veterinarian, dentist or dental practitioner |
| (3) Driving schools | בעל בית ספר לנהיגה | owner of a licensed driving school |
| (4) Schools and group instruction | בעל בית ספר לרבות גן ילדים ... שאיננו מלכ"ר וכן בית ספר שבו ניתנת הדרכה מקצועית, עיונית או מעשית, לרבות הדרכה לאמנויות ולספורט, לקבוצות שבכל אחת מהן לא פחות מחמישה תלמידים, להוציא הדרכה מקרית של לא יותר משלושים ימי הדרכה ... באותה שנת מס | owner of a school, including a kindergarten, that is not a non-profit; also a school giving vocational, theoretical or practical instruction, including arts and sport, to groups of at least five students each, except incidental instruction of up to thirty days of instruction in the tax year |
| (5) Real estate | סוחר מקרקעין או מתווך מקרקעין | real-estate dealer or broker |
| (6) Vehicles | סוחר רכב ומתווך רכב | vehicle dealer and vehicle broker |
| (7)-(8) Entities | חברה ... אגודה שיתופית | a company or a cooperative society |

## How to apply it

1. Ask what the user will actually do, not their job title. A coach who runs weekly group classes of
   six people sits in group (4). Coaching, training and instruction one-to-one is still a regulation
   6A service (see below), so only the VAT office can say patur.
2. One listed activity is enough: if the business has several activities and one of them is on the
   list, the whole business registers as murshe (Kol Zchut, עוסק פטור page).
3. "Engineer" (מהנדס) and "technician" (טכנאי) are on
   it, so a freelancer who works as an engineer or technician should confirm with the VAT office
   before registering as patur. So should anyone whose work is one of the regulation 6A services
   (teaching, tutoring, lecturing, instruction, training, translating, writing, copywriting,
   editing, performing, exams, typing, mediation).
4. Show this whole list (groups (1) to (8)) and ask "is your occupation, or any one of your
   activities, on it?". Record yes as `reg13_profession: true`, no as `false`, unsure as null.
   Ask group (4) again as its own question ("a school or classes giving instruction to groups of
   at least five students, beyond incidental instruction of up to thirty days a year?"), recorded
   as `group_classes_5plus`. A yes to either makes murshe mandatory. No or unsure, with turnover
   under the ceiling, gives "PATUR POSSIBLE, CONFIRM FIRST": the user asks the regional VAT office
   BEFORE filing anything (in person, through its contact details on gov.il, or through a
   representative linked to Sha'am), describing the activity in their own words, and files the
   online patur request only after the office confirms, because filing it declares that the
   business is not on this list. With "unsure" or a warning line, do not file until the office
   answers. The pack lays out both paths, "If the VAT office confirms patur" and "If not, or if you
   choose murshe". Neither the skill nor the script ever decides that an activity is NOT on the
   list.
5. The script also runs a keyword check on the occupation text (Hebrew and English, folding final
   letters so כלכלן matches כלכלנית, gershayim and hyphens). A hit only adds a warning line to the
   "patur possible" result ("your description looks like a listed activity: expect murshe"); it
   never changes the result, and a miss proves nothing.

## Regulation 6A services: two readings

Regulation 13(1) ends with "וכן עוסקים שעיסוקם מתן שירותים מהסוגים המפורטים בתקנה 6א ... ולגבי אותם
שירותים בלבד". Regulation 6A(a)(1) lists the services (Hebrew Wikisource, verbatim):

מופע אמנותי, לרבות הנחיה במופע; בניית תפאורה או הכנתה; הכנת מבחנים, בדיקתם וכן ניהול מבחנים או
פיקוח עליהם; הרצאה, הוראה, הדרכה, תרגול או השתתפות במופע שאינו מופע אמנותי; כתבנות או קצרנות;
תרגום בכתב או בעל פה; כתיבה או עריכה; פישור, ... או חברות בועדות שהוקמו על פי דין.

Regulation 6A(a) itself is about the recipient: a dealer, non-profit or financial institution that
receives one of these services from someone whose main income is salary, pension or allowance pays
the VAT, unless the provider gave a tax invoice.

Two readings exist and this skill does not choose between them:

- The regulation 13(1) text covers any dealer whose business is giving these services, for those
  services, with no mention of salary.
- Kol Zchut (עוסק פטור page, secondary) presents the list as a rule for people whose MAIN income is a
  salary, pension or allowance, who then need not register at all, the VAT falling on the business
  client.

So every 6A-type activity (teaching, tutoring, lecturing, coaching, training, instructing,
translating, interpreting, writing, copywriting, editing, performing or hosting, stage sets, exams,
typing or stenography, mediation, statutory committees) is something to confirm with the VAT office
before registering as patur. The script never answers patur for any activity: it says murshe is
mandatory, or "patur possible, confirm first" with both paths. A 6A-type description adds a warning
line ("expect murshe") to that result. When the user's main income is a salary and the clients are
businesses, the pack also prints Kol Zchut's reading as a note, without deciding it.

## Source tension, recorded

Kol Zchut's list of barred professions omits "סוכן ביטוח" from group (1) and lists it only among the
salaried-provider services. The Wikisource text of regulation 13(1) includes it. The skill follows
the regulation text and tells an insurance agent to confirm with the VAT office.

Kol Zchut also reads the 6A services as a salaried-provider rule, where the regulation 13(1) text
does not mention salary (see the section above). The skill does not resolve this: for every
6A-type activity it sends the user to the VAT office before patur.
