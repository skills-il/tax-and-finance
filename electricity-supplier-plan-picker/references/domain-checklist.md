# Domain Coverage Checklist: electricity-supplier-plan-picker

Generated: 2026-11-30 from the Electricity Authority tariff book (July 2026), the Authority's supplier-switching guide (09/2025), each supplier's own plan page or terms, the Time Determination Law, and TheMarker's supplier guide (taxonomy only, never as the cited value).

## Must cover (core)
- [x] Discount base is the regulated household variable rate only; fixed charges unchanged. Sources: HOT terms (Nov 2026), Bezeq plan page, Amisragas page, Partner page footer.
- [x] Regulated household variable rate 53.83 ag/kWh before VAT from 1.7.2026 (table 5.3-1), VAT 18%. Source: tariff book July 2026.
- [x] Every household plan currently offered, per supplier, with percentage, hours, days, smart-meter requirement, conditions. Sources: each supplier's page (see plans.json).
- [x] Day filter: Sunday-Thursday plans give nothing on Friday and Saturday (includes Cellcom's all-hours 7.5%).
- [x] Overnight window ownership: "23:00 to 07:00 the next morning" belongs to the start day (Bezeq, Partner, Super Power wording).
- [x] Holiday exclusion on Bezeq day and night plans ("למעט ערבי וימי חג כקבוע בהסכם ההתקשרות").
- [x] Conditional plans (HOT/NEXT TV customers; Amisragas gas customers) not ranked unless the user qualifies.
- [x] Step-up plan (Partner fixed 5/6/7%).
- [x] IEC voluntary time-of-use tariff for uniform-tariff households: rates (table 5.2-1 low voltage), hour clusters (table 5.1-1), holiday treatment, higher fixed charges, one-year minimum, meter fee. Sources: tariff book, IEC voluntary TOU page, Authority criterion 31(b). (The book's heading 5.5 for household TOU is empty; the voluntary arrangement lives in tables 5.1-1 and 5.2-1. An earlier draft wrongly read the empty heading as 'no household TOU'.)
- [x] File format: UTF-8 with BOM, ~12 header lines with personal fields, data header, 15-minute rows, DD/MM/YYYY, leading-dot kWh values.
- [x] Validation: gaps, duplicates, partial days, negative and empty values, multiple meters.
- [x] Daylight saving: wall-clock stamps; spring missing hour zero-filled, autumn repeated hour summed; sensitivity shown. Source: Time Determination Law (period rule) and the observed export.
- [x] Solar feed-in column: flagged, ranking on consumption only.
- [x] Switching procedure and timelines (14 business days, 1st of next month; 3 business days for smart meters from 1.1.2027; return to IEC any time). Source: Authority guide.
- [x] Statutory reduced-rate entitlement survives switching. Source: Authority guide.
- [x] Privacy: header personal fields never printed or stored.

## Should cover (advanced)
- [x] Annualisation and season bias for files shorter than a year.
- [x] Near-tie handling (top two within 5%).
- [x] Monthly breakdown for the top plans.
- [x] Supplier fees: amounts reported by TheMarker (Pazgas operation fee, Partner standing-order fee) shown per plan with an 'if that fee applies' figure, not deducted unless confirmed (--fee). Not verified on the suppliers' own pages.
- [x] Supplier exclusions visible in the file: HOT excludes solar meters, TOU meters and several meters per contract; such plans are not ranked.
- [x] Meter type: only consumption-meter rows are counted; duplicates are deduplicated per meter.

## Out of scope (explicit)
- Net metering and solar generation payments: stay with IEC per the Authority guide; the skill warns instead of modelling them.
- Customers already on TOU, and the general (כללי) tariff: supplier plans differ; HOT excludes TOU meters and Bezeq asks TOU customers to request a separate offer.
- Eilat VAT treatment: not modelled; --vat lets the agent use the rate shown on the user's bill.
- Basic-meter homes: no interval data to simulate; they can join flat-discount plans only.
- Green-electricity plans: not found among current household plans on the suppliers' pages on 2026-11-29.
- Pazgas club credit (צוברים): a credit in an app, not a bill discount.
- Fixed-charge amounts per connection size: unchanged by any supplier, so they do not affect the ranking.

## Known bad figures
- Reading the July 2026 tariff book's empty heading 5.5 ("תעו"ז לסקטור הביתי") as "no household TOU": wrong, see tables 5.1-1 and 5.2-1 and criterion 31(b).
- Reading table 5.4-1 fixed charges as per two months: the unit header is ₪ per month; the frequency column only says the bill is bimonthly.
- Pazgas "5% קבוע" (sign-up form on the same page that shows the 6% plan card). Conflict flagged in plans.json.

## Authoritative sources
- https://www.gov.il/BlobFolder/generalpage/tarriffbook/he/sefer_tariff_07_2026.pdf (rate, fixed charges, empty household TOU section)
- https://www.gov.il/BlobFolder/generalpage/madrich_mahavr_mesapkim/he/Files_Tzarchanut_madrich_mahavar_mesapkim_09_2025.pdf (switching)
- https://he.wikisource.org/wiki/חוק_קביעת_הזמן (daylight-saving period)
- https://www.iec.co.il/content/tariffs/contentpages/taozb-private (voluntary TOU terms)
- https://www.gov.il/BlobFolder/policy/63704/he/Files_Hachlatot_nisp_d_63704_akov.pdf (criterion 31, voluntary TOU)
- Supplier pages listed in plans.json
