#!/usr/bin/env python3
"""Planning estimate for an Israeli household that sells one apartment and buys another.

Computes, side by side for several orders of deals (sell first / buy first / same day):
  * betterment tax (mas shevach) on the sale: single-apartment exemption check
    (section 49B(2) conditions as published by the Israel Tax Authority), the exemption
    ceiling, and the linear split of the real gain by days (section 48A definitions);
  * purchase tax (mas rechisha) on the new home: single-apartment track, replacement
    ("mishaper diyur") relief with its sale window, the additional-apartment track, and the
    oleh (regulation 12) and disability (regulation 11) reductions where the inputs say so;
  * a deadline calendar that shows the betterment-tax and the purchase-tax last days.

This is a PLANNING ESTIMATE ONLY. It is not a self-assessment, not a declaration to the
Real Estate Taxation office, and not tax advice. The deal lawyer files the declarations.

No CPI data is bundled. Indexation is driven by ratios YOU supply
(CPI known at the sale date / CPI known at the purchase or expense date). A ratio of 1.0
means "no indexation", and the report says so.

Day counts follow the statute's ratios: "the period from the purchase day to day X" is
(X minus purchase day) in days, so a boundary day belongs to the period it closes
(1.1.2014 is in the exempt part; 7.11.2001 in the first part; 31.12.2011 in the middle part).

Standard library only. No network access. Deterministic.

Usage:
  python3 home_deal_planner.py INPUT.json [--json OUT.json]
  python3 home_deal_planner.py -            (read the JSON from standard input)
  python3 home_deal_planner.py --example    (print a sample input and exit)
  python3 home_deal_planner.py --self-test
"""
import argparse
import calendar
import datetime as dt
import json
import sys

D = dt.date

# ---------------------------------------------------------------------------
# Tables (each with its source, see evidence.json in the skill folder)
# ---------------------------------------------------------------------------

# Purchase tax, single residential apartment of an Israeli-resident individual.
# Israel Tax Authority execution directive 1/2025: frozen 16.1.2025-15.1.2028
# (Kol Zchut: same table from 16.01.2024).
SINGLE_BRACKETS = [  # (upper bound of bracket, rate)
    (1_978_745, 0.0),
    (2_347_040, 0.035),
    (6_055_070, 0.05),
    (20_183_565, 0.08),
    (None, 0.10),
]
SINGLE_VALID = (D(2024, 1, 16), D(2028, 1, 15))

# Purchase tax, residential apartment that is NOT the single apartment, and any buyer who is
# not an Israeli-resident individual. Temporary order: 8% / 10%, extended to 10.2.2027.
ADDITIONAL_BRACKETS = [(6_055_070, 0.08), (None, 0.10)]
ADDITIONAL_VALID = (D(2024, 1, 16), D(2027, 2, 10))

# Oleh relief (regulation 12, Kol Zchut "hanacha be-mas rechisha le-olim").
OLEH_NEW_RULES_FROM = D(2024, 8, 15)
OLEH_NEW_BRACKETS = [(1_978_745, 0.0), (6_055_070, 0.005), (20_183_565, 0.08)]  # single apt only
OLEH_NEW_PRICE_CAP = 20_183_565
OLEH_NEW_VALID = (D(2024, 8, 15), D(2028, 1, 15))
OLEH_OLD_BRACKETS = [(1_988_090, 0.005), (None, 0.05)]  # aliyah or purchase before 15.8.2024
OLEH_OLD_VALID = (D(2024, 1, 16), D(2028, 1, 15))
OLEH_YEARS_AFTER = 7
OLEH_MONTHS_BEFORE = 12

# Disability relief (regulation 11, Kol Zchut "hanacha be-mas rechisha le-nechim").
DISABLED_SINGLE_CAP = 2_500_000
DISABLED_SINGLE_BRACKETS = [(1_978_745, 0.0), (None, 0.005)]
DISABLED_FLAT_RATE = 0.005
# Regulation 11 gives the same rates to the disabled (as defined there), the blind, hostile-action victims
# (and their bereaved families) and bereaved families of fallen soldiers and security forces.
# Minimum permanent degree per group (regulation 1, definitions of "disabled" and "hostile-action victim").
REG11_THRESHOLDS = {
    "idf_disabled": 19, "nazi_war_disabled": 19, "hostile_action_victim": 19,
    "road_accident_disabled": 50, "paralysis_amputation": 50,
    "work_injury": 50,                 # and entitled to a National Insurance pension or grant
    "nazi_persecution_disabled": 50,   # and receiving benefits from the state
    "bl_general_disability": 75,       # incapacity to earn a living
    "severe_disability": 100,          # or 90% across several organs by the special calculation
}
# Groups that need recognition rather than a degree.
REG11_RECOGNITION = ("blind", "bereaved_family", "hostile_action_bereaved")
# A bare "disabled" falls under the regulation 1 catch-all, 100% (or 90% across several organs).
REG11_ALIASES = {"holocaust_survivor": "nazi_persecution_disabled", "disabled": "severe_disability"}
REG11_MAX_USES = 2
REG11_OTHER = ("other",)

# Surtax (Income Tax Ordinance s.121B(e)): a home sale's gain counts only if the sale is not exempt and the
# sale value exceeds this amount (2025 and 2026).
SURTAX_HOME_THRESHOLD = 5_385_285
SURTAX_THRESHOLD_VALID = (D(2025, 1, 1), D(2026, 12, 31))

# Single-apartment exemption ceiling (sale value), 1.1.2024-31.12.2027.
EXEMPTION_CEILING = 5_008_000
CEILING_VALID = (D(2024, 1, 1), D(2027, 12, 31))

# Linear split dates (section 48A definitions; Tax Authority guide 2026).
START_DAY = D(2001, 11, 7)           # "yom ha-tchila": first part = purchase to 7.11.2001
CHANGE_DAY_END = D(2011, 12, 31)     # middle part ends on the day before 1.1.2012
TRANSITION_DAY = D(2014, 1, 1)       # "yom ha-maavar": exempt part = purchase to 1.1.2014
INFLATION_TAXABLE_END = D(1993, 12, 31)
REDUCTION_FROM, REDUCTION_TO = D(2001, 11, 7), D(2003, 12, 31)   # section 48A(d1)
ADVANCE_15_UNTIL = D(2001, 11, 6)    # advance 15% if bought until 6.11.2001

RATE_PRE_2001 = 0.47      # highest rate in section 121 (guide table)
RATE_2001_2011 = 0.20     # "up to 20%"
RATE_AFTER_2011 = 0.25
RATE_NEW_LINEAR = 0.25
RATE_TAXABLE_INFLATION = 0.10

BROKER_CAP = 0.02         # brokerage deductible up to 2% of the price, at purchase and at sale

# Replacement windows (directive 2/2026): 18 months for a replacement bought
# 1.6.2023-31.5.2025, otherwise 24 months; contractor purchase: 12 months from possession.
SHORT_WINDOW = (D(2023, 6, 1), D(2025, 5, 31))
# War-time extension (directive 2/2026, "second determining period"); it covers the purchase-tax
# windows of section 9(c1c)(2)(b) AND the betterment rule of section 49C(1).
WAR2 = (D(2026, 2, 28), D(2026, 5, 31))
WAR2_FLOOR = D(2026, 8, 31)

HOLD_MONTHS = 18          # 49B(2) holding period and cooling between exempt sales
DECLARATION_DAYS = 30     # section 73: declaration within 30 days of the deal
PAYMENT_DAYS = 60         # self-assessment payment within 60 days of the deal


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_date(s):
    if s is None or s == "":
        return None
    if isinstance(s, D):
        return s
    return dt.date.fromisoformat(str(s))


def add_months(d, months):
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    last = calendar.monthrange(y, m)[1]
    # Month-end stays month-end (directive 2/2026: 30.4.2025 + 18 months = 31.10.2026).
    if d.day == calendar.monthrange(d.year, d.month)[1]:
        return D(y, m, last)
    return D(y, m, min(d.day, last))


def overlaps(a_start, a_end, b_start, b_end):
    return a_start <= b_end and b_start <= a_end


def money(x):
    return f"{x:,.0f} ILS"


def bracket_tax(price, brackets):
    tax, lower, lines = 0.0, 0.0, []
    for upper, rate in brackets:
        top = price if upper is None else min(price, upper)
        if top > lower:
            part = top - lower
            tax += part * rate
            lines.append((lower, top, rate, part * rate))
        if upper is None or price <= upper:
            break
        lower = upper
    return tax, lines


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------

def extend_for_war(start, end, notes):
    """Directive 2/2026: if the period touches 28.2.2026-31.5.2026 by at least one day,
    the last day moves to 3 months after the later of (31.5.2026, the original end)."""
    if start == WAR2[1]:
        notes.append("the period starts on 31.5.2026, the last day of the war-time period; Kol Zchut "
                     "lists the extension for purchases up to 30.5.2026, so ask the lawyer whether it applies")
    if overlaps(start, end, WAR2[0], WAR2[1]):
        new_end = max(add_months(end, 3), WAR2_FLOOR)
        notes.append(f"war-time extension (directive 2/2026) moved {end.isoformat()} to {new_end.isoformat()}")
        return new_end
    if D(2023, 10, 7) <= end < D(2026, 2, 28):
        notes.append("this window ended before 28.2.2026; earlier war-time extension laws may have "
                     "applied to it, confirm with the deal lawyer")
    return end


def window_months(new_purchase):
    return 18 if SHORT_WINDOW[0] <= new_purchase <= SHORT_WINDOW[1] else 24


def replacement_window_end(new_purchase, from_contractor=False, possession=None,
                           actual_possession=None, delay_beyond_buyer=False):
    """Last day to sell the old apartment and keep the single-apartment PURCHASE-TAX track."""
    notes = []
    months = window_months(new_purchase)
    end_a = extend_for_war(new_purchase, add_months(new_purchase, months), notes)
    notes.insert(0, f"{months} months from the new purchase ({new_purchase.isoformat()})")
    end = end_a
    if from_contractor and (possession or actual_possession):
        base = possession
        if actual_possession and (possession is None or (actual_possession > possession and delay_beyond_buyer)):
            base = actual_possession
            notes.append("contractor route counted from actual delivery (delayed for reasons outside the buyer's control)")
        elif actual_possession and possession and actual_possession > possession:
            notes.append("delivery is late: if the delay is outside the buyer's control the 12 months run from "
                         "actual delivery; set delay_beyond_buyer_control to use it")
        n2 = []
        end_b = extend_for_war(base, add_months(base, 12), n2)
        notes.append(f"contractor route: 12 months from possession ({base.isoformat()}) "
                     f"= {end_b.isoformat()}" + (f"; {'; '.join(n2)}" if n2 else ""))
        end = max(end_a, end_b)
        notes.append("the later of the two routes applies")
    return end, months, notes


def betterment_replacement_ok(new_purchase, sale_date):
    """Section 49C(1) as described in directive 2/2026 (section 2.2.1): the sold apartment still
    counts as the single apartment if the other one was bought as its replacement within 24 months
    (18 for a replacement bought 1.6.2023-31.5.2025) before the sale, with the war-time extension."""
    notes = []
    months = window_months(new_purchase)
    end = extend_for_war(new_purchase, add_months(new_purchase, months), notes)
    return sale_date <= end, end, months, notes


# ---------------------------------------------------------------------------
# Betterment tax
# ---------------------------------------------------------------------------

def real_gain(sale, warnings=None):
    warnings = warnings if warnings is not None else []
    price = float(sale["purchase_price"])
    sale_price = float(sale["sale_price"])
    ratio = float(sale.get("cpi_ratio", 1.0))
    ratios = [ratio]
    adj_cost = price * ratio
    nominal_cost = price
    for e in sale.get("expenses", []):
        amt = float(e["amount"])
        kind = e.get("kind")
        if kind in ("broker_purchase", "broker_sale"):
            base = price if kind == "broker_purchase" else sale_price
            cap = base * BROKER_CAP
            if amt > cap:
                warnings.append(f"{e.get('label', kind)}: brokerage capped at 2% of the price "
                                f"({money(cap)} instead of {money(amt)})")
                amt = cap
        r = float(e.get("cpi_ratio", 1.0))
        ratios.append(r)
        adj_cost += amt * r
        nominal_cost += amt
    if any(r < 1.0 for r in ratios):
        warnings.append("a CPI ratio is below 1.0 (prices fell): the inflationary amount is negative and the "
                        "real gain exceeds the nominal gain; ask the lawyer how the index decline is treated")
    gain = sale_price - nominal_cost
    inflationary = adj_cost - nominal_cost
    real = sale_price - adj_cost
    return {"sale_price": sale_price, "nominal_cost": nominal_cost, "adjusted_cost": adj_cost,
            "nominal_gain": gain, "inflationary_amount": inflationary, "real_gain": real}


def split_days(purchase, sale_date):
    """Section 48A ratios: first part = purchase to 7.11.2001; middle part = from 7.11.2001 (or the
    purchase, the later) to 31.12.2011, the day before 1.1.2012; exempt part for a qualifying
    apartment = purchase to 1.1.2014."""
    total = (sale_date - purchase).days
    if total <= 0:
        raise ValueError("sale date must be after the purchase date")
    p1 = max(0, (min(sale_date, START_DAY) - purchase).days)
    s2 = max(purchase, START_DAY)
    e2 = min(sale_date, CHANGE_DAY_END)
    p2 = max(0, (e2 - s2).days)
    p3 = total - p1 - p2
    pre14 = max(0, (min(sale_date, TRANSITION_DAY) - purchase).days)
    return {"total": total, "pre_7_11_2001": p1, "7_11_2001_to_31_12_2011": p2,
            "after_2011": p3, "pre_1_1_2014": pre14, "after_1_1_2014": total - pre14}


def new_linear_tax(real, days):
    taxable = real * days["after_1_1_2014"] / days["total"] if real > 0 else 0.0
    return {"method": "new linear (qualifying apartment)",
            "taxable_real_gain": taxable, "tax": taxable * RATE_NEW_LINEAR,
            "note": "real gain until 1.1.2014 exempt, 25% after; inflationary amount exempt"}


def regular_linear_tax(real, days, taxable_inflation=None):
    if real <= 0:
        parts = [0.0, 0.0, 0.0]
    else:
        parts = [real * days["pre_7_11_2001"] / days["total"],
                 real * days["7_11_2001_to_31_12_2011"] / days["total"],
                 real * days["after_2011"] / days["total"]]
    tax = parts[0] * RATE_PRE_2001 + parts[1] * RATE_2001_2011 + parts[2] * RATE_AFTER_2011
    note = "47% / 20% / 25% by period (47% and 20% are the ceilings of those periods)"
    if taxable_inflation:
        tax += taxable_inflation * RATE_TAXABLE_INFLATION
        note += f"; plus 10% on taxable inflationary amount {money(taxable_inflation)}"
    return {"method": "regular linear", "parts": parts, "tax": tax, "note": note}


def exemption_check(sale, household, sale_date, other_apartments_at_sale, notes):
    """Returns (eligible: bool, reasons list, open questions)."""
    reasons, unsure = [], []
    if not sale.get("qualifying_apartment", True):
        reasons.append("not a qualifying residential apartment (dira mezaka)")
    seller_resident = household.get("seller_resident_at_sale", household.get("israeli_resident", True))
    certificate = (household.get("seller_no_home_certificate")
                   or household.get("foreign_no_home_certificate"))
    if not seller_resident and not certificate:
        reasons.append("seller not an Israeli resident: under section 49A(a) he is treated as owning a home in "
                       "his country of residence until he produces a certificate from that country's tax "
                       "authorities that he owns none; get the certificate before relying on the exemption")
    start = parse_date(sale.get("became_residential_date")) or parse_date(sale["purchase_date"])
    if sale.get("acquisition") == "inheritance":
        unsure.append("inherited apartment: the 18-month count and the section 49B(5) route need the "
                      "lawyer; the holding test below uses the date you gave")
    if add_months(start, HOLD_MONTHS) > sale_date:
        reasons.append(f"held less than 18 months since {start.isoformat()} (earliest: "
                       f"{add_months(start, HOLD_MONTHS).isoformat()})")
    elif add_months(start, HOLD_MONTHS) == sale_date:
        unsure.append("the sale falls exactly on the 18-month anniversary; do not plan on the boundary day")
    prior = parse_date(household.get("prior_49b2_sale_date"))
    if prior and add_months(prior, HOLD_MONTHS) > sale_date:
        reasons.append(f"the household sold another apartment with this exemption on {prior.isoformat()}, "
                       f"less than 18 months before the sale")
    if sale.get("acquisition") == "gift":
        # Section 49F: 4 years from becoming owner if he did not live there; 3 years from the day he
        # began living there permanently as owner; for a recipient under 18, counted from age 18.
        got = parse_date(sale.get("gift_received_date"))
        lived = sale.get("gift_lived_in", False)
        moved = parse_date(sale.get("gift_moved_in_date"))
        adult = parse_date(sale.get("recipient_turned_18_date"))
        years = 3 if lived else 4
        start_g = moved if lived else got
        if lived and moved is None:
            unsure.append("gift lived in: the 3 years run from the day the recipient began living there as "
                          "owner; give gift_moved_in_date (the gift date is used meanwhile)")
            start_g = got
        if start_g is None:
            unsure.append("gift: date received is missing, cooling period not checked")
        else:
            if adult and adult > start_g:
                start_g = adult
                notes.append("gift received before age 18: the cooling period counts from age 18")
            if add_months(start_g, 12 * years) > sale_date:
                reasons.append(f"gift cooling period: {years} years from {start_g.isoformat()} not yet over "
                               f"(ends {add_months(start_g, 12 * years).isoformat()})")
    share_sold = float(sale.get("share_sold", 1.0))
    if share_sold < 1.0:
        unsure.append(f"you sell a {share_sold:.0%} share: ask the lawyer whether the 5,008,000 ceiling applies "
                      "in full to the share's price or in proportion to the share; the script uses the full ceiling")
    if sale.get("rented"):
        unsure.append("the apartment was rented: depreciation for the rented period reduces the cost, running "
                      "expenses are not deductible under the rental income-tax exemption, and nothing already "
                      "deducted for income tax can be deducted again; ask the lawyer for the adjusted cost")
    for apt in other_apartments_at_sale:
        if apt.get("excluded_reason"):
            continue
        reasons.append(f"household owns another apartment at the sale: {apt.get('label', 'apartment')}")
    if reasons:
        return False, reasons, unsure
    return True, [], unsure


def classify_other(apt):
    """Guide 2026: not counted if share <= 1/3, inherited share <= 1/2, or protected tenancy pre-1997."""
    share = float(apt.get("share", 1.0))
    if apt.get("protected_tenancy_pre_1997"):
        return "protected tenancy before 1.1.1997"
    if apt.get("inherited") and share <= 0.5 + 1e-9:
        return "inherited share of one half or less"
    if share <= 1 / 3 + 1e-9:
        return "share of one third or less"
    return None


def betterment(inp, sale_date, other_at_sale, replacement_note=None):
    sale = inp["sale"]
    household = inp.get("household", {})
    notes = []
    if replacement_note:
        notes.append(replacement_note)
    warnings = []
    g = real_gain(sale, warnings)
    purchase = parse_date(sale["purchase_date"])
    days = split_days(purchase, sale_date)
    eligible, reasons, unsure = exemption_check(sale, household, sale_date, other_at_sale, notes)
    out = {"gain": g, "days": days, "eligible_49b2": eligible, "blocking_reasons": reasons,
           "open_questions": unsure, "notes": notes, "warnings": warnings}
    taxable_infl = None
    if purchase <= INFLATION_TAXABLE_END:
        r93 = sale.get("cpi_ratio_1993_to_purchase")
        if r93:
            taxable_infl = float(sale["purchase_price"]) * (float(r93) - 1.0)
        else:
            unsure.append("bought before 1994: under regular linear 10% applies to the inflationary amount "
                          "up to 31.12.1993; give cpi_ratio_1993_to_purchase to include it (purchase price "
                          "only; expenses incurred before 1994 are not included)")
    qualifying = sale.get("qualifying_apartment", True)
    sp = g["sale_price"]
    uses_regular = False
    if eligible:
        if not (CEILING_VALID[0] <= sale_date <= CEILING_VALID[1]):
            unsure.append("sale date outside 2024-2027: confirm the exemption ceiling for that year")
        if sp <= EXEMPTION_CEILING:
            out.update(result="exempt", tax_low=0.0, tax_high=0.0)
        else:
            frac = (sp - EXEMPTION_CEILING) / sp
            nl = new_linear_tax(g["real_gain"] * frac, days)
            rl = regular_linear_tax(g["real_gain"] * frac, days,
                                    taxable_infl * frac if taxable_infl else None)
            uses_regular = True
            lo, hi = sorted([nl["tax"], rl["tax"]])
            out.update(result="partly exempt (above the ceiling)", taxable_fraction=frac,
                       tax_low=lo, tax_high=hi, new_linear=nl, regular_linear=rl)
            unsure.append("above the ceiling: which linear method applies to the taxable fraction is a "
                          "question for the lawyer; the range shows both")
    else:
        if qualifying:
            nl = new_linear_tax(g["real_gain"], days)
            out.update(result="taxable", tax_low=nl["tax"], tax_high=nl["tax"], new_linear=nl)
        else:
            rl = regular_linear_tax(g["real_gain"], days, taxable_infl)
            uses_regular = True
            out.update(result="taxable", tax_low=rl["tax"], tax_high=rl["tax"], regular_linear=rl)
    if REDUCTION_FROM <= purchase <= REDUCTION_TO and out["tax_high"] > 0:
        unsure.append("bought 7.11.2001-31.12.2003: a 20% (to 31.12.2002) or 10% (in 2003) reduction of the "
                      "tax may apply (section 48A(d1)); not deducted here")
    if uses_regular and days["pre_7_11_2001"] > 0:
        unsure.append("regular linear taxes the part before 7.11.2001 at the highest section 121 rate (47%); "
                      "a lower rate needs the director's permission; ask about spreading the tax (form 7003)")
    if g["real_gain"] <= 0:
        out.update(result=out["result"] + " (no real gain)", tax_low=0.0, tax_high=0.0)
    # Buyer's advance (section 15(b)): not applicable on a qualifying apartment for which a chapter 5.1
    # exemption is requested (Tax Authority guide 2026), including a partly exempt sale above the ceiling.
    adv = 0.15 if purchase <= ADVANCE_15_UNTIL else 0.075
    if eligible:
        out["advance_note"] = ("no buyer's advance: the single-apartment exemption (chapter 5.1) is requested, "
                               "and the advance does not apply to such a sale, even above the ceiling. In practice "
                               "the lawyers often hold part of the price in trust until the Tax Authority approves "
                               "the exemption; ask the deal lawyer (practice, not a rule in the sources used here)")
    elif out["tax_high"] > 0:
        out["buyer_advance"] = sp * adv
        out["buyer_advance_rate"] = adv
        out["advance_note"] = ("the advance does not apply if another chapter 5.1 exemption is requested for "
                               "this sale (ask the lawyer), and the parties can ask to reduce it in the declaration")
    return out


def betterment_range(a, b, question):
    """Combine two betterment computations into one range (used where the law is unsettled)."""
    out = dict(b)
    out["tax_low"] = min(a["tax_low"], b["tax_low"])
    out["tax_high"] = max(a["tax_high"], b["tax_high"])
    out["result"] = f"{a['result']} or {b['result']} (unsettled)"
    out["open_questions"] = list(dict.fromkeys(a["open_questions"] + b["open_questions"] + [question]))
    out["notes"] = list(b["notes"])
    out["alt_exempt"] = a
    return out


# ---------------------------------------------------------------------------
# Purchase tax
# ---------------------------------------------------------------------------

def purchase_tax_tracks(price, contract_date, share=1.0):
    warn = []
    if not (SINGLE_VALID[0] <= contract_date <= SINGLE_VALID[1]):
        warn.append("contract date outside 16.1.2024-15.1.2028: single-apartment brackets not confirmed")
    if not (ADDITIONAL_VALID[0] <= contract_date <= ADDITIONAL_VALID[1]):
        warn.append("contract date after 10.2.2027 (or before 2024): additional-apartment rates not confirmed, "
                    "the 8% temporary order may have ended")
    single, s_lines = bracket_tax(price, SINGLE_BRACKETS)
    additional, a_lines = bracket_tax(price, ADDITIONAL_BRACKETS)
    return {"single": single * share, "single_lines": s_lines, "additional": additional * share,
            "additional_lines": a_lines, "warnings": warn}


def reliefs(household, price, share, buy_date, kind):
    """Oleh (reg. 12) and disability (reg. 11) alternatives. kind: 'single' or 'additional'.
    Returns a list of (label, tax, questions)."""
    out = []
    aliyah = parse_date(household.get("oleh_aliyah_date"))
    if aliyah and household.get("oleh_relief_used"):
        out.append(("oleh relief not available: already used once (regulations 12(d) and 12A(b))", None, []))
        aliyah = None
    if aliyah:
        extra = int(household.get("oleh_service_months", 0))
        latest = add_months(aliyah, 12 * OLEH_YEARS_AFTER + extra)
        earliest = add_months(aliyah, -OLEH_MONTHS_BEFORE)
        q = ["oleh relief: confirm eligibility with the lawyer (once only, the oleh must live in the apartment; "
             "a purchase before aliyah needs aliyah within a year); it is requested from the Real Estate "
             "Taxation office (form 2973 covers the regulation 12 routes listed on it)"]
        if not (earliest <= buy_date <= latest):
            off_plan_q = ([] if buy_date > aliyah else
                          ["purchase more than a year before aliyah: for an apartment bought off plan (still under construction, with the seller "
                           "committed to finish it), regulation 12A "
                           "does not count the construction period, up to three years from the purchase to aliyah, "
                           "if the aliyah approval was given within a year of the purchase; ask the lawyer"])
            out.append(("oleh relief not available: purchase outside 1 year before to 7 years after aliyah", None,
                        off_plan_q))
        elif aliyah >= OLEH_NEW_RULES_FROM and buy_date >= OLEH_NEW_RULES_FROM:
            if kind != "single" or price > OLEH_NEW_PRICE_CAP:
                out.append(("oleh relief (aliyah from 15.8.2024) needs a single apartment up to 20,183,565 ILS; "
                            "not available on this track", None, []))
            else:
                if buy_date > OLEH_NEW_VALID[1]:
                    q.append("contract after 15.1.2028: oleh brackets not confirmed")
                t, _ = bracket_tax(price, OLEH_NEW_BRACKETS)
                out.append(("oleh relief, single apartment (0% / 0.5% / 8%)", t * share, q))
        else:
            if not (OLEH_OLD_VALID[0] <= buy_date <= OLEH_OLD_VALID[1]):
                q.append("contract outside 16.1.2024-15.1.2028: the 1,988,090 bracket is not confirmed")
            t, _ = bracket_tax(price, OLEH_OLD_BRACKETS)
            out.append(("oleh relief, pre-15.8.2024 route (0.5% / 5%)", t * share, q))
    status = household.get("reduced_purchase_status")
    status = REG11_ALIASES.get(status, status)
    if status in REG11_THRESHOLDS or status in REG11_RECOGNITION:
        q = [f"regulation 11 relief ({status}): eligibility is confirmed by the Real Estate Taxation office; "
             "given twice only in a lifetime; requested on form 2973"]
        if status in REG11_THRESHOLDS:
            need = REG11_THRESHOLDS[status]
            deg = household.get("reduced_purchase_degree")
            ok = deg is not None and float(deg) >= need
            why = f"needs a permanent degree of at least {need}% (degree given: {deg if deg is not None else 'unknown'})"
        else:
            ok = household.get("reduced_purchase_recognized") is True
            why = ("needs recognition (blind; or a bereaved family entitled to benefits, or parents or a widow not "
                   "entitled only because of age or income, orphans up to age 50)")
        uses = household.get("reg11_prior_uses")
        if uses is not None and int(uses) >= REG11_MAX_USES:
            out.append((f"regulation 11 relief ({status}) not available: already used twice", None, []))
            return out
        if uses is None:
            q.append("how many times has the buyer already used the regulation 11 relief (twice only)?")
        if not ok:
            out.append((f"regulation 11 relief ({status}) not computed: {why}; the regular track is shown", None,
                        [f"regulation 11 relief ({status}) {why}; confirm the degree or recognition with the "
                         "lawyer"]))
            return out
        if kind == "single" and price <= DISABLED_SINGLE_CAP:
            t, _ = bracket_tax(price, DISABLED_SINGLE_BRACKETS)
            out.append((f"regulation 11 relief ({status}), single apartment up to 2,500,000 (0% / 0.5%)",
                        t * share, q))
        else:
            out.append((f"regulation 11 relief ({status}), 0.5% of the whole value",
                        price * DISABLED_FLAT_RATE * share, q))
    elif status in REG11_OTHER:
        out.append((f"reduced purchase tax may apply ({status}); not computed here, ask the lawyer "
                    "(regulation 11, form 2973)", None, []))
    return out


def best_purchase_tax(household, price, share, buy_date, kind, base_tax):
    """Lowest of the base track and any computed relief, with notes and questions."""
    best, label, notes, questions, extra = base_tax, None, [], [], []
    for lab, t, q in reliefs(household, price, share, buy_date, kind):
        if t is None:
            notes.append(lab)
            extra += q
            continue
        notes.append(f"{lab}: {money(t)}")
        if t < best:
            best, label, questions = t, lab, q
    return best, label, notes, questions + extra


# ---------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------

def other_apartments(inp):
    """One entry per apartment. Rows with the same 'apartment' key (for example the wife's share and
    the husband's share of one flat) are summed first: the household counts as one owner."""
    rows = inp.get("household", {}).get("other_apartments", [])
    grouped, order = {}, []
    for i, apt in enumerate(rows):
        key = apt.get("apartment") or f"row{i}"
        if key not in grouped:
            grouped[key] = dict(apt)
            grouped[key]["share"] = 0.0
            order.append(key)
        g = grouped[key]
        g["share"] = float(g["share"]) + float(apt.get("share", 1.0))
        g["inherited"] = bool(g.get("inherited")) and bool(apt.get("inherited"))
        g["protected_tenancy_pre_1997"] = (bool(g.get("protected_tenancy_pre_1997"))
                                           and bool(apt.get("protected_tenancy_pre_1997")))
    out = []
    for k in order:
        a = grouped[k]
        if a["share"] > 1.0:
            a["share"] = 1.0
        a["excluded_reason"] = classify_other(a)
        if "label" not in a:
            a["label"] = k
        out.append(a)
    return out


def scenario(inp, name, sale_date, buy_date):
    p = inp["purchase"]
    household = inp.get("household", {})
    price = float(p["price"])
    share = float(p.get("share", 1.0))
    contractor = bool(p.get("from_contractor"))
    possession = parse_date(p.get("possession_date"))
    actual_poss = parse_date(p.get("actual_possession_date"))
    delay_ok = bool(p.get("delay_beyond_buyer_control"))
    others = other_apartments(inp)
    counted_others = [a for a in others if not a["excluded_reason"]]
    resident = household.get("buyer_resident_at_contract", household.get("israeli_resident", True))
    pt = purchase_tax_tracks(price, buy_date, share)
    res = {"name": name, "sale_date": sale_date.isoformat(), "purchase_date": buy_date.isoformat(),
           "purchase_tax_warnings": pt["warnings"], "open_questions": []}
    # s.9(c1c): "Israeli resident" includes one who becomes a first-time resident within two years of the
    # purchase, so an oleh who signs before aliyah is tested as a resident (and reg. 12A can apply).
    aliyah = parse_date(household.get("oleh_aliyah_date"))
    if not resident and (household.get("buyer_resident_within_2_years")
                         or (aliyah and buy_date <= aliyah <= add_months(buy_date, 24))):
        resident = True
        res["open_questions"].append(
            "buyer not resident at signing: treated as an Israeli resident for the single-apartment test "
            "because he becomes a first-time resident or veteran returning resident within two years of the "
            "purchase (section 9(c1c)); if that slips, the additional-apartment rates apply; whether the "
            "office charges the additional rate at signing and refunds it once residency is shown is a "
            "question for the lawyer")
    if share < 1.0:
        res["purchase_tax_warnings"].append(f"share bought {share:.0%}: tax computed on the whole price, then "
                                            "multiplied by the share")

    replacement_note = None
    sale_others = list(others)
    b_alt = None
    if buy_date <= sale_date:
        # Buying first (or same day): the new home exists at the sale.
        ok, end_b, months_b, n_b = betterment_replacement_ok(buy_date, sale_date)
        res["betterment_window_end"] = end_b.isoformat()
        if ok and not counted_others:
            replacement_note = (f"new home bought {buy_date.isoformat()} as a replacement, within "
                                f"{months_b} months before the sale (window end {end_b.isoformat()})")
        else:
            sale_others.append({"label": "the new home (bought more than the replacement window before the sale)",
                                "excluded_reason": None} if not ok else
                               {"label": "new home", "excluded_reason": "replacement apartment"})
        if contractor:
            q = ("new home bought from a contractor: whether an apartment still under construction counts as an "
                 "apartment against the exemption on the old one, and whether the betterment window then runs "
                 "from the contract or from possession, is unsettled; ask the lawyer")
            res["open_questions"].append(q)
            poss_base = actual_poss if (actual_poss and delay_ok) else possession
            if not ok and not counted_others:
                alt_end = None
                if poss_base:
                    alt_end = extend_for_war(poss_base, add_months(poss_base, months_b), [])
                    res["betterment_window_end_if_from_possession"] = alt_end.isoformat()
                if alt_end is None or sale_date <= alt_end:
                    b_alt = (q, f"new home (contractor) not yet counted at the sale")
    # Purchase tax track.
    if not resident:
        kind = "additional"
        track = "additional apartment (buyer is not an Israeli-resident individual)"
        res["open_questions"].append(
            "non-resident buyer: if a buyer becomes an Israeli resident for the first time or a veteran "
            "returning resident within two years of the purchase (extended for some purchases by the war-time "
            "law), the single-apartment brackets apply (section 9(c1c)); whether the additional rate is "
            "charged at signing and refunded later is a question for the lawyer")
    elif counted_others:
        kind, track = "additional", "additional apartment (household owns another apartment)"
    elif buy_date <= sale_date:
        end, months, notes = replacement_window_end(buy_date, contractor, possession, actual_poss, delay_ok)
        res.update(replacement_window_end=end.isoformat(), replacement_window_notes=notes)
        if sale_date <= end:
            kind, track = "single", "single apartment via replacement relief"
        else:
            kind, track = "additional", "additional apartment (old home sold after the replacement window)"
    else:
        kind, track = "single", "single apartment"
    base = pt[kind]
    tax, relief_label, relief_notes, relief_q = best_purchase_tax(household, price, share, buy_date, kind, base)
    if relief_label:
        track += f" + {relief_label}"
    res["open_questions"] += relief_q
    res["relief_notes"] = relief_notes
    if "replacement_window_end" in res:
        single_eff = best_purchase_tax(household, price, share, buy_date, "single", pt["single"])[0]
        add_eff = best_purchase_tax(household, price, share, buy_date, "additional", pt["additional"])[0]
        res["missed_window_extra"] = add_eff - single_eff
    res.update(purchase_track=track, purchase_tax=tax, purchase_tax_base=base,
               purchase_tax_single=pt["single"], purchase_tax_additional=pt["additional"])
    b = betterment(inp, sale_date, sale_others, replacement_note)
    if b_alt:
        q, lab = b_alt
        b_ex = betterment(inp, sale_date, [a for a in sale_others if "new home" not in a.get("label", "")],
                          lab)
        if b_ex["eligible_49b2"] and b_ex["tax_low"] < b["tax_high"]:
            b = betterment_range(b_ex, b, q)
    b["open_questions"] = list(dict.fromkeys(b["open_questions"] + res["open_questions"]))
    res["betterment"] = b
    res["surtax_note"] = surtax_note(b, sale_date)
    res["total_low"] = tax + b["tax_low"]
    res["total_high"] = tax + b["tax_high"]
    res["deadlines"] = deadlines(sale_date, buy_date, b, res)
    return res


def deadlines(sale_date, buy_date, b, res):
    items = [
        (sale_date + dt.timedelta(days=DECLARATION_DAYS), "sale declaration to the Real Estate Taxation office (section 73(a)), filed by the lawyer"),
        (buy_date + dt.timedelta(days=DECLARATION_DAYS), "purchase declaration to the Real Estate Taxation office (section 73(c)), filed by the lawyer"),
        (buy_date + dt.timedelta(days=PAYMENT_DAYS), "purchase tax: due on the earliest of possession, payment of over 50% of the price or a power of attorney (section 51), and not before this day (60 days from the deal)"),
    ]
    if b["tax_high"] > 0:
        items.append((sale_date + dt.timedelta(days=PAYMENT_DAYS), "betterment tax by self-assessment within 60 days of the sale (unless deferred to possession, over 40% paid or an irrevocable power of attorney)"))
    pend = res.get("replacement_window_end")
    bend = res.get("betterment_window_end")
    if pend and bend and pend == bend:
        items.append((parse_date(pend), "LAST DAY to sell the old home: keeps the single-apartment purchase tax AND the betterment exemption"))
    else:
        if pend:
            items.append((parse_date(pend), "LAST DAY to sell the old home and keep the single-apartment PURCHASE TAX"))
        if bend:
            items.append((parse_date(bend), "LAST DAY to sell the old home and keep the BETTERMENT exemption (window counted from the new purchase contract)"))
        if res.get("betterment_window_end_if_from_possession"):
            items.append((parse_date(res["betterment_window_end_if_from_possession"]),
                          "betterment window if counted from possession (unsettled, ask the lawyer; do not rely on it)"))
    return [(d.isoformat(), t) for d, t in sorted(items)]


def run(inp):
    sale_date = parse_date(inp["sale"]["sale_date"])
    buy_date = parse_date(inp["purchase"]["contract_date"])
    scen = inp.get("scenarios")
    if not scen:
        gap = int(inp.get("scenario_gap_days", 90))
        scen = [
            {"name": "sell first", "sale_date": sale_date.isoformat(),
             "purchase_date": (sale_date + dt.timedelta(days=gap)).isoformat()},
            {"name": "buy first", "sale_date": (buy_date + dt.timedelta(days=gap)).isoformat(),
             "purchase_date": buy_date.isoformat()},
            {"name": "same day", "sale_date": sale_date.isoformat(), "purchase_date": sale_date.isoformat()},
        ]
    return [scenario(inp, s["name"], parse_date(s["sale_date"]), parse_date(s["purchase_date"])) for s in scen]


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def surtax_note(b, sale_date):
    """Income Tax Ordinance s.121B(e): whether the gain counts toward surtax. The amount is not computed."""
    price = b["gain"]["sale_price"]
    if b["tax_high"] <= 0:
        return "surtax: none on this gain (section 121B(e): an exempt home sale is not counted)"
    out = ""
    if not (SURTAX_THRESHOLD_VALID[0] <= sale_date <= SURTAX_THRESHOLD_VALID[1]):
        out = " (5,385,285 is the amount for 2025-2026; confirm the amount for the sale year)"
    if price <= SURTAX_HOME_THRESHOLD:
        return ("surtax: the gain is not counted, the home sells for no more than 5,385,285 ILS "
                "(section 121B(e))" + out)
    note = ("surtax may apply: the gain, less the inflationary amount, counts toward the 3% surtax (and 2% on "
            "capital income) on the year's taxable income above the surtax threshold; the amount depends on the "
            "household's other income for the year, so it is not computed; ask the lawyer" + out)
    if b["result"].startswith("partly"):
        note += "; whether a partly exempt sale counts as not exempt is a question for the lawyer"
    return note


def report(inp, results):
    L = []
    s = inp["sale"]
    L.append("PLANNING ESTIMATE ONLY. Not tax advice and not a filed declaration.")
    L.append("The deal lawyer prepares and files the self-assessment and the declarations.")
    L.append("Do not submit this sheet to the Real Estate Taxation office or attach it to a declaration.")
    L.append("")
    w = []
    g = real_gain(s, w)
    L.append("Sale: indexation")
    L.append(f"  purchase price {money(float(s['purchase_price']))} x CPI ratio {float(s.get('cpi_ratio', 1.0)):.4f}")
    if float(s.get("cpi_ratio", 1.0)) == 1.0:
        L.append("  WARNING: CPI ratio is 1.0 (no indexation). Real gain is overstated until you supply the ratio.")
    for x in w:
        L.append(f"  WARNING: {x}")
    L.append(f"  nominal cost {money(g['nominal_cost'])}, indexed cost {money(g['adjusted_cost'])}")
    L.append("  one CPI ratio is used for every scenario; refresh it for each scenario's sale date")
    L.append(f"  nominal gain {money(g['nominal_gain'])}, inflationary amount {money(g['inflationary_amount'])}, "
             f"real gain {money(g['real_gain'])}")
    L.append("")
    L.append("| Scenario | Sale | Purchase | Betterment tax | Purchase-tax track | Purchase tax | Total |")
    L.append("|---|---|---|---|---|---|---|")
    for r in results:
        b = r["betterment"]
        bt = money(b["tax_low"]) if b["tax_low"] == b["tax_high"] else f"{money(b['tax_low'])} to {money(b['tax_high'])}"
        tot = money(r["total_low"]) if r["total_low"] == r["total_high"] else f"{money(r['total_low'])} to {money(r['total_high'])}"
        L.append(f"| {r['name']} | {r['sale_date']} | {r['purchase_date']} | {bt} ({b['result']}) | "
                 f"{r['purchase_track']} | {money(r['purchase_tax'])} | {tot} |")
    for r in results:
        b = r["betterment"]
        L.append("")
        L.append(f"## {r['name']}")
        d = b["days"]
        L.append(f"  days held {d['total']}: to 1.1.2014 {d['pre_1_1_2014']}, after {d['after_1_1_2014']}; "
                 f"to 7.11.2001 {d['pre_7_11_2001']}, 7.11.2001-31.12.2011 {d['7_11_2001_to_31_12_2011']}, "
                 f"after {d['after_2011']}")
        if b.get("alt_exempt"):
            L.append("  single-apartment exemption: met if the contractor apartment does not count yet (low end); "
                     "NOT met if it counts (high end):")
            for x in b["blocking_reasons"]:
                L.append(f"    - {x}")
        elif b["eligible_49b2"]:
            L.append("  single-apartment exemption: conditions met on the inputs given")
        else:
            L.append("  single-apartment exemption: NOT met:")
            for x in b["blocking_reasons"]:
                L.append(f"    - {x}")
        for x in b["notes"]:
            L.append(f"  note: {x}")
        if "taxable_fraction" in b:
            L.append(f"  taxable fraction above the ceiling: {b['taxable_fraction']:.4f}")
        if "new_linear" in b:
            L.append(f"  new linear: taxable real gain {money(b['new_linear']['taxable_real_gain'])} x 25% = {money(b['new_linear']['tax'])}")
        if "regular_linear" in b:
            p = b["regular_linear"]["parts"]
            L.append(f"  regular linear: {money(p[0])} x 47% + {money(p[1])} x 20% + {money(p[2])} x 25% = {money(b['regular_linear']['tax'])}")
        if b.get("alt_exempt"):
            L.append(f"  cash flow: {b['alt_exempt']['advance_note']} (low end)")
        if b.get("buyer_advance") and b.get("alt_exempt"):
            L.append(f"  cash flow (taxable end only): the buyer withholds an advance of "
                     f"{b['buyer_advance_rate']*100:.1f}% of the price = {money(b['buyer_advance'])}, only if the "
                     "exemption is not requested; if it is requested, no advance applies")
        elif b.get("buyer_advance"):
            L.append(f"  cash flow: the buyer withholds an advance of {b['buyer_advance_rate']*100:.1f}% "
                     f"of the price = {money(b['buyer_advance'])}; {b['advance_note']}")
        elif b.get("advance_note"):
            L.append(f"  cash flow: {b['advance_note']}")
        L.append(f"  {r['surtax_note']}")
        L.append(f"  purchase tax: single track {money(r['purchase_tax_single'])}, additional track "
                 f"{money(r['purchase_tax_additional'])}; applied: {r['purchase_track']} = {money(r['purchase_tax'])}")
        for x in r.get("relief_notes", []):
            L.append(f"  relief: {x}")
        if r.get("replacement_window_end"):
            L.append(f"  purchase-tax replacement window ends {r['replacement_window_end']} ({'; '.join(r['replacement_window_notes'])})")
            L.append(f"  if the old home is NOT sold by then: extra purchase tax {money(r['missed_window_extra'])} "
                     f"plus linkage and interest")
        if r.get("betterment_window_end"):
            L.append(f"  betterment replacement window (section 49C(1)) ends {r['betterment_window_end']}")
        for w2 in r["purchase_tax_warnings"]:
            L.append(f"  WARNING: {w2}")
        for x in b.get("warnings", []):
            if x not in w:
                L.append(f"  WARNING: {x}")
        for q in b["open_questions"]:
            L.append(f"  question for the lawyer: {q}")
        L.append("  deadlines:")
        for day, t in r["deadlines"]:
            L.append(f"    {day}  {t}")
    L.append("")
    L.append("Not on this sheet: the surtax amount (it depends on the year's whole income), and any betterment levy "
             "(heitel hashbacha) of the local planning committee, a separate charge (a levy already paid is a "
             "deductible expense).")
    return "\n".join(L)


EXAMPLE = {
    "household": {"seller_resident_at_sale": True, "seller_no_home_certificate": None,
                  "buyer_resident_at_contract": True, "buyer_resident_within_2_years": None,
                  "prior_49b2_sale_date": None, "other_apartments": [],
                  "oleh_aliyah_date": None, "reduced_purchase_status": None},
    "sale": {"acquisition": "purchase", "purchase_date": "2012-03-15", "purchase_price": 1450000,
             "cpi_ratio": 1.2410,
             "expenses": [{"label": "kitchen + bathroom renovation", "amount": 120000, "cpi_ratio": 1.15},
                          {"label": "lawyer at purchase", "amount": 12000, "cpi_ratio": 1.2410},
                          {"label": "broker at purchase", "kind": "broker_purchase", "amount": 18000, "cpi_ratio": 1.2410}],
             "sale_date": "2027-03-01", "sale_price": 3100000, "qualifying_apartment": True, "rented": False},
    "purchase": {"price": 4200000, "share": 1.0, "contract_date": "2027-01-15", "from_contractor": False,
                 "possession_date": None, "actual_possession_date": None, "delay_beyond_buyer_control": False},
    "scenarios": [
        {"name": "sell first", "sale_date": "2027-01-10", "purchase_date": "2027-03-01"},
        {"name": "buy first", "sale_date": "2028-05-01", "purchase_date": "2027-01-15"},
        {"name": "same day", "sale_date": "2027-02-01", "purchase_date": "2027-02-01"},
    ],
}


def self_test():
    # Kol Zchut worked example: single apartment 2,400,000 -> 15,538.
    t, _ = bracket_tax(2_400_000, SINGLE_BRACKETS)
    assert round(t) == 15538, t
    # Additional: 8% up to 6,055,070.
    t, _ = bracket_tax(3_000_000, ADDITIONAL_BRACKETS)
    assert round(t) == 240000, t
    # Kol Zchut: buying 25% of an apartment worth 2,000,000 = 25% of the tax on the whole.
    assert abs(purchase_tax_tracks(2_000_000, D(2026, 1, 1), 0.25)["single"]
               - bracket_tax(2_000_000, SINGLE_BRACKETS)[0] * 0.25) < 1e-6
    # Directive 2/2026 examples (purchase tax, section 2.1.1.1).
    assert replacement_window_end(D(2024, 9, 1))[0] == D(2026, 8, 31)
    assert replacement_window_end(D(2025, 4, 30))[0] == D(2027, 1, 31)
    assert replacement_window_end(D(2025, 6, 1))[0] == D(2027, 9, 1)
    assert replacement_window_end(D(2024, 6, 1), True, D(2025, 12, 31))[0] == D(2027, 3, 31)
    # Contractor delivery delayed beyond the buyer's control: 12 months from actual delivery.
    assert replacement_window_end(D(2027, 1, 15), True, D(2029, 1, 1), D(2029, 9, 1), True)[0] == D(2030, 9, 1)
    assert replacement_window_end(D(2027, 1, 15), True, D(2029, 1, 1), D(2029, 9, 1), False)[0] == D(2030, 1, 1)
    # Directive 2/2026 examples (betterment, section 2.2.1): 31.3.25 -> 31.12.26; 1.6.25 -> 1.9.27.
    assert betterment_replacement_ok(D(2025, 3, 31), D(2026, 12, 31))[0]
    assert betterment_replacement_ok(D(2025, 3, 31), D(2026, 12, 31))[1] == D(2026, 12, 31)
    assert betterment_replacement_ok(D(2025, 6, 1), D(2027, 9, 1))[1] == D(2027, 9, 1)
    # New linear: section 48A ratio, purchase to 1.1.2014 over purchase to sale.
    d = split_days(D(2010, 1, 1), D(2017, 1, 1))
    assert d["pre_1_1_2014"] == (D(2014, 1, 1) - D(2010, 1, 1)).days
    nl = new_linear_tax(600000, d)
    assert abs(nl["taxable_real_gain"] - 600000 * d["after_1_1_2014"] / d["total"]) < 1e-6
    # Regular linear edges: 7.11.2001 closes the first part, 31.12.2011 closes the middle part.
    d = split_days(D(2001, 11, 6), D(2012, 1, 1))
    assert d["pre_7_11_2001"] == 1 and d["7_11_2001_to_31_12_2011"] == (D(2011, 12, 31) - D(2001, 11, 7)).days
    assert d["after_2011"] == 1
    # Gift: 3 years from moving in; minor counted from 18.
    hh = {"israeli_resident": True}
    sale = {"purchase_date": "2021-06-01", "acquisition": "gift", "gift_received_date": "2021-06-01",
            "gift_lived_in": True, "gift_moved_in_date": "2023-06-01"}
    assert not exemption_check(sale, hh, D(2025, 3, 1), [], [])[0]
    sale2 = dict(sale, gift_lived_in=False, recipient_turned_18_date="2024-01-01")
    assert not exemption_check(sale2, hh, D(2026, 6, 1), [], [])[0]
    # Advance: none on an exempt or partly exempt sale where the exemption is requested.
    inp = {"household": hh, "sale": {"purchase_date": "1992-09-01", "purchase_price": 420000, "cpi_ratio": 3.4,
                                     "sale_date": "2027-01-15", "sale_price": 6200000},
           "purchase": {"price": 7500000, "contract_date": "2027-02-01"}}
    b = betterment(inp, D(2027, 1, 15), [])
    assert b["result"].startswith("partly exempt") and "buyer_advance" not in b
    # Non-resident buyer: additional track.
    inp2 = dict(inp, household={"israeli_resident": False})
    r = scenario(inp2, "x", D(2027, 1, 15), D(2027, 2, 1))
    assert r["purchase_tax"] == bracket_tax(7_500_000, ADDITIONAL_BRACKETS)[0]
    # Spouses' 25% + 25% of one flat = 50%: counted.
    inp3 = dict(inp, household={"other_apartments": [{"apartment": "A", "share": 0.25},
                                                     {"apartment": "A", "share": 0.25}]})
    assert [a["excluded_reason"] for a in other_apartments(inp3)] == [None]
    # 48A(d1) flag on 31.12.2003, inclusive.
    inp4 = {"household": hh, "sale": {"purchase_date": "2003-12-31", "purchase_price": 1000000, "cpi_ratio": 1.5,
                                      "sale_date": "2027-01-15", "sale_price": 6000000},
            "purchase": {"price": 3000000, "contract_date": "2027-02-01"}}
    assert any("48A(d1)" in q for q in betterment(inp4, D(2027, 1, 15), [])["open_questions"])
    # Oleh signing before aliyah (not yet resident): single track + oleh rates, 0.5% x 1,021,255 = 5,106.
    inp5 = {"household": {"israeli_resident": False, "oleh_aliyah_date": "2027-06-01", "other_apartments": []},
            "sale": {"purchase_date": "2015-01-01", "purchase_price": 1000000, "cpi_ratio": 1.1,
                     "sale_date": "2027-03-01", "sale_price": 2000000},
            "purchase": {"price": 3000000, "contract_date": "2027-02-01"}}
    r5 = scenario(inp5, "x", D(2027, 3, 1), D(2027, 2, 1))
    assert round(r5["purchase_tax"]) == 5106, r5["purchase_tax"]
    # Aliyah more than two years after the purchase: still the additional track.
    inp6 = dict(inp5, household=dict(inp5["household"], oleh_aliyah_date="2029-06-01"))
    assert scenario(inp6, "x", D(2027, 3, 1), D(2027, 2, 1))["purchase_tax"] == bracket_tax(3_000_000, ADDITIONAL_BRACKETS)[0]
    # Regulation 11, bereaved family: 2.4M single -> 0.5% x (2,400,000 - 1,978,745) = 2,106; 3M -> 15,000.
    hb = {"reduced_purchase_status": "bereaved_family", "reduced_purchase_recognized": True}
    assert round(best_purchase_tax(hb, 2_400_000, 1.0, D(2027, 2, 1), "single", 1e9)[0]) == 2106
    assert round(best_purchase_tax(hb, 3_000_000, 1.0, D(2027, 2, 1), "single", 1e9)[0]) == 15000
    assert best_purchase_tax({"reduced_purchase_status": "other"}, 2_400_000, 1.0, D(2027, 2, 1),
                             "single", 1e9)[0] == 1e9
    # Residency split: seller abroad at the sale (no home certificate) blocks the exemption; buyer resident.
    hs = {"seller_resident_at_sale": False, "buyer_resident_at_contract": True}
    sale_s = {"purchase_date": "2015-01-01"}
    assert not exemption_check(sale_s, hs, D(2027, 1, 15), [], [])[0]
    assert exemption_check(sale_s, dict(hs, seller_no_home_certificate=True), D(2027, 1, 15), [], [])[0]
    # Regulation 11 thresholds: road accident below the minimum -> not computed; at it -> computed; used twice -> not.
    hr = {"reduced_purchase_status": "road_accident_disabled", "reduced_purchase_degree": 30}
    assert best_purchase_tax(hr, 2_400_000, 1.0, D(2027, 2, 1), "single", 1e9)[0] == 1e9
    assert round(best_purchase_tax(dict(hr, reduced_purchase_degree=50), 2_400_000, 1.0, D(2027, 2, 1),
                                   "single", 1e9)[0]) == 2106
    assert best_purchase_tax(dict(hr, reduced_purchase_degree=50, reg11_prior_uses=2), 2_400_000, 1.0,
                             D(2027, 2, 1), "single", 1e9)[0] == 1e9
    assert best_purchase_tax({"reduced_purchase_status": "holocaust_survivor"}, 2_400_000, 1.0, D(2027, 2, 1),
                             "single", 1e9)[0] == 1e9
    assert best_purchase_tax({"reduced_purchase_status": "bereaved_family"}, 2_400_000, 1.0, D(2027, 2, 1),
                             "single", 1e9)[0] == 1e9
    # Bereaved wording covers parents or widow not entitled only by age or income.
    nb = reliefs({"reduced_purchase_status": "bereaved_family"}, 2_400_000, 1.0, D(2027, 2, 1), "single")
    assert "age or income" in nb[0][0]
    # Bare "disabled": needs a degree of 100%; recognition alone is not enough.
    hd = {"reduced_purchase_status": "disabled", "reduced_purchase_recognized": True}
    assert best_purchase_tax(hd, 2_400_000, 1.0, D(2027, 2, 1), "single", 1e9)[0] == 1e9
    assert round(best_purchase_tax(dict(hd, reduced_purchase_degree=100), 2_400_000, 1.0, D(2027, 2, 1),
                                   "single", 1e9)[0]) == 2106
    # Oleh relief already used: not computed.
    ho = {"oleh_aliyah_date": "2025-01-01", "oleh_relief_used": True}
    assert best_purchase_tax(ho, 4_800_000, 1.0, D(2027, 2, 1), "single", 1e9)[0] == 1e9
    # Buyer not resident at signing but returning within two years: single track.
    inp7 = dict(inp5, household={"buyer_resident_at_contract": False, "buyer_resident_within_2_years": True})
    assert round(scenario(inp7, "x", D(2027, 3, 1), D(2027, 2, 1))["purchase_tax"]) == round(
        bracket_tax(3_000_000, SINGLE_BRACKETS)[0])
    # Surtax: exempt -> none; taxable at or under 5,385,285 -> not counted; above -> may apply.
    bb = {"gain": {"sale_price": 5_000_000}, "tax_high": 10.0, "result": "taxable"}
    assert "not counted" in surtax_note(bb, D(2026, 6, 1))
    assert "may apply" in surtax_note(dict(bb, gain={"sale_price": 5_400_000}), D(2026, 6, 1))
    assert "none" in surtax_note(dict(bb, tax_high=0.0), D(2026, 6, 1))
    # Oleh (aliyah from 15.8.2024): 4,800,000 -> 0.5% x (4,800,000 - 1,978,745) = 14,106.
    t, _ = bracket_tax(4_800_000, OLEH_NEW_BRACKETS)
    assert round(t) == 14106, t
    print("self-test passed")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", help="input JSON file, or - for standard input")
    ap.add_argument("--json", help="also write the full result as JSON to this path")
    ap.add_argument("--example", action="store_true", help="print a sample input JSON and exit")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.example:
        print(json.dumps(EXAMPLE, indent=2, ensure_ascii=False))
        return 0
    if not a.input:
        ap.error("give an input JSON file, - for stdin, or --example")
    raw = sys.stdin.read() if a.input == "-" else open(a.input, encoding="utf-8").read()
    inp = json.loads(raw)
    results = run(inp)
    print(report(inp, results))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    print("\nJSON:")
    print(json.dumps([{k: v for k, v in r.items() if k not in ("deadlines",)} | {"deadlines": r["deadlines"]}
                      for r in results], ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
