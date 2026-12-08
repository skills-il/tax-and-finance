---
name: israeli-self-employed-annual-return-builder
description: "Not tax advice and not a filed return. Prepares a self-employed person's annual return (Form 1301) from their own P&L, Forms 106 and 867, pension, keren and Bituach Leumi certificates, donations, rent and advances. Lists missing documents, maps each figure to its line, compares the three rental tracks, and runs an offline script (credit points, brackets, pension and keren split, withholding, advances) for an estimated balance or refund with full arithmetic. Use when an osek patur or murshe, maybe also salaried or a landlord, prepares the 2025 or 2026 return; the pension split and rental track can move thousands. Do NOT use for general tax-form questions (israeli-tax-returns), salaried-only refunds (israeli-employee-tax-refund), VAT reports (israeli-vat-reporting), company returns (Form 1214), payroll, tax coordination, deadline tracking, opening a business, capital gains, foreign income or US tax, Airbnb, or selling a home."
license: MIT
compatibility: "Best with an agent that can run Python 3 (a terminal agent, or a chat app with code execution such as Claude.ai, Claude Desktop or ChatGPT). Without code execution, follow the hand arithmetic in the Instructions. No network access is needed."
---

# Israeli Self-Employed Annual Return Builder

## Legal notice

This is a free information tool operated by an AI model. It explains the tax rules and helps you organise your own figures. All of its outputs are produced automatically by an AI model, with no involvement, review, or approval by a tax adviser or accountant. The output is not a tax opinion, not a return prepared by a licensed representative, and not professional advice, but an arithmetic estimate from the figures you entered. It does not check that your expenses are recognised, does not verify your source documents, and does not cover capital gains, foreign income or losses carried forward. An AI model may err, omit data, or present a wrong conclusion.

Any form or text this tool produces is an automatic draft for your personal preparation only, and is not a filed return. Responsibility for reporting and for paying the tax is yours, the binding computation is the Tax Authority's, and representation before the Tax Authority is reserved to those permitted by law. This tool is not a substitute for advice that takes account of the particular circumstances and needs of each person. Consult a tax adviser or accountant before filing or paying. All use of its output is the user's sole responsibility.

## Problem

A self-employed Israeli (osek patur or osek murshe), often also salaried for part of the year and
often renting out one flat, has to file Form 1301 once a year. The documents are scattered
(Forms 106, 867 and 857, pension, keren and Bituach Leumi certificates, receipts, rent, advances),
and each figure goes on a specific line. A
general explanation of Form 1301 does not tell the user where their own numbers go, which rental
track is cheapest for their household, how their pension deposit splits between deduction and
credit, or whether they will pay or get money back. This skill takes the user's documents, finds
what is missing, places every figure, and computes an arithmetic-checked estimate.

All amounts below are in NIS. "Tax year 2025" is the return filed in 2026.

## Instructions

### Intake

Ask, in one message, and record the answers in the input JSON (`python3 scripts/annual_return.py --example`
prints a template):

1. Tax year (2025 is the default; 2026 is supported with its own parameters).
2. Sex and marital status. If married, the spouse's own figures go in a `spouse` object with the
   same keys, and `you_are_registered_spouse` says who is the registered spouse. Model the
   household in ONE run: both spouses' rent counts toward one exemption ceiling, and regular-track
   rent is taxed with the spouse whose exertion income is higher.
3. Children: birth year of each, and whether the user is in the "mother" column (the mother, or the
   parent who receives the child allowance) or the "father" column. Children with a disability
   (`disabled_children`, 2 points each, not if a section 44 credit was received for the child).
   Enter them for ONE spouse only: section 45(a) gives the points once, in one spouse's computation.
4. Family status (`family_status`): `single_parent_separated` (divorced or separated, raising the
   children), `single_parent_sole` (the other parent died or is not registered), or
   `non_custodial_parent` with `non_custodial_share` (0 to 1). `family_status_months` for a part year.
   A single parent also answers the line 65 follow-up: do you run a joint household with another
   individual (`joint_household_with_adult`)? Its effect on the points goes to the accountant.
5. Qualifying locality (yishuv mezakeh): name, months lived there, and its rate and ceiling from the
   locality table in the deductions booklet.
6. Degree (BA or MA, completion year, study years); new immigrant or returning resident (arrival
   date); discharged soldier (discharge month, full service or not); for tax year 2026, combat
   reserve days served in 2025 (`reserve_days_prev_year`).
7. VAT status, turnover reported to VAT, and Swords of Iron compensation received
   (`war_compensation`, and whether it is already in the P&L).
8. Turnover AND net profit, separately. Profit is after recognised expenses. Go through
   references/expenses-intake.md with the user before accepting the profit figure. A loss is
   entered as a negative profit.
9. Disability of the user or spouse (note only, see Gotchas).
10. Disability-insurance premiums deducted this year (`disability_insurance_deduction`; none opens
    the extra pension credit) and date of birth (`birth_date`, for the age-50 rates).

### Step 1: Expected documents versus provided

| Document | Why | If missing |
|---|---|---|
| P&L for the year (Form 1320), or the invoicing app export | net business income, turnover | cannot compute |
| Form 106 from every employer in the year | salary and tax withheld | ask the employer, or the Tax Authority personal area |
| Form 867 from every bank and broker | interest, tax withheld | ask the bank or broker |
| Form 857 (annual withholding certificate) from every client who withheld tax | client withholding, line 87 | ask the client; it must be attached to the return |
| Pension certificate (self-employed deposits, for tax purposes) | section 47 / 45A split | ask the pension fund |
| Keren hishtalmut certificate (self-employed) | section 17(5a) deduction | ask the fund |
| Disability and life insurance annual certificates | deduction / 25% credit | ask the insurer |
| Bituach Leumi annual statement (dues and health insurance shown separately) | 52% deduction | Bituach Leumi personal area |
| Donation receipts (approved institutions) | section 46 credit | the donation system or the receipts |
| Rent received per flat per month (both spouses), and expenses | rental tracks | the leases and bank statements |
| Advances statement for the tax year | balance | Tax Authority personal area |
| Form 1342 (assets for depreciation), Form 119 and degree certificate, ID appendix | depreciation, degree and child points | the user |

**Check before moving on:** every employer has a 106, every account with interest an 867, every
client who withheld tax an 857, and the P&L covers January to December.

### Step 2: Map each figure to Form 1301

Use ONLY the field codes below. They were read off the official 2025 Form 1301 PDF; the first code
is the registered spouse, the second the other spouse. Rent lines have one code, in the column
headed "income of both spouses"; the other two codes printed on lines 8 and 24 (201 / 301 and
284 / 344) are the "year before marriage / inheritance" columns and are NOT for ordinary rent. If a
figure belongs somewhere not in this table, name the line by its label and never guess a code.

| Figure | Line on Form 1301 (2025) | Fields |
|---|---|---|
| Net business profit, including Swords of Iron indirect-damage compensation | line 1 | 150 / 170 |
| Taxable Bituach Leumi payments (reserve duty, maternity) for a period you were only self-employed | line 2a | 250 / 270 |
| Same, for a period you were on a payroll, when NOT already on a 106 | line 2b | 194 / 196 |
| Salary, sum of all 106s | line 3 | 158 / 172 |
| Rent, regular track (after expenses) | line 8, income from a property | 059 |
| Interest on deposits, 15% / up to 20% / up to 25% (Form 867) | lines 21 / 22 / 23 | 078 / 126 / 142 |
| Rent, 10% track (gross) | line 24 | 222 |
| Turnover excluding VAT | line 36 | 238 / 239 |
| Exempt residential rent | line 42 | 332 |
| Disability insurance paid as self-employed | line 49 | 112 / 113 |
| Keren hishtalmut deposits (self-employed) | line 51 | 136 / 137 |
| Pension deposits used as a deduction | line 53 | 135 / 180 |
| Bituach Leumi dues paid on the BUSINESS income (dues only, not health insurance) | line 54 | 030 / 089 |
| Single-parent family, children in custody, child allowance received | line 65 | tick 026 (a box, no number) |
| Under it: the parent runs a joint household with another individual | line 65, follow-up | no code: 2 = yes, 1 = no |
| Sharing the upkeep of children under 19 not living with you | line 66 | 029 / 129 |
| Number of children with a disability | line 68 | 023 / 131 |
| Life insurance premiums | line 73 | 036 / 081 |
| Employee pension contributions on the 106 | line 75 | 045 / 086 |
| Pension deposits used for the credit | line 76 | 268 / 269 |
| Donations, Israel | line 78a | 037 / 237 |
| Turnover for advances, all businesses | line 83 | 294 |
| Tax withheld from salary | line 84 | 042 |
| Tax withheld from the interest in lines 21 to 23 (Form 867) | line 85 | 043 |
| Tax withheld by clients (Form 857) and other withholding | line 87 | 040 |
| Business loss offset against this year's income | line 47c | 279 |
| Business losses carried to the next tax year | line 48a | 079 |

The micro-business boxes in section A have no field code; see references/micro-business.md. Other
credit-point details (children, degree with the Form 119 code, new immigrant, discharged soldier)
go in lines 61 to 72 by label. A mother deferring a birth-year point attaches Form 116D.

Two labels mislead. Line 54 reads "income that is not work income": work income means salary
(section 1, "income under section 2(2)"), so the dues on business income go there. For a reserve-duty
payment Bituach Leumi paid directly, ask the service dates: during a payroll period it is line 2b
(194); in a self-employed-only period, line 2a (250).

**Check:** the salary equals the sum of the 106s; Bituach Leumi payments already on a 106 are not
entered again in line 2b; rent is not also inside the business P&L; an 867 withholding is entered
once, in line 85, and never also in line 87.

### Step 3: Residential rental track comparison (household)

For each flat rented for residence (5 or fewer; 10 or more is a business, 6 to 10 case by case),
there are three tracks. The exemption ceiling is tested **month by month** on the **total
residential rent of both spouses** that month (enter `start_month` and `months`, or a 12-value
`monthly` list):

1. **Exemption.** Total rent up to 5,654 in a month: all exempt. Between 5,654 and 11,308: exempt =
   5,654 minus (total minus 5,654). Above that: nothing. The exempt amount is shared among the
   exempt-track flats in proportion to their rent. The non-exempt remainder of a flat is taxed on
   the regular track, and that remainder may deduct the **proportional share of the flat's
   expenses** (expenses x taxed rent / total rent of that flat). Whether proportional depreciation
   is also allowed is a question for the accountant; the script prints the result both ways.
   Example: 7,000 a month leaves 4,308 exempt and 2,692 taxed; expenses of 7,000 a year then
   deduct 2,692.
2. **10% track.** 10% of the gross rent, no expenses, paid by 30 January of the next year (for 2025
   by 30.01.2026). Paid later, it carries interest and linkage; whether the track is still open
   after a missed payment is a question for the accountant. Not available for a flat that used a
   partial exemption.
3. **Regular track.** Rent minus expenses and depreciation, added to the exertion income of the
   spouse with the higher exertion income (section 66(a)(2)) and taxed at the bracket it lands in,
   but at no less than 31% under age 60.

Credit points also offset the tax on regular-track rent, EXCEPT points the law sets only against
exertion tax: a married parent's child points (section 66(c)(4)-(5)), a non-custodial parent's
points for a child in a single-parent family (section 40(b)(1a)), and a sole parent's extra point
and the (1a) points it also receives (section 40(b)(1b)). A single parent's child points (section 40(b)(1)) and
disabled-child points (section 45) carry no such limit. A business loss left after salary is
offset against regular-track rent (section 28(a)), never against 10%-track rent (section 122(c)),
so a loss can make the regular track cheapest. The script tries every assignment of every flat and
ranks them by the household's total tax.

### Step 4: Compute the tax (script, or by hand)

Run: `python3 scripts/annual_return.py input.json`. Without code execution, for each spouse:

**4a. Personal-exertion income** E = net business profit (plus 52% of any Bituach Leumi refund that
exceeds the dues paid, section 47A(b1)) + salary + taxable Bituach Leumi payments.

**4b. Deductions:** keren hishtalmut, the lower of the deposits and 4.5% of business income up to
293,397 (section 17(5a)); disability insurance up to 3.5% of business income (section 32(14)(b),
which also limits the income counted; ask the accountant to confirm).

**4c. Pension split** (section 47 deduction, 45A credit). T = E minus 4b; qualifying income
includes the regular-track rent the spouse carries.
- **Mutav** (total deposits at least 24,069 in 2025, 26,436 in 2026): D1 = 11% of (the lower of T and
  116,400, minus insured salary). N = the lower of (T minus insured salary, up to 116,400) and (the
  lower of T and 291,000, minus the higher of insured salary and 116,400). D2 is at most 7% of N,
  plus up to 4% of N for deposits (after D1) above 12% of N, and under the plain text of section
  47(b1)(2) at most the deposits above the mutav threshold. Credit base up to 5% of the lower of T
  and 232,800 (pure self-employed; T before the pension and Bituach Leumi deductions, the
  "after" reading goes to the accountant).
- **Extra credit base** (section 45A(f)), if no disability insurance was deducted: up to 0.5% of
  business income (not T) up to 232,800 minus insured salary, on deposits neither deducted
  nor credited. It may take deposits a deduction could take (the narrower reading goes to the
  accountant).
- **Not mutav** (section 47(b)(1)): first the credit base, the lower of the deposits and the
  higher of 2,268 or 5% (7% with salary) of qualifying income. Then the deposits left over are
  DEDUCTED, up to 7% of N (N = qualifying income that is not salary, up to 164,400), plus up to 4%
  of N for deposits above 12% of N. Example: deposits 6,000, T 106,800: credit base 5,340, extra
  534, and the other 126 is a deduction (narrow reading: 660 deducted, tax 846 instead of 734).
  Age 50 or over on 1.1 (regulation 2, 1980 deduction regulations): 10.5% instead of 7%, and
  up to 6% for deposits above 10.5% + 5% of N, within 11,508 and 18,084. A mutav may file as not
  mutav when that is cheaper; the script tries both.
- Hand order: D1, then the credit base up to its cap, then the extra base, then D2 with what is
  left. Only at a marginal rate of 35% or more does D2 come before the credits.
- The script searches every split of the deposits between credit and deduction and keeps the
  cheapest. When the broader Kol-Zchut reading of the 16% limb would change the total, it prints
  both for the accountant.

**4d. Bituach Leumi deduction** (section 47A): 52% of the national insurance dues paid on business
income, net of refunds received in the year. Dues only, never the health-insurance part.

**4e. Taxable exertion income** = E minus 4b, the pension deduction and 4d. If E is negative (a
business loss larger than the salary), it is zero, and the loss offsets regular-track rent (Step 3);
whatever is left carries forward (section 28(b)) to field 079, and the amount offset this year goes
in field 279. The script flags every loss for the accountant.

**4f. Brackets**, 2025: 10% up to 84,120; 14% to 120,720; 20% to 193,800; 31% to 269,280; 35% to
560,280; 47% above. 2026: the 20% bracket runs to 228,000 and the 31% bracket to 301,200. Surtax 3%
on taxable income above 721,560.

**4g. Credits:** credit points x 2,904 (table below; degree, new immigrant, discharged soldier and
reservist points are in references/domain-checklist.md); 35% of the pension credit base; 25% of life-insurance premiums (pure
risk cover, within the same section 45A cap as the pension credit); 35% of donations above 207, on
up to 30% of taxable income; the qualifying-locality credit. Credits cannot take the tax below zero.

Credit points, the same in 2025 and 2026. Resident 2.25; woman 0.5. Children, by the age the
child reaches in the tax year:

| Age | Birth year | 1 and 2 | 3 | 4 and 5 | 6 to 17 | 18 | 19+ |
|---|---|---|---|---|---|---|---|
| Mother column (the mother, or the parent receiving the child allowance) | 2.5 | 4.5 | 3.5 | 2.5 | 2 | 0.5 | 0 |
| Father column | 2.5 | 4.5 | 3.5 | 2.5 | 1 | 0 | 0 |

Family status decides the column and adds points ("exertion" = only against exertion tax):

| Status | Children | Extra |
|---|---|---|
| Married | own column, exertion | none |
| Divorced or separated, raising the children | mother column whatever the sex (s.40(b)(1)) | +1 (s.40(b)(2)) |
| Sole parent: other parent died or not registered | mother column, PLUS the father column for each child, exertion (s.40(b)(1b) with (1a)) | +1, exertion (s.40(b)(1b)) |
| Not raising the children, sharing their upkeep | father column whatever the sex, exertion (s.40(b)(1a)) | the share of 1 (s.40(b)(2)) |

A disabled child adds 2 (s.45). A part-year status counts months/12. Check: a divorced mother
whose daughter turns 13 has 2.25 + 0.5 + 2 + 1 = 5.75; a widow whose son turns 10, 6.75; a
married mother whose daughter turns 13, 4.75.

**4h. Add** the 10% rental tax and the fixed-rate tax on 867 interest. **Subtract** tax withheld
(106, 867, 857), advances for the tax year, and the 10% rental tax already paid. Positive = balance
due; negative = refund.

**4i. Micro-business check.** For an osek patur within the ceiling, compare with 70% of turnover and
no Bituach Leumi deduction (references/micro-business.md). The script prints both totals.

**Check:** run `python3 scripts/annual_return.py --self-test` once per session.

### Step 5: Cross-checks

The script prints these; by hand, check each: 106 totals and two employers; osek patur ceiling
(120,000 in 2025, 122,833 in 2026); turnover in the P&L against VAT; profit equal to turnover;
savings with no 867; client withholding with no 857; the same withholding entered twice; salary or
rent counted twice; health insurance inside the Bituach Leumi figure; keren above 4.5%; advances
counted by tax year, not calendar year; the 10% rental payment missing or late; filing deadlines.

### Step 6: Output template

Hand back, in this order:

1. **Missing documents** (from Step 1).
2. **Fill sheet**: one row per figure, each with its line, field code and amount. Every figure the
   user gave gets a row: salary as the SUM of the 106s (line 3, 158); tax withheld from salary
   (84, 042); employee pension (75, 045); life insurance (73, 036); interest (lines 21 to 23) and
   its 867 withholding (85, 043, never 040); Bituach Leumi dues on the business (54, 030); Bituach
   Leumi payments (2a or 2b, kept apart from salary and profit); turnover (36, 238; 83, 294). A
   figure with no code in Step 2, such as a capital gain on securities, gets a row by label and an
   accountant question.
3. **Rental track** chosen and the comparison table. If the accountant question on depreciation
   could change the cheapest track, say so explicitly.
4. **Computation** with every line of arithmetic, then **estimated balance due or refund**.
5. **Cross-check findings**.
6. **Questions for the accountant**, always including every script note marked "ask the
   accountant", salary-plus-business pension caps, disability, family-status points, and anything
   out of scope.
7. The legal notice, and a reminder that the binding computation is the Tax Authority's.

**Deadlines for the 2025 return:** 29.5.2026 (paper) and 30.6.2026 (online). Filers through a
representative: the 2025 arrangement for individuals requires 10% of clients by 31.8.2026, 50% by
30.11.2026 and 100% by 28.2.2027. Micro-business summary report: 31.8.2026. A return filed late
carries a fine under section 188 for every month of delay, and tax not paid by the end of the tax
year carries linkage and interest from 1.1.2026 until paid (section 187); a refund is paid with
linkage and interest too. A self-filer past the deadline should file now and ask the accountant
about the fine. Do not state 2026-return deadlines until the Tax Authority publishes them.

## Examples

### Worked example (2025, verified by running the script)

Input: `references/examples/worked_example.json`. Married man, separate filing (spouse with no
rent), children born 2015 and 2022, BA completed 2023 (three study years). Osek murshe, turnover
340,000, net profit 260,000. Pension deposits 36,000, keren hishtalmut 11,700, Bituach Leumi dues
30,000, donations 2,000, advances 30,000. One flat rented at 7,000 a month (expenses 8,000,
depreciation 12,000). Bank interest 4,000 with 1,000 withheld.

Hand arithmetic:
- Keren: 4.5% of 260,000 = 11,700, all deductible.
- Mutav (36,000 is above 24,069). D1 = 11% of 116,400 = 12,804. N = 116,400, so D2 is at most
  8,148 + 4,656 = 12,804, and at most 36,000 - 24,069 = 11,931 under the plain text. Best split:
  credit 11,640 (the cap, 5% of 232,800) plus the extra 1,164 (0.5% of business income up to 232,800, no disability
  insurance), D2 = 36,000 - 12,804 - 12,804 = 10,392. Deduction 23,196.
- Bituach Leumi: 52% of 30,000 = 15,600.
- Taxable: 260,000 - 11,700 - 23,196 - 15,600 = 209,504. Tax: 8,412 + 5,124 + 14,616 + 4,868 = 33,020.
- Points: 2.25 + 1 (child turning 10) + 3.5 (child turning 3) + 1 (BA) = 7.75 x 2,904 = 22,506.
- Credits: pension 35% x 12,804 = 4,481; donations 35% x 2,000 = 700. Tax after credits 5,333.
- Rental: the 10% track costs 8,400. The exemption track leaves 2,692 a month taxed (32,304 a year);
  after the proportional expenses (8,000 x 32,304 / 84,000 = 3,077) that is 29,227 at 31%, about
  9,060, so it costs 660 more. The regular track is the most expensive. Choose 10%.
- Total 5,333 + 8,400 + 1,000 = 14,733. Minus 1,000 withheld and 30,000 advances: refund 16,267
  (narrow reading, 4c: 14,779, refund 16,221).
- **The cheapest track flips if proportional depreciation is allowed:** 12,000 x 32,304 / 84,000 =
  4,615 more deducted, total about 13,963, and the exemption track becomes cheapest. Also, the 10%
  tax was due by 30.1.2026; paid late it carries interest and linkage. Both go to the accountant
  before choosing.

Script output (abridged):

```
| Petah Tikva flat=10% | 0 | 84,000 | 0 | 14,733 |
| Petah Tikva flat=exempt | 51,696 | 0 | 29,227 | 15,393 |
| Petah Tikva flat=regular | 0 | 0 | 64,000 | 26,342 |
- Pension (mutav (deposits 36,000 >= 24,069)): deduction 12,804 + 10,392 = 23,196; credit base 11,640 (of which self-employed 11,640); extra 0.5% base 1,164
- Taxable personal-exertion income: 209,504
- Tax on exertion income: 33,020
- Pension credit 35%: 4,481; life insurance 25%: 0; donations: 700; qualifying locality: 0
- **Total tax for the year: 14,733**
**Estimated REFUND: 16,267**
- If proportional depreciation is allowed on a partly exempt flat, the total would be 13,963 and the cheapest assignment would change to Petah Tikva flat=exempt. Ask the accountant.
```

### Edge case 1: osek patur over the ceiling, salary in the same year, 2026

Input: `references/examples/edge_patur_with_salary_2026.json`. Turnover 131,000, profit 95,000,
salary 84,000 (one 106, 2,100 withheld), a child born in 2026, discharged in August 2024.

```
- Pension (not mutav (deposits 16,500 < 26,436); salary and self-employed income together: the 47/45A caps are approximated, check with the accountant): deduction 0 + 0 = 0; credit base 11,040
- Credit points: resident 2.25 + woman 0.5 + child 1 (turns 0 in 2026, mother column) 2.5 + discharged soldier, 12 months x 0.1667 2 = 7.25 x 2,904 = 21,054
**Estimated REFUND: 2,100**
- Turnover 131,000 is above the osek patur ceiling 122,833 for 2026. Ask the accountant about the VAT status change.
```

### Edge case 2: two flats with a partial exemption, filer aged 60+

Input: `references/examples/edge_two_flats_age60.json`. Flats at 5,500 and 3,500 a month: total
9,000, so the exempt amount is 5,654 - (9,000 - 5,654) = 2,308 a month. With Flat B on the
exemption track, its taxed remainder is 14,304 a year, minus the proportional expenses (3,000 x
14,304 / 42,000 = 1,022) = 13,282.

```
| Flat A=10%, Flat B=exempt | 27,696 | 66,000 | 13,282 | 17,521 |
| Flat A=10%, Flat B=10% | 0 | 108,000 | 0 | 19,164 |
| Flat A=exempt, Flat B=10% | 27,696 | 42,000 | 35,983 | 19,653 |
- Rental on the regular track 13,282, stacked on top: 2,656
**Estimated balance DUE: 8,521**
```

## Bundled Resources

- `scripts/annual_return.py`: offline calculator. `--example` prints an input template,
  `--self-test` checks it against published figures, `--json OUT` writes a summary.
- `references/domain-checklist.md`: full tables (brackets, every credit-point category, pension
  ceilings) and the 2025 / 2026 split.
- `references/micro-business.md`: osek zair eligibility, 30% deduction, reporting dates, form boxes.
- `references/expenses-intake.md`: turnover versus profit, and the expense questions to answer.
- `references/examples/*.json`: the three inputs used above.

## Gotchas

1. **Running 2026 parameters on a 2025 return.** The 2026 brackets were widened retroactively by a
   law published on 31.3.2026, and the mutav threshold rose. Set `tax_year` explicitly.
2. **Entering Bituach Leumi totals that include health insurance.** The 52% deduction is on national
   insurance dues only. From 2025, refunds received in the year are netted first, and a refund
   larger than the dues turns 52% of the excess into business income.
3. **Rent codes 201 / 301 and 284 / 344.** Those are the "year before marriage / inheritance"
   columns. Ordinary rent goes in 059 (regular) and 222 (10%).
4. **One run per spouse.** Two separate runs double the rental exemption. Put the spouse in the
   `spouse` object instead.
5. **Mutav limb.** Section 47(b1)(2) ends with a 16%-of-average-wage limb. The script applies the
   plain text and prints the broader Kol-Zchut reading when it differs.
6. **Turnover entered as profit.** Line 1 takes profit; line 36 takes turnover.
7. **Combat-reservist points on a 2025 return.** They start in tax year 2026, for days served in 2025.
8. **Field codes from memory.** Only the codes in Step 2 were read from the 2025 form.
9. **Writing "2" in field 026.** 026 is a tick box. The "2 = yes, 1 = no" codes belong to the
   joint-household question printed under it.
10. **Flooring a loss at zero.** A business loss reduces salary, then regular-track rent, in the
    same year (section 28(a)); dropping it overstates the tax.

## Reference Links

| Source | URL | What to Check |
|---|---|---|
| ITA 2025 yearly deductions booklet | https://www.gov.il/BlobFolder/generalpage/income-tax-annual-deductions-booklet/he/generalInformation_income-tax-yearly-deductions-booklet_yearly-deductions-booklet-2025.pdf | 2025 brackets, point value, pension and keren ceilings, locality table |
| ITA 2026 monthly deductions booklet | https://www.gov.il/BlobFolder/generalpage/income-tax-monthly-deductions-booklet/he/generalInformation_income-tax-monthly-deductions-booklet_monthly-deductions-booklet-2026.pdf | 2026 brackets after the efficiency law, mutav threshold |
| Form 1301 for 2025 | https://www.gov.il/BlobFolder/service/reporting-and-payment-2025-annual-tax-report-for-individuals/he/Service_Pages_Income_tax_annual-report-2026_itc1301-2025.pdf | field codes and line labels |
| gov.il annual report service, 2025 | https://www.gov.il/he/service/reporting-and-payment-2025-annual-tax-report-for-individuals | deadlines, appendices (Forms 1320, 1342) |
| ITA representatives' extension, 2025 | https://www.gov.il/BlobFolder/dynamiccollectorresultitem/represent-info-280426-1/he/IncomeTax_represent-info-280426-1.pdf | extension stages for individuals |
| gov.il micro-business reporting | https://www.gov.il/he/service/report-and-payment-for-micro-business-owner | 2025 summary report date |
| Income Tax Ordinance | https://he.wikisource.org/wiki/פקודת_מס_הכנסה | sections 17(5a), 32(14), 40, 45, 45A, 46, 47, 47A, 66, 87B-87G, 187, 188 |
| Rental Exemption Law | https://he.wikisource.org/wiki/חוק_מס_הכנסה_(פטור_ממס_על_הכנסה_מהשכרת_דירת_מגורים) | spouse's rent counts (s.2(a)) |
| Kol-Zchut, rental tracks | https://www.kolzchut.org.il/he/ניכוי_מס_הכנסה_מדמי_שכירות_של_דירה_למגורים | exemption, 10%, regular track |
| Kol-Zchut, rental exemption | https://www.kolzchut.org.il/he/פטור_ממס_על_הכנסה_מהשכרת_דירה_למגורים | monthly test, partial-exemption expenses |
| Kol-Zchut, self-employed pension | https://www.kolzchut.org.il/he/הטבות_במס_הכנסה_בגין_הפקדות_עצמאיות_לביטוח_פנסיוני | deduction and credit model |
| Kol-Zchut, micro-business | https://www.kolzchut.org.il/he/עסק_זעיר | ceiling, exclusions, reporting |

## Troubleshooting

- **The refund looks too large.** Check that advances were not entered twice, that they are the
  advances for the tax year, and that every 106 is included.
- **The script says "tax_year not supported".** Only 2025 and 2026 are built in.
- **The user has no Python.** Follow Step 4 by hand; each step lists the rate and ceiling to use.
- **Credit points worth more than the tax.** Unused points are lost; the script shows "used" next to
  the total. This is normal at lower incomes.
- **Spouse also self-employed or also a landlord.** Put the spouse's figures in the `spouse` object
  and run once; the placement sheet marks each row with the spouse it belongs to.
