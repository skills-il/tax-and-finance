#!/usr/bin/env python3
"""osek_plan.py: opening-a-business pack for a new Israeli osek (patur or murshe).

Reads the user's intake (JSON file or CLI flags) and decides ONLY whether osek murshe is
mandatory (a "yes" to the regulation 13 list, or turnover above the ceiling). It never
decides patur: otherwise the result is "patur possible, confirm first", with both paths.
It writes:
  * osek_pack.md        summary memo, ordered registration checklist per authority,
                        pre-filled details sheet, dated first-year calendar
  * osek_calendar.ics   mandatory murshe: the deadlines as iCalendar (one VEVENT each)
  * osek_calendar_patur.ics / osek_calendar_murshe.ics   patur possible: one per path

Python 3 standard library only. No network access. Every constant below names the
evidence.json claim_id it comes from; the figures are the ones in force on the date
the skill was written (2026-12-17). Amounts change every January: when a year is not
in a table the script falls back to the latest known year and says so in the output.

Usage:
  python3 osek_plan.py --example                 # run the built-in example
  python3 osek_plan.py --template > intake.json  # print an empty intake template
  python3 osek_plan.py --input intake.json --out ./pack [--lang he]
  python3 osek_plan.py --start 2027-02-01 --monthly-turnover 7000 --profession "graphic designer" --reg13 no
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import uuid

# ---------------------------------------------------------------------------
# Constants (each traced to evidence.json)
# ---------------------------------------------------------------------------

# Osek patur turnover ceiling by year (VAT Law section 1).
# 2026: ITA "amounts and rates in VAT" table, claim patur-ceiling-2026.
# 2025: Kol Zchut (secondary), claim patur-ceiling-2025.
PATUR_CEILING = {2025: 120000, 2026: 122833}

# Bimonthly VAT reporting threshold (VAT Law section 67A(2)).
# 2026: claim bimonthly-2026 (ITA guide + amounts table).
# 2027: claim bimonthly-2027 (Kol Zchut, secondary).
BIMONTHLY_THRESHOLD = {2026: 1775000, 2027: 1805000}

# VAT rate, claim vat-rate-18. Expressed as a fraction for the input-VAT share.
VAT_RATE = 0.18

# Bituach Leumi (BTL) self-employed figures for 2026.
# claims btl-rate-reduced, btl-rate-full, btl-rate-numbers, btl-min-income,
# btl-circ-min-adv, btl-circ-max-adv, btl-circ-max, btl-def-6885, btl-def-12h.
BTL = {
    2026: {
        "reduced_band": 7703,      # monthly income taxed at the reduced rate
        "reduced_rate": 0.077,     # national insurance 4.47 + health 3.23
        "full_rate": 0.18,         # national insurance 12.83 + health 5.17
        "max_income": 51910,       # monthly ceiling for contributions
        "min_income": 3442,        # minimum monthly income base
        "min_advance": 265,        # minimum monthly advance
        "max_advance": 8550,       # maximum monthly advance
        "def_income_50": 6885,     # 50 percent of the average wage
        "def_income_15": 2065,     # 15 percent of the average wage
    }
}

# Allocation-number threshold for tax invoices from 01.06.2026, claim alloc-5000.
ALLOCATION_THRESHOLD = 5000

# Published due dates for VAT periodic reports and income tax advances, keyed by the
# LAST month of the reporting period. 2026: ITA table of 15.10.2025 (claims dates-2026-*).
# 2027: ITA table published 13.10.2026, pa131026-1 (claims dates-2027-*). A bimonthly
# report uses the date of its second month. Years not listed here are COMPUTED: the
# statutory 15th, moved past a Fri/Sat/Sun to Monday (claims dates-15th, dates-weekend),
# and the output flags every computed row.
PUBLISHED_DUE = {
    (2026, 1): dt.date(2026, 2, 16), (2026, 2): dt.date(2026, 3, 16),
    (2026, 3): dt.date(2026, 4, 27), (2026, 4): dt.date(2026, 5, 18),
    (2026, 5): dt.date(2026, 6, 15), (2026, 6): dt.date(2026, 7, 15),
    (2026, 7): dt.date(2026, 8, 17), (2026, 8): dt.date(2026, 9, 24),
    (2026, 9): dt.date(2026, 10, 19), (2026, 10): dt.date(2026, 11, 16),
    (2026, 11): dt.date(2026, 12, 15), (2026, 12): dt.date(2027, 1, 18),
    (2027, 1): dt.date(2027, 2, 15), (2027, 2): dt.date(2027, 3, 18),
    (2027, 3): dt.date(2027, 4, 15), (2027, 4): dt.date(2027, 5, 24),
    (2027, 5): dt.date(2027, 6, 17), (2027, 6): dt.date(2027, 7, 15),
    (2027, 7): dt.date(2027, 8, 16), (2027, 8): dt.date(2027, 9, 15),
    (2027, 9): dt.date(2027, 10, 28), (2027, 10): dt.date(2027, 11, 15),
    (2027, 11): dt.date(2027, 12, 15), (2027, 12): dt.date(2028, 1, 17),
}

# Mandatory pension deposit for the self-employed (Kol Zchut, claims pension-*):
# ages 21 to 60, registered as a VAT dealer for at least 6 months of the tax year,
# 4.45% of income up to half the average wage, 12.55% from there up to the average
# wage, deposited by the end of the tax year. Fine of 500 after a 90-day notice where
# income is above 77,326.2 (2026).
PENSION = {
    2026: {"half_avg": 82614, "avg": 165228, "low_rate": 0.0445, "high_rate": 0.1255,
           "fine_income": 77326.2, "fine": 500},
}
PENSION_MIN_AGE, PENSION_MAX_AGE = 21, 60

# Bituach Leumi: different rates apply under 18 and from retirement age (67 for men,
# 62 to 65 for women by birth date), claims btl-age-rates, btl-retirement-age.
BTL_MIN_AGE, BTL_RETIREMENT_FLOOR = 18, 62

# Online annual return (Income Tax Ordinance s.131(b2), regulations on exemption from
# filing an online self-employed report, reg. 1(1)): an individual with income from
# business, salary or s.2(8) files ONLINE unless his own income from those sources AND
# his total taxable income are each up to the threshold, his spouse's such income is up
# to it too, and the couple's total taxable income is up to the joint figure. Required
# to file online -> 31 May (s.132(b)(1a)); otherwise 30 April. An update notice is
# published each January; the one for 2026 (Kovetz Takanot 12173, 31.12.2025) left the
# amounts at 95,820 / 191,640 (claims online-2026-own, online-2026-joint, it-annual-may31-law).
ONLINE_FILING_THRESHOLD = {2026: 95820}
CEILING_BAND = 1.05  # start year with no published ceiling: up to 5% above the newest one, both paths
ONLINE_FAR_ABOVE = 1.05  # indexation band: within 5% above the newest threshold, show both dates
ONLINE_FILING_JOINT = {2026: 191640}

# Micro-business: shortened report deducts 30% of turnover as expenses (claim
# micro-report-30pct).
MICRO_DEEMED_EXPENSE = 0.30

# Regulation 13 of the VAT (Registration) Regulations: occupations that must register
# as osek murshe whatever the turnover (claims reg13-1 .. reg13-7-8).
#
# The script never decides patur. It decides only that murshe is MANDATORY: the user
# answered "yes" to the full list below (REG13_LIST, including the regulation 6A services),
# or the annualised turnover is above the ceiling. Every other case is "patur possible,
# confirm first" with both paths laid out. REG13_KEYWORDS only adds a visible warning line
# to that result ("looks like a listed activity: expect murshe"); it never changes it.
REG13_LIST = [
    ("(1)", "אגרונום, אדריכל, הנדסאי, חוקר פרטי, טוען רבני, טכנאי, טכנאי שיניים, יועץ לארגון, יועץ לניהול, יועץ מדעי, יועץ מס, כלכלן, מהנדס, מודד, מנהל חשבונות, מתורגמן, סוכן ביטוח, עורך דין, רואה חשבון או שמאי, בעל מעבדה כימית או רפואית",
     "agronomist, architect, practical engineer, private investigator, rabbinical pleader, technician, dental technician, organisation consultant, management consultant, scientific consultant, tax consultant, economist, engineer, surveyor, bookkeeper, interpreter, insurance agent, lawyer, accountant or appraiser, owner of a chemical or medical lab (feminine forms included)"),
    ("(1)", "וכן עוסקים שעיסוקם מתן שירותים מהסוגים שבתקנה 6א(א)(1), ולגבי אותם שירותים בלבד: מופע אמנותי (לרבות הנחיה במופע); בניית תפאורה או הכנתה; הכנת מבחנים, בדיקתם וניהולם; הרצאה, הוראה, הדרכה, תרגול או השתתפות במופע; כתבנות או קצרנות; תרגום בכתב או בעל פה; כתיבה או עריכה; פישור; חברות בוועדות. כל זכות מציגה את זה ככלל למי שעיקר הכנסתו ממשכורת, ונוסח התקנה לא אומר את זה. נותנים אחד מהשירותים האלה? מבררים מול משרד מע\"מ לפני שבוחרים עוסק פטור",
     "also dealers whose business is giving the services listed in regulation 6A(a)(1), for those services only: artistic performance (including hosting); building or preparing a stage set; preparing, marking and running exams; lecturing, teaching, instruction, training or taking part in a performance; typing or stenography; written or oral translation; writing or editing; mediation; membership of statutory committees. Kol Zchut presents this as a rule for people whose main income is a salary; the regulation text does not say so. Giving one of these services? Confirm with the VAT office before choosing patur"),
    ("(2)", "רופא, לרבות פסיכולוג, פיזיותרפיסט, רופא וטרינר, רופא שיניים או מרפא שיניים",
     "doctor, including psychologist, physiotherapist, veterinarian, dentist or dental practitioner"),
    ("(3)", "בעל בית ספר לנהיגה", "owner of a driving school"),
    ("(4)", "בעל בית ספר, לרבות גן ילדים, שאינו מלכ\"ר; וכן הדרכה מקצועית, עיונית או מעשית, לרבות אמנויות וספורט, לקבוצות של חמישה תלמידים לפחות (חוץ מהדרכה מקרית של עד שלושים ימים בשנה)",
     "owner of a school, including a kindergarten, that is not a non-profit; also vocational, theoretical or practical instruction, including arts and sports, to groups of at least five students (except incidental instruction of up to thirty days a year)"),
    ("(5)", "סוחר מקרקעין או מתווך מקרקעין", "real-estate dealer or broker"),
    ("(6)", "סוחר רכב ומתווך רכב", "vehicle dealer and vehicle broker"),
    ("(7)-(8)", "חברה, אגודה שיתופית", "a company or a cooperative society"),
]

REG13_KEYWORDS = [
    ("agronomist", ["agronom", "אגרונום", "אגרונומ"]),
    ("architect", ["architect", "אדריכל"]),
    ("practical engineer", ["practical engineer", "הנדסאי"]),
    ("private investigator", ["investigat", "detective", "חוקר פרטי", "חוקרת פרטית", "חקיר", "בלש"]),
    ("rabbinical pleader", ["rabbinical", "טוען רבני", "טוענת רבנית"]),
    ("technician", ["technician", "טכנאי"]),
    ("organisation or management consultant", ["management consult", "organisation consult", "organization consult",
                                               "business consult", "business advis", "strategy consult",
                                               "יועץ לארגון", "יועצת לארגון", "יועץ לניהול", "יועצת לניהול",
                                               "יועץ ארגוני", "יועצת ארגונית", "ייעוץ ארגוני", "ייעוץ עסקי",
                                               "יועץ עסקי", "יועצת עסקית", "ייעוץ ניהולי", "יועץ ניהולי", "יועצת ניהולית",
                                               "ייעוץ אסטרטגי", "יועץ אסטרטגי", "יועצת אסטרטגית"]),
    ("scientific consultant", ["scientific consult", "יועץ מדעי", "יועצת מדעית"]),
    ("tax consultant", ["tax consult", "tax advis", "tax practition", "tax prepar", "יועץ מס", "יועצת מס", "ייעוץ מס"]),
    ("economist", ["economist", "economic consult", "כלכלן", "ייעוץ כלכלי", "יועץ כלכלי", "יועצת כלכלית"]),
    ("engineer", ["engineer", "מהנדס", "הנדסת", "הנדסי"]),
    ("surveyor", ["surveyor", "surveying", "מודד", "מדידות", "מדידה"]),
    ("bookkeeper", ["bookkeep", "book keep", "accounting", "מנהל חשבונות", "מנהלת חשבונות", "הנהלת חשבונות", "הנהח\"ש",
                    "מנהל פנקסים", "מנהלת פנקסים", "הנהלת פנקסים", "חשבונאות", "חשבונאי"]),
    ("interpreter", ["interpret", "מתורגמן", "תרגום בעל פה", "תרגום סימולטני"]),
    ("insurance agent", ["insurance agent", "insurance broker", "סוכן ביטוח", "סוכנת ביטוח", "סוכנות ביטוח"]),
    ("lawyer", ["lawyer", "attorney", "advocate", "solicitor", "legal counsel", "legal service", "legal advi",
                "law practice", "law firm", "law office",
                "notary", "נוטריון", "עורך דין", "עורכת דין", "עורכי דין", "עו\"ד", "עוה\"ד", "עריכת דין", "משרד עורכי דין",
                "שירותים משפטיים", "שירות משפטי", "ייעוץ משפטי", "יועץ משפטי", "יועצת משפטית"]),
    ("accountant", ["accountant", "cpa", "chartered account", "רואה חשבון", "רואת חשבון", "רואי חשבון", "רו\"ח"]),
    ("appraiser", ["apprais", "valuer", "valuation", "loss adjust", "שמאי", "שמאית", "שמאות"]),
    ("chemical or medical lab", ["laborator", " lab ", "מעבדה"]),
    ("physician", ["doctor", "physician", "medical", "רופא", "רופאה", "therap", "תרפיסט", "קלינאי", "פסיכותרפ"]),
    ("psychologist", ["psycholog", "פסיכולוג"]),
    ("physiotherapist", ["physiotherap", "physical therap", "פיזיותרפ"]),
    ("veterinarian", ["veterinar", "vet clinic", "וטרינר"]),
    ("dentist", ["dentist", "dental", "שיניים"]),
    ("driving school", ["driving school", "driving instruct", "driving lesson", "בית ספר לנהיגה", "מורה לנהיגה", "מורה נהיגה",
                        "שיעורי נהיגה", "לימוד נהיגה"]),
    ("school or kindergarten", ["kindergarten", "preschool", "nursery", "daycare", "day care", "school",
                                "גן ילדים", "גננת", "בית ספר", "צהרון", "פעוטון", "מעון"]),
    ("real estate dealer or broker", ["real estate", "real-estate", "realtor", "estate agent", "property broker",
                                      "property flip", "flipping", "מתווך", "מתווכת", "תיווך", "נדל\"ן", "נדלן", "מקרקעין", "שיווק דירות", "סוכן נדל", "סוכנת נדל"]),
    ("vehicle dealer or broker", ["car dealer", "car broker", "vehicle dealer", "auto dealer", "car sales", "used car",
                                  "סוחר רכב", "סוחרת רכב", "מתווך רכב", "יבוא רכב", "מכירת רכב", "רכבים", "טרייד אין"]),
    # Regulation 13(4) also covers vocational, arts or sports instruction to groups of
    # at least five students (except incidental instruction of up to 30 days a year).
    ("group instruction (reg. 13(4))", ["instructor", "teacher", "trainer", "coach", "pilates", "yoga", "fitness",
                                        "group class", "classes", "lesson", "workshop", "dance", "martial art",
                                        "crossfit", "cross fit", "zumba", "bootcamp",
                                        "מדריך", "מדריכה", "מורה", "מאמן", "מאמנת", "פילאטיס", "יוגה", "כושר",
                                        "חוג", "סדנ", "ריקוד", "אומנויות לחימה", "קבוצ", "שיעורים", "קרוספיט", "זומבה"]),
]

# Regulation 13(1) also covers dealers giving regulation 6A(a)(1) services, for those
# services only (claims reg13-1, reg6a-services). Kol Zchut reads it as a salaried-provider
# rule; the text does not. The skill does not resolve that; the VAT office does.
REG13_KEYWORDS.append(("regulation 6A service (reg. 13(1))", [
    "lectur", "teach", "tutor", "lesson", "instruct", " train", "coach", "mentor", "translat", "interpret",
    " writ", "copywrit", " edit", "proofread", "perform", "stage set", "set design", " exam", "typing",
    "typist", "stenograph", "mediat", "committee",
    "הרצא", "מרצה", "הורא", "מורה", "שיעור", "הדרכ", "מדריך", "מדריכה", "תרגול", "מתרגל", "מאמן", "מאמנת", "אימון",
    "תרגום", "מתרגם", "מתורגמן", "כתיב", "כותב", "קופירייט", "עריכ", "עורכת", "עורך תוכן", "עורך וידאו",
    "מופע", "הנחיה", "מנחה", "תפאורה", "מבחנ", "בחינות", "כתבנ", "קצרנ", "פישור", "גישור", "מגשר", "ועדה", "ועדות",
]))

REG13_LABEL_HE = {
    "agronomist": "אגרונום", "architect": "אדריכל", "practical engineer": "הנדסאי",
    "private investigator": "חוקר פרטי", "rabbinical pleader": "טוען רבני", "technician": "טכנאי",
    "organisation or management consultant": "יועץ לארגון או לניהול", "scientific consultant": "יועץ מדעי",
    "tax consultant": "יועץ מס", "economist": "כלכלן", "engineer": "מהנדס", "surveyor": "מודד",
    "bookkeeper": "מנהל חשבונות", "interpreter": "מתורגמן", "insurance agent": "סוכן ביטוח",
    "lawyer": "עורך דין", "accountant": "רואה חשבון", "appraiser": "שמאי",
    "chemical or medical lab": "מעבדה כימית או רפואית", "physician": "רופא", "psychologist": "פסיכולוג",
    "physiotherapist": "פיזיותרפיסט", "veterinarian": "רופא וטרינר", "dentist": "רופא שיניים",
    "driving school": "בית ספר לנהיגה", "school or kindergarten": "בית ספר או גן ילדים",
    "real estate dealer or broker": "סוחר או מתווך מקרקעין", "vehicle dealer or broker": "סוחר או מתווך רכב",
    "group instruction (reg. 13(4))": "הדרכה לקבוצות (תקנה 13(4))",
    "regulation 6A service (reg. 13(1))": "שירות מתקנה 6א (תקנה 13(1))",
}


def suggestion_text(labels, he):
    return ", ".join((REG13_LABEL_HE.get(x, x) if he else x) for x in labels)


# Services under the salaried-provider rule (claims salaried-6a-exception, salaried-6a-list).
SALARIED_6A_KEYWORDS = [
    "lectur", "teach", "tutor", "translat", "writ", "edit", "perform", "stage",
    "set design", "exam", "typing", "stenograph", "mediat", "committee", "insurance agent",
    "הרצא", "הורא", "הדרכ", "תרגו", "כתיב", "עריכ", "מופע", "פישור", "סוכן ביטוח",
]

EXAMPLE_INTAKE = {
    "name": "Noa Levi",
    "id_number": "",
    "private_address": "12 Herzl St, Haifa",
    "phone": "050-0000000",
    "email": "noa@example.com",
    "business_name": "Noa Design",
    "activity": "Freelance graphic design for small businesses",
    "profession": "graphic designer",
    "reg13_profession": False,
    "start_date": "2027-02-01",
    "expected_monthly_turnover": 7000,
    "expected_monthly_expenses": 800,
    "hours_per_week": 25,
    "age": 34,
    "clients": "mostly_business",
    "foreign_clients": "none",
    "salaried_too": True,
    "monthly_salary": 9000,
    "salary_end_date": None,
    "main_income_is_salary": True,
    "premises": "home",
    "employees": False,
    "income_from_own_employer": False,
    "over_25pct_from_relative_or_recent_employer": False,
    "micro_business": None,
    "equipment_purchases_incl_vat": 11800,
    "married_living_separately": False,
    "btl_standing_order": True,
}

# Template: every field empty. reg13_profession: true (yes, on the list: murshe is mandatory),
# false (no) or null (unsure). With false or null the result is "patur possible, confirm
# first", never patur.
TEMPLATE = {k: None for k in EXAMPLE_INTAKE}
TEMPLATE["reg13_profession"] = "true | false | null  (is the occupation, or any activity, on the regulation 13 list, including the regulation 6A services? see references/barred-professions.md; true = murshe is mandatory; false or null = patur possible, confirm with the VAT office first)"
TEMPLATE["group_classes_5plus"] = "true | false | null  (will you run a school, including classes, giving vocational, theoretical or practical instruction, including arts or sport, to groups of at least five students, beyond incidental instruction of up to 30 days a year? regulation 13(4): true = murshe is mandatory)"
TEMPLATE["spouse_income_annual"] = "null | spouse's expected annual income from work or business (decides online filing: 31 May or 30 April)"
TEMPLATE["online_filing_required"] = "null | true | false  (leave null to let the script estimate it)"
TEMPLATE["has_spouse"] = "null | true | false  (online-filing exemption looks at the spouse's income and age)"
TEMPLATE["spouse_age"] = "null | spouse's age"
TEMPLATE["reached_retirement_age"] = "null | true | false  (only needed at ages 62 to 66: retirement age is 67 for men, 62 to 65 for women by birth date)"
TEMPLATE["spouse_reached_retirement_age"] = "null | true | false"
TEMPLATE["double_entry_books"] = "null | true  (double-entry books also move the annual return to 31 May)"
TEMPLATE["clients"] = "private | mostly_business | mixed"
TEMPLATE["foreign_clients"] = "none | some | all"
TEMPLATE["premises"] = "home | rented | owned"
TEMPLATE["salary_end_date"] = "null | YYYY-MM-DD (last day of the salaried job, if it ends)"
TEMPLATE["micro_business"] = "null | true | false  (null: automatic for patur, regular track for murshe)"


def normalise_template_values(intake):
    """Treat unedited template placeholders as empty."""
    for k, v in list(intake.items()):
        if isinstance(v, str) and k in TEMPLATE and v == TEMPLATE[k]:
            intake[k] = None
    return intake


# ---------------------------------------------------------------------------
# Labels (English / Hebrew)
# ---------------------------------------------------------------------------

L = {
    "en": {
        "title": "Business opening pack",
        "memo": "1. Is osek murshe mandatory? Summary",
        "checklist": "2. Registration checklist (in this order)",
        "sheet": "3. Details sheet (copy into each form)",
        "calendar": "4. First-year deadline calendar",
        "warnings": "5. Check before you rely on this",
        "patur": "osek patur", "murshe": "osek murshe (mandatory)",
        "possible": "PATUR POSSIBLE, CONFIRM FIRST",
        "path_patur": "If the VAT office confirms patur", "path_murshe": "If not, or if you choose murshe",
        "result": "Result", "rule": "Driving rule", "why": "To weigh (information, not a verdict)",
        "annualised": "Expected annual turnover (annualised)",
        "ceiling": "Patur ceiling used", "headroom": "Headroom under the ceiling",
        "input_vat": "VAT inside planned equipment purchases (reclaimable only as murshe)",
        "freq": "VAT reporting frequency (murshe)", "monthly": "monthly", "bimonthly": "every two months",
        "btl": "Bituach Leumi monthly advance estimate",
        "btl_status": "BTL status", "btl_self": "self-employed (meets the definition)",
        "btl_not": "does not meet the self-employed definition: treated as income not from work; ask BTL",
        "date": "Date", "authority": "Authority", "what": "What",
        "field": "Field", "value": "Value", "fill": "to fill",
        "disclaimer": "An automatic calculation and plan for personal preparation only. Not tax advice and not a filed return. The binding decisions are the Tax Authority's and Bituach Leumi's.",
    },
    "he": {
        "title": "חבילת פתיחת עסק",
        "memo": "1. האם חובה להירשם כעוסק מורשה? סיכום",
        "checklist": "2. רשימת רישום (לפי הסדר)",
        "sheet": "3. דף פרטים (להעתקה לכל טופס)",
        "calendar": "4. לוח מועדים לשנה הראשונה",
        "warnings": "5. לבדוק לפני שסומכים על זה",
        "patur": "עוסק פטור", "murshe": "עוסק מורשה (חובה)",
        "possible": "ייתכן עוסק פטור, צריך לאשר קודם",
        "path_patur": "אם משרד מע\"מ מאשר עוסק פטור", "path_murshe": "אם לא, או אם בוחרים עוסק מורשה",
        "result": "תוצאה", "rule": "הכלל", "why": "שיקולים (מידע, לא הכרעה)",
        "annualised": "מחזור שנתי צפוי (בחישוב שנתי)",
        "ceiling": "תקרת עוסק פטור שהופעלה", "headroom": "מרווח מתחת לתקרה",
        "input_vat": "המע\"מ שבתוך רכישות הציוד המתוכננות (אפשר לקזז רק כעוסק מורשה)",
        "freq": "תדירות דיווח למע\"מ (עוסק מורשה)", "monthly": "כל חודש", "bimonthly": "כל חודשיים",
        "btl": "הערכת מקדמה חודשית לביטוח לאומי",
        "btl_status": "מעמד בביטוח לאומי", "btl_self": "עצמאי (עומד בהגדרה)",
        "btl_not": "לא עומד בהגדרת עצמאי: ייחשב כבעל הכנסה שלא מעבודה, כדאי לברר מול ביטוח לאומי",
        "date": "תאריך", "authority": "גוף", "what": "מה",
        "field": "שדה", "value": "ערך", "fill": "למלא",
        "disclaimer": "חישוב ותוכנית אוטומטיים להתארגנות אישית בלבד. אינו ייעוץ מס ואינו דוח שהוגש. ההחלטות המחייבות הן של רשות המסים ושל ביטוח לאומי.",
    },
}

AUTH = {
    "en": {"vat": "VAT (Tax Authority)", "it": "Income tax (assessing office)", "btl": "Bituach Leumi", "all": "All"},
    "he": {"vat": "מע\"מ (רשות המסים)", "it": "מס הכנסה (פקיד השומה)", "btl": "ביטוח לאומי", "all": "כולם"},
}

# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


def year_value(table, year, warnings, what):
    """Value for `year`, else the latest known year with a warning."""
    if year in table:
        return table[year]
    known = max(k for k in table if k <= year) if any(k <= year for k in table) else min(table)
    warnings.append((f"{what[0]}: no published figure for {year} in this skill; used the {known} value. "
                     f"Check the current figure before registering.",
                     f"{what[1]}: אין בסקיל נתון שפורסם לשנת {year}, ולכן נלקח הנתון של {known}. "
                     f"לבדוק את הסכום העדכני לפני הרישום."))
    return table[known]


def annualised_turnover(intake):
    """Regulation 14(b): a new dealer's turnover is the estimate for a full year."""
    if intake.get("expected_annual_turnover"):
        return float(intake["expected_annual_turnover"])
    return float(intake.get("expected_monthly_turnover") or 0) * 12


_FINALS = str.maketrans({"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ", "\u05f4": '"', "\u05f3": "'",
                         "\u05be": " ", "-": " ", "\u2010": " ", "\u2011": " ", "_": " ", "/": " "})


def _norm(text):
    """Lower-case, fold Hebrew final letters (so כלכלן also matches כלכלנית), turn gershayim
    into a plain double quote and maqaf or hyphens into spaces, collapse spaces."""
    return " " + " ".join((text or "").lower().translate(_FINALS).split()) + " "


def reg13_suggestion(*texts):
    """Labels of regulation 13 groups the occupation text suggests. A secondary hint only:
    it can miss titles, and it never replaces the user's answer to the regulation 13 question."""
    text = _norm(" ".join(t or "" for t in texts))
    def key(p):  # a leading space anchors a word start; a trailing one a word end (" lab ")
        k = _norm(p).strip()
        return (" " if p.startswith(" ") else "") + k + (" " if p.endswith(" ") else "")
    return sorted({label for label, pats in REG13_KEYWORDS if any(key(p) in text for p in pats)})


def salaried_6a_hit(intake):
    text = f"{intake.get('profession') or ''} {intake.get('activity') or ''}".lower()
    return any(k in text for k in SALARIED_6A_KEYWORDS)


def foreign_clients(intake):
    """none | some | all. clients_abroad_only=true is the legacy spelling of all."""
    v = intake.get("foreign_clients")
    if v in ("none", "some", "all"):
        return v
    return "all" if intake.get("clients_abroad_only") else "none"


REG13_ANSWERS = {"yes": True, "כן": True, "no": False, "לא": False, "unsure": None, "לא בטוח": None, "לא בטוחה": None}
def parse_reg13(value):
    """True / False only for a real boolean or a documented answer string; anything else
    (1, 0, 1.0, "1", "true", lists...) counts as not answered."""
    if type(value) is bool:
        return value
    if isinstance(value, str):
        return REG13_ANSWERS.get(" ".join(value.strip().lower().split()))
    return None


def decide(intake, warnings):
    start = parse_date(intake["start_date"])
    year = start.year
    ceiling = year_value(PATUR_CEILING, year, warnings, ("Patur ceiling", "תקרת עוסק פטור"))
    turnover = annualised_turnover(intake)
    reasons, voluntary = [], []
    reg13 = parse_reg13(intake.get("reg13_profession"))
    suggestion = reg13_suggestion(intake.get("profession"), intake.get("activity"))
    foreign = foreign_clients(intake)

    for k in ("vat_override", "reg13_confirmed_by"):
        if intake.get(k) not in (None, ""):
            warnings.append((f"{k} is not used: the script never decides patur, so both paths are shown when murshe is not mandatory.",
                             f"השדה {k} לא בשימוש: הסקריפט אף פעם לא מכריע עוסק פטור, ולכן כשעוסק מורשה אינו חובה מוצגים שני המסלולים."))

    groups = parse_reg13(intake.get("group_classes_5plus"))
    # The ceiling is updated every January. For a start year whose ceiling is not in the
    # table, turnover just above the newest figure is not a definite "murshe mandatory".
    ceiling_unpublished = year > max(PATUR_CEILING)
    in_band = ceiling_unpublished and ceiling < turnover <= ceiling * CEILING_BAND
    if reg13 is True:
        result, rule = "murshe", "reg13"
        reasons.append("reg13")
    elif groups is True:
        result, rule = "murshe", "reg13_4"
        reasons.append("reg13")
    elif turnover > ceiling and not in_band:
        result, rule = "murshe", "over_ceiling"
        reasons.append("over_ceiling")
    elif in_band:
        result, rule = "possible", "ceiling_band"
        reasons.append("ceiling_band")
        voluntary.append("near_ceiling")
    else:
        # Under the ceiling and "no" or "unsure": patur is POSSIBLE, never decided here.
        result, rule = "possible", ("possible_no" if reg13 is False else "possible_unsure")
        if foreign == "all":
            voluntary.append("export")
        if intake.get("clients") == "mostly_business":
            voluntary.append("b2b")
        if float(intake.get("equipment_purchases_incl_vat") or 0) > 0:
            voluntary.append("equipment")
        if ceiling - turnover < ceiling * 0.1:
            voluntary.append("near_ceiling")

    six_a = bool(intake.get("main_income_is_salary")) and salaried_6a_hit(intake) and intake.get("clients") in ("mostly_business", "mixed")

    murshe_worth_weighing = result == "possible" and ("export" in voluntary or ("b2b" in voluntary and "equipment" in voluntary))

    equipment = float(intake.get("equipment_purchases_incl_vat") or 0)
    input_vat = round(equipment * VAT_RATE / (1 + VAT_RATE))

    if True:  # the murshe path is always shown, so its reporting frequency is always needed
        threshold = year_value(BIMONTHLY_THRESHOLD, year, warnings, ("Bimonthly VAT threshold", "תקרת דיווח דו-חודשי במע\"מ"))
        freq = "bimonthly" if turnover <= threshold else "monthly"

    return {
        "year": year, "start": start, "ceiling": ceiling, "turnover": turnover,
        "headroom": ceiling - turnover, "result": result, "rule": rule,
        "murshe_worth_weighing": murshe_worth_weighing, "voluntary": voluntary, "reasons": reasons, "reg13_answer": reg13, "group_classes": groups,
        "reg13_suggestion": suggestion, "six_a": six_a, "input_vat": input_vat,
        "vat_frequency": freq, "foreign": foreign,
    }


def micro_info(intake, d):
    """Micro-business (עסק זעיר) eligibility, for patur AND murshe.

    Conditions as sourced (claims micro-ceiling, micro-exclusions*, micro-murshe):
    turnover up to the patur ceiling, no employees, no income from the dealer's own
    employer, not more than 25% of income from a relative or an employer of the last
    three years. Patur is registered automatically (section 87C); a murshe applies.
    """
    status = final_status(d)
    blockers = []
    if status == "possible":
        return micro_info(intake, dict(d, path="patur"))
    if d["turnover"] > d["ceiling"]:
        blockers.append("over_ceiling")
    if intake.get("employees"):
        blockers.append("employees")
    if intake.get("income_from_own_employer"):
        blockers.append("own_employer")
    if intake.get("over_25pct_from_relative_or_recent_employer"):
        blockers.append("over_25pct")
    eligible = not blockers
    choice = intake.get("micro_business")
    if status == "patur":
        active = eligible and choice is not False
    else:
        active = eligible and choice is True
    return {"eligible": eligible, "active": active, "blockers": blockers, "auto": status == "patur",
            "unknown_25": intake.get("over_25pct_from_relative_or_recent_employer") is None}


def micro_track(intake, d):
    return micro_info(intake, d)["active"]


def final_status(d):
    """murshe (mandatory), possible (patur possible, confirm first), or the path being
    rendered ("patur" / "murshe") when both paths of a possible result are laid out."""
    return d.get("path") or d["result"]


def salary_months_in_year(intake, start):
    """Months of the opening year (from the start month) in which the salary is still paid."""
    if not intake.get("salaried_too"):
        return 0
    end = intake.get("salary_end_date")
    if not end:
        return 12 - start.month + 1
    e = parse_date(end)
    if e < start.replace(day=1):
        return 0
    if e.year > start.year:
        return 12 - start.month + 1
    return e.month - start.month + 1


def _btl_month(profit, salary, p):
    base = profit
    note = None
    if salary == 0 and base < p["min_income"]:
        base = p["min_income"]
        note = "min_income"
    reduced_left = max(0.0, p["reduced_band"] - salary)
    room = max(0.0, p["max_income"] - salary)
    base = min(base, room)
    in_reduced = min(base, reduced_left)
    in_full = max(0.0, base - in_reduced)
    amount = in_reduced * p["reduced_rate"] + in_full * p["full_rate"]
    if salary == 0:
        amount = min(max(amount, p["min_advance"]), p["max_advance"])
    return {"base": base, "in_reduced": in_reduced, "in_full": in_full, "amount": round(amount), "note": note}


def btl_estimate(intake, year, warnings):
    p = year_value(BTL, year, warnings, ("Bituach Leumi rates", "שיעורי ביטוח לאומי"))
    turnover_m = float(intake.get("expected_monthly_turnover") or (float(intake.get("expected_annual_turnover") or 0) / 12))
    profit = max(0.0, turnover_m - float(intake.get("expected_monthly_expenses") or 0))
    hours = float(intake.get("hours_per_week") or 0)
    meets = hours >= 20 or profit >= p["def_income_50"] or (hours >= 12 and profit >= p["def_income_15"])
    age = intake.get("age")
    retired = reached_retirement(age, intake.get("reached_retirement_age"))
    if (age is not None and age < BTL_MIN_AGE) or retired is True:
        return {"meets": meets, "profit": profit, "age_flag": True, "age": age}
    age_maybe = retired is None and age is not None  # 62 to 66, retirement status unknown
    if not meets:
        return {"meets": False, "profit": profit}
    start = parse_date(intake["start_date"])
    salary = float(intake.get("monthly_salary") or 0) if intake.get("salaried_too") else 0.0
    sal_months = salary_months_in_year(intake, start) if salary else 0
    with_sal = _btl_month(profit, salary, p) if sal_months else None
    no_sal = _btl_month(profit, 0.0, p) if (not salary or intake.get("salary_end_date")) else None
    main = no_sal if no_sal else with_sal
    return {"meets": True, "profit": profit, "amount": main["amount"], "note": main["note"], "age_maybe": age_maybe,
            "salary": salary, "salary_months": sal_months,
            "amount_with_salary": with_sal["amount"] if with_sal else None,
            "amount_without_salary": no_sal["amount"] if no_sal else None}


def pension_estimate(intake, d, warnings):
    """Mandatory pension deposit for the self-employed (claims pension-*)."""
    year, start = d["year"], d["start"]
    p = year_value(PENSION, year, warnings, ("Pension deposit bands", "מדרגות ההפקדה לפנסיה"))
    p_year = max(k for k in PENSION if k <= year) if any(k <= year for k in PENSION) else min(PENSION)
    age = intake.get("age")
    six_months = start <= dt.date(year, 6, 30)
    first_year = year if six_months else year + 1
    turnover_m = float(intake.get("expected_monthly_turnover") or (float(intake.get("expected_annual_turnover") or 0) / 12))
    profit_m = max(0.0, turnover_m - float(intake.get("expected_monthly_expenses") or 0))
    months = (12 - start.month + 1) if first_year == year else 12
    income = profit_m * months
    low = min(income, p["half_avg"]) * p["low_rate"]
    high = max(0.0, min(income, p["avg"]) - p["half_avg"]) * p["high_rate"]
    if age is None:
        applies = None
    else:
        applies = PENSION_MIN_AGE <= age <= PENSION_MAX_AGE
    return {"applies": applies, "first_year": first_year, "six_months": six_months,
            "income": income, "deposit": round(low + high), "params": p, "params_year": p_year, "age": age}


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------


def parse_date(s):
    return dt.datetime.strptime(str(s), "%Y-%m-%d").date()


def shift_weekend(d):
    """Fri/Sat/Sun move to the following Monday (ITA rule for the 15th)."""
    while d.weekday() in (4, 5, 6):
        d += dt.timedelta(days=1)
    return d


def add_months(year, month, n):
    m = month - 1 + n
    return year + m // 12, m % 12 + 1


# Monthly withholding (ניכויים) report and payment, due on the 16th as the base date; the ITA tables
# give each month's date in their own column (claims wh-2026-*, wh-2027-*, wh-16th).
WITHHOLD_DUE = {
    (2026, 1): dt.date(2026, 2, 16), (2026, 2): dt.date(2026, 3, 16), (2026, 3): dt.date(2026, 4, 27),
    (2026, 4): dt.date(2026, 5, 18), (2026, 5): dt.date(2026, 6, 16), (2026, 6): dt.date(2026, 7, 16),
    (2026, 7): dt.date(2026, 8, 17), (2026, 8): dt.date(2026, 9, 24), (2026, 9): dt.date(2026, 10, 19),
    (2026, 10): dt.date(2026, 11, 16), (2026, 11): dt.date(2026, 12, 16), (2026, 12): dt.date(2027, 1, 18),
    (2027, 1): dt.date(2027, 2, 16), (2027, 2): dt.date(2027, 3, 18), (2027, 3): dt.date(2027, 4, 19),
    (2027, 4): dt.date(2027, 5, 24), (2027, 5): dt.date(2027, 6, 17), (2027, 6): dt.date(2027, 7, 19),
    (2027, 7): dt.date(2027, 8, 16), (2027, 8): dt.date(2027, 9, 16), (2027, 9): dt.date(2027, 10, 28),
    (2027, 10): dt.date(2027, 11, 16), (2027, 11): dt.date(2027, 12, 16), (2027, 12): dt.date(2028, 1, 17),
}


def withholding_due(year, month):
    if (year, month) in WITHHOLD_DUE:
        return WITHHOLD_DUE[(year, month)], True
    y, m = add_months(year, month, 1)
    return shift_weekend(dt.date(y, m, 16)), False


def due_for_period(year, month, warnings):
    """Due date for a period whose last month is (year, month)."""
    if (year, month) in PUBLISHED_DUE:
        return PUBLISHED_DUE[(year, month)], True
    y, m = add_months(year, month, 1)
    warnings.append("computed")
    return shift_weekend(dt.date(y, m, 15)), False


def last_active_month(d):
    """(year, month) of the 12th month of activity, counting the start month as month 1."""
    return add_months(d["start"].year, d["start"].month, 11)


def same_day_next_year(day):
    try:
        return day.replace(year=day.year + 1)
    except ValueError:  # 29 February
        return day.replace(year=day.year + 1, day=28)


def calendar_end(d, micro, annual_date=None):
    """The calendar runs at least to the same day 12 months later and through the
    annual-return deadline. The VAT, advance and BTL rows for every period that falls in
    the first 12 months are added even when their due date is later than that
    (build_calendar forces them), so the end can move further out."""
    start, year = d["start"], d["year"]
    annual = annual_date or (dt.date(year + 1, 3, 31) if micro else dt.date(year + 1, 4, 30))
    return max(same_day_next_year(start), annual)


def reached_retirement(age, explicit):
    """True / False / None. 67 and over: reached for everyone; 62 to 66: depends on sex and
    birth date (women 62 to 65), so unknown unless stated (claim btl-retirement-age)."""
    if type(explicit) is bool:
        return explicit
    if age is None:
        return None
    if age >= 67:
        return True
    if age >= 62:
        return None
    return False


def online_filing(intake, d):
    """Income test (reg. 1(1)) first, then the retirement-age exemption (reg. 1(2): he and
    his spouse have both reached retirement age; claim online-retire)."""
    res = _online_income(intake, d)
    res = dict(res, ask_en="", ask_he="")
    if res.pop("ask_spouse_income", False):
        res["ask_en"] = " To decide, add the spouse's income (spouse_income_annual), or has_spouse=false."
        res["ask_he"] = " כדי להכריע, מוסיפים את ההכנסה של בן או בת הזוג (spouse_income_annual), או has_spouse=false."
    if res["required"] is False or intake.get("online_filing_required") in (True, False) or intake.get("double_entry_books"):
        return res
    me = reached_retirement(intake.get("age"), intake.get("reached_retirement_age"))
    has_spouse = intake.get("has_spouse")
    spouse = True if has_spouse is False else reached_retirement(intake.get("spouse_age"), intake.get("spouse_reached_retirement_age"))
    if me is True and spouse is True:
        return dict(res, required=False,
                    why_en="you" + (" and your spouse have" if has_spouse is not False else " have") + " reached retirement age (exempt from online filing)",
                    why_he="אתם" + (" ובן או בת הזוג" if has_spouse is not False else "") + " הגעתם לגיל פרישה (פטור מהגשה מקוונת)")
    if me is False or spouse is False:
        return res
    if spouse is None and me is True:
        res["ask_en"] += " Add the spouse's age (spouse_age), or has_spouse=false, to apply the retirement-age exemption."
        res["ask_he"] += " כדי להחיל את הפטור בגיל פרישה, מוסיפים את הגיל של בן או בת הזוג (spouse_age), או has_spouse=false."
    return dict(res, required=None,
                why_en=res["why_en"] + "; you are exempt from online filing, and the deadline is 30 April, if you and your spouse have both reached retirement age (67 for men, 62 to 65 for women by birth date)",
                why_he=res["why_he"] + "; אם אתם ובן או בת הזוג הגעתם שניכם לגיל פרישה (67 לגברים, 62 עד 65 לנשים לפי תאריך הלידה), אתם פטורים מהגשה מקוונת והמועד הוא 30 באפריל")


def _online_income(intake, d):
    """Is the user required to file the annual return online (31 May) or not (30 April)?
    Returns required True / False / None (cannot tell) with a short reason."""
    year = d["year"]
    ty = max(k for k in ONLINE_FILING_THRESHOLD if k <= year) if any(k <= year for k in ONLINE_FILING_THRESHOLD) else min(ONLINE_FILING_THRESHOLD)
    thr, joint = ONLINE_FILING_THRESHOLD[ty], ONLINE_FILING_JOINT[ty]
    flag_en = f"threshold NIS {money(thr)}, the {ty} figure" + ("" if ty == year else f"; the {year} figure is set in an update notice each January and is not in this skill")
    flag_he = f"סף של {money(thr)} ₪, הנתון לשנת {ty}" + ("" if ty == year else f"; הנתון לשנת {year} נקבע בהודעת עדכון בכל ינואר ואינו בסקיל")
    override = intake.get("online_filing_required")
    if override in (True, False):
        return {"required": override, "income": None, "threshold": thr, "threshold_year": ty,
                "why_en": "as you entered", "why_he": "כפי שהזנתם"}
    if intake.get("double_entry_books"):
        return {"required": True, "income": None, "threshold": thr, "threshold_year": ty,
                "why_en": "double-entry books", "why_he": "הנהלת חשבונות כפולה"}
    start = d["start"]
    months = 12 - start.month + 1
    profit = max(0.0, float(intake.get("expected_monthly_turnover") or (d["turnover"] / 12)) - float(intake.get("expected_monthly_expenses") or 0))
    salary_months = salary_months_in_year(intake, dt.date(year, 1, 1)) if intake.get("salaried_too") else 0
    own = profit * months + float(intake.get("monthly_salary") or 0) * salary_months
    base = {"income": round(own), "threshold": thr, "threshold_year": ty}
    # The thresholds are indexed every 1 January, so the figure for the filing year is
    # higher than the newest one in the skill. Only income well above it (FAR_ABOVE) is a
    # definite "required"; in the band just above it both dates are shown.
    # When the skill has the filing year's own figure (2026, Kovetz Takanot 12173) there is
    # nothing to index, so the band applies only to later years.
    band = ONLINE_FAR_ABOVE if ty != year else 1.0
    far = thr * band
    if own > far:
        return dict(base, required=True,
                    why_en=f"estimated {year} income from business and salary about NIS {money(own)}, well above the {flag_en}",
                    why_he=f"הכנסה משוערת לשנת {year} מעסק וממשכורת של כ-{money(own)} ₪, הרבה מעל {flag_he}")
    if own > thr:
        return dict(base, required=None,
                    why_en=f"estimated {year} income about NIS {money(own)}, just above the {flag_en}; the {year} figure may be above your income",
                    why_he=f"הכנסה משוערת לשנת {year} של כ-{money(own)} ₪, קצת מעל {flag_he}; הנתון לשנת {year} עשוי להיות מעל ההכנסה שלכם")
    spouse = intake.get("spouse_income_annual")
    if spouse is None and intake.get("has_spouse") is False:
        spouse = 0
    if spouse is not None:
        spouse = float(spouse)
        if spouse > thr * band or own + spouse > joint * band:
            return dict(base, required=True,
                        why_en=f"your spouse's income or your joint income is well above the {flag_en} (joint NIS {money(joint)})",
                        why_he=f"ההכנסה של בן או בת הזוג או ההכנסה המשותפת הרבה מעל {flag_he} (משותף {money(joint)} ₪)")
        if spouse <= thr and own + spouse <= joint:
            return dict(base, required=False,
                        why_en=f"your estimated income about NIS {money(own)} and your spouse's NIS {money(spouse)} are each up to the {flag_en}, and together up to NIS {money(joint)}",
                        why_he=f"ההכנסה המשוערת שלכם (כ-{money(own)} ₪) ושל בן או בת הזוג ({money(spouse)} ₪) כל אחת עד {flag_he}, ויחד עד {money(joint)} ₪")
        return dict(base, required=None,
                    why_en=f"your spouse's income or your joint income is just above the {flag_en} (joint NIS {money(joint)}); the thresholds are updated every January",
                    why_he=f"ההכנסה של בן או בת הזוג או ההכנסה המשותפת קצת מעל {flag_he} (משותף {money(joint)} ₪); הספים מתעדכנים בכל ינואר")
    return dict(base, required=None, ask_spouse_income=True,
                why_en=f"your own estimated income about NIS {money(own)} is up to the {flag_en}; you must still file online if your spouse's income from work or business is above it or your joint taxable income is above NIS {money(joint)}",
                why_he=f"ההכנסה המשוערת שלכם (כ-{money(own)} ₪) עד {flag_he}; עדיין חייבים בהגשה מקוונת אם ההכנסה מעבודה או מעסק של בן או בת הזוג מעליו, או אם ההכנסה החייבת המשותפת מעל {money(joint)} ₪")


def build_calendar(intake, d, lang, warnings, pension=None):
    start, year = d["start"], d["year"]
    status = final_status(d)
    micro = micro_track(intake, d)
    online = online_filing(intake, d)
    annual_date = dt.date(year + 1, 5, 31) if online["required"] is True else dt.date(year + 1, 4, 30)
    end = calendar_end(d, micro, None if micro else annual_date)
    last = last_active_month(d)
    ev = []
    he = lang == "he"

    path = d.get("path") if d["result"] == "possible" else None

    def add(date, auth, en, hb, force=False, murshe_path=False):
        if path == "patur":
            en, hb = "(patur path) " + en, "(מסלול פטור) " + hb
        elif path == "murshe":
            en, hb = "(murshe path) " + en, "(מסלול מורשה) " + hb
        if force or date <= end:
            ev.append((date, AUTH[lang][auth], hb if he else en))

    add(start, "vat", "Register with VAT before you start work and before your first invoice or receipt",
        "להירשם במע\"מ לפני תחילת העבודה ולפני החשבונית או הקבלה הראשונה")
    add(start, "it", "Income tax notice due no later than the day the business opens",
        "הודעה לפקיד השומה לא יאוחר מיום פתיחת העסק")
    add(start, "btl", "Notify Bituach Leumi when you start working as self-employed",
        "הודעה לביטוח לאומי עם תחילת העבודה כעצמאי")

    computed = []

    def periods(step):
        """(year, last month of period) for every period that covers one of the first 12
        months of activity, whatever its due date (so a mid-month start still gets the
        report and advance for its 12th month)."""
        y, m = start.year, start.month
        if step == 2 and m % 2 == 1:
            m += 1
        while add_months(y, m, -(step - 1)) <= last:
            due, pub = due_for_period(y, m, [])
            if not pub:
                computed.append((y, m))
            yield y, m, due, pub
            y, m = add_months(y, m, step)

    def flag(pub):
        return "" if pub else (" (מועד מחושב, לבדוק בלוח של רשות המסים)" if he else " (computed date, check the Tax Authority table)")

    pays_advances = not micro
    if pays_advances:
        y1, m1 = add_months(start.year, start.month, 1)
        add(dt.date(y1, m1, min(start.day, 28)), "it",
            "No advances booklet yet? Contact the assessing office (a month after notifying)",
            "לא הגיע פנקס מקדמות? לפנות למשרד השומה (חודש אחרי ההודעה)", murshe_path=True)
        for y, m, due, pub in periods(1):
            add(due, "it", f"Income tax advance for {m:02d}/{y} (rate per your booklet){flag(pub)}",
                f"מקדמת מס הכנסה עבור {m:02d}/{y} (לפי השיעור בפנקס){flag(pub)}", force=True, murshe_path=True)

    if status == "murshe":
        bimonthly = d["vat_frequency"] == "bimonthly"
        for y, m, due, pub in periods(2 if bimonthly else 1):
            label = f"{m - 1:02d}-{m:02d}/{y}" if bimonthly else f"{m:02d}/{y}"
            add(due, "vat", f"VAT periodic report and payment for {label} (zero report if no activity){flag(pub)}",
                f"דוח תקופתי ותשלום מע\"מ עבור {label} (דוח אפס אם לא הייתה פעילות){flag(pub)}", force=True, murshe_path=True)

    second_year = last[0] > year and start.month >= 7  # most of the first 12 months fall in year + 1
    if status == "patur":
        add(dt.date(year + 1, 1, 31), "vat", f"Patur annual turnover declaration for {year}",
            f"הצהרת עוסק פטור על מחזור {year}", force=True)
        if second_year:
            add(dt.date(year + 2, 1, 31), "vat", f"Patur annual turnover declaration for {year + 1}",
                f"הצהרת עוסק פטור על מחזור {year + 1}", force=True)
        for yy in (year, year + 1):
            for mm in (1, 4, 7, 10):
                qd = dt.date(yy, mm, 1)
                if qd > start:
                    add(qd, "vat",
                        "Ceiling check: turnover so far divided by months active, times 12 (from January if you were open all year). Exceeds or will exceed the ceiling? You become murshe from that day",
                        "בדיקת תקרה: המחזור עד עכשיו חלקי מספר החודשים שעבדתם, כפול 12 (מינואר אם עבדתם כל השנה). עולה או יעלה על התקרה? עוברים לעוסק מורשה מאותו יום")

    if micro:
        if start <= dt.date(year, 12, 25):
            add(dt.date(year, 12, 25), "it", "Micro-business: online tax coordination for this year",
                "עסק זעיר: תיאום מס מקוון לשנה הזו")
        add(dt.date(year + 1, 3, 31), "it", f"Micro-business shortened annual report for {year} (30% of turnover deducted as expenses)",
            f"דיווח שנתי מקוצר לעסק זעיר עבור {year} (ניכוי הוצאות של 30% מהמחזור)", force=True)
        add(dt.date(year + 1, 12, 25), "it", f"Micro-business: online tax coordination for {year + 1}",
            f"עסק זעיר: תיאום מס מקוון לשנת {year + 1}", force=second_year)
        if second_year:
            add(dt.date(year + 2, 3, 31), "it", f"Micro-business shortened annual report for {year + 1}",
                f"דיווח שנתי מקוצר לעסק זעיר עבור {year + 1}", force=True)
    else:
        if online["required"] is True:
            add(dt.date(year + 1, 5, 31), "it",
                f"Annual income tax return for {year}, filed online (you are required to file online: {online['why_en']})",
                f"דוח שנתי למס הכנסה עבור {year}, בהגשה מקוונת (אתם חייבים בהגשה מקוונת: {online['why_he']})", force=True, murshe_path=True)
        elif online["required"] is False:
            add(dt.date(year + 1, 4, 30), "it",
                f"Annual income tax return for {year} (you are not required to file online: {online['why_en']}; 31 May applies only to those required to file online or keeping double-entry books)",
                f"דוח שנתי למס הכנסה עבור {year} (אתם לא חייבים בהגשה מקוונת: {online['why_he']}; 31 במאי חל רק על מי שחייב בהגשה מקוונת או מנהל הנהלת חשבונות כפולה)", force=True, murshe_path=True)
        else:
            add(dt.date(year + 1, 4, 30), "it",
                f"Annual income tax return for {year}: 30 April, OR 31 May if you are required to file online ({online['why_en']})",
                f"דוח שנתי למס הכנסה עבור {year}: 30 באפריל, או 31 במאי אם אתם חייבים בהגשה מקוונת ({online['why_he']})", force=True, murshe_path=True)
            add(dt.date(year + 1, 5, 31), "it",
                f"Annual income tax return for {year}, if you are required to file online (otherwise it was due 30 April)",
                f"דוח שנתי למס הכנסה עבור {year}, אם אתם חייבים בהגשה מקוונת (אחרת המועד היה 30 באפריל)", force=True, murshe_path=True)

    if intake.get("employees"):
        add(start, "btl", "Employer: report each employee to Bituach Leumi when they start work",
            "מעסיק: לדווח לביטוח לאומי על כל עובד עם תחילת העבודה")
        wcomp = []
        pm_y, pm = start.year, start.month
        while (pm_y, pm) <= last:
            due, pub = withholding_due(pm_y, pm)
            if not pub:
                wcomp.append((pm_y, pm))
            add(due, "it", f"Employer: withholding (ניכויים) monthly report and payment for {pm:02d}/{pm_y}{flag(pub)}",
                f"מעסיק: דיווח ותשלום ניכויים חודשי עבור {pm:02d}/{pm_y}{flag(pub)}", force=True)
            pm_y, pm = add_months(pm_y, pm, 1)
        computed.extend(wcomp)

    if pension and pension["applies"] is not False:
        py = pension["first_year"]
        add(dt.date(py, 12, 31), "all", f"Mandatory self-employed pension deposit for {py} must be in by today (ages 21 to 60)",
            f"היום האחרון להפקדת החובה לפנסיה כעצמאי עבור {py} (גילאי 21 עד 60)", force=True)

    if intake.get("btl_standing_order", True):
        pm_y, pm = start.year, start.month
        while (pm_y, pm) <= last:
            y, m = add_months(pm_y, pm, 1)
            add(dt.date(y, m, 22), "btl", f"Bituach Leumi advance for {pm:02d}/{pm_y} (standing order, charged on the 22nd; the date can move for Shabbat or holidays)",
                f"מקדמת ביטוח לאומי עבור {pm:02d}/{pm_y} (הוראת קבע, נגבית ב-22 בחודש; התאריך יכול לזוז בגלל שבתות וחגים)", force=True)
            pm_y, pm = add_months(pm_y, pm, 1)
    else:
        y1, m1 = add_months(start.year, start.month, 1)
        add(dt.date(y1, m1, 1), "btl", "Check the Bituach Leumi payment sheet for your payment dates",
            "לבדוק בדף התשלומים של ביטוח לאומי את מועדי התשלום")

    if computed:
        yrs = sorted({y for y, m in computed} | {add_months(y, m, 1)[0] for y, m in computed})
        warnings.append((f"Rows marked 'computed date' fall in a year with no published table in this skill ({', '.join(map(str, yrs))}): the 15th of the month (the 16th for withholding), moved past Fri/Sat/Sun to Monday. "
                         f"The Tax Authority publishes the binding table each autumn and often moves dates for holidays.",
                         f"שורות שמסומנות 'מועד מחושב' נופלות בשנה שאין לה בסקיל לוח שפורסם ({', '.join(map(str, yrs))}): ה-15 בחודש (ה-16 לניכויים), ואם הוא נופל בשישי, שבת או ראשון עובר ליום שני. "
                         f"רשות המסים מפרסמת בכל סתיו את הלוח המחייב ולעיתים קרובות מזיזה מועדים בגלל חגים."))
    ev.sort(key=lambda e: e[0])
    return ev


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def money(x):
    return f"{x:,.0f}"


def ceiling_label(year, he):
    used = max((k for k in PATUR_CEILING if k <= year), default=min(PATUR_CEILING))
    if used == year:
        return str(year)
    return (f"הנתון של {used}; התקרה ל-{year} עוד לא פורסמה" if he
            else f"{used} figure; the {year} ceiling is not published yet")


def reg13_list_lines(he):
    out = ["**" + ("רשימת תקנה 13 (עיסוקים שנרשמים כעוסק מורשה בכל מחזור)" if he
                   else "The regulation 13 list (occupations that register as murshe at any turnover)") + ":**", ""]
    for grp, h, e in REG13_LIST:
        out.append(f"- {grp} {h if he else e}")
    out.append("")
    return out


def books_lines(status, he):
    out = ["**" + ("ספרים, קבלות וחשבוניות" if he else "Books, receipts and invoices") + ":**"]
    if status in ("patur", "possible"):
        out.append("- " + ("עוסק פטור: מוציאים קבלה על כל תקבול. אסור להוציא חשבונית מס." if he
                           else "Osek patur: issue a receipt for every payment received. You may not issue tax invoices."))
    if status in ("murshe", "possible"):
        out.append("- " + ("עוסק מורשה: מוציאים חשבונית מס על כל עסקה." if he
                           else "Osek murshe: issue a tax invoice for every transaction."))
        out.append("- " + (f"מספר הקצאה: מ-01.06.2026 חשבונית מס בסכום העולה על {money(ALLOCATION_THRESHOLD)} ₪ (ללא מע\"מ) מחייבת מספר הקצאה בן 9 ספרות מרשות המסים." if he
                           else f"Allocation number: from 01.06.2026 a tax invoice above NIS {money(ALLOCATION_THRESHOLD)} (before VAT) needs a 9-digit allocation number from the Tax Authority."))
    out.append("- " + ("רושמים כל תקבול (מזומן, שיק, כרטיס אשראי, אפליקציית תשלום) בספרי העסק מיד עם קבלתו." if he
                       else "Record every payment received (cash, cheque, credit card, payment app) in the business books immediately."))
    out.append("- " + ("גם עוסק פטור או עוסק זעיר לא פטור מניהול פנקסים למס הכנסה, אלא אם קיבל פטור בכתב." if he
                       else "A patur or micro-business is not exempt from keeping books for income tax unless exempted in writing."))
    out.append("- " + ("שומרים את הפנקסים, הרישומים והמסמכים שבע שנים." if he
                       else "Keep the books, records and documents for seven years."))
    out.append("")
    return out


def memo_lines(intake, d, btl, pension, lang):
    t = L[lang]
    he = lang == "he"
    status = final_status(d)
    sug = suggestion_text(d["reg13_suggestion"], he)
    rule_text = {
        "reg13": ("You answered that your occupation, or one of your activities, is on the regulation 13 list of the VAT (Registration) Regulations, so osek murshe is mandatory whatever your turnover.",
                  "עניתם שהעיסוק שלכם, או אחת הפעילויות שלכם, מופיע ברשימה של תקנה 13 לתקנות מס ערך מוסף (רישום), ולכן חובה להירשם כעוסק מורשה בלי קשר למחזור."),
        "over_ceiling": ("Your expected annual turnover is above the patur ceiling, so osek murshe is mandatory.",
                         "המחזור השנתי הצפוי גבוה מתקרת עוסק פטור, ולכן חובה להירשם כעוסק מורשה."),
        "possible_no": ("Your turnover is under the ceiling and you answered that your activity is not on the regulation 13 list. Patur is possible only if that is right, including the regulation 6A services (lecturing, teaching, instruction, translation, writing, editing, performing and the rest), which the regulation text and Kol Zchut read differently. This pack does not decide it: the VAT office does.",
                        "המחזור מתחת לתקרה, ועניתם שהפעילות לא ברשימה של תקנה 13. עוסק פטור אפשרי רק אם זה נכון, כולל השירותים של תקנה 6א (הרצאה, הוראה, הדרכה, תרגום, כתיבה, עריכה, מופע ועוד), שנוסח התקנה וכל זכות קוראים אחרת. החבילה הזו לא מכריעה: משרד מע\"מ מכריע."),
        "reg13_4": ("You answered that you will run a school (including classes) giving vocational, theoretical or practical instruction, including arts or sport, to groups of at least five students, beyond incidental instruction of up to thirty days a year. Regulation 13(4) makes osek murshe mandatory for that.",
                    "עניתם שתפעילו בית ספר (כולל חוגים) שבו ניתנת הדרכה מקצועית, עיונית או מעשית, לרבות לאמנויות ולספורט, לקבוצות של חמישה תלמידים לפחות, מעבר להדרכה מקרית של עד שלושים ימי הדרכה בשנה. לפי תקנה 13(4) חובה להירשם כעוסק מורשה."),
        "ceiling_band": ("Your expected annual turnover is just above the newest published patur ceiling (the 2026 figure). The ceiling is updated every January and the figure for your start year is not published in this skill's sources, so it may turn out to be above your turnover. Patur is possible only if your turnover is under that year's ceiling and your activity is not on the regulation 13 list. This pack does not decide it: check the new ceiling and confirm with the VAT office.",
                         "המחזור השנתי הצפוי קצת מעל תקרת עוסק פטור האחרונה שפורסמה (הנתון של 2026). התקרה מתעדכנת בכל ינואר, והנתון לשנת הפתיחה שלכם לא נמצא במקורות של הסקיל, ולכן ייתכן שיהיה מעל המחזור שלכם. עוסק פטור אפשרי רק אם המחזור מתחת לתקרה של אותה שנה והפעילות לא ברשימה של תקנה 13. החבילה הזו לא מכריעה: בודקים את התקרה החדשה ומאשרים מול משרד מע\"מ."),
        "possible_unsure": ("Your turnover is under the ceiling and you are not sure whether your activity is on the regulation 13 list. Patur is possible only if it is not, including the regulation 6A services, which the regulation text and Kol Zchut read differently. This pack does not decide it: the VAT office does.",
                            "המחזור מתחת לתקרה, ואתם לא בטוחים אם הפעילות ברשימה של תקנה 13. עוסק פטור אפשרי רק אם היא לא ברשימה, כולל השירותים של תקנה 6א, שנוסח התקנה וכל זכות קוראים אחרת. החבילה הזו לא מכריעה: משרד מע\"מ מכריע."),
    }[d["rule"]]
    out = [f"## {t['memo']}", ""]
    label = {"murshe": t["murshe"], "possible": t["possible"]}[d["result"]]
    out += [f"**{t['result']}: {label}**", "", f"**{t['rule']}:** {rule_text[1] if he else rule_text[0]}", ""]
    if d["result"] == "possible":
        if d["reg13_suggestion"]:
            out += ["**" + ("אזהרה" if he else "Warning") + ":** " + (f"התיאור שלכם נראה כמו פעילות שברשימה ({sug}): צפו לעוסק מורשה." if he
                    else f"your description looks like a listed activity ({sug}): expect murshe."), ""]
        out.append("**" + ("איך מאשרים" if he else "How to confirm") + ":**")
        for line_he, line_en in CONFIRM_STEPS:
            out.append("- " + (line_he if he else line_en))
        if d["reg13_answer"] is not False or d["reg13_suggestion"]:
            out.append("- " + ("עניתם \"לא בטוח\" או שהופיעה שורת אזהרה: לא מגישים את הבקשה המקוונת עד שמשרד מע\"מ עונה." if he
                               else "You answered \"unsure\" or the warning line fired: do not file the online request until the VAT office answers."))
        out.append("- " + ("עוסק מורשה מותר תמיד. החבילה מציגה את שני המסלולים זה לצד זה: \"" + t["path_patur"] + "\" ו-\"" + t["path_murshe"] + "\"." if he
                           else "Osek murshe is always allowed. This pack lays out both paths side by side: \"" + t["path_patur"] + "\" and \"" + t["path_murshe"] + "\"."))
        out.append("")
    if d["headroom"] >= 0:
        head = (t["headroom"], money(d["headroom"]))
    else:
        head = ("חריגה מעל התקרה" if he else "Above the ceiling by", money(-d["headroom"]))
    out += [f"| | |", "|---|---|",
            f"| {t['annualised']} | {money(d['turnover'])} |",
            f"| {t['ceiling']} ({ceiling_label(d['year'], he)}) | {money(d['ceiling'])} |",
            f"| {head[0]} | {head[1]} |"]
    if d["input_vat"]:
        out.append(f"| {t['input_vat']} | {money(d['input_vat'])} |")
    if d["vat_frequency"]:
        out.append(f"| {t['freq']} | {t[d['vat_frequency']]} |")
    if btl.get("age_flag"):
        out.append(f"| {t['btl']} | " + ("לא חושב: בגיל הזה חלים שיעורים אחרים (ראו למטה)" if he else "not computed: different rates apply at this age (see below)") + " |")
    elif btl["meets"]:
        if btl.get("amount_with_salary") is not None and btl.get("amount_without_salary") is not None:
            out.append(f"| {t['btl']} ({'בחודשים שיש בהם עוד משכורת' if he else 'months still on salary'}) | {money(btl['amount_with_salary'])} |")
            out.append(f"| {t['btl']} ({'אחרי שהמשכורת נגמרת' if he else 'after the salary ends'}) | {money(btl['amount_without_salary'])} |")
        else:
            out.append(f"| {t['btl']} | {money(btl['amount'])} |")
    else:
        out.append(f"| {t['btl_status']} | {t['btl_not']} |")
    if pension["applies"] is not False:
        out.append(f"| {'הפקדת חובה לפנסיה עבור' if he else 'Mandatory pension deposit for'} {pension['first_year']} ({'הערכה' if he else 'estimate'}) | {money(pension['deposit'])} |")
    out.append("")
    why = {
        "export": ("Clients abroad only: services to a foreign resident can be zero-rated (conditions below), so registering as murshe costs your clients nothing and lets you reclaim VAT on Israeli expenses.",
                   "לקוחות בחו\"ל בלבד: שירות לתושב חוץ יכול להיות במע\"מ בשיעור אפס (התנאים למטה), כך שרישום כעוסק מורשה לא מייקר ללקוחות ומאפשר לקזז מע\"מ על הוצאות בישראל."),
        "b2b": ("Mostly business clients: a client registered as murshe reclaims the VAT you charge, so charging VAT usually does not raise their real cost.",
                "רוב הלקוחות עסקים: לקוח שהוא עוסק מורשה מקזז את המע\"מ שתגבו, כך שגביית מע\"מ בדרך כלל לא מייקרת לו."),
        "equipment": ("Planned equipment purchases: their VAT is reclaimable only as murshe (figure above).",
                      "רכישות ציוד מתוכננות: את המע\"מ שבהן אפשר לקזז רק כעוסק מורשה (הסכום בטבלה)."),
        "near_ceiling": ("You are close to the ceiling: if turnover will cross it mid-year, switch to murshe before the payment that crosses it. VAT on earlier expenses cannot be reclaimed retroactively.",
                         "אתם קרובים לתקרה: אם המחזור יחצה אותה באמצע השנה, עוברים לעוסק מורשה לפני התשלום שחוצה אותה. מע\"מ על הוצאות מהתקופה הקודמת לא מקזזים רטרואקטיבית."),
    }
    if d["voluntary"]:
        out.append(f"**{t['why']}:**")
        for v in d["voluntary"]:
            out.append(f"- {why[v][1] if he else why[v][0]}")
        if d["murshe_worth_weighing"]:
            out.append("- " + ("לפי כלל האצבע של הסקיל, השיקולים האלה נוטים לעוסק מורשה גם אם יאשרו לכם פטור. ההחלטה שלכם." if he
                               else "By this skill's rule of thumb these considerations lean to murshe even if the VAT office confirms patur. The choice is yours."))
        out.append("")

    if d["rule"] != "reg13":
        out += reg13_list_lines(he)
        if d["reg13_answer"] is None:
            out.append("- " + ("עניתם \"לא בטוח\". אם פעילות אחת שלכם ברשימה, עוסק מורשה הוא חובה. משרד מע\"מ מכריע." if he
                               else "You answered \"unsure\". If any one of your activities is on the list, murshe is mandatory. The VAT office decides."))
        elif d["reg13_answer"] is False and d["result"] == "possible":
            out.append("- " + ("עניתם \"לא\". התשובה הזו לבדה לא פותחת עוסק פטור בחבילה: משרד מע\"מ מאשר. אם פעילות אחת שלכם ברשימה, עוסק מורשה הוא חובה." if he
                               else "You answered \"no\". That answer alone does not open patur in this pack: the VAT office confirms. If any one of your activities is on the list, murshe is mandatory."))
        if d["result"] == "possible" and d["group_classes"] is not False:
            out.append("- " + ("תקנה 13(4), שאלה נפרדת: אם תפעילו בית ספר (כולל חוגים) שבו ניתנת הדרכה מקצועית, עיונית או מעשית, לרבות לאמנויות ולספורט, לקבוצות של חמישה תלמידים לפחות, מעבר להדרכה מקרית של עד שלושים ימי הדרכה בשנה, עוסק מורשה הוא חובה. עונים על זה בשדה group_classes_5plus." if he
                               else "Regulation 13(4), a separate question: if you will run a school (including classes) giving vocational, theoretical or practical instruction, including arts or sport, to groups of at least five students, beyond incidental instruction of up to thirty days a year, murshe is mandatory. Answer it in group_classes_5plus."))
        out.append("")

    # Micro-business track (patur AND murshe).
    mi = micro_info(intake, d)
    if True:
        out.append("**" + ("מסלול עסק זעיר" if he else "Micro-business track (עסק זעיר)") + ":**")
        if mi["eligible"]:
            profit_y = max(0.0, d["turnover"] - float(intake.get("expected_monthly_expenses") or 0) * 12)
            deemed = d["turnover"] * (1 - MICRO_DEEMED_EXPENSE)
            if mi["auto"]:
                out.append("- " + ("עוסק פטור נרשם כבעל עסק זעיר אוטומטית (סעיף 87ג לפקודה), ואפשר לבקש לבטל." if he
                                   else "A patur is registered as a micro-business automatically (section 87C of the Ordinance) and may ask to cancel it."))
            if not mi["auto"] or status == "possible":
                out.append("- " + ("גם עוסק מורשה יכול להיחשב בעל עסק זעיר אם המחזור עד התקרה ואין החרגה. עוסק מורשה חדש שעומד בתנאים מגיש בקשה במערכת המקוונת." if he
                                   else "A murshe can also be a micro-business if turnover is up to the ceiling and no exclusion applies. A new murshe who qualifies applies online."))
            out.append("- " + (f"במסלול: ניכוי הוצאות קבוע של 30% מהמחזור, כלומר הכנסה חייבת של כ-{money(deemed)} בשנה, לעומת כ-{money(profit_y)} לפי ההוצאות שהזנתם. אם ההוצאות בפועל גבוהות מ-30% מהמחזור, המסלול הרגיל עדיף." if he
                               else f"On the track 30% of turnover is deducted as expenses: about {money(deemed)} taxable a year, against about {money(profit_y)} from the expenses you entered. If your real expenses are above 30% of turnover, the regular track is better."))
            out.append("- " + ("ברוב המקרים בלי מקדמות; תיאום מס מקוון עד 25.12, ודיווח שנתי מקוצר עד 31.3 של השנה הבאה." if he
                               else "In most cases no advances; online tax coordination by 25.12, and a shortened annual report by 31.3 of the next year."))
            if not mi["active"] and status != "possible":
                out.append("- " + ("הלוח למטה בנוי על המסלול הרגיל. אם תבחרו בעסק זעיר, הריצו שוב עם \"micro_business\": true." if he
                                   else "The calendar below assumes the regular track. If you choose micro-business, run again with \"micro_business\": true."))
            if mi.get("unknown_25"):
                out.append("- " + ("לבדוק: אם יותר מ-25% מההכנסות מגיעות מקרוב משפחה או ממי שהיה המעסיק שלכם בשלוש השנים האחרונות, אין מסלול עסק זעיר." if he
                                   else "Check: if more than 25% of income comes from a relative or from someone who employed you in the last three tax years, the micro track is not available."))
        else:
            reasons = {"status": ("", ""), "over_ceiling": ("המחזור מעל התקרה", "turnover above the ceiling"),
                       "employees": ("יש עובדים", "you employ workers"),
                       "own_employer": ("חלק מההכנסה מהמעסיק שלכם", "part of the income comes from your own employer"),
                       "over_25pct": ("יותר מ-25% מקרוב או ממעסיק בשלוש השנים האחרונות", "more than 25% from a relative or a recent employer")}
            out.append("- " + ("לא זמין: " if he else "Not available: ") + ", ".join(reasons[b][0 if he else 1] for b in mi["blockers"] if b in reasons) + ".")
        out.append("")

    # Zero-rated export of services, whenever there is any foreign client.
    if d["foreign"] != "none":
        out.append("**" + ("לקוח בחו\"ל: מע\"מ בשיעור אפס" if he else "Foreign client: zero-rated VAT") + ":**")
        if status == "murshe":
            out.append("- " + ("כעוסק מורשה, שירות לתושב חוץ חייב במע\"מ בשיעור אפס (סעיף 30(א)(5) לחוק), ולכן בחשבונית ללקוח בחו\"ל המע\"מ הוא 0%. ללקוחות בישראל גובים 18% כרגיל." if he
                               else "As murshe, a service to a foreign resident is zero-rated (VAT Law section 30(a)(5)), so the invoice to the foreign client carries 0% VAT. Israeli clients are charged 18% as usual."))
        else:
            out.append("- " + ("עוסק פטור לא גובה מע\"מ מאף לקוח. שיעור אפס משנה רק כעוסק מורשה: אז החשבונית ללקוח בחו\"ל היא 0%, ואפשר לקזז את המע\"מ על ההוצאות." if he
                               else "A patur charges no VAT to anyone. Zero rating matters only as murshe: then the invoice to the foreign client is 0% and you reclaim VAT on expenses."))
        out.append("- " + ("התנאים העיקריים לפני שמחייבים 0% (הרשימה אינה ממצה): הלקוח תושב חוץ שנמצא מחוץ לישראל ואין לו עסקים או פעילות בישראל; השירות לא ניתן בפועל גם לתושב ישראל בישראל, והלקוח אינו שותפות שרוב הזכויות בה של שותפים תושבי ישראל ואינו חברה שנחשבת תושבת ישראל לפי פקודת מס הכנסה (סעיף 30(א)(5), למעט שירות שהתמורה בעדו היא חלק מערך הטובין לפי פקודת המכס); השירות לא ניתן לגבי נכס שנמצא בישראל (תקנה 12א(א)); ההסכם אינו על מתן שירות לתושב חוץ אחר בזמן שהוא שוהה בישראל (תקנה 12א(ג)). אם אחד מהם לא מתקיים, או אם לא בטוחים, גובים מע\"מ מלא ושואלים את משרד מע\"מ." if he
                           else "Main conditions before charging 0% (not an exhaustive list): the client is a foreign resident located outside Israel with no business or activity in Israel; the service is not in fact also given to an Israeli resident in Israel, and the client is not a partnership most of whose rights are held by Israeli residents nor a company treated as Israeli-resident under the Income Tax Ordinance (section 30(a)(5), except a service whose payment is part of the customs value of goods); the service is not given in connection with an asset located in Israel (VAT regulation 12A(a)); the agreement is not to serve another foreign resident while that person is in Israel (regulation 12A(c)). If any one fails, or if unsure, charge full VAT and ask the VAT office."))
        out.append("")

    # Mandatory pension deposit.
    out.append("**" + ("פנסיה חובה לעצמאים" if he else "Mandatory pension deposit for the self-employed") + ":**")
    pp = pension["params"]
    if pension["applies"] is False:
        out.append("- " + (f"לפי הגיל שהזנתם ({pension['age']}) אין חובת הפקדה (החובה חלה בגילאי 21 עד 60). אפשר להפקיד מרצון." if he
                           else f"At the age you entered ({pension['age']}) there is no duty to deposit (it applies at ages 21 to 60). You may deposit voluntarily."))
    else:
        if pension["applies"] is None:
            out.append("- " + ("לא הזנתם גיל: החובה חלה על עצמאים בגילאי 21 עד 60." if he else "No age given: the duty applies to self-employed people aged 21 to 60."))
        if pension["six_months"]:
            out.append("- " + (f"אתם פותחים את העסק עד סוף יוני, כלומר תהיו רשומים לפחות 6 חודשים בשנת {d['year']}, ולכן חייבים להפקיד כבר עבור {d['year']}, עד 31.12.{d['year']}." if he
                               else f"You open by the end of June, so you will be registered at least 6 months of {d['year']} and must deposit for {d['year']} already, by 31.12.{d['year']}."))
        else:
            out.append("- " + (f"אתם פותחים את העסק מיולי ואילך, כלומר תהיו רשומים פחות מ-6 חודשים בשנת {d['year']}: אין חובה עבור {d['year']}, והחובה מתחילה בשנת {d['year'] + 1} (הפקדה עד 31.12.{d['year'] + 1})." if he
                               else f"You open from July onward, so under 6 months of {d['year']}: no duty for {d['year']}; it starts in {d['year'] + 1} (deposit by 31.12.{d['year'] + 1})."))
        out.append("- " + (f"שיעורים (נתוני {pension['params_year']}): 4.45% מההכנסה עד {money(pp['half_avg'])} ₪ בשנה, ו-12.55% מהיתרה עד {money(pp['avg'])} ₪. על ההכנסה שמעל אין חובה. לפי ההכנסה שהזנתם: כ-{money(pension['deposit'])} ₪ עבור {pension['first_year']}." if he
                           else f"Rates ({pension['params_year']} figures): 4.45% of income up to NIS {money(pp['half_avg'])} a year, and 12.55% of the rest up to NIS {money(pp['avg'])}. No duty above that. From the income you entered: about {money(pension['deposit'])} for {pension['first_year']}."))
        if intake.get("salaried_too"):
            out.append("- " + ("מי שגם שכיר מפקיד כעצמאי רק את ההפרש, אם ההפרשות בתלוש (עובד ומעסיק) נמוכות מהחובה כעצמאי." if he
                               else "If you are also salaried, you deposit as self-employed only the shortfall when the payslip deposits (employee plus employer) are below the self-employed duty."))
        out.append("- " + (f"מי שלא הפקיד והכנסתו מעל {money(pp['fine_income'])} ₪ (2026) מקבל התראה, ואם לא משלים תוך 90 יום, קנס של 500 ₪." if he
                           else f"Not deposited and income above NIS {money(pp['fine_income'])} (2026)? The Tax Authority sends a notice; if the shortfall is not deposited within 90 days, a fine of NIS 500."))
    out.append("")

    out += books_lines(status, he)

    # Annual return: online filing duty decides 31 May or 30 April.
    if status == "possible" or not micro_track(intake, d):
        of = online_filing(intake, d)
        out.append("**" + ("הדוח השנתי: הגשה מקוונת" if he else "Annual return: online filing") + (" (" + ("במסלול מורשה, או מחוץ למסלול עסק זעיר" if he else "murshe path, or outside the micro track") + ")" if status == "possible" else "") + ":**")
        if of["required"] is True:
            out.append("- " + (f"אתם חייבים בהגשה מקוונת ({of['why_he']}), ולכן המועד הוא 31 במאי {d['year'] + 1}." if he
                               else f"You are required to file online ({of['why_en']}), so the deadline is 31 May {d['year'] + 1}."))
        elif of["required"] is False:
            out.append("- " + (f"אתם לא חייבים בהגשה מקוונת ({of['why_he']}), ולכן המועד הוא 30 באפריל {d['year'] + 1}, גם אם תגישו באינטרנט." if he
                               else f"You are not required to file online ({of['why_en']}), so the deadline is 30 April {d['year'] + 1}, even if you file online by choice."))
        else:
            ask_he, ask_en = of.get("ask_he", ""), of.get("ask_en", "")
            out.append("- " + (f"30 באפריל {d['year'] + 1}, או 31 במאי {d['year'] + 1} אם אתם חייבים בהגשה מקוונת ({of['why_he']}). הלוח מציג את שני המועדים.{ask_he}" if he
                               else f"30 April {d['year'] + 1}, or 31 May {d['year'] + 1} if you are required to file online ({of['why_en']}). The calendar shows both.{ask_en}"))
        out.append("- " + ("רשות המסים נוהגת להאריך את המועדים האלה בכל שנה. בודקים את ההודעה של השנה הרלוונטית." if he
                           else "The Tax Authority usually extends these dates each year. Check that year's announcement."))
        out.append("")

    # Bituach Leumi: age and salary end.
    if btl.get("age_flag"):
        out.append("**" + ("ביטוח לאומי לפי גיל" if he else "Bituach Leumi at your age") + ":**")
        out.append("- " + ("מתחת לגיל 18 או מגיל פרישה (67 לגברים, 62 עד 65 לנשים לפי תאריך הלידה) חלים שיעורי דמי ביטוח אחרים, ולכן ההערכה לפי 7.7% ו-18% לא מוצגת. לחשב במחשבון של ביטוח לאומי: https://www.btl.gov.il/Insurance/Rates/Pages/לעצמאים.aspx" if he
                           else "Under 18, or from retirement age (67 for men, 62 to 65 for women by birth date), different contribution rates apply, so no 7.7% / 18% estimate is shown. Use the Bituach Leumi rates page and calculator: https://www.btl.gov.il/Insurance/Rates/Pages/לעצמאים.aspx"))
        out.append("")
    elif btl.get("age_maybe"):
        out.append("- " + ("ביטוח לאומי: ההערכה לפי השיעורים הרגילים, שחלים עד גיל פרישה (67 לגברים, 62 עד 65 לנשים לפי תאריך הלידה). אם כבר הגעתם לגיל פרישה חלים שיעורים אחרים: לבדוק בביטוח לאומי." if he
                           else "Bituach Leumi: the estimate uses the ordinary rates, which apply until retirement age (67 for men, 62 to 65 for women by birth date). If you have already reached it, different rates apply: check with BTL."))
        out.append("")
    if intake.get("employees"):
        out.append("**" + ("יש לכם עובדים: אתם גם מעסיקים" if he else "You will have employees: you are also an employer") + ":**")
        out += ["- " + x for x in ((
            "פותחים תיק ניכויים במס הכנסה (חובה כשמעסיקים עובדים).",
            "מדווחים לביטוח לאומי על כל עובד עם תחילת העבודה, ומעבירים את דמי הביטוח שנוכו משכר העובד עד ה-15 בכל חודש.",
            "דיווח ותשלום ניכויים למס הכנסה כל חודש, מועד הבסיס ב-16 בחודש; המועדים בלוח למטה לקוחים מעמודת הניכויים בלוח שפרסמה רשות המסים.",
            "פנסיה: חובה לבטח כל עובד בביטוח פנסיוני, בהפרשות של העובד ושל המעסיק.",
            "חישוב שכר, תלושים וחוזה עבודה לא נכללים בחבילה הזו: הסקילים israeli-payroll-calculator ו-israeli-employment-contracts בקטלוג.",
        ) if he else (
            "Open a withholding (deductions) file with income tax (required when you employ workers).",
            "Report each employee to Bituach Leumi when they start work, and transfer the contributions deducted from their pay by the 15th of each month.",
            "Monthly withholding report and payment to income tax, due on the 16th as the base date; the dates in the calendar below come from the withholding column of the Tax Authority's published table.",
            "Pension: every employee must be insured in a pension plan, with deposits by both the employee and the employer.",
            "Payroll, payslips and the employment contract are outside this pack: see the israeli-payroll-calculator and israeli-employment-contracts skills in the catalog.",
        ))]
        out.append("")
    if intake.get("salaried_too"):
        out.append("**" + ("משכורת" if he else "Salary") + ":**")
        out.append("- " + ("המשכורת לא נספרת בתקרת עוסק פטור, אבל היא כן נכנסת לחישוב מס הכנסה ולדוח השנתי." if he
                           else "Your salary does not count toward the patur ceiling, but it does count for income tax and the annual return."))
        if intake.get("salary_end_date"):
            out.append("- " + (f"המשכורת נגמרת ב-{intake['salary_end_date']}: מהחודש שאחריו המשכורת כבר לא ממלאת את מדרגת השיעור המופחת בביטוח לאומי, ולכן ההערכה בטבלה מביאה בחשבון את המשכורת רק בחודשים שבהם היא עוד משולמת. יש לדווח לביטוח לאומי על שינוי במקורות ההכנסה בטופס דין וחשבון רב שנתי." if he
                               else f"The salary ends on {intake['salary_end_date']}: from the next month it no longer fills the reduced-rate band at Bituach Leumi, so the estimate in the table counts the salary only for the months in which it is still paid. Report the change in your income sources to BTL on the multi-year report form."))
            out.append("- " + ("דמי אבטלה: מי שהתפטר מרצון בלי סיבה שהוכרה כמוצדקת זכאי רק 90 יום אחרי הפסקת העבודה, ועצמאים בדרך כלל לא מבוטחים בביטוח אבטלה. אם אתם שוקלים דמי אבטלה, לברר מול ביטוח לאומי לפני פתיחת התיק." if he
                               else "Unemployment benefit: someone who resigns without a cause recognised as justified is entitled only 90 days after stopping work, and the self-employed are generally not insured for unemployment. If you are counting on unemployment benefit, check with Bituach Leumi before you open the file."))
        out.append("")
    if d["six_a"]:
        out.append("- " + ("כל זכות מתארת גם כלל למי שעיקר הכנסתו ממשכורת ונותן לעסק שירות כמו הרצאה, הוראה, תרגום, כתיבה או עריכה: לפי התיאור שם הוא לא חייב להירשם, והמע\"מ חל על מקבל השירות. נוסח התקנה עצמו לא מזכיר משכורת, והסקיל לא מכריע בין השניים: לברר מול משרד מע\"מ."
                           if he else "Kol Zchut also describes a rule for people whose main income is a salary and who give a business services such as lecturing, teaching, translation, writing or editing: on that reading they need not register, and the client pays the VAT. The regulation text itself does not mention salary, and this skill does not decide between the two: confirm with the VAT office."))
        out.append("")
    if status == "murshe":
        out.append("- " + ("דוח תקופתי למע\"מ שלא הוגש במועד: קנס פיגורים של 252 ₪ לכל שבועיים או חלק מהם. מגישים גם דוח אפס." if he
                           else "A VAT periodic report filed late carries a late-filing fine of NIS 252 per two weeks or part. File a zero report too."))
        out.append("")
    return out


# How to confirm, shared by the memo and checklist step 0. The new-dealer guide lists three
# ways to open patur (online, through a representative linked to Sha'am, in person at the
# VAT office) and says further details are given at the regional VAT office (claims
# patur-open-channels, patur-open-inperson, vat-office-details). Filing the online request
# is itself a declaration that the business is not on the regulation 13 list (claim
# reg13-online-bar), so it comes only after the office has answered.
CONFIRM_STEPS = [
    ("שואלים את משרד מע\"מ האזורי לפני שמגישים משהו: מגיעים למשרד, פונים אליו דרך פרטי הקשר שלו ב-gov.il, או דרך מייצג מקושר לשע\"מ. מתארים במילים שלכם מה תעשו בפועל, לא רק את התואר.",
     "First ask the regional VAT office, before filing anything: visit the office, contact it through its details on gov.il, or go through a representative linked to Sha'am. Describe in your own words what you will actually do, not only your title."),
    ("רק אחרי שהמשרד אישר, מגישים את הבקשה המקוונת לפתיחת תיק עוסק פטור (https://www.gov.il/he/service/request-open-exempt-dealer-via-internet), או נרשמים דרך המייצג או במשרד. הגשת הבקשה היא הצהרה שהעסק לא נמנה על העיסוקים שבתקנה 13.",
     "Only after the office confirms, file the online osek patur request (https://www.gov.il/he/service/request-open-exempt-dealer-via-internet), or register through the representative or at the office. Filing the request declares that the business is not one of the regulation 13 occupations."),
]


def checklist_lines(intake, d, lang):
    he = lang == "he"
    t = L[lang]
    out = [f"## {t['checklist']}", ""]
    if d["result"] != "possible":
        return out + _checklist_path(intake, d, lang, "murshe")
    out += ["### " + ("0. קודם: לאשר מול משרד מע\"מ" if he else "0. First: confirm with the VAT office")]
    out += ["- " + (a if he else b) for a, b in CONFIRM_STEPS]
    out += ["- " + ("עד שיש תשובה, לא מוציאים קבלות או חשבוניות. אם עניתם \"לא בטוח\" או שהופיעה שורת אזהרה, לא מגישים את הבקשה המקוונת עד שמשרד מע\"מ עונה." if he
                    else "Until you have an answer, issue no receipts or invoices. If you answered \"unsure\" or the warning line fired, do not file the online request until the VAT office answers."), ""]
    out += ["### " + ("מסלול א: " if he else "Path A: ") + t["path_patur"], ""]
    out += _checklist_path(intake, dict(d, path="patur"), lang, "patur", level="####")
    out += ["### " + ("מסלול ב: " if he else "Path B: ") + t["path_murshe"], ""]
    out += _checklist_path(intake, dict(d, path="murshe"), lang, "murshe", level="####")
    return out


def _checklist_path(intake, d, lang, status, level="###"):
    he = lang == "he"
    out = []
    rented = intake.get("premises") == "rented"
    if status == "patur":
        steps = [
            ("1. מע\"מ ומס הכנסה יחד: בקשה מקוונת לפתיחת תיק עוסק פטור" if he else "1. VAT and income tax together: online osek patur opening request",
             "https://www.gov.il/he/service/request-open-exempt-dealer-via-internet",
             ["תעודת זהות", "אישור ניהול חשבון בנק", "חוזה שכירות או רכישה אם העסק בנכס שכור"] if he else ["ID card", "Bank account confirmation", "Lease or purchase contract if the business runs from rented premises"],
             ("מסרון ומייל עם עדכון הבקשה. השירות ללא עלות." if he else "SMS and email with the request status. The service is free.")),
            ("2. ביטוח לאומי: אין צורך בפנייה נפרדת. לפי הנתונים בבקשה המקוונת נקבע אם צריך תיק, ואם כן רשות המסים מעבירה הודעה אוטומטית לביטוח לאומי" if he else "2. Bituach Leumi: no separate application. The data in the online request decides whether a BTL file is needed; if so, the Tax Authority notifies BTL automatically",
             "https://www.btl.gov.il/Insurance/National%20Insurance/type_list/Self_Employed/Pages/howtoregister.aspx",
             ["הערכה של שעות עבודה והכנסה חודשית"] if he else ["Your estimate of weekly hours and monthly income"],
             ("הבקשה מועברת לביטוח לאומי ונפתח תיק. אחר כך מגיע דף תשלומים." if he else "The request is passed to BTL and a file is opened; a payment sheet follows.")),
        ]
    else:
        steps = [
            ("1. מע\"מ: טופס 821, פיזית במשרד האזורי (בתיאום תור) או דרך מייצג" if he else "1. VAT: Form 821, in person at the regional office (book an appointment) or through a representative",
             "https://www.gov.il/he/service/vat-821",
             ["טופס 821 מלא וחתום", "תעודת זהות", "צילום צ'ק מבוטל או אישור בנק", "חוזה שכירות או רכישה של מקום העסק", "הוכחת פעילות צפויה (הסכמים, חשבוניות ציוד, תעודת מקצוע)"] if he
             else ["Form 821 filled and signed", "ID card", "Cancelled cheque or bank confirmation", "Lease or purchase contract for the premises", "Proof of expected activity (contracts, equipment invoices, professional certificate)"],
             ("אישור רישום כעוסק מע\"מ, קוד משתמש וסיסמה לדיווח ולתשלום. התעודה נשלחת בדואר." if he else "Registration confirmation, user code and password for reporting and payment; the certificate is mailed later.")),
            ("2. מס הכנסה: הודעה לפקיד השומה, אפשר בטופס 5329 דרך מערכת פניות הציבור" if he else "2. Income tax: notice to the assessing officer, e.g. Form 5329 through the public-inquiries system",
             "https://www.gov.il/he/service/itc5329",
             (["טופס 5329 מלא", "מספר עוסק במע\"מ משלב 1"] + (["טופס 106 מהמעסיק"] if intake.get("salaried_too") else [])) if he
             else (["Form 5329 filled in", "Your VAT dealer number from step 1"] + (["Form 106 from your employer"] if intake.get("salaried_too") else [])),
             ("פתיחת תיק, ואחריה פנקס מקדמות בדואר." if he else "An open file, then an advances booklet by mail.")),
            ("3. ביטוח לאומי: טופס דין וחשבון רב שנתי (6101), מקוון או ידני" if he else "3. Bituach Leumi: multi-year report form (6101), online or on paper",
             "https://www.btl.gov.il/Insurance/National%20Insurance/type_list/Self_Employed/Pages/howtoregister.aspx",
             ["פרטים אישיים", "הערכת שעות עבודה והכנסה חודשית"] if he else ["Personal details", "Your estimate of weekly hours and monthly income"],
             ("פתיחת תיק עצמאי ודף תשלומים עם מקדמה חודשית." if he else "A self-employed file and a payment sheet with a monthly advance.")),
        ]
    for title, link, docs, get in steps:
        out += [f"{level} {title}", f"- {'קישור' if he else 'Link'}: {link}",
                f"- {'להכין' if he else 'Have ready'}: " + "; ".join(docs),
                f"- {'מה מקבלים' if he else 'What you get back'}: {get}", ""]
    extra = []
    if intake.get("employees") or rented:
        extra.append("תיק ניכויים: יש עובדים או שכירות של נכס לעסק, לכן פותחים גם תיק ניכויים." if he
                     else "Withholding (deductions) file: you employ workers or rent premises for the business, so open one too.")
    if intake.get("married_living_separately"):
        extra.append("בני זוג נשואים שחיים בנפרד ומגישים בנפרד: לצרף טופס 4440 חתום על ידי עורך דין." if he
                     else "Married and living separately, applying separately: attach Form 4440 signed by a lawyer.")
    if status == "murshe" and intake.get("clients") in ("mostly_business", "mixed") and d["foreign"] != "all":
        extra.append("אישור ניכוי מס במקור ואישור ניהול ספרים: לקוחות עסקיים מסוימים חייבים לנכות מס במקור מהתשלום לכם, בשיעור שקובע פקיד השומה. אחרי פתיחת התיק אפשר לפנות לפקיד השומה כדי להפחית את שיעור הניכוי או לקבל פטור, והלקוח בודק את האישור באתר רשות המסים (https://www.gov.il/he/service/itc-gmishurim). מה שנוכה מקוזז מהמקדמות ומהמס השנתי." if he
                     else "Withholding-at-source and bookkeeping certificate: some business clients must withhold income tax from what they pay you, at the rate the assessing officer sets. Once the file is open you can ask the assessing officer to reduce the rate or exempt you, and the client checks the certificate on the Tax Authority site (https://www.gov.il/he/service/itc-gmishurim). Amounts withheld are credited against your advances and annual tax.")
    elif status == "patur" and d["foreign"] != "all":
        extra.append("ניכוי מס במקור: מספטמבר 2017 רשות המסים נותנת אישור פטור מניכוי במקור לבעלי תיק חדש במס הכנסה שסווגו כעוסק פטור. אם לקוח מבקש אישור, בודקים אותו באתר רשות המסים." if he
                     else "Withholding at source: since September 2017 the Tax Authority gives new income tax files classified as osek patur an exemption certificate from withholding. If a client asks for it, check it on the Tax Authority site.")
    if intake.get("salaried_too") and intake.get("salary_end_date"):
        extra.append("המשכורת נגמרת השנה: בסוף השנה תקבלו טופס 106 מהמעסיק עבור חודשי המשכורת, ומצרפים אותו לדוח השנתי." if he
                     else "Your salary ends this year: you get Form 106 from the employer for the salaried months at year end, and attach it to the annual return.")
    if intake.get("btl_standing_order", True):
        extra.append("הוראת קבע לביטוח לאומי: אפשר להקים באתר הבנק לקוד מוטב 28900." if he
                     else "BTL standing order: set it up on your bank's website to beneficiary code 28900.")
    if extra:
        out += [f"{level} " + ("עוד" if he else "Also"), *[f"- {e}" for e in extra], ""]
    return out


def sheet_lines(intake, d, btl, lang):
    he = lang == "he"
    t = L[lang]
    blank = f"____ ({t['fill']})"

    def v(key):
        val = intake.get(key)
        return blank if val in (None, "") else str(val)

    turnover = money(d["turnover"])
    if not intake.get("salaried_too"):
        salaried_text = "לא" if he else "no"
    elif intake.get("salary_end_date"):
        salaried_text = (f"כן, עד {intake['salary_end_date']}" if he else f"yes, until {intake['salary_end_date']}")
    else:
        salaried_text = "כן" if he else "yes"
    rows = [
        ("שם מלא" if he else "Full name", v("name"), "VAT, IT, BTL"),
        ("מספר זהות" if he else "ID number", v("id_number"), "VAT, IT, BTL"),
        ("כתובת פרטית" if he else "Private address", v("private_address"), "VAT, IT, BTL"),
        ("טלפון" if he else "Phone", v("phone"), "VAT, IT, BTL"),
        ("דואר אלקטרוני" if he else "Email", v("email"), "VAT, BTL"),
        ("שם העסק" if he else "Business name", v("business_name"), "VAT, IT"),
        ("מהות העיסוק" if he else "Nature of activity", v("activity"), "VAT, IT"),
        ("כתובת העסק" if he else "Business address",
         (v("private_address") + (" (בית)" if he else " (home)")) if intake.get("premises") == "home" else blank, "VAT, IT"),
        ("תאריך פתיחת העסק" if he else "Business start date", v("start_date"), "VAT, IT, BTL"),
        ("מחזור שנתי צפוי" if he else "Expected annual turnover", turnover, "VAT, IT"),
        ("סוג תיק במע\"מ" if he else "VAT file type", t["murshe"] if d["result"] == "murshe" else (t["possible"] + (" (אחרת עוסק מורשה)" if he else " (otherwise osek murshe)")), "VAT"),
        ("מספר עוסק במע\"מ" if he else "VAT dealer number", f"____ ({'מתקבל ממע\"מ' if he else 'from VAT, step 1'})", "IT"),
        ("פרטי חשבון בנק של העסק" if he else "Business bank account", blank, "VAT"),
        ("מקום העסק" if he else "Premises", ({"home": "בית", "rented": "שכור", "owned": "בבעלות"}.get(intake.get("premises"), v("premises")) if he else v("premises")), "VAT"),
        ("שכיר במקביל" if he else "Also salaried", salaried_text, "IT, BTL"),
        ("שעות עבודה שבועיות צפויות" if he else "Expected weekly hours", v("hours_per_week"), "BTL"),
        ("הכנסה חודשית צפויה מהעסק (אחרי הוצאות)" if he else "Expected monthly business income (after expenses)", money(btl["profit"]), "BTL"),
    ]
    out = [f"## {t['sheet']}", "", f"| {t['field']} | {t['value']} | {'לאן' if he else 'Used by'} |", "|---|---|---|"]
    out += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    out.append("")
    return out


def calendar_lines(events, lang, heading=None):
    t = L[lang]
    out = ([f"## {t['calendar']}", ""] if heading is None else [heading, ""]) + [f"| {t['date']} | {t['authority']} | {t['what']} |", "|---|---|---|"]
    out += [f"| {e[0].isoformat()} | {e[1]} | {e[2]} |" for e in events]
    out.append("")
    return out


def write_ics(events, path):
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//skills-il//israeli-osek-opening-kit//EN", "CALSCALE:GREGORIAN"]
    for date, auth, what in events:
        uid = uuid.uuid5(uuid.NAMESPACE_URL, f"osek:{date.isoformat()}:{auth}:{what}")
        summary = f"{auth}: {what}".replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
        lines += ["BEGIN:VEVENT", f"UID:{uid}@skills-il", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{date.strftime('%Y%m%d')}",
                  f"DTEND;VALUE=DATE:{(date + dt.timedelta(days=1)).strftime('%Y%m%d')}",
                  f"SUMMARY:{summary}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(fold(l) for l in lines) + "\r\n")


def fold(line):
    """RFC 5545 line folding at 75 octets."""
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        e = ch.encode("utf-8")
        if len(cur) + len(e) > (75 if not parts else 74):
            parts.append(cur.decode("utf-8"))
            cur = b""
        cur += e
    parts.append(cur.decode("utf-8"))
    return "\r\n ".join(parts)


def run(intake, out_dir, lang):
    warnings = []
    for key in ("start_date",):
        if not intake.get(key):
            sys.exit(f"error: intake is missing '{key}' (YYYY-MM-DD)")
    if not (intake.get("expected_monthly_turnover") or intake.get("expected_annual_turnover")):
        sys.exit("error: give expected_monthly_turnover or expected_annual_turnover")
    d = decide(intake, warnings)
    btl = btl_estimate(intake, d["year"], warnings)
    pension = pension_estimate(intake, d, warnings)
    if intake.get("age") is None:
        warnings.append(("No age given: Bituach Leumi uses different rates under 18 and from retirement age, and the pension duty applies at ages 21 to 60. Add \"age\" to the intake.",
                         "לא הוזן גיל: בביטוח לאומי חלים שיעורים אחרים מתחת לגיל 18 ומגיל פרישה, וחובת הפנסיה חלה בגילאי 21 עד 60. כדאי להוסיף \"age\" לנתונים."))
    if btl["meets"] and btl.get("salary") and btl.get("amount_with_salary") is not None:
        warnings.append(("BTL estimate with a salary: your salary fills the reduced-rate band first; the minimum-income floor was not applied. BTL makes the final calculation.",
                         "הערכת ביטוח לאומי עם משכורת: המשכורת ממלאת קודם את מדרגת השיעור המופחת, ורצפת ההכנסה המזערית לא הופעלה. החישוב הסופי של ביטוח לאומי."))
    if btl["meets"] and not btl.get("age_flag"):
        warnings.append(("BTL estimate is a flat calculation; BTL deducts 52% of the national insurance part from the income base, so the real advance is a little lower.",
                         "הערכת ביטוח לאומי היא חישוב פשוט; ביטוח לאומי מפחית מבסיס ההכנסה 52% מדמי הביטוח הלאומי, כך שהמקדמה בפועל קצת נמוכה יותר."))
    if d["result"] == "possible":
        paths = {"patur": build_calendar(intake, dict(d, path="patur"), lang, warnings, pension),
                 "murshe": build_calendar(intake, dict(d, path="murshe"), lang, warnings, pension)}
    else:
        paths = {"murshe": build_calendar(intake, d, lang, warnings, pension)}
    events = sorted(e for p in paths.values() for e in p)
    t = L[lang]
    md = [f"# {t['title']}: {intake.get('name') or ''}".rstrip(": "), "", f"> {t['disclaimer']}", ""]
    md += memo_lines(intake, d, btl, pension, lang)
    md += checklist_lines(intake, d, lang)
    md += sheet_lines(intake, d, btl, lang)
    if d["result"] == "possible":
        md += [f"## {t['calendar']}", ""]
        md += calendar_lines(paths["patur"], lang, "### " + ("מסלול א: " if lang == "he" else "Path A: ") + t["path_patur"] + " (osek_calendar_patur.ics)")
        md += calendar_lines(paths["murshe"], lang, "### " + ("מסלול ב: " if lang == "he" else "Path B: ") + t["path_murshe"] + " (osek_calendar_murshe.ics)")
    else:
        md += calendar_lines(paths["murshe"], lang)
    md += [f"## {t['warnings']}", ""] + [f"- {w[1] if lang == 'he' else w[0]}" for w in dict.fromkeys(warnings)] + [""]
    os.makedirs(out_dir, exist_ok=True)
    md_path = os.path.join(out_dir, "osek_pack.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    ics = {}
    for name in ("osek_calendar.ics", "osek_calendar_patur.ics", "osek_calendar_murshe.ics"):
        p = os.path.join(out_dir, name)
        if os.path.exists(p):
            os.remove(p)  # a stale file from an earlier run must not survive
    if d["result"] == "possible":
        for k in ("patur", "murshe"):
            ics[k] = os.path.join(out_dir, f"osek_calendar_{k}.ics")
            write_ics(paths[k], ics[k])
    else:
        ics["murshe"] = os.path.join(out_dir, "osek_calendar.ics")
        write_ics(paths["murshe"], ics["murshe"])
    dm = dict(d, path="murshe")
    dp = dict(d, path="patur")
    summary = {"status": "murshe_mandatory" if d["result"] == "murshe" else "patur_possible_confirm_first", "rule": d["rule"],
               "murshe_worth_weighing": d["murshe_worth_weighing"], "voluntary_considerations": d["voluntary"],
               "keyword_warning": d["reg13_suggestion"],
               "annual_turnover": d["turnover"], "ceiling": d["ceiling"], "vat_frequency": d["vat_frequency"],
               "btl_monthly_estimate": btl.get("amount_with_salary") if btl.get("amount_with_salary") is not None else btl.get("amount"),
               "btl_with_salary": btl.get("amount_with_salary"), "btl_age_flag": bool(btl.get("age_flag")),
               "micro_business_patur_path": micro_track(intake, dp) if d["result"] == "possible" else None,
               "micro_business_murshe_path": micro_track(intake, dm), "micro_eligible": micro_info(intake, d)["eligible"],
               "foreign_clients": d["foreign"], "pension_first_year": pension["first_year"],
               "pension_applies": pension["applies"], "pension_deposit_estimate": pension["deposit"],
               "online_filing_required_murshe_path": None if micro_track(intake, dm) else online_filing(intake, d)["required"],
               "calendar_from": events[0][0].isoformat() if events else None,
               "calendar_to": events[-1][0].isoformat() if events else None,
               "events": {k: len(v) for k, v in paths.items()},
               "files": [md_path] + list(ics.values())}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def main():
    ap = argparse.ArgumentParser(
        description="Build an Israeli business-opening pack: whether osek murshe is mandatory (and both paths when it is not), registration checklist, details sheet, first-year calendar (.md + .ics). Offline, stdlib only.")
    ap.add_argument("--input", help="intake JSON file (see --template)")
    ap.add_argument("--example", action="store_true", help="run the built-in example intake")
    ap.add_argument("--template", action="store_true", help="print an empty intake template and exit")
    ap.add_argument("--out", default="osek-pack", help="output directory (default: ./osek-pack)")
    ap.add_argument("--lang", choices=["en", "he"], default="en", help="output language")
    ap.add_argument("--start", help="business start date YYYY-MM-DD")
    ap.add_argument("--monthly-turnover", type=float, help="expected monthly turnover")
    ap.add_argument("--annual-turnover", type=float, help="expected annual turnover (full-year basis)")
    ap.add_argument("--profession", help="profession or activity, e.g. 'graphic designer'")
    ap.add_argument("--group-classes", choices=["yes", "no", "unsure"], help="regulation 13(4): will you run a school or classes for groups of at least five students (beyond 30 incidental days a year)? yes = murshe is mandatory")
    ap.add_argument("--reg13", choices=["yes", "no", "unsure"], help="is the occupation, or any activity, on the regulation 13 list (incl. regulation 6A services)? yes = murshe is mandatory; no or unsure = patur possible, confirm first")
    ap.add_argument("--spouse-age", type=int, help="spouse's age (online-filing retirement exemption)")
    ap.add_argument("--no-spouse", action="store_true", help="no spouse (online-filing tests look only at you)")
    ap.add_argument("--employees", action="store_true", help="the business will employ workers")
    ap.add_argument("--spouse-income", type=float, help="spouse's expected annual income from work or business (decides online filing)")
    ap.add_argument("--clients", choices=["private", "mostly_business", "mixed"])
    ap.add_argument("--abroad-only", action="store_true", help="all clients are abroad (export services)")
    ap.add_argument("--equipment", type=float, help="planned equipment purchases including VAT")
    ap.add_argument("--hours", type=float, help="expected working hours per week")
    ap.add_argument("--expenses", type=float, help="expected monthly expenses")
    ap.add_argument("--salary", type=float, help="monthly salary if also salaried")
    ap.add_argument("--salary-end", help="last day of the salaried job if it ends, YYYY-MM-DD")
    ap.add_argument("--foreign", choices=["none", "some", "all"], help="clients abroad: none, some or all")
    ap.add_argument("--age", type=int, help="age (Bituach Leumi rates and the pension duty depend on it)")
    ap.add_argument("--micro", choices=["yes", "no"], help="choose the micro-business track (if eligible)")
    a = ap.parse_args()

    if a.template:
        print(json.dumps(TEMPLATE, ensure_ascii=False, indent=2))
        return
    if a.example:
        intake = dict(EXAMPLE_INTAKE)
    elif a.input:
        with open(a.input, encoding="utf-8") as f:
            intake = normalise_template_values(json.load(f))
    else:
        intake = {}
    cli = {"start_date": a.start, "expected_monthly_turnover": a.monthly_turnover,
           "expected_annual_turnover": a.annual_turnover, "profession": a.profession,
           "clients": a.clients, "equipment_purchases_incl_vat": a.equipment,
           "hours_per_week": a.hours, "expected_monthly_expenses": a.expenses}
    for k, val in cli.items():
        if val is not None:
            intake[k] = val
    if a.reg13:
        intake["reg13_profession"] = parse_reg13(a.reg13)
    if a.group_classes:
        intake["group_classes_5plus"] = parse_reg13(a.group_classes)
    if a.spouse_age is not None:
        intake["spouse_age"] = a.spouse_age
    if a.no_spouse:
        intake["has_spouse"] = False
    if a.employees:
        intake["employees"] = True
    if a.spouse_income is not None:
        intake["spouse_income_annual"] = a.spouse_income
    if a.abroad_only:
        intake["foreign_clients"] = "all"
    if a.foreign:
        intake["foreign_clients"] = a.foreign
    if a.age is not None:
        intake["age"] = a.age
    if a.salary_end:
        intake["salary_end_date"] = a.salary_end
    if a.micro:
        intake["micro_business"] = a.micro == "yes"
    if a.salary is not None:
        intake["salaried_too"], intake["monthly_salary"] = True, a.salary
    if not intake:
        ap.print_help()
        sys.exit(1)
    intake.setdefault("reg13_profession", None)
    run(intake, a.out, a.lang)


if __name__ == "__main__":
    main()
