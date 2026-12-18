# Changelog

## 1.0.0 (2026-12-17)

- First release. Says whether osek murshe is mandatory (current ceiling, regulation 13 list,
  full-year turnover rule) and, when it is not, lays out both paths; ordered registration checklist
  for VAT, income tax and Bituach Leumi, pre-filled details sheet, and a dated first-year calendar.
- `scripts/osek_plan.py` writes the pack as Markdown and the calendar as `.ics` (one file per path
  when patur is possible), in English or Hebrew, offline.
- Figures as of 2026-12-18. The 2027 reporting and payment dates are the Tax Authority table
  published 13.10.2026. The 2027 patur ceiling and 2027 Bituach Leumi figures are not in the
  skill's sources; the script falls back to 2026 and warns.
- Covers the micro-business track for patur and murshe (30% deemed expenses), the mandatory pension
  deposit for the self-employed, zero-rated services to a foreign client (the main conditions, marked as not exhaustive), the withholding
  certificate, a salary that ends mid-year, age-based Bituach Leumi rates and the unemployment
  benefit pointer.
- The script never outputs a patur verdict. A "yes" to the regulation 13 list (including the
  regulation 6A services), a "yes" to the separate regulation 13(4) group-classes question, or
  turnover above the ceiling makes murshe mandatory. For a start year after 2026, turnover up to 5%
  above the 2026 ceiling gives "patur possible" rather than mandatory murshe, since the ceiling is
  updated each January. Otherwise the result is "PATUR POSSIBLE, CONFIRM FIRST": ask the VAT office
  before filing anything (in person, through its gov.il contact details or a representative linked
  to Sha'am), and file the online patur request only after it confirms, since filing it declares
  the business is not on the list; with the patur path and the murshe path side by side, each with its own
  checklist and calendar file. A keyword check on the occupation text only adds an "expect murshe"
  warning line; it never changes the result. Considerations for choosing murshe anyway are
  information, not a verdict.
- The annual-return date follows the online-filing duty (31 May when income is above the
  2026 thresholds from Kovetz Takanot 12173, or well above them in a later year, since they are
  updated each January; 30 April below; both dates near the threshold
  or when the spouse's income is unknown) and the retirement-age exemption. The calendar covers the
  first 12 months of activity in full. The pack includes receipts, tax invoices and allocation
  numbers per path.
- A late start gets the next year's patur and micro-business rows. With employees, a short employer
  block and monthly withholding rows from the published tables. No withholding certificate item when
  all clients are abroad.
