---
name: electricity-supplier-plan-picker
description: "An estimate only. Ranks every current Israeli household electricity-supplier plan (Super Power, Cellcom Energy, Partner Power, Bezeq energy, HOT energy, Amisragas, Pazgas) on the user's own 15-minute smart-meter export (CSV) from the IEC personal area, and checks IEC's voluntary time-of-use tariff against them. A bundled script validates the file (gaps, duplicates, daylight saving, solar feed-in, extra meters), profiles the usage by hour, applies each discount to the regulated kWh rate only, and reports the estimated saving in ILS per plan, the hours that drive it, a monthly breakdown and how to switch. Use when the user asks which supplier or plan (night, day, fixed) saves them most, says ספק חשמל, מסלול לילה, תעו\"ז or איזה מסלול חשמל משתלם לי, or attaches the meter file. An estimate on past usage, not a promise. Do NOT use for water, cellular or arnona comparisons (use israeli-utility-rates-comparator), solar ROI, or business tariffs."
license: MIT
compatibility: "Needs an agent that can run Python 3 code: a terminal agent, or a chat app with code execution (Claude.ai, Claude Desktop, ChatGPT and similar) where the user uploads the file or pastes the rows. No network access is needed."
---

# Electricity Supplier Plan Picker

## Legal notice

The ranking is an estimate based on your past consumption and the plan terms published on the update date, not a guarantee of savings. Supplier terms change; check the current terms on the supplier's site before switching. Use is subject to the site's Terms of Use.

## Problem

Seven brands sell electricity to Israeli homes with about twenty plans: a flat discount at every hour, or a bigger discount inside a time window, often only Sunday to Thursday. IEC also offers a voluntary time-of-use tariff with cheap and expensive hours. The headline percentage is not the saving. A 21% night plan is worth less than a 6.5% flat plan for a home that uses little at night, and only the household's own 15-minute meter data shows which one wins. This skill runs every current plan on that data and returns a ranked, explained estimate in shekels.

## Instructions

### Step 1: Get the meter file (and keep it private)

This works in a chat app as well as a terminal. In Claude.ai, Claude Desktop, ChatGPT or another app with code execution, the user uploads the file or pastes the rows into the chat, and you run the bundled script with the app's code-execution tool. No terminal is needed on the user's side. If code execution is switched off in the app, ask the user to turn it on; do not estimate the ranking by hand.

Ask the user for the consumption export from the IEC personal area: **מצב צריכה עדכני**, then the **לפי תקופה** tab; the file arrives by email. A full year gives the best estimate. Only smart-meter homes have this file; a basic-meter home can still join the flat-discount plans, but there is nothing to simulate.

The file opens with about 12 header lines that hold the customer name, address and contract number. Tell the user they may delete those lines before sharing: the script does not need them. If the user pasted rows into the chat instead of attaching a file, do not write a file: pipe the rows exactly as pasted into the script on standard input (`python3 scripts/plan_picker.py -`, or `--stdin`), keeping the data header row if there is one. This is the default route for pasted data. Never retype or summarise the rows by hand. **Never print, quote, store or repeat those fields, or the meter number**, even if the user pastes them.

### Step 2: Re-verify the plan table before you recommend

`references/plans.json` is dated (`as_of`) and every plan carries its `source_url` and `fetched_at`. Plans change often. If a search tool is available, open each supplier's source page and confirm the percentage, hours and days. If something changed, copy `plans.json`, edit the copy and pass it with `--plans`. Do the same for the regulated rate in `references/tariff.json` (the Electricity Authority updates it every 1 January and sometimes mid-year). If you cannot verify, say which table date you used. Never invent a plan or a percentage.

### Step 3: Run the script

```bash
python3 scripts/plan_picker.py METER.csv --json result.json
python3 scripts/plan_picker.py - --json result.json   # pasted rows on standard input
```

When the file covers fewer than 28 days, the report opens with a short-sample warning. Pass it on: a projected annual figure from a short sample is a weak basis, and a 12-month file is recommended.

Options:
- `--eligible hot,amisragas-gas`: include plans that need another subscription (HOT or NEXT TV customers; Amisragas gas customers). Ask the user before using it. Without it those plans are listed separately, not ranked.
- `--partner-year N`: the Partner Power fixed plan steps 5% / 6% / 7% by year; the ranking uses year 1 unless told otherwise. The report also shows its 3-year average.
- `--fee PLAN_ID=ILS_PER_MONTH`: deduct a fee the supplier confirmed (for example a monthly operation or standing-order fee). Fees reported only by the press are shown, not deducted.
- `--vat 0.18`: the VAT rate on the user's bills, if different from the table.
- `--three-phase`: a three-phase connection under 3x100A (changes the fixed-charge comparison for the time-of-use tariff).
- `--top N`: shorten the ranking table.

Run `python3 scripts/plan_picker.py --self-test` once if you edited anything; it must print `self-test OK`.

### Step 4: Read the data checks before the ranking

The report has a **Data checks** section. Act on it:

| Finding | What to tell the user |
|---|---|
| Missing days or partial days | The estimate is scaled to a year; a gap in a high-use season biases it. A partial first day is normal for a new export. |
| Fewer than 330 days | Season mix matters: summer air-conditioning hours differ from winter. Say the figure is less certain. |
| Duplicate intervals | The same meter's repeated interval is kept once (the first value). |
| Empty values | Treated as missing readings, not zero; the period is scaled from the readings that exist. Ask whether the meter was off. |
| Several consumption meters | Their intervals are summed. If they are separate contracts, each switches separately: run the file per meter. HOT's terms exclude several meters under one contract, so HOT is not ranked. |
| Rows from a non-consumption meter | Left out (a production meter is generation, not use). |
| Feed-in (הזרמה) above zero | A solar or net-metering home. The ranking uses consumption only. HOT's terms exclude a solar meter, so HOT is not ranked; the other suppliers' pages we checked do not say. The Authority's guide says the generation payment stays with IEC. Tell the user to confirm with the supplier before switching. |

### Step 5: Explain the ranking in shekels

Start from the report's **Summary for the user** block and relay every line of it, then any Data checks item it does not mention (top plan and runner-up with period and yearly figures, any Sunday-Thursday "all hours" plan and the Friday-Saturday share, plans not ranked and why, file findings, the estimate caveat). Then, from the rest of the report, give the user:
1. The top plan and its estimated ILS per year, then the runner-up and the gap. If the top two are within 5%, call it a tie and decide on terms (fees, whether a time window fits their life).
2. **Why**: the share of their kWh inside the winning plan's window and the "effective %" (window share times discount). Name the hours that drive it, and the Friday and Saturday share when a Sunday-Thursday plan is in play.
3. The monthly breakdown for the top three, so they see summer versus winter.
4. The **IEC voluntary time-of-use** section: the share of use in peak hours, the energy saving or extra cost for the period and by season, and the higher fixed charges per year. The script gives no annual TOU verdict: TOU pays only if a full year's energy saving exceeds the higher fixed charges plus what the best supplier plan saves, so judge it on a 12-month export that includes a summer.
5. Fees: for plans with a fee reported only by the press, give the "if that fee applies" figure and tell the user to confirm it.
6. Plans not ranked for them (another subscription needed, or excluded by the file's solar or several meters), and plans not simulated, with the reason.

State plainly: this is an estimate on past usage at the current regulated rate. It is not a guaranteed saving.

### Step 6: Rules the script applies (do not re-derive them differently)

- **Discount base.** The discount applies to the regulated household variable rate (the kWh charge) only. Fixed charges (capacity per KVA, distribution, supply) are paid in full with any supplier. Saving = kWh in window x rate x discount. The rate used is before-VAT 53.83 agorot plus VAT 18%, from the July 2026 tariff book.
- **Overnight windows belong to the evening they start.** "Sunday to Thursday 23:00 to 07:00" covers Sunday night to Monday morning through Thursday night to Friday morning, not Saturday night to Sunday morning. Bezeq, Partner and Super Power say "until 07:00 the next morning" explicitly.
- **Sunday to Thursday means Friday and Saturday get nothing**, even on Cellcom's "all hours" 7.5% plan.
- **Holidays.** Bezeq's day and night plans exclude holiday eves and holidays as defined in its agreement. The script removes the days in `references/holidays.json` (main festivals and their eves); the agreement governs the exact list.
- **Partner's fixed plan** is 5% in year 1, 6% in year 2 and 7% in year 3; the page does not say what follows, so do not promise 7% after that.
- **Clock.** The export is in local wall-clock time. On the spring daylight-saving day the missing 02:00 hour shows as zeros; on the autumn day the repeated 01:00 hour is summed into one set of 01:xx rows, so every day still has 96 rows. The report prints both days and a sensitivity check (what the result would be if the stamps were standard time).
- **IEC voluntary time-of-use (תעו"ז ברירתי).** Any uniform-tariff household may ask IEC to bill it on time-of-use instead (the Authority's criterion 31(b)). Rates per kWh before VAT (July 2026, low voltage): winter 39.52 off-peak / 97.20 peak, transition 38.80 / 42.02, summer 42.73 / 145.96. Peak is 17:00-22:00 every day in winter (December-February), 17:00-22:00 on weekdays in transition (March-May, October-November), 17:00-23:00 on weekdays in summer (June-September). Holidays count as Saturdays and their eves as Fridays. The fixed distribution charge is higher on TOU (32.10 instead of 9.97 ILS a month before VAT for a single-phase home), so a full year's energy saving has to exceed that extra charge before TOU pays. Minimum one year; returning costs 105.02 ILS for the meter swap. It is billed by IEC. HOT's terms exclude a TOU meter and Bezeq asks TOU customers to request a separate offer; the other suppliers' pages we checked do not say. Treat it as an alternative to the plans here and ask the supplier.

### Step 7: Switching steps (from the Electricity Authority's guide)

1. Contact the chosen supplier. Give it the IEC contract number, the ID or company number of the registered customer, the meter number, and a contact for signing the power of attorney. (The user gives these to the supplier directly; you do not need them.)
2. The supplier files the request on the system operator's (Noga) switching platform. The customer signs a digital power of attorney sent by email and SMS.
3. The switch is approved within 14 business days and takes effect on the 1st of the following month (or the month after). From 1.1.2027, smart-meter switches start within 3 business days of the request, still on the 1st of the next month.
4. The grid, the meter and fault reports stay with IEC. A customer entitled to a statutory reduced rate keeps it.
5. The supplier may set a commitment period but must also offer a plan without one. The user can return to IEC at any time; it takes effect the following month.

Before signing, tell the user to ask in writing for: the days and hours the discount applies, any monthly operation or standing-order fee, plan-change fees, and exit terms. Some suppliers reserve the right to change or cancel a discount (Partner and HOT say so).

For IEC's voluntary time-of-use tariff the user applies to IEC, not to a supplier. IEC installs a suitable meter within 3 months of the request (up to 12 if out of stock). A meter inside the apartment must first be moved outside at the customer's cost; with several meters the others are removed for 105.02 ILS.

## Examples

### Example 1: EV charged at night
User says: "יש לי רכב חשמלי שנטען בלילה, הנה קובץ הצריכה. איזה ספק הכי משתלם?"
Actions: run the script; data checks clean; a Sunday-Thursday night plan ranks first because most kWh falls 23:00-07:00 on weekday nights.
Result: top plan with ILS/year, the night share, a note that Saturday-night charging is outside Sunday-Thursday windows, and the switching steps.

### Example 2: Family that uses most on Friday and Saturday
User says: "We're home all weekend. Cellcom offers 7.5% all day, is that the best?"
Actions: run the script; the report shows the Friday plus Saturday share; Cellcom's 7.5% applies Sunday-Thursday only, so its effective rate falls below a 6.5% every-day plan.
Result: ranking with the explanation in shekels.

### Example 3: Solar home
User says: "This is my meter file, I have panels on the roof."
Actions: run the script; feed-in is non-zero; the report warns.
Result: ranking on consumption only, plus the instruction to confirm with each supplier that a solar meter can join.

## Bundled Resources

### Scripts
- `scripts/plan_picker.py`: parses and validates the IEC 15-minute export, builds the profile, simulates every plan, ranks by annual ILS saving, prints a Markdown report and optional JSON. Python 3 standard library only, no network. Run: `python3 scripts/plan_picker.py METER.csv`.

### References
- `references/plans.json`: every household plan found on the suppliers' own pages, with `as_of`, `source_url` and `fetched_at` per plan, plus plans left out and why.
- `references/tariff.json`: the regulated household rate, fixed charges, VAT and IEC's voluntary time-of-use rates, hours and terms, with sources and dates.
- `references/holidays.json`: holiday and holiday-eve dates for plans that exclude them, and IEC's time-of-use holiday list (covers 2025-2027).
- `references/domain-checklist.md`: coverage checklist for future updates.

## Gotchas

- Agents rank by the headline percentage. A 20% night plan on a home that uses a fifth of its power at night is worth less than a 6% flat plan (20% times 0.2 is below 6%). Always multiply by the window share.
- Agents apply the discount to the whole bill. It applies to the kWh charge only; fixed charges do not change.
- Agents treat "Sunday-Thursday 23:00-07:00" as including Saturday night to Sunday morning. It does not: each night belongs to the evening it starts.
- Agents assume the export is standard time and shift summer rows by an hour. The file is wall-clock time; do not shift it.
- Agents forget that some plans need another subscription (HOT or NEXT TV, Amisragas gas) and rank them as if open to everyone.
- Agents either say no household time-of-use tariff exists, or compare it on the energy charge alone. IEC's voluntary tariff exists, and its higher fixed charge and one-year minimum belong in the comparison.

## Reference Links

| Source | URL | What to Check |
|--------|-----|---------------|
| Electricity Authority tariff book (July 2026) | https://www.gov.il/BlobFolder/generalpage/tarriffbook/he/sefer_tariff_07_2026.pdf | Table 5.3-1 household rate, table 5.4-1 fixed charges, tables 5.1-1 and 5.2-1 time-of-use hours and rates |
| Electricity Authority switching guide | https://www.gov.il/BlobFolder/generalpage/madrich_mahavr_mesapkim/he/Files_Tzarchanut_madrich_mahavar_mesapkim_09_2025.pdf | Switching steps, timelines, returning to IEC |
| Super Power plans | https://super-power.co.il/ | Percentages, hours, days |
| Cellcom Energy plans | https://cellcom.co.il/production/Private/1/energy3/ | Percentages, hours, days |
| Bezeq energy plans | https://www.bezeq.co.il/benergy/ | Percentages, hours, holiday exclusion |
| HOT energy plan terms | https://www.hot.net.il/media/ehdhftdj/taknon-hot-energy-nov-2026.pdf | Plans, discount base, solar exclusion |
| IEC voluntary time-of-use tariff | https://www.iec.co.il/content/tariffs/contentpages/taozb-private | Eligibility, one-year minimum, meter fee, holidays |

## Troubleshooting

### Error: "No data header found"
Cause: the file is not the 15-minute export, or it was re-saved by a spreadsheet that renamed columns.
Solution: ask for the original emailed file from the IEC personal area (מצב צריכה עדכני, then לפי תקופה). Do not ask the user to retype it.

### The ranking looks wrong for a solar home
Cause: the file's feed-in column is non-zero and the ranking uses consumption only.
Solution: present the result as indicative and tell the user to confirm with the supplier; this skill does not model net metering.

### A supplier's page shows a different percentage
Cause: plans change; the bundled table is dated.
Solution: edit a copy of `plans.json` with the current figure and `fetched_at`, re-run with `--plans`, and tell the user which figure you used.
