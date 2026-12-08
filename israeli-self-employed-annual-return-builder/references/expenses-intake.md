# Turnover, profit and recognised expenses: intake checklist

The script takes NET PROFIT as given (`business_income`). It does not decide which expenses the Tax
Authority recognises, and it does not check receipts. This checklist only makes sure the user has
asked the right questions before the profit figure is entered. It states no recognition rates on
purpose: the recognised share of mixed-use expenses depends on the facts and on rules this skill
has not verified. Every "what share?" below is a question for the accountant.

## Turnover is not profit

- **Turnover** (מחזור) is all receipts from the business in the year, excluding VAT. It goes in
  line 36 (field 238) and is the figure compared with the osek patur and micro-business ceilings.
- **Profit** (רווח) is turnover minus recognised business expenses. It goes in line 1 (field 150),
  from the profit and loss statement (Form 1320).
- If the user gives one number, ask which it is. If profit equals turnover, either the business
  truly had no expenses, or the expenses were never entered. The script flags this.
- Bituach Leumi dues, self-employed pension deposits and keren hishtalmut deposits are NOT entered
  as business expenses here. Each has its own line and its own computation (Step 4).

## Expense questions to answer before entering profit

For each item: did you pay it in the tax year, do you have the invoice or receipt, and is it used
only for the business or also privately?

| Expense | What to bring | Question for the accountant |
|---|---|---|
| Vehicle (fuel, insurance, licence, repairs, leasing) | annual totals, whether the car is also private | what share is recognised, and whether the vehicle benefit rules apply |
| Mobile phone and internet | bills | what share is recognised for mixed use |
| Home office (rent or mortgage interest, arnona, electricity) | area of the room used, total area, bills | whether a home office is recognised and in what share |
| Refreshments and meals | receipts | what is recognised, and at what share |
| Gifts to clients | receipts, number of recipients | what is recognised |
| Professional courses, books, conferences | receipts | whether they relate to the current business |
| Equipment (computer, camera, tools) | purchase invoices and dates | depreciation instead of a one-off expense; list the assets on Form 1342 |
| Accounting, legal and bank fees | invoices | usually straightforward, confirm |
| Business insurance | policy and payment | confirm |
| Subcontractors and services | invoices | confirm the invoices are valid tax invoices |

Form 1342 (details of assets for which depreciation can be claimed) is one of the 2025 annual-return
appendices on gov.il.

## After the questions

- Enter the profit the accountant or the bookkeeping software arrives at, not a guess.
- If the user has no books at all and turnover is within the micro-business ceiling, read
  references/micro-business.md before choosing a route.
