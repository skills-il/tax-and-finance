---
name: israeli-debt-free-planner
description: >-
  Work out the month an Israeli household will be debt-free, and whether it is still losing money each month.
  Use when user asks how to get out of the overdraft (minus), when their loans will be finished, which debt to
  pay first, whether an extra payment helps, or says "latzet me'haminus", "hachzarat chovot", "tochnit lechisul chovot".
  Handles overdrafts, bank loans, credit card debt, family loans and US cards together, compares highest interest first
  (avalanche) with smallest balance first (snowball), and includes one-off money such as a tax refund. Runs offline
  with a small Python script. Do NOT use for choosing a mortgage, investment advice, insolvency proceedings
  (chadlut pirayon), or connecting to bank accounts.
license: MIT
allowed-tools: "Bash(python:*) Bash(python3:*)"
compatibility: "Needs Python 3.8 or newer. No packages and no network."
metadata:
  author: vogelmy
  version: 1.0.0
  category: tax-and-finance
---

# Israeli Debt-Free Planner

Answers two questions, in this order:

1. **Is the household still losing money each month?** If it is, no payoff date is real yet.
2. **In which month is the last debt gone?** And what brings that month closer.

This is arithmetic, not financial advice. Say so once, briefly.

## Instructions

### Step 1: Ask for the numbers

Ask in one message, in the user's language. Accept rough figures and mark them as rough.

| Needed | Notes |
|---|---|
| Money in, in a usual month | Net salaries, allowances. Leave out one-off money |
| Money out, in a usual month | Everything, **including** current loan payments. Count card purchases or the card bill, never both |
| Each debt: what is owed, yearly interest, monthly payment | See the table below |
| Extra they could add each month | 0 is a fine answer |
| One-off money that is coming | Month and amount |

| Debt | How to enter it |
|---|---|
| Overdraft (minus) | Balance as a positive number, payment 0. Its interest is on the bank statement |
| Bank or car loan | The balance left today, not the original amount |
| Interest-free instalments (tashlumim) | Rate 0, with the monthly instalment as the payment |
| Prime-linked loan | Use today's total yearly rate from the bank, not only the margin |
| CPI-linked loan | The result is only approximate. Say so |
| Credit card in dollars | Turn it into shekels first, and say which exchange rate was used |
| Mortgage | Leave it out unless they ask. It hides the progress on everything else |

Never ask for bank passwords, account numbers or ID numbers. They are not needed.

If a rate is missing, ask once. If they don't know it, run without it and say the date is too hopeful.

### Step 2: Check the month first

Money in minus money out is the monthly surplus.

- **Below zero:** say this first, with the number. Every month adds new debt, so talk about closing that gap before any date.
- **Above zero:** the extra payment should not be more than the surplus.

### Step 3: Run the script

Write the input to a file in a temporary folder and run it. Delete the file afterwards.

```
python scripts/debt_free.py --input debts.json
```

```json
{
  "start": "2027-01",
  "monthly_income": 18000,
  "monthly_spending": 16800,
  "extra": 1000,
  "strategy": "avalanche",
  "debts": [
    {"name": "Overdraft", "balance": 9000, "rate": 11, "payment": 0},
    {"name": "Bank loan", "balance": 30000, "rate": 8, "payment": 1000}
  ],
  "boosts": [{"month": "2027-04", "amount": 3000}]
}
```

- `rate` is percent a year: write 8, not 0.08.
- `--extra 1500` and `--strategy snowball` try another version without changing the file.
- `--example` runs with invented numbers.

Don't work out the date by hand or estimate it. Interest and freed-up payments make mental arithmetic wrong.

### Step 4: Give the answer

Lead with the month. Then, in short lines:

1. The date, and how long that is.
2. The order the debts clear, with months. The first one matters most, because it is the first win.
3. Compared with changing nothing: months sooner and interest saved. If `changing_nothing` has no date, say that without a plan those debts never end.
4. One lever: run again with a little more extra, such as 300 a month, and show what it does to the date.
5. Every line in `warnings`, in plain words.

If `plan.debt_free` is null, say plainly that these payments don't cover the interest. Don't give a date. Raise the extra step by step to find the amount that does work.

### Step 5: Highest interest or smallest debt first

- **Highest interest first (avalanche)** normally costs the least.
- **Smallest first (snowball)** closes one debt sooner, which helps some people keep going.

Show the difference in shekels from `other_strategy`. If it is small, let them choose what they will stick to.

### Limits to respect

- Never suggest cutting charity (tzedakah, maaser). It is the household's own choice.
- Don't suggest a new loan to cover old ones as a default. If they raise it, compare the total cost and not only the monthly payment.
- An early payment on a loan may carry a fee. Tell them to ask the bank for a payoff quote before paying a loan early.
- If they can't cover basics, are getting letters from hotza'a lapo'al, or sound in distress, point them to people and not to a spreadsheet. Paamonim gives free financial guidance to families and individuals in Israel: https://www.paamonim.org/he/

## Examples

### Example 1: A date
User says: "We have 9,000 in minus at 11%, a 30,000 loan at 8% paying 1,000 a month, and we owe my brother 6,000 with no interest, 300 a month. We can add 1,000. When are we out?"

Result: Runs the script. With a start of January 2027 and a 3,000 tax refund in April, they are debt-free in **August 2028**. The overdraft goes first, in July 2027. With nothing changed, the overdraft never clears.

### Example 2: Still losing money
User says: "We bring in 16,000 and spend 17,500. How do we finish our loans?"

Result: Says first that the household loses 1,500 a month, so the debt grows and any date would be fiction. Helps find 1,500 before planning extra payments.

### Example 3: Hebrew
User says: "איזה חוב לסגור קודם, ההלוואה או הכרטיס?"

Result: Answers in Hebrew. Asks for the balance, interest and payment of each, runs both strategies, and shows the difference in shekels and in months.

## Bundled Resources

- `scripts/debt_free.py`: the calculator. Standard Python only. It reads one file, prints JSON, and sends nothing anywhere.

## Gotchas

- A cleared debt's payment moves to the next debt. That is why the date comes closer than people expect, and it only works if they really move the payment.
- An overdraft has no monthly payment, so without extra money it never clears.
- The dates assume no new debt and fixed rates. Run it again every month or two with fresh balances.
- Card instalments already bought are debts too. People often forget them.

## Reference Links

| Source | URL | What for |
|---|---|---|
| Paamonim | https://www.paamonim.org/he/ | Free guidance for families and individuals |
| Bank of Israel | https://www.boi.org.il | Interest rate and exchange rates |

## Troubleshooting

### Error: "rate is over 100"
Cause: The rate was entered in shekels, or as a monthly amount.
Solution: Use the yearly percentage from the loan papers or bank statement.

### Warning: "If you meant 8%, write 8"
Cause: The rate was written as a decimal, such as 0.08.
Solution: Write it as a percentage, and run again.

### The plan has no date
Cause: The payments and the extra don't cover the monthly interest.
Solution: Run again with a larger `--extra`, or check that the balances and rates are right.

### The date looks too good
Cause: A rate is missing, or monthly spending left out something such as yearly bills or instalments.
Solution: Read `warnings`, then go over the monthly spending again.
