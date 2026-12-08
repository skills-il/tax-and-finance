# Domain Coverage Checklist, israeli-self-employed-annual-return-builder

Generated: 2026-12-08 via research on: the ITA 2025 yearly deductions booklet, the ITA 2026 monthly
deductions booklet (republished after the Economic Efficiency Law of 31.3.2026), the official Form
1301 for 2025, the gov.il 2025 annual-report service page, the Income Tax Ordinance (Wikisource text,
sections 17(5a), 32(14), 40, 45, 45A, 46, 47, 47A, 66, 87B-87G, 121B, 187, 188), the Rental
Exemption Law (sections 2 and 5), the ITA representatives' extension notice for 2025, the gov.il
micro-business reporting page, and Kol-Zchut pages on rental tracks, the rental exemption, credit
points (separated parents, combat reservists), self-employed pension benefits, osek patur,
micro-business, and client withholding (Form 857). Updated 2026-12-08 after the review panel.

All amounts are in NIS. "2025" is the tax year filed in 2026.

## Must cover (core)

- [x] Intake of filer profile, source documents and the expected-documents list, source: Form 1301 for 2025 (https://www.gov.il/BlobFolder/service/reporting-and-payment-2025-annual-tax-report-for-individuals/he/Service_Pages_Income_tax_annual-report-2026_itc1301-2025.pdf), why core: a missing 106 or 867 is the most common reason an estimate is wrong.
- [x] Placement of each figure on Form 1301, using only field codes read off the official 2025 PDF, source: same form, why core: this is the artifact the user copies into the online form.
- [x] Tax brackets, both years, source: 2025 yearly booklet and 2026 monthly booklet, why core: everything downstream depends on them.
- [x] Credit points by every category the intake asks about, source: Kol-Zchut credit point pages and the 2025 booklet (point value), why core: wrong points move the result by thousands.
- [x] Self-employed pension: Section 47 deduction and Section 45A credit, mutav and non-mutav, source: Ordinance on Wikisource plus the Kol-Zchut model, why core: the biggest lever a self-employed person controls.
- [x] Keren hishtalmut for the self-employed (Section 17(5a)), source: Ordinance, why core: deductible and often entered wrongly as a credit.
- [x] Bituach Leumi 52% deduction (Section 47A), net of refunds from 2025, source: Ordinance, why core: commonly missed.
- [x] Section 46 donations credit, source: Ordinance, why core: standard on most returns.
- [x] Residential rental track comparison (exemption, 10%, regular), source: Kol-Zchut rental pages, why core: the persona often has one flat and picks the wrong track.
- [x] Withholding (106 in line 84, 867 interest in line 85, client Form 857 in line 87), advances and the 10% rental payment, to get the balance, source: Form 1301 lines 84 to 87, why core: the user wants due or refund.
- [x] Household rental model: both spouses' rent against one monthly ceiling, regular-track rent with the higher-exertion spouse, source: Rental Exemption Law s.2(a), Ordinance s.66(a)(2), why core: per-spouse runs double the exemption.
- [x] Rental ceiling month by month, proportional expenses on a partly exempt flat, source: Kol-Zchut rental exemption page, why core: annual averaging and the no-expenses rule both misstate the exemption track.
- [x] Credit points other than child points offset regular-track rent tax, source: Ordinance s.66(c)(4)-(5), Kol-Zchut regular-track example, why core: understates the regular and exemption tracks for low-income filers.
- [x] Turnover versus profit and a recognised-expenses intake checklist (no rates), source: Form 1301 lines 1 and 36, Forms 1320 and 1342, why core: entering turnover as profit is the commonest self-preparer error.
- [x] Cross-checks: 106 totals, osek patur ceiling, VAT turnover against the P&L, missing 867, double counting, source: Form 1301 turnover lines and Kol-Zchut osek patur page, why core: these are the mismatches the Tax Authority's own systems flag.
- [x] Temporal split 2025 / 2026 (see the table below), source: 2026 booklet, Ordinance section 47(a)(7), Kol-Zchut osek patur, why core: a user can easily run 2026 numbers on a 2025 return.

## Should cover (advanced / edge cases)

- [x] Salary plus business in the same year (Section 47(a)(1)(3) split, insured income), flagged as approximate.
- [x] Discharged soldier, new immigrant and degree points with month counting.
- [x] Age 60+ rental regular track without the 31% floor.
- [x] Mother deferring a birth-year point (Form 116D).
- [x] Qualifying locality credit, taken as user input (rate and ceiling vary by locality, chapter in the booklet).
- [x] Single-parent, separated-parent and non-custodial-parent points (s.40(b)), disabled-child points (s.45), with the line 65 / 66 / 68 fields.
- [x] Same-year business loss against salary and regular-track rent (s.28(a), s.122(c)), carryforward (s.28(b)), fields 279 / 079.
- [x] Micro-business (osek zair): 30% of turnover, no 47A deduction, eligibility exclusions, the 2025 summary report by 31.8.2026, the section A boxes, the two-year lock-in (references/micro-business.md).
- [x] Disability insurance capped at 3.5% of business income (the s.32(14)(b) income ceiling is an accountant question).
- [x] Life-insurance 25% credit within the s.45A cap, line 73.
- [x] Combat-reservist points for tax year 2026 (s.39B, Kol-Zchut table).
- [x] Swords of Iron indirect-damage compensation in line 1 and in micro-business turnover.
- [x] Bituach Leumi refund above the dues: 52% of the excess becomes business income (s.47A(b1)).
- [x] Late filing (s.188 fine), linkage and interest on unpaid tax (s.187), late 10% rental payment, representatives' extension stages.
- [x] Pension: search over every credit / deduction split, 12% test on the deposits after D1, strict 16% limb with the Kol-Zchut reading printed, qualifying income including regular-track rent.
- [ ] Loss carry-forward, capital gains, foreign income: out of scope (see below).

## Out of scope (explicit, with rationale)

- Filing or submitting anything. The skill prepares a draft for the user; representation before the Tax Authority is reserved by law.
- Company returns (Form 1214), VAT reports, salaried-only refunds (Form 135): sibling skills cover them.
- Capital gains, crypto, foreign income: different forms and rules.
- The 2% surtax on capital-source income, the 9(5) disability exemption, mortgage life insurance and policies with a savings component: flagged as accountant questions.
- Recognition of individual business expenses and their rates: the user enters net profit; the intake checklist routes each mixed-use expense to the accountant.
- Whether the 10% track stays open after a missed 30 January payment, and whether proportional depreciation is allowed on a partly exempt flat: accountant questions, printed by the script.
- Advances paid in January for the previous year: the user takes the advances statement for the tax year; timing rules were not verified.

## Full tables

### Brackets on personal-exertion income

| From | To (2025) | Rate | To (2026) |
|---|---|---|---|
| 0 | 84,120 | 10% | 84,120 |
| 84,121 | 120,720 | 14% | 120,720 |
| 120,721 | 193,800 | 20% | 228,000 |
| 193,801 / 228,001 | 269,280 | 31% | 301,200 |
| 269,281 / 301,201 | 560,280 | 35% | 560,280 |
| above | | 47% | |

Surtax: 3% on taxable income above 721,560 (2024 to 2027). Income not from personal exertion
(regular-track rent) is taxed at no less than 31% under age 60.

### Credit points

| Category | Points |
|---|---|
| Resident | 2.25 |
| Woman | 0.5 extra |
| Child, birth year (mother / father column) | 2.5 / 2.5 |
| Child turning 1 or 2 | 4.5 / 4.5 |
| Child turning 3 | 3.5 / 3.5 |
| Child turning 4 or 5 | 2.5 / 2.5 |
| Child turning 6 to 17 | 2 / 1 |
| Child turning 18 | 1/2 / none |
| Discharged soldier, men 23+ months, women 22+, national service 24 months | 2 a year, 36 months from the month after discharge |
| Discharged soldier, shorter service (from 12 months) | 1 a year |
| Bachelor degree completed 2023 or later | 1 a year, years = study years, at most 3 |
| Bachelor degree completed 2014 to 2022 | 1 for one year |
| Master degree completed 2023 or later | 0.5 a year, at most 2 years |
| Master degree completed 2014 to 2022 | 0.5 for one year |
| New immigrant, arrived from 2022 | per month: 1/12 for 12 months, 1/4 for 18, 1/6 for 12, 1/12 for 12 |
| New immigrant, arrived before 2022 | per month: 1/4 for 18 months, 1/6 for 12, 1/12 for 12 |
| Single-parent family (s.40(b)(1)) | children in the mother column, against all income |
| Divorced or separated parent raising the children (s.40(b)(2)) | 1, against all income |
| Child with one parent (other parent deceased or unregistered, s.40(b)(1b)) | 1 extra, against exertion income; PLUS the (1a) points for each child (father-column schedule), conservatively against exertion income |
| Parent not raising the child in a single-parent family (s.40(b)(1a)) | father-column schedule for each child whatever the parent's sex, against exertion income |
| Parent sharing the upkeep of children not living with them (s.40(b)(2)) | up to 1, by share |
| Child with a disability (s.45(a)) | 2 per child, once per household (in one spouse's computation), against all income |
| Combat reservist, tax year 2026, days in 2025 | 30-39: 0.5; 40-49: 0.75; 50-54: 1; +0.25 per 5 days; 110+: 4 |

Only these points act solely against tax on personal-exertion income: a married couple's child
points (s.66(c)(4)-(5)), a non-custodial father's points for a child in a single-parent family
(s.40(b)(1a)) and the extra point of s.40(b)(1b) together with the (1a) points that limb also grants. A single parent's s.40(b)(1) child points, the
s.45 disabled-child points and all other points also act against tax on regular-track rent.

Line 65 (field 026) is a tick box. The "2 = yes, 1 = no" codes printed under it answer a separate
question, whether the parent runs a joint household with another individual; its effect on the
points is left to the accountant.

### Business loss in the same year

A business loss is offset against the person's other taxable income of the same year (s.28(a)):
salary first (it is already netted in personal-exertion income), then regular-track rent. Rent on
the 10% track allows no offset (s.122(c)) and exempt rent is not taxable. The remainder carries
forward to future business income (s.28(b)). Form 1301 for 2025: line 47c, field 279 (loss offset
this year) and line 48a, field 079 (losses carried to 2026). Whether the loss reaches fixed-rate
income or the spouse's income: accountant question.

Point value: 2,904 a year (242 a month) in both 2025 and 2026.

### Self-employed pension and keren hishtalmut (2024 to 2027 unless noted)

| Parameter | 2025 | 2026 |
|---|---|---|
| Qualifying income, work income only (47(a)(1)(1)) | 116,400 | 116,400 |
| Qualifying income, no work income (47(a)(1)(2)) | 164,400 | 164,400 |
| Mutav threshold (16% of average wage) | 24,069 | 26,436 |
| Additional income ceiling (2.5 x 116,400) | 291,000 | 291,000 |
| Credit income ceiling for a mutav member (2 x 116,400) | 232,800 | 232,800 |
| Minimum credit base (45A(d)(1)) | 2,268 | 2,268 |
| Keren hishtalmut income ceiling (17(5a)) | 293,397 | 293,397 |

Mutav member: deduction 11% of income up to 116,400 (minus insured income), plus 7% of additional
income and up to 4% more for deposits above 12% of it; credit 35% on up to 5% of income up to
232,800, plus 35% on up to 0.5% of business income (not the 5% base), counted up to 232,800 minus insured
income, when no disability insurance was deducted.
Kol-Zchut states the combined maximum as a deduction of 25,608 and a credit base of 12,804.

Not a mutav member: deduction 7% of qualifying income that is not work income (plus 4% above 12%);
credit base the higher of 2,268 or the lower of the deposits and 5% (7% with work income) of
qualifying income. Business income is "not work income" here, since the Ordinance defines work
income as salary (section 2(2)). Aged 50 or over at the start of the tax year: 10.5% instead of 7%,
and up to 6% (instead of 4%) for deposits above 10.5% plus 5%, within 11,508 and 18,084
(regulation 2 of the 1980 deduction regulations, made under section 47(d); ITA guide "ניכוי מוגדל
לגיל 50"). Sections 47 and 45A themselves have no age rate; the mutav route (47(b1)) has none. A
mutav member may file on whichever route is better (2025 deductions booklet).

Section 45A(f) extra credit, open questions for the accountant:
- Which deposits: the section asks that they were neither deducted nor credited under 45A(b), and
  section 47(c) excludes deducted amounts. The script lets deposits a deduction could have taken
  move to the extra base. The ITA guide also calls the excess deposits "not entitled" to a
  deduction or credit; on that narrower reading only leftover deposits qualify (the script prints
  that total too).
- Which income the mutav 5% cap uses: "taxable income" in 45A(e)(2)(b)(1) is read here as income
  before the pension and Bituach Leumi deductions, the base section 47(a) uses. If it means income
  after them, the cap is lower (the script prints the lower cap when it binds).

### Temporal split, 2025 return versus 2026

| Item | 2025 | 2026 |
|---|---|---|
| 20% bracket ends | 193,800 | 228,000 |
| 31% bracket ends | 269,280 | 301,200 |
| Mutav threshold | 24,069 | 26,436 |
| Osek patur ceiling | 120,000 | 122,833 |
| Combat-reservist points | none | for days served in 2025 |
| Rental exemption ceiling a month | 5,654 | 5,654 |
| Credit point a year | 2,904 | 2,904 |

## Known bad figures

- 25,608 as the deduction cap is Kol-Zchut's figure and ignores the closing 16% limb of section
  47(b1)(2). The script applies the plain text and prints the Kol-Zchut total when it differs.
- Form 1301 codes 201 / 301 (line 8) and 284 / 344 (line 24) are the 'year before marriage /
  inheritance' columns. Ordinary rent goes in 059 and 222.
- Client withholding (Form 857) is line 87, field 040; 867 interest withholding is line 85, field 043.
- Bracket tables published before 31.3.2026 show 2026 brackets equal to 2025. They are wrong for 2026.
- Some sites still quote the 2024 osek patur ceiling for 2025. For 2025 it is 120,000.

## Authoritative sources

- https://www.gov.il/BlobFolder/generalpage/income-tax-annual-deductions-booklet/he/generalInformation_income-tax-yearly-deductions-booklet_yearly-deductions-booklet-2025.pdf
- https://www.gov.il/BlobFolder/generalpage/income-tax-monthly-deductions-booklet/he/generalInformation_income-tax-monthly-deductions-booklet_monthly-deductions-booklet-2026.pdf
- https://www.gov.il/BlobFolder/service/reporting-and-payment-2025-annual-tax-report-for-individuals/he/Service_Pages_Income_tax_annual-report-2026_itc1301-2025.pdf
- https://www.gov.il/he/service/reporting-and-payment-2025-annual-tax-report-for-individuals
- https://he.wikisource.org/wiki/פקודת_מס_הכנסה
- https://www.kolzchut.org.il/he/ניכוי_מס_הכנסה_מדמי_שכירות_של_דירה_למגורים
- https://www.kolzchut.org.il/he/הטבות_במס_הכנסה_בגין_הפקדות_עצמאיות_לביטוח_פנסיוני
- https://www.kolzchut.org.il/he/פטור_ממס_על_הכנסה_מהשכרת_דירה_למגורים
- https://www.kolzchut.org.il/he/עסק_זעיר
- https://www.gov.il/he/service/report-and-payment-for-micro-business-owner
- https://www.gov.il/BlobFolder/dynamiccollectorresultitem/represent-info-280426-1/he/IncomeTax_represent-info-280426-1.pdf
- https://he.wikisource.org/wiki/חוק_מס_הכנסה_(פטור_ממס_על_הכנסה_מהשכרת_דירת_מגורים)
