# Domain Coverage Checklist, israeli-osek-opening-kit

Generated: 2026-12-17, revised 2026-12-18, via research on: Tax Authority (gov.il) VAT amounts table, online osek patur
service, Form 821 and Form 5329 service pages, the VAT new-dealer guide, the income tax business-opening
guide, the 2026 reporting-dates notice, the micro-business service pages; VAT (Registration)
Regulations and Income Tax Ordinance on Hebrew Wikisource; Bituach Leumi self-employed pages, rates
page and the 2026 advances circular; Kol Zchut pages on osek patur, osek murshe, VAT periodic reports,
income tax advances, micro-business and BTL for people with several income sources.

## Step A: aggregator sweep

Kol Zchut (עוסק פטור, עוסק מורשה, פתיחת תיק עוסק במס ערך מוסף, פתיחת תיק עוסק במס הכנסה, פתיחת תיק
עוסק עצמאי במוסד לביטוח לאומי, דמי ביטוח לאומי לעצמאי, תשלום מקדמות, עסק זעיר) and the Tax
Authority's two "new business" guides cover the same core: the turnover ceiling, the barred
occupations, three registrations, advances, periodic VAT reports, the annual patur declaration and
bookkeeping. Every topic below appears in at least one primary page.

## Must cover (core)

- [x] Patur turnover ceiling for the start year, source: https://www.gov.il/he/pages/vat-rate-amount-new, why core: above it murshe is mandatory
- [x] Turnover of a new business is the full-year estimate, source: https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף_(רישום), why core: a business opening in autumn must not divide the ceiling by the months left
- [x] Occupations barred from patur (regulation 13), source: https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף_(רישום), why core: overrides the turnover test entirely. A "yes", given against the full list, makes murshe mandatory; "no" or "unsure" gives only "patur possible, confirm first" (ask the VAT office before filing anything); the script's keyword check only adds a warning line and can miss titles
- [x] Regulation 13(4) as its own intake question (`group_classes_5plus`): a school or classes giving instruction to groups of at least five students, beyond incidental instruction of up to thirty days a year; yes makes murshe mandatory, source: https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף_(רישום), why core: group fitness, arts and sports teachers are common patur candidates
- [x] Mixed activities: one barred activity makes the whole business murshe, source: https://www.kolzchut.org.il/he/עוסק_פטור, why core: common with side businesses
- [x] Considerations for choosing murshe anyway (business clients, equipment VAT, export at a zero rate), printed as information, not a verdict, source: https://www.kolzchut.org.il/he/עוסק_פטור, why core: the question is not only "may I be patur"
- [x] Zero-rated export of services whenever ANY client is abroad, with the conditions (main conditions, not exhaustive: foreign resident outside Israel with no business or activity in Israel; not also given to an Israeli resident in Israel, an Israeli-held partnership or an Israeli-resident company (this limb does not reach a service whose payment is part of the customs value of goods); not tied to an asset in Israel; not to serve another foreign resident while in Israel (reg. 12A(c)); if unsure, full VAT and ask the VAT office), source: https://he.wikisource.org/wiki/חוק_מס_ערך_מוסף (section 30) and https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף (regulation 12A), why core: wrong VAT on the first foreign invoice
- [x] Mandatory pension deposit for the self-employed (ages 21 to 60, 6-month rule, 2026 bands, deposit by year end, fine), source: https://www.kolzchut.org.il/he/ביטוח_פנסיוני_לעובד_עצמאי, why core: a first-year obligation with a 31 December deadline
- [x] Mid-year crossing of the ceiling, source: https://www.gov.il/he/pages/vat-rate-amount-new and https://www.kolzchut.org.il/he/עוסק_פטור, why core: no retroactive input-VAT credit
- [x] Registration channel per status: patur (ask the VAT office first, in person, through gov.il contact details or a representative linked to Sha'am; then the online patur request, VAT + income tax + BTL option) vs Form 821 in person or through a representative, source: https://www.gov.il/he/service/request-open-exempt-dealer-via-internet, https://www.gov.il/he/pages/vat-to-the-new-dealer?chapterIndex=4 and https://www.gov.il/he/service/vat-821, why core: the user needs the right door
- [x] Documents per authority and what comes back, source: Form 821, Form 5329 and BTL pages, why core: the checklist artifact
- [x] Income tax notice no later than the opening day, source: https://www.gov.il/he/pages/income-tax-guide-open-business, why core: deadline on day one
- [x] BTL registration at the start of work, Form 6101, one-process option, source: https://www.btl.gov.il/Insurance/National%20Insurance/type_list/Self_Employed/Pages/howtoregister.aspx, why core: third authority, benefits depend on it
- [x] VAT reporting frequency and the bimonthly threshold, source: https://www.gov.il/he/pages/vat-to-the-new-dealer?chapterIndex=9, why core: calendar
- [x] Due dates: 15th rule, weekend shift, 2026 and 2027 published tables, source: https://www.gov.il/he/pages/pa151025-2, why core: calendar
- [x] Income tax advances: booklet, rate from expected turnover, monthly on the 15th, source: https://www.gov.il/he/pages/income-tax-guide-open-business?chapterIndex=3, why core: first-year cash flow
- [x] Annual patur declaration by 31 January, source: https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף_(רישום), why core: calendar
- [x] Micro-business track for patur AND murshe (auto registration for patur, online request for murshe, 30% deemed expenses, the main exclusions (employees, income from one's own employer), tax coordination, shortened report by 31.3), source: https://www.kolzchut.org.il/he/עסק_זעיר, https://he.wikisource.org/wiki/פקודת_מס_הכנסה and https://www.gov.il/he/service/report-and-payment-for-micro-business-owner, why core: changes the advances and the annual filing
- [x] BTL self-employed definition, rates, minimum income, minimum and maximum advance, source: BTL rates page and the 2026 circular, why core: the advance estimate
- [x] BTL for someone also salaried (salary fills the reduced band first), source: https://www.kolzchut.org.il/he/דמי_ביטוח_לאומי_לעצמאי_עם_מקורות_הכנסה_נוספים, why core: the persona is often salaried
- [x] Bookkeeping basics, printed in the pack per status: patur issues receipts only; murshe issues tax invoices, with an allocation number above 5,000 NIS before VAT from 01.06.2026; patur is not exempt from books for income tax; record each receipt at once; keep records seven years, source: income tax guide chapter 2, VAT guide chapters 4, 5 and 14, Kol Zchut עוסק מורשה, why core: first-year obligation
- [x] Annual return date: 31 May for those required to file online (s.131(b2), exemption thresholds 95,820 NIS per person and 191,640 NIS per couple, 2026 figures per Kovetz Takanot 12173, unchanged from 2025), otherwise 30 April; both dates shown with the condition when the spouse's income is unknown, source: https://he.wikisource.org/wiki/תקנות_מס_הכנסה_(פטור_מהגשת_דוח_עצמאי_מקוון), https://www.kolzchut.org.il/he/הגשת_דו%22ח_שנתי_למס_הכנסה, why core: the wrong date is a missed deadline
- [x] Calendar covers the first 12 months of activity in full, including reports and advances due after the 12th month, why core: a mid-month start otherwise loses its last period
- [x] Withholding file when employing workers or renting premises, source: online patur service page, why core: missed registrations
- [x] Regulation 6A(a)(1) services under regulation 13(1): both readings stated; the script never decides patur (only "murshe mandatory" or "patur possible, confirm first" with both paths), and a 6A-type description adds an "expect murshe" warning line, source: https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף and the Kol Zchut patur page, why core: tutors, translators and writers are the commonest patur candidates
- [x] Employer duties when `employees` is true (withholding file, BTL report at start and transfer by the 15th, withholding report and payment per the published tables' withholding column, employee pension), source: pa151025-2, pa131026-1, Kol Zchut employee BTL and employee pension pages, why core: a first employee changes the monthly calendar; payroll itself is out of scope
- [x] Online-filing retirement-age exemption (user and spouse), source: https://he.wikisource.org/wiki/תקנות_מס_הכנסה_(פטור_מהגשת_דוח_עצמאי_מקוון) and the Kol Zchut annual-return page, why core: sets 30 April vs 31 May for older starters
- [ ] Not delivered: online payment of VAT and advances up to the 19th (the pack gives only the report and payment due date)
- [ ] Not delivered: the full list of micro-business exclusions (the pack names the main ones and links the source)
- [x] Patur ceiling band: start year after the last published ceiling, turnover up to 5% above it, gives "patur possible, confirm first" with both paths, not "murshe mandatory", why core: the ceiling is updated each January
- [x] Withholding-at-source and bookkeeping certificate for a new murshe with Israeli business clients; automatic exemption for new patur files since September 2017, source: https://www.kolzchut.org.il/he/ניכוי_מס_הכנסה_במקור_על-ידי_לקוח_של_עסק_עצמאי and https://www.gov.il/he/service/itc-gmishurim, why core: cash flow on the first invoice
- [x] Salary that ends mid-year: BTL estimate counts the salary only while paid; report the change to BTL, source: https://www.kolzchut.org.il/he/דמי_ביטוח_לאומי_לעצמאי_עם_מקורות_הכנסה_נוספים, why core: the persona is often leaving a job
- [x] BTL rates differ under 18 and from retirement age: no 7.7% / 18% estimate, pointer to the BTL calculator, source: https://www.btl.gov.il/Insurance/Rates/Pages/לעצמאים.aspx, why core: wrong advance otherwise

## Should cover (useful)

- [x] Patur may issue receipts only, not tax invoices; no input VAT, source: VAT guide chapter 4
- [x] Allocation numbers for tax invoices above the threshold (murshe), source: VAT guide chapter 14
- [x] Late-filing fine for VAT reports, source: VAT amounts table
- [x] Zero report when there was no activity, source: VAT guide chapter 9 (the script labels the event)
- [x] BTL standing order on the 22nd (can move for Shabbat and holidays) and beneficiary code, source: BTL "how to pay"
- [x] Salaried-provider rule for lecturing, teaching, translation, writing (VAT on the recipient), source: Kol Zchut עוסק פטור
- [x] Unemployment benefit for someone resigning to go independent (90-day wait after a voluntary resignation; self-employed generally not insured), pointer only, source: https://www.kolzchut.org.il/he/זכאות_לדמי_אבטלה

## Out of scope (route elsewhere)

- Companies (בע"מ) and partnerships: different registration (Registrar of Companies); the skill covers individuals.
- Business licensing from the municipality (רישוי עסקים): not a tax registration.
- Filing VAT reports after opening: israeli-vat-reporting.
- The annual return itself: israeli-self-employed-annual-return-builder.
- Running the business day to day (invoices, clients, cash flow): israeli-freelancer-ops.
- Closing a file, foreign residents, and occasional one-off transactions (עסקת אקראי).

## Sources

- https://www.gov.il/he/pages/vat-rate-amount-new (browser read)
- https://www.gov.il/he/service/request-open-exempt-dealer-via-internet (browser read)
- https://www.gov.il/he/service/vat-821 (browser read)
- https://www.gov.il/he/pages/vat-to-the-new-dealer (chapters 2, 3, 4, 5, 9, 14, browser read)
- https://www.gov.il/he/pages/income-tax-guide-open-business (chapters 1, 2, 3, 5, browser read)
- https://www.gov.il/he/service/itc5329 (browser read)
- https://www.gov.il/he/pages/pa151025-2 (browser read)
- https://www.gov.il/he/pages/pa131026-1 (2027 table, browser read 2026-12-18)
- https://www.gov.il/he/service/itc-gmishurim (browser read 2026-12-18)
- https://www.kolzchut.org.il/he/ביטוח_פנסיוני_לעובד_עצמאי
- https://he.wikisource.org/wiki/תקנות_מס_הכנסה_(פטור_מהגשת_דוח_עצמאי_מקוון)
- https://www.kolzchut.org.il/he/הגשת_דו%22ח_שנתי_למס_הכנסה
- https://www.kolzchut.org.il/he/ניכוי_מס_הכנסה_במקור_על-ידי_לקוח_של_עסק_עצמאי
- https://www.kolzchut.org.il/he/זכאות_לדמי_אבטלה
- https://he.wikisource.org/wiki/חוק_מס_ערך_מוסף and https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף
- https://www.gov.il/he/service/request-transfer-to-micro-business-owner and https://www.gov.il/he/service/report-and-payment-for-micro-business-owner (browser read)
- https://he.wikisource.org/wiki/תקנות_מס_ערך_מוסף_(רישום)
- https://he.wikisource.org/wiki/פקודת_מס_הכנסה
- https://www.btl.gov.il/Insurance/Rates/Pages/לעצמאים.aspx
- https://www.btl.gov.il/Insurance/HozrimBituah/Hozrim/_מקדמות_ודמי_ביטוח_לעצמאים_2026__.pdf
- Kol Zchut pages listed in evidence.json (secondary, used for the 2025 ceiling, the 2027 bimonthly threshold and worked explanations)

## Step C.1: full-table enumeration

- Regulation 13: all eight groups are enumerated in references/barred-professions.md, verbatim.
- 2026 and 2027 reporting-dates tables: all twenty-four periods are in the script (`PUBLISHED_DUE`) and in evidence.json, one claim per row.
- BTL 2026 rates: reduced and full bands for the ordinary self-employed (age 18 to retirement). The
  rows for under 18 and retirement age are NOT encoded. Instead the script asks for age: under 18 or
  from 67 it shows no 7.7% / 18% estimate, flags that different rates apply, and points to the BTL
  rates page and calculator; from 62 to 66 (retirement status depends on sex and birth date) it shows
  the ordinary-rate estimate with that caveat. SKILL.md Step 6 says the same.
- Withholding (ניכויים) column of the 2026 and 2027 tables: all twenty-four months are in the script
  (`WITHHOLD_DUE`) and in evidence.json, one claim per row.
- 2026 BTL circular "data for 2026" table: reduced-rate band, minimum monthly income, maximum
  income, minimum and maximum advance are all encoded.

## Step C.1a: temporal splits

- Patur ceiling: 120,000 in 2025, 122,833 from 1.1.2026. The 2027 figure was not published in the
  sources on 2026-12-17: the script falls back to the 2026 value and prints a warning.
- Bimonthly threshold: 1,775,000 from 1.1.2026; 1,805,000 from 1.1.2027 (Kol Zchut, secondary;
  the Tax Authority table checked on 2026-12-17 still showed 2026 only).
- Due dates: the 2026 table (published 15.10.2025) and the 2027 table (published 13.10.2026) are
  both encoded. Only 2028 onward is computed by the statutory 15th plus the weekend rule, and each
  such row is flagged. The VAT guide's bimonthly example (03-04/2026 due 15/05/2026) ignores the
  published shift; the table (18.5.2026) wins.
- Pension bands (82,614 / 165,228, fine threshold 77,326.2) are 2026 figures; later years warn.
- BTL figures are 2026 figures; a 2027 start date prints a warning.
- Allocation-number threshold: dropped to 5,000 from 01.06.2026 (earlier in 2026 it was higher).
- Micro-business shortened report: 31.3 of the following year in general; for 2025 only an
  extension to 31.8.2026 was given. The skill uses the general rule.
