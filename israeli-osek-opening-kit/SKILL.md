---
name: israeli-osek-opening-kit
description: "Not tax advice and not a filed return. Takes a new Israeli freelancer's or small business owner's own answers (activity, expected turnover, client mix, salary, start date, premises, equipment) and returns a registration pack: whether osek murshe is mandatory, and both paths when it is not, an ordered checklist for VAT, income tax and Bituach Leumi with the channel and documents for each, a pre-filled details sheet, and a dated first-year deadline calendar exported as .ics. Applies the current ceiling, the barred list and the full-year rule. Use when someone is about to start working independently: lifto'ach tik osek, osek patur or osek murshe, open a business file. Do NOT use for running an existing business (israeli-freelancer-ops), the annual return (israeli-self-employed-annual-return-builder), filing VAT reports (israeli-vat-reporting), general tax-form questions (israeli-tax-returns), or opening a company."
license: MIT
---

# Israeli Osek Opening Kit

## Legal notice

This is a free information tool operated by an AI model. It explains the registration rules and helps you organise your own details. All of its outputs are produced automatically by an AI model, with no involvement, review, or approval by a tax adviser or accountant. The output is not a tax opinion, not a registration filed by a licensed representative, and not professional advice, but a calculation and plan computed from the answers you entered. It does not confirm how the Tax Authority will classify your occupation, does not verify your documents, and does not decide your Bituach Leumi status. An AI model may err, omit data, or present a wrong conclusion.

Any form or text this tool produces is an automatic draft for your personal preparation only, and is not a filed return or a filed registration. Responsibility for reporting and for paying the tax is yours, the binding computation is the Tax Authority's, and representation before the Tax Authority is reserved to those permitted by law. Your classification as osek patur or osek murshe is decided by the Tax Authority, and your status and contributions by Bituach Leumi. This tool is not a substitute for advice that takes account of the particular circumstances and needs of each person. Consult a tax adviser or accountant before registering. All use of its output is the user's sole responsibility.

## Problem

Someone in Israel is about to start working independently: a freelance designer, a
weekend baker, an electrician leaving a salaried job. They have to "open a tik" with three
authorities (VAT, income tax, Bituach Leumi), and the first question, osek patur or osek murshe,
sets their invoices, their reports and their cash flow for the year. Explanations of patur vs
murshe are everywhere. What is missing is the step that takes THEIR numbers and occupation,
applies the current ceiling and the barred-occupations list, says whether murshe is mandatory,
and, when it is not, lays out both registration paths with the details each authority asks for
and every first-year deadline on a calendar. Whether a given activity may be patur is the VAT
office's call, never this skill's.

All amounts are in NIS. Figures are those in force on 2026-12-18; the patur ceiling, the
Bituach Leumi figures and the pension bands change every January.

## What you need from the user

Ask in one message; the script's `--template` prints the same fields as JSON. Ask the
regulation 13 question too (Step 1): yes, no or unsure, and the group-classes question
(regulation 13(4)): yes, no or unsure.

1. What they will actually do (activity, not only a title) and for whom: private people, mostly
   businesses, or mixed; and whether any clients are abroad (none, some, all).
2. Start date (YYYY-MM-DD) and age (Bituach Leumi rates and the pension duty depend on it).
3. Expected turnover per month (or per full year) and expected monthly expenses.
4. Expected hours per week.
5. Whether they are also salaried, the monthly salary, whether it is their main income, and the
   date the salaried job ends if it ends.
6. Premises: home, rented, or owned. Employees: yes or no. Will any income come from their own
   employer? Will more than 25% of income come from a relative or from someone who employed them
   in the last three tax years?
7. Planned equipment purchases in the first year, including VAT.
8. For the details sheet: full name, private address, phone, email, business name. The ID number
   can stay blank; the user fills it in the form.
9. Optional: latest payslip or Form 106 (confirms the salary figure), and the spouse's expected
   yearly income from work or business (decides whether the annual return is due 30 April or
   31 May, Step 5). Ask the spouse's age or retirement status only when the user is 62 or over.

## Instructions

### Step 1: Ask the regulation 13 question, against the full list

Regulation 13 of the VAT (Registration) Regulations lists occupations that register as osek murshe
whatever the turnover. This skill never decides that an activity is NOT on the list; it decides
only that murshe is mandatory:

1. Show the user the FULL list from `references/barred-professions.md` (all groups, (1) to (8), in
   the user's language; the pack prints the same list).
2. Ask: "Is your occupation, or any one of your activities, on this list?" One listed activity
   among several makes the whole business murshe. Group (4) covers vocational, arts or sports
   instruction to groups of five or more students; ask it as its own question too (below). Group (1) also covers dealers who give the
   services of regulation 6A(a)(1), for those services only: artistic performance, stage sets,
   exams, lecturing, teaching, instruction, training, typing or stenography, translation, writing
   or editing, mediation, and membership of statutory committees. The regulation text and Kol
   Zchut read the 6A services differently (see the reference file), and the skill does not choose.
3. Record the answer in `reg13_profession`: yes = true, no = false, unsure = null. Only a real
   true or false (or yes, no, unsure, כן, לא, לא בטוח) counts; 1, 0 or "true" as text count as
   unsure.
4. Ask separately (regulation 13(4)): "Will you run a school or classes giving vocational,
   theoretical or practical instruction, including arts or sport, to groups of at least five
   students, beyond incidental instruction of up to thirty days a year?" Record it in
   `group_classes_5plus` the same way. A yes makes murshe mandatory.

Results:

- **Yes** (to the list or to the group question): osek murshe is mandatory. One murshe pack and
  calendar.
- **No or unsure**, turnover under the ceiling: **"PATUR POSSIBLE, CONFIRM FIRST"**. Patur is
  possible only if the activity is not on the list, including the 6A services. How to confirm:
  1. Ask the regional VAT office BEFORE filing anything: in person at the office, through its
     contact details on gov.il, or through a representative linked to Sha'am. Describe in your own
     words what you will actually do, not only your title.
  2. Only after the office confirms, file the online osek patur request (or register through the
     representative or at the office). Filing it declares that the business is not one of the
     regulation 13 occupations.
  If you answered "unsure", or the warning line below fired, do not file the online request until
  the VAT office answers. The pack lays out both paths side by side: "If the VAT office confirms
  patur" and "If not, or if you choose murshe", each with its checklist and its own calendar file.

A keyword check on the occupation text adds one warning line to "patur possible" when the
description looks like a listed activity ("expect murshe"). It never changes the result, and a
miss proves nothing.

Check: the user saw the whole list and answered; the pack's result is either "murshe (mandatory)"
or "patur possible, confirm first", never plain patur.

### Step 2: Annualise the turnover and apply the ceiling

For a new business, turnover is the estimate for a FULL year as if it operated all year
(regulation 14(b)), so multiply the monthly estimate by 12 even if the business opens in October.
Count business turnover only: a salary does not count toward the patur ceiling.

| Start year | Patur ceiling | Source |
|------------|---------------|--------|
| 2025 | 120,000 NIS | Kol Zchut (secondary) |
| 2026 | 122,833 NIS | Tax Authority amounts table |
| 2027 | not in this skill's sources on 2026-12-18: use the 2026 figure and tell the user to check the 1.1.2027 update | |

Rule: a "yes" in Step 1, or annual turnover above the ceiling: osek murshe (mandatory). Otherwise
"patur possible, confirm first" (Step 1), with both paths.

Ceiling band: the ceiling is updated each January, and the skill has no figure after 2026. For a
start year after 2026 with annualised turnover above the 2026 ceiling by up to 5% (up to about
128,975), the pack does NOT say "murshe mandatory": it says "patur possible, confirm first", notes
that the new year's ceiling may be higher, and gives both paths. Well above that band, murshe
stays mandatory.

During the year keep the annualised measure: if turnover exceeds or will exceed the ceiling, the
higher amount applies from that day. Check quarterly: turnover so far / months active x 12.

Check: show the multiplication (monthly x 12) and the ceiling you used, with its year.

### Step 3: Considerations for choosing murshe anyway

Only for "patur possible". These are information for the user, not a verdict. Flag each reason
that applies:

- Clients abroad only: services to a foreign resident can be zero-rated (conditions below), so
  murshe costs the clients nothing and lets the user reclaim VAT on Israeli expenses.
- Mostly business clients: a client registered as murshe reclaims the VAT charged, so charging VAT
  usually does not raise their real cost.
- Equipment purchases: the VAT inside them (amount x 18 / 118 at the 18% rate) is reclaimable only
  as murshe. Patur cannot issue tax invoices or deduct input VAT.
- Close to the ceiling: if turnover will cross it mid-year, switch to murshe BEFORE the payment
  that crosses it. Input VAT from the patur period cannot be claimed retroactively.

When the clients are abroad only, or mostly businesses AND there are equipment purchases, the pack
notes that these considerations lean to murshe even if the VAT office confirms patur. This is the skill's rule
of thumb, not a statute and not a verdict: the user chooses.

Special case: Kol Zchut says someone whose main income is a salary and who gives a business
lecturing, teaching, translation, writing or editing services need not register (the client pays
the VAT); the regulation text does not mention salary. Flag it and send them to the VAT office.

Check: the summary names one driving rule and lists every consideration that applied.

### Step 3a: Any client abroad: zero-rated export of services

Whenever at least one client is abroad (not only when all are), state the zero rate and its
conditions. As murshe, a service to a foreign resident carries VAT at 0% (VAT Law section 30(a)(5));
Israeli clients are charged 18% as usual. A patur charges no VAT to anyone, so the zero rate
matters only as murshe. The main conditions before invoicing at 0% (not an exhaustive list):

- The client is a foreign resident located outside Israel with no business or activity in Israel
  (section 30(c)).
- The service is not in fact also given to an Israeli resident in Israel, the client is not a
  partnership most of whose rights belong to Israeli residents, and not a company treated as
  Israeli-resident under the Income Tax Ordinance (section 30(a)(5); this limb does not apply
  to a service whose payment is part of the customs value of goods, per its closing clause).
- The service is not given in connection with an asset located in Israel (VAT regulation 12A(a)).
- The agreement is not to serve another foreign resident while that person is in Israel (VAT
  regulation 12A(c)).

If any one fails, or if unsure, charge full VAT and ask the VAT office. Check: the summary has this block for every intake with a
foreign client.

### Step 4: Pick the registration route

For "patur possible" the pack prints both rows as Path A and Path B, after a step 0 (confirm with
the VAT office). For mandatory murshe it prints only the murshe row.

| Path | VAT | Income tax | Bituach Leumi |
|--------|-----|------------|---------------|
| Patur (only if the VAT office confirms) | Online osek patur request (opens VAT and income tax together) | Same request | No separate application: the data in the request decides whether a BTL file is needed, and if so the Tax Authority notifies BTL automatically |
| Murshe | Form 821: in person at the regional VAT office by appointment, or through a linked representative | Written notice to the assessing officer no later than the opening day, e.g. Form 5329 sent through the public-inquiries system | Multi-year report, Form 6101, online or on paper |

Also: a withholding (deductions) file if the business employs workers or rents premises (see the
employer block below);
for a murshe with Israeli business clients, the withholding-at-source and bookkeeping certificate
(ask the assessing officer for a reduced rate or exemption; clients check it at
https://www.gov.il/he/service/itc-gmishurim; new patur files are exempt automatically since
September 2017);
Form 4440 signed by a lawyer for married people living separately who apply separately. Register
with VAT before starting work and before the first invoice. Use `references/details-sheet-fields.md`
for the documents and the fields.

Check: every authority has a channel, a "have ready" list and a "what you get back" line.

### Step 5: Set the first-year obligations

| Obligation | Patur path (if confirmed) | Murshe |
|------------|-------|--------|
| VAT reports | Annual turnover declaration by 31 January of the next year | Periodic report and payment: every two months if annual turnover is up to 1,775,000 NIS (2026; 1,805,000 NIS from 1.1.2027 per Kol Zchut), otherwise monthly. Due on the date in the Tax Authority's yearly table (statutory 15th, often moved). File a zero report even with no activity. Late report: fine of 252 NIS per two weeks or part |
| Income tax advances | None on the micro-business track in most cases; otherwise monthly from the booklet | Monthly at the rate in the advances booklet, same due dates as VAT. None in most cases on the micro-business track. No booklet a month after notifying: call the office |
| Annual income tax | Micro-business: tax coordination online by 25.12, shortened report by 31.3 of the next year. Otherwise the annual return, dated as for murshe | Annual return by 30 April of the next year, or by 31 May for those REQUIRED to file online or keeping double-entry books (see below); filing online voluntarily does not move the date |
| Pension | Mandatory deposit (ages 21 to 60), see below | Same |
| Bookkeeping | Receipts only, never a tax invoice. Books required for income tax unless exempted in writing; record each receipt at once; keep records seven years | A tax invoice for every transaction; a tax invoice above 5,000 NIS before VAT needs a 9-digit allocation number (from 01.06.2026); same books and seven years |

**Online filing (31 May or 30 April).** Required to file online (31 May): income above the thresholds (95,820 NIS own, 191,640 NIS joint, 2026 figures per Kovetz Takanot 12173, unchanged from 2025; set by an update notice each January), unless the user and the spouse have both reached retirement age. Only income more than 5% above the 2026 figure gets 31 May alone; in that band, below the threshold with the spouse unknown, or at retirement age with the spouse's status unknown, the pack gives "30 April, or 31 May if you are required to file online" and both calendar rows. Full rule and sources: `references/first-year-obligations.md`.

**Micro-business track (עסק זעיר), for patur AND murshe.** Turnover up to the patur ceiling, no employees, no income from one's own employer, 30% deemed expenses; a patur is registered automatically, a murshe applies. Conditions and the comparison: `references/first-year-obligations.md`.

**Mandatory pension deposit.** Ages 21 to 60, opened by the end of June: 4.45% of income up to 82,614 NIS and 12.55% of the rest up to 165,228 NIS (2026), by 31 December. Details and the fine: `references/first-year-obligations.md`.

Due dates: 2026 and 2027 come from the Tax Authority's published tables (2027 table published
13.10.2026, for example the February 2027 period is due 18.3.2027, April 24.5.2027, May 17.6.2027,
September 28.10.2027). A bimonthly report uses the date of its second month. Only years with no
published table in the skill (2028 on) are computed: the 15th, moved past a Friday, Saturday or
Sunday to Monday, and every such row is marked "computed date".

**Patur possible: two calendars.** The pack builds a full calendar for each path, labelled "(patur
path)" and "(murshe path)", and writes them to `osek_calendar_patur.ics` and
`osek_calendar_murshe.ics`. The murshe one always has the VAT reports, the advances and the
annual-return deadline.

**Late start (July to December).** Most of the first 12 months then fall in the next year, so a
patur path also gets the next year's 31 January declaration, and the micro track the next year's 25.12
coordination and 31.3 shortened report, when they fall in the window.

**Employees (`employees: true`).** One short employer block, not payroll: withholding (ניכויים) file, BTL report at the start, monthly withholding report and payment per the published tables (base date the 16th), employee pension; payroll goes to `israeli-payroll-calculator` and `israeli-employment-contracts`. Details: `references/first-year-obligations.md`.

Check: no deadline in the calendar lacks a source row in this step.

### Step 6: Estimate the Bituach Leumi advance

Self-employed for BTL means at least 20 hours a week, or monthly income of at least 6,885 NIS, or
at least 12 hours and at least 2,065 NIS (2026). Otherwise the user is treated as having income not
from work: say so and stop the estimate.

| Monthly income from the business (after expenses) | Rate (2026) |
|---------------------------------------------------|-------------|
| Up to 7,703 NIS | 7.7% (national insurance 4.47% + health 3.23%) |
| 7,703 to 51,910 NIS | 18% (12.83% + 5.17%) |
| Below 3,442 NIS | charged as if 3,442 NIS (minimum income) |

The advance stays between 265 NIS and 8,550 NIS a month. If the user is also salaried, the salary
fills the 7,703 band first, so business income above that point is charged at 18% (Kol Zchut
example). BTL deducts 52% of the national-insurance part from the income base, so the real
advance is slightly lower than this flat estimate. A standing order is charged on the 22nd for
the previous month; the date can move for Shabbat and holidays, and the calendar rows say so.

If the salary ends during the year (`salary_end_date`), count it only for the months it is still
paid: once it stops, business income fills the reduced band itself. Example: salary ending in
February and 11,000 a month profit from March gives 7,703 x 7.7% + 3,297 x 18% = about 1,187, not
1,980. Report the change in income sources to BTL on the multi-year report form.

Age: under 18, or from retirement age (67 for men, 62 to 65 for women by birth date), different
rates apply. Do not use 7.7% / 18%; send the user to the BTL rates page and calculator
(https://www.btl.gov.il/Insurance/Rates/Pages/לעצמאים.aspx). The script computes no estimate under
18 or from 67. Between 62 and 66 it cannot tell whether the user has reached retirement age (that
depends on sex and birth date), so it shows the ordinary-rate estimate with the note "ordinary rates
until your retirement age; check with BTL", unless `reached_retirement_age` says otherwise.

Leaving a salaried job: a voluntary resignation without a cause recognised as justified gives
unemployment benefit only 90 days after work stops, and the self-employed are generally not insured
for unemployment. If the user is counting on unemployment benefit, tell them to check with Bituach
Leumi before opening the file.

Check: show the band split and the final monthly figure, or the age flag.

### Step 7: Build the pack

With a shell: `python3 scripts/osek_plan.py --input intake.json --out pack --lang he` (or `en`).
It writes `pack/osek_pack.md` plus `pack/osek_calendar.ics` (murshe mandatory) or
`pack/osek_calendar_patur.ics` and `pack/osek_calendar_murshe.ics` (patur possible). `--example`
runs a full worked case.
Without code execution (claude.ai without tools, ChatGPT, Manus, Grok): apply Steps 1 to 6 by
hand with the tables above and write the same sections; give the calendar as a table and offer
the .ics text only if the user asks.

## Output

One document, `osek_pack.md`, in this order:

1. **Is osek murshe mandatory? Summary**: the result ("osek murshe (mandatory)" or "PATUR
   POSSIBLE, CONFIRM FIRST"), the driving rule, any keyword warning line, "how to confirm" (ask the
   VAT office first, file the online request only after it confirms), and a table: annualised
   turnover, the ceiling and its year, headroom, VAT in planned equipment, VAT frequency (murshe),
   the BTL and pension estimates. Then the considerations for murshe, the full regulation 13 list
   with the user's answers, and the blocks that apply: micro-business, zero rate, pension, books
   and invoices, online filing, employer, salary.
2. **Registration checklist**, numbered in the order to do it, one block per authority: channel
   with link, "have ready" list, "what you get back"; then extras (withholding certificate for a
   murshe with Israeli business clients, deductions file, Form 106, standing order). For "patur
   possible": step 0 (ask the VAT office before filing anything), then Path A "If the VAT office confirms patur"
   and Path B "If not, or if you choose murshe".
3. **Details sheet**: a table Field / Value / Used by (VAT, IT, BTL), filled from the intake, with
   `____ (to fill)` where the user must add something (ID number, bank account, VAT dealer number).
4. **First-year calendar**: Date / Authority / What, sorted by date, one table per path for
   "patur possible". It covers every VAT report, income tax advance and BTL advance for the first
   12 months of activity even when the due date falls later, the pension-deposit date, on the
   murshe path the opening year's annual-return deadline, and with employees a monthly withholding
   row.
5. **Check before you rely on this**: each fallback the script used (unpublished year, computed
   dates, BTL estimate limits, missing age).

Plus the calendar file(s): `osek_calendar.ics` for mandatory murshe, or `osek_calendar_patur.ics`
and `osek_calendar_murshe.ics` for "patur possible"; one all-day VEVENT per row, importable to
Google Calendar, Outlook or Apple Calendar.

## Examples

### Example 1: designer, also salaried, business clients

Input: graphic designer, age 34, starts 2027-02-01, 7,000 a month turnover, 800 expenses, 25 hours
a week, salaried at 9,000 a month, works from home, mostly business clients, no clients abroad,
11,800 of equipment including VAT, `reg13_profession: false`.

Result: annual turnover 84,000, under the ceiling (2026 figure used, flagged), and she answered no:
"PATUR POSSIBLE, CONFIRM FIRST". Considerations (not a verdict): mostly business clients plus
equipment (VAT 1,800) lean to murshe even if the VAT office confirms patur. BTL: salary already fills the
reduced band, so 6,200 x 18% = about 1,116 a month. Pension: she opens before July, so about 3,035
for 2027 (less whatever her payslip already deposits), due by 31.12.2027.

Path A (if the VAT office confirms patur): the online patur request, micro-business track
automatically (about 58,800 taxable against about 74,400 from her own expenses), receipts only;
23 events in `osek_calendar_patur.ics`. Path B (if not, or if she chooses murshe): Form 821, then
Form 5329, then Form 6101, plus the withholding certificate; tax invoices with an allocation
number above 5,000 NIS before VAT; bimonthly VAT. Online filing on the murshe path: her 2027 income
is about 176,200 (6,200 x 11 months plus 9,000 x 12), well above the 95,820 threshold (2026 figure;
the 2027 one is flagged), so the annual return is due 31.5.2028. `osek_calendar_murshe.ics` has 37 events: VAT
01-02/2027 on 18.3.2027 (published table), advances through 01/2028 (her 12th month), 2028 rows
marked computed.

### Example 2: yoga teacher, one-to-one lessons

Input: "yoga instructor", one-to-one lessons, starts 2026-09-01, 4,000 a month, 500 expenses,
15 hours a week, private clients, no salary, age 30, `reg13_profession: false`.

Result: "PATUR POSSIBLE, CONFIRM FIRST", with the warning line "your description looks like a
listed activity (group instruction (reg. 13(4)), regulation 6A service (reg. 13(1))): expect
murshe". Instruction and teaching are 6A services, which the regulation text applies whatever the
group size, so only the VAT office can say patur. Step 0: ask the VAT office first and file the
online patur request only after it confirms; with the warning line, do not file until it answers.
The answer null (unsure) gives the same result.

Path A (if the VAT office confirms patur): annual 48,000, online request (BTL is notified
automatically when a file is needed), micro-business track, BTL about 270 a month (3,500 x 7.7%),
tax coordination by 2026-12-25, patur declaration for 2026 by 2027-01-31 and shortened report by
2027-03-31; she opens in September, so the patur calendar also has the 2027 rows (26 events). Path B (if not, or if she chooses murshe): Form 821, monthly or bimonthly
VAT, advances, and the 2026 return on 30.4.2027 or 31.5.2027 (her spouse's income is unknown);
37 events. The pension duty starts in 2027 (deposit by 31.12.2027).

More worked cases (an architect, and a salary that ends with one client abroad): `references/worked-examples.md`.

## Bundled Resources

### Scripts
- `scripts/osek_plan.py`: applies Steps 1 to 6 and writes the pack (`osek_pack.md`) and the
  calendar file(s) (`osek_calendar.ics`, or one per path). Run: `python3 scripts/osek_plan.py --help`. Python 3 standard
  library, no network.

### References
- `references/barred-professions.md`: regulation 13 verbatim with English glosses, the regulation 6A
  services and their two readings, and the source conflicts found. Consult in Step 1.
- `references/details-sheet-fields.md`: fields and documents per authority. Consult in Steps 4 and 7.
- `references/first-year-obligations.md`: online filing, micro-business track, mandatory pension and
  employer duties in full. Consult in Step 5.
- `references/worked-examples.md`: Examples 3 and 4 (mandatory murshe cases).
- `references/domain-checklist.md`: what the skill covers, what it routes elsewhere, and the
  year-by-year figure changes.

## Reference Links

| Source | URL | What to Check |
|--------|-----|---------------|
| Tax Authority, VAT amounts and rates | https://www.gov.il/he/pages/vat-rate-amount-new | Patur ceiling and bimonthly threshold for the start year |
| Online osek patur request | https://www.gov.il/he/service/request-open-exempt-dealer-via-internet | Conditions and attachments for the online route |
| Form 821, osek murshe | https://www.gov.il/he/service/vat-821 | Documents, routes, what you receive |
| Form 5329, income tax file | https://www.gov.il/he/service/itc5329 | Attachments and the online inquiry route |
| Bituach Leumi, opening a self-employed file | https://www.btl.gov.il/Insurance/National%20Insurance/type_list/Self_Employed/Pages/howtoregister.aspx | One-process option and the multi-year report |
| Reporting and payment dates 2026 | https://www.gov.il/he/pages/pa151025-2 | The published due date of each period |
| Reporting and payment dates 2027 | https://www.gov.il/he/pages/pa131026-1 | The published due date of each 2027 period |
| Pension duty for the self-employed | https://www.kolzchut.org.il/he/ביטוח_פנסיוני_לעובד_עצמאי | Ages, 6-month rule, bands, fine |
| VAT Law, section 30 | https://he.wikisource.org/wiki/חוק_מס_ערך_מוסף | Zero-rate conditions for services to a foreign resident |
| Online-filing exemption thresholds | https://he.wikisource.org/wiki/תקנות_מס_הכנסה_(פטור_מהגשת_דוח_עצמאי_מקוון) | Who files online (31 May) and who by 30 April |
| Annual return dates | https://www.kolzchut.org.il/he/הגשת_דו%22ח_שנתי_למס_הכנסה | Deadlines and the yearly extensions |

## Gotchas

- Agents compare partial-year turnover with the full ceiling, in either direction. For a business
  that opens mid-year, annualise: the monthly estimate x 12 at registration, and turnover so far
  divided by months active x 12 at each later check.
- Agents add the salary to the turnover. The patur ceiling counts business turnover only.
- Agents tell the user "you can be patur". Neither the agent nor this skill decides that: under the
  ceiling, without a "yes" to the list, the answer is "patur possible, confirm first" with both
  paths, and the user asks the VAT office before filing anything. Group classes of five or more, an engineer's work, or one listed side activity make murshe
  mandatory.
- Agents treat tutoring, translating or copywriting as obviously patur. They are regulation 6A
  services, covered by regulation 13(1); the answer is the VAT office's, not the agent's.
- Agents send a murshe to the online patur service, or file it before asking. That request is only
  for businesses not on the regulation 13 list, and filing it declares exactly that, so ask the VAT
  office first; murshe registers with Form 821.
- Agents say the micro-business track is for patur only. A murshe under the ceiling can apply too.
- Agents forget the mandatory pension deposit. Opening by the end of June means a deposit for that
  same year by 31 December.
- Agents mention zero rating only when every client is abroad. One foreign client is enough to need
  the 0% invoice and its conditions.
- Agents compute the 2027 due dates. The table was published on 13.10.2026 (Step 5).
- Agents give 31 May to anyone who files online, or 30 April to everyone. 31 May is for those
  required to file online (income above the threshold in Step 5) or keeping double-entry books.
  The threshold is updated every January, so just above the 2026 figure the answer is both dates.
- Agents promise the advance amount. The income tax rate is set in the booklet; the BTL figure is an
  estimate and BTL bills the real one.

## Troubleshooting

### The VAT office says the business must be murshe
Cause: the activity is on the regulation 13 list (including group classes or a 6A service), or the
turnover is above the ceiling.
Solution: follow Path B in the pack and register with Form 821. Do not file the online patur
request.

### No advances booklet arrived
Cause: the income tax booklet comes after the file opens, and the guide says to call the assessing
office if it has not arrived a month after the notice.
Solution: the calendar has this reminder one month after the start date.

### The pack says "PATUR POSSIBLE, CONFIRM FIRST" and the user wants a yes or no
Cause: by design the skill never decides patur. Only a "yes" to the list or turnover above the
ceiling is decided (murshe is mandatory).
Solution: the user asks the VAT office before filing anything, then follows Path A (file the online
patur request) or Path B in the pack. There is no field that turns the result into
patur; `reg13_confirmed_by` and `vat_override` are ignored with a warning.

### The script printed "no published figure for 2027"
Cause: the start date is in a year whose ceiling or BTL rates are not in the script's tables.
Solution: check the Tax Authority amounts page and the BTL rates page for the new year, and treat
the result as provisional until then.
