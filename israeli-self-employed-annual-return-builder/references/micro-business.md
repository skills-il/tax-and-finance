# Micro-business (osek zair, עסק זעיר)

All amounts in NIS. Sources: Income Tax Ordinance sections 87B to 87G, Kol-Zchut "עסק זעיר",
the gov.il micro-business reporting service, the official Form 1301 for 2025, and the ITA
representatives' extension notice of 28.4.2026. Claims are in evidence.json.

## What it is

A self-employed individual whose annual turnover (not profit) does not exceed the osek patur
ceiling: 120,000 for 2025, 122,833 for 2026.

- Instead of actual expenses, 30% of turnover is deducted (section 87D(a)). The system computes
  taxable income as 70% of turnover.
- Sections 17 to 27 (ordinary expense deductions) do not apply, except 17(5a) (keren hishtalmut).
- Section 47A does not apply: there is NO 52% Bituach Leumi deduction on this route.
- The script assumes the pension deduction and credit (sections 47 and 45A) still apply, since
  section 87D names only 17 to 27 and 47A. Confirm with the accountant.
- War compensation (for example Swords of Iron indirect-damage compensation) counts as turnover.
  Reserve-duty pay and maternity pay do not.

## Who cannot use it

The 30% deduction is not available if, in the tax year, the person:

- employs workers;
- does not keep admissible books (books from earlier years were not approved);
- had business income that is not from personal exertion;
- received part of the business income from their own employer;
- had income attributed from a transparent company;
- received more than 25% of the business income from a relative, or from someone who employed them
  during the previous three tax years;
- is a controlling shareholder in a closely held company (חברת מעטים).

The script cannot check these. It prints the micro-business comparison only when the VAT status is
osek patur and the turnover is within the ceiling, and leaves eligibility to the user and the
accountant.

## Registration and lock-in

- An osek patur is registered as a micro-business owner automatically and may ask to cancel it, by
  the filing date or within the return (section 87C). Others apply online.
- Section 87E(b): someone who took the 30% deduction in one year, and the next year had business
  income but did not take it, cannot take it in the two tax years after that.

## Reporting for 2025

- The short summary report (דיווח מסכם, file type 44) for 2025 can be filed until **31.8.2026**
  (gov.il extension for 2025 only; Kol-Zchut states the same date). In later years the date is
  31.03 of the following year.
- A micro-business owner who does not report the actual turnover by that date is moved to a regular
  business and must file a full annual return.
- The representatives' arrangement counts a type-44 summary report as filed only if it is
  transmitted by the statutory date; otherwise a full return is required.
- A micro-business owner who is also salaried and did not do the online tax coordination at the
  start of the year files a regular Form 1301 and marks the micro-business status on the form.

## On Form 1301 (2025)

Section A has two boxes, named here by label (no field code is printed next to them):

- "הנני בעל עסק זעיר העומד בתנאים לקבלת ניכוי הוצאות בגובה 30%" (I am a micro-business owner who
  meets the conditions for the 30% expense deduction).
- "למרות שנרשמתי כבעל עסק זעיר, אבקש בשנת מס זו שלא להחיל עליי את כללי בעל עסק זעיר" (although
  registered as a micro-business owner, I ask not to apply the micro-business rules this year).

## Which route is cheaper

Compare the regular route (actual profit, minus the 52% Bituach Leumi deduction) with the micro
route (70% of turnover, no Bituach Leumi deduction). The micro route tends to win when the real
recognised expenses are well below 30% of turnover; with higher real expenses the regular route
wins. The script runs both and prints the two totals. Remember the lock-in before switching.
