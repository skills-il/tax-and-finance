#!/usr/bin/env python3
"""Estimate an Israeli self-employed household's annual income-tax balance (Form 1301).

Takes the user's own figures (P&L, Form 106, Forms 867 and 857, pension and keren
hishtalmut certificates, Bituach Leumi statement, donation receipts, rental income,
advances paid) as a JSON file and prints:

  1. a placement sheet: each figure next to the Form 1301 (2025) line and field code it
     belongs in, as printed on the official 2025 form,
  2. the residential-rental track comparison (exemption / 10% / regular), with the
     exemption ceiling applied month by month on the household's total residential rent,
  3. the tax computation with every step shown, and the balance due or refund,
  4. the micro-business (osek zair) comparison when the turnover allows it,
  5. cross-check findings and questions for the accountant.

This is an arithmetic estimate from the figures entered, for the user's own preparation.
It is not a filed return and not a tax opinion. Standard library only, no network,
deterministic.

Usage:
  python3 annual_return.py INPUT.json [--json OUT.json]
  python3 annual_return.py --example            (print a sample input file)
  python3 annual_return.py --self-test

Household: the top-level object is you; an optional "spouse" object takes the same
personal keys. Each spouse's exertion income is computed separately; regular-track rent
is taxed with the spouse whose exertion income is higher (s.66(a)(2)), and both
spouses' rent counts toward one exemption ceiling (Exemption Law s.2(a)).
Not modelled: capital gains, foreign income, losses carried forward, a family company,
disability exemption 9(5), recognition of individual expenses (you enter net profit).
"""
import argparse
import itertools
import json
import sys

# ---------------------------------------------------------------------------
# Parameters. Sources are in evidence.json; see references/domain-checklist.md.
# ---------------------------------------------------------------------------
PARAMS = {
    2025: {
        # 2025 yearly deductions booklet (ITA)
        "brackets": [(84120, 0.10), (120720, 0.14), (193800, 0.20), (269280, 0.31),
                     (560280, 0.35), (None, 0.47)],
        "credit_point": 2904,
        "surtax_threshold": 721560,
        "surtax_rate": 0.03,
        "q1": 116400,            # s.47(a)(1)(1) work-income ceiling, 2024-2027
        "q2": 164400,            # s.47(a)(1)(2) no work income, 2024-2027
        "mutav_threshold": 24069,  # s.47(a)(7), 16% of average wage, 2024-2025
        "min_credit_amount": 2268,  # s.45A(d)(1), 2024-2027
        "keren_ceiling": 293397,   # s.17(5a) income ceiling, 2024-2027
        "keren_rate": 0.045,
        "btl_deduction_rate": 0.52,  # s.47A
        "donation_min": 207,       # s.46(a), 2024-2027
        "donation_max": 10354816,
        "donation_rate": 0.35,
        "donation_income_cap": 0.30,
        "rent_exempt_ceiling_month": 5654,
        "rent_floor_rate_under_60": 0.31,
        "rent_10pct_rate": 0.10,
        "osek_patur_ceiling": 120000,
        "disability_ins_rate": 0.035,  # s.32(14)(b)
        "life_ins_rate": 0.25,         # s.45A(a)(1)
        "micro_expense_rate": 0.30,    # s.87D(a)
        "reservist_points": False,     # s.39B points start in tax year 2026
    },
    2026: {
        # 2026 monthly deductions booklet (brackets changed retroactively from 1.1.2026)
        "brackets": [(84120, 0.10), (120720, 0.14), (228000, 0.20), (301200, 0.31),
                     (560280, 0.35), (None, 0.47)],
        "credit_point": 2904,
        "surtax_threshold": 721560,
        "surtax_rate": 0.03,
        "q1": 116400,
        "q2": 164400,
        "mutav_threshold": 26436,  # s.47(a)(7), 2026
        "min_credit_amount": 2268,
        "keren_ceiling": 293397,
        "keren_rate": 0.045,
        "btl_deduction_rate": 0.52,
        "donation_min": 207,
        "donation_max": 10354816,
        "donation_rate": 0.35,
        "donation_income_cap": 0.30,
        "rent_exempt_ceiling_month": 5654,
        "rent_floor_rate_under_60": 0.31,
        "rent_10pct_rate": 0.10,
        "osek_patur_ceiling": 122833,
        "disability_ins_rate": 0.035,
        "life_ins_rate": 0.25,
        "micro_expense_rate": 0.30,
        "reservist_points": True,
    },
}

# Filing dates for the 2025 return, from gov.il (see evidence.json).
DEADLINES_2025 = {
    "self_filer_online": "30.6.2026",
    "micro_summary_report": "31.8.2026",
    "representatives": "31.8.2026 (10%), 30.11.2026 (50%), 28.2.2027 (100%)",
}

# Form 1301 (2025) field codes, (registered spouse, spouse), copied from the official
# PDF (Service_Pages_Income_tax_annual-report-2026_itc1301-2025.pdf). Only codes that
# were read off that form are listed; everything else is named by line label.
# Rent lines carry one household code: the column headed "income of both spouses".
FIELDS = {
    "business_income": ("line 1, personal exertion from a business or profession (including Swords of Iron indirect-damage compensation)", "150", "170"),
    "btl_benefits_self": ("line 2a, taxable Bituach Leumi payments for your self-employed income", "250", "270"),
    "btl_benefits_salaried": ("line 2b, taxable Bituach Leumi payments as an employee not in Form 106", "194", "196"),
    "salary": ("line 3, salary / wages (Form 106 attached)", "158", "172"),
    "rent_regular": ("line 8, income from a property, regular track (both-spouses column)", "059", "059"),
    "interest_15": ("line 21, interest on deposits and savings plans, 15% rate", "078", None),
    "interest_20": ("line 22, interest on deposits and savings plans, up to 20%", "126", None),
    "interest_25": ("line 23, interest on deposits and savings plans, up to 25%", "142", None),
    "rent_10pct": ("line 24, residential rent / renewable-energy law, 10% rate", "222", "222"),
    "rent_exempt": ("line 42, exempt residential rental income", "332", "332"),
    "turnover": ("line 36, total turnover from business or profession (excluding VAT)", "238", "239"),
    "disability_insurance": ("line 49, loss-of-earning-capacity insurance paid as self-employed", "112", "113"),
    "keren_hishtalmut": ("line 51, keren hishtalmut for the self-employed", "136", "137"),
    "pension_deduction": ("line 53, pension fund as a self-employed member (deduction)", "135", "180"),
    "btl_deduction": ("line 54, national insurance paid on income that is not work income", "030", "089"),
    "single_parent": ("line 65, tick: parent in a single-parent family with the children in custody, receiving child allowance", "026", "026"),
    "joint_household": ("line 65 follow-up, no field code: does the parent run a joint household with another individual (2 = yes, 1 = no)", "by label", "by label"),
    "non_custodial": ("line 66, share in the upkeep of children under 19 not living with you", "029", "129"),
    "disabled_children": ("line 68, number of children with a disability", "023", "131"),
    "life_insurance": ("line 73, life insurance (credit)", "036", "081"),
    "employee_pension": ("line 75, pension as a salaried member (credit)", "045", "086"),
    "pension_credit": ("line 76, pension as a self-employed member (credit)", "268", "269"),
    "donations": ("line 78a, donations to approved institutions in Israel", "037", "237"),
    "turnover_advances": ("line 83, turnover for advances, all businesses", "294", None),
    "withholding_salary": ("line 84, tax withheld from salary (Forms 106)", "042", "042"),
    "withholding_interest": ("line 85, tax withheld from interest in lines 21-23 (Form 867)", "043", "043"),
    "withholding_other": ("line 87, tax withheld at source from other income (client Forms 857/806)", "040", "040"),
    "loss_offset": ("line 47c, business loss offset against this year's income", "279", None),
    "loss_carry": ("line 48a, business losses carried to the next tax year (excluding abroad)", "079", None),
}
INTEREST_FIELD = {0.15: "interest_15", 0.20: "interest_20", 0.25: "interest_25"}


def r(x):
    return int(round(x))


def bracket_tax(income, brackets):
    """Progressive tax on income with the year's brackets. Returns (tax, rows)."""
    tax, lower, rows = 0.0, 0.0, []
    for upper, rate in brackets:
        if income <= lower:
            break
        top = income if upper is None else min(income, upper)
        slice_ = top - lower
        if slice_ > 0:
            tax += slice_ * rate
            rows.append((lower, top, rate, slice_ * rate))
        if upper is None or income <= upper:
            break
        lower = upper
    return tax, rows


def stacked_tax(base, extra, brackets, floor_rate):
    """Tax on `extra` stacked on top of `base`, each slice at max(bracket rate, floor)."""
    if extra <= 0:
        return 0.0
    tax, lower = 0.0, 0.0
    start, end = base, base + extra
    for upper, rate in brackets:
        hi = end if upper is None else min(end, upper)
        lo = max(start, lower)
        if hi > lo:
            tax += (hi - lo) * max(rate, floor_rate)
        if upper is None or end <= upper:
            break
        lower = upper
    return tax


# ---------------------------------------------------------------------------
# Credit points. Each row: (label, points, kind). kind "child" points act against tax
# on personal-exertion income only: a married couple's child points (s.66(c)(4)-(5)),
# the father column of s.40(b)(1a) and the extra point of s.40(b)(1b). "general" points
# also act against tax on regular-track rent: this includes a single parent's child
# points under s.40(b)(1) and the s.45 disabled-child points, which carry no such limit.
# ---------------------------------------------------------------------------
CHILD_POINTS = {  # age reached in the tax year -> (mother column, father column), from 2024
    0: (2.5, 2.5), 1: (4.5, 4.5), 2: (4.5, 4.5), 3: (3.5, 3.5), 4: (2.5, 2.5), 5: (2.5, 2.5),
}


def child_points(age, column):
    if age in CHILD_POINTS:
        m, f = CHILD_POINTS[age]
        return m if column == "mother" else f
    if 6 <= age <= 17:
        return 2.0 if column == "mother" else 1.0
    if age == 18:
        return 0.5 if column == "mother" else 0.0
    return 0.0


def months_in_window(year, start_y, start_m, length):
    """How many months of a window of `length` months starting at (start_y, start_m) fall in `year`."""
    first = start_y * 12 + (start_m - 1)
    last = first + length - 1
    ys, ye = year * 12, year * 12 + 11
    return max(0, min(last, ye) - max(first, ys) + 1)


def oleh_points(year, aliyah_y, aliyah_m):
    if aliyah_y >= 2022:
        plan = [(12, 1 / 12), (18, 1 / 4), (12, 1 / 6), (12, 1 / 12)]
    else:
        plan = [(18, 1 / 4), (12, 1 / 6), (12, 1 / 12)]
    pts, y, m = 0.0, aliyah_y, aliyah_m
    for length, per_month in plan:
        pts += months_in_window(year, y, m, length) * per_month
        idx = y * 12 + (m - 1) + length
        y, m = idx // 12, idx % 12 + 1
    return pts


def degree_points(year, kind, completion_year, study_years, use_second_year=False):
    if kind == "BA":
        if completion_year >= 2023:
            n = min(max(study_years, 1), 3)
            return 1.0 if completion_year < year <= completion_year + n else 0.0
        if 2014 <= completion_year <= 2022:
            target = completion_year + (2 if use_second_year else 1)
            return 1.0 if year == target else 0.0
    if kind == "MA":
        if completion_year >= 2023:
            n = min(max(study_years, 1), 2)
            return 0.5 if completion_year < year <= completion_year + n else 0.0
        if 2014 <= completion_year <= 2022:
            target = completion_year + (2 if use_second_year else 1)
            return 0.5 if year == target else 0.0
    return 0.0


def reservist_points(days):
    """s.39B as summarised by Kol-Zchut: days served in 2025 -> points in tax year 2026."""
    if days < 30:
        return 0.0
    if days < 40:
        return 0.5
    if days < 50:
        return 0.75
    return min(4.0, 1.0 + 0.25 * ((days - 50) // 5))


def credit_points(inp, year, p):
    rows = [("resident", 2.25, "general")]
    if inp.get("sex") == "female":
        rows.append(("woman", 0.5, "general"))
    fam = inp.get("family_status")
    fam_months = float(inp.get("family_status_months", 12))
    column = inp.get("child_column", "mother" if inp.get("sex") == "female" else "father")
    if fam in ("single_parent_separated", "single_parent_sole"):
        column = "mother"  # s.40(b)(1): the parent in a single-parent family takes the mother schedule
    elif fam == "non_custodial_parent":
        column = "father"  # s.40(b)(1a): the parent not raising the child gets the (1a) schedule, whatever their sex
    kids = inp.get("children", [])
    child_kind = "general" if fam in ("single_parent_separated", "single_parent_sole") else "child"
    for i, c in enumerate(kids):
        age = year - int(c["birth_year"])
        pts = child_points(age, column)
        if pts:
            rows.append((f"child {i + 1} (turns {age} in {year}, {column} column)", pts, child_kind))
        # s.40(b)(1b) second limb: where the child has one parent, that parent also gets the
        # (1a) points, which would otherwise go to the other parent (father column schedule).
        # Set against exertion income ("child"), the conservative reading.
        pts_1a = child_points(age, "father") if fam == "single_parent_sole" else 0.0
        if pts_1a:
            rows.append((f"child {i + 1}, the other parent's points (s.40(b)(1b) with (1a))", pts_1a, "child"))
    has_minor = any(year - int(c["birth_year"]) <= 18 for c in kids)
    if fam == "single_parent_separated" and has_minor:
        rows.append(("separated or divorced parent raising the children (s.40(b)(2))", fam_months / 12, "general"))
    elif fam == "single_parent_sole" and has_minor:
        rows.append(("single-parent family, other parent deceased or unregistered (s.40(b)(1b))", fam_months / 12, "child"))
    elif fam == "non_custodial_parent" and has_minor:
        share = max(0.0, min(1.0, float(inp.get("non_custodial_share", 1.0))))
        rows.append((f"parent sharing the children's upkeep, share {share:g} (s.40(b)(2))", share * fam_months / 12, "general"))
    dc = int(inp.get("disabled_children", 0))
    if dc and not inp.get("s44_credit_for_child"):
        rows.append((f"{dc} child(ren) with a disability, 2 points each (s.45(a))", 2.0 * dc, "general"))
    s = inp.get("discharged_soldier")
    if s:
        per_month = 1 / 6 if s.get("full_service", True) else 1 / 12
        dy, dm = int(s["discharge_year"]), int(s["discharge_month"])
        sy, sm = (dy, dm + 1) if dm < 12 else (dy + 1, 1)
        n = months_in_window(year, sy, sm, 36)
        if n:
            rows.append((f"discharged soldier, {n} months x {per_month:.4f}", n * per_month, "general"))
    o = inp.get("oleh")
    if o:
        pts = oleh_points(year, int(o["aliyah_year"]), int(o["aliyah_month"]))
        if pts:
            rows.append(("new immigrant (s.35)", pts, "general"))
    for d in inp.get("degrees", []):
        pts = degree_points(year, d["kind"], int(d["completion_year"]), int(d.get("study_years", 3)),
                            bool(d.get("use_second_year", False)))
        if pts:
            rows.append((f"{d['kind']} completed {d['completion_year']}", pts, "general"))
    days = int(inp.get("reserve_days_prev_year", 0))
    if days and p["reservist_points"]:
        pts = reservist_points(days)
        if pts:
            rows.append((f"combat reservist, {days} days in {year - 1} (s.39B)", pts, "general"))
    if inp.get("extra_credit_points"):
        rows.append(("extra points entered by user", float(inp["extra_credit_points"]), "general"))
    return rows


# ---------------------------------------------------------------------------
# Pension: s.47 deduction and s.45A credit (self-employed deposits)
# ---------------------------------------------------------------------------
def pension_frame(P, emp_dep, mutav_total, T, Tq, W, B, S_ins, p, age50=False, extra_ok=False, force_nonmutav=False):
    """Fixed caps for a filer. T: exertion income before s.47/47A. Tq: T plus regular-track rent.
    age50: 50 or over at the start of the tax year (regulation 2, non-mutav route only).
    extra_ok: deposits may be routed past the credit cap to the s.45A(f) extra base.
    force_nonmutav: a mutav files on the non-mutav route (the filer takes the better of the two)."""
    q1, q2 = p["q1"], p["q2"]
    mutav = mutav_total >= p["mutav_threshold"] and not force_nonmutav
    notes = []
    if mutav:
        inc_atzmai = max(0.0, min(T, q1) - S_ins)                          # s.47(a)(3)
        d1 = min(P, 0.11 * inc_atzmai)                                     # s.47(b1)(1)
        N = max(0.0, min(max(0.0, min(Tq - S_ins, q1)),
                         min(Tq, 2.5 * q1) - max(S_ins, q1)))              # s.47(a)(5)
        if S_ins > 0:
            cap_credit = 0.07 * min(S_ins, q1) + 0.05 * max(0.0, min(Tq - S_ins, 2 * q1 - min(q1, S_ins)))
        else:
            # s.45A(e)(2)(b)(1) "5% of his taxable income": read here as income before the s.47
            # and 47A deductions, the base s.47(a) uses; the other reading goes to the accountant.
            cap_credit = 0.05 * min(Tq, 2 * q1)
        strict = max(0.0, P - p["mutav_threshold"])                        # s.47(b1)(2) last limb
        notes.append(f"mutav (deposits {r(mutav_total):,} >= {p['mutav_threshold']:,})")
        rem_total = P - d1
        d2cap = 0.07 * N + min(max(0.0, rem_total - 0.12 * N), 0.04 * N)
    else:
        Wq = min(W, q1)
        Tq_nonwork = max(0.0, min(Tq - W, q2 - Wq))                        # s.47(a)(1)(3)
        d1 = 0.0
        N = Tq_nonwork
        cap_credit = (0.07 if W > 0 else 0.05) * (Wq + Tq_nonwork)         # s.45A(d)(2)(b)
        strict = None
        if mutav_total >= p["mutav_threshold"]:
            notes.append(f"mutav elected to file as not mutav (deposits {r(mutav_total):,}; the better route is taken)")
        else:
            notes.append(f"not mutav (deposits {r(mutav_total):,} < {p['mutav_threshold']:,})")
        rem_total = P
        if age50:
            # Regulation 2 of the 1980 deduction regulations (made under s.47(d)): 10.5% instead
            # of 7%, up to 6% more for deposits above that plus 5%, total within 11,508 / 18,084.
            ceil = q2 - Wq
            base = min(0.105 * N, 0.07 * ceil)
            add = min(max(0.0, rem_total - (base + 0.05 * N)), 0.06 * N)
            d2cap = min(base + add, 0.11 * ceil)
            notes.append("age 50 or over on 1.1: deduction rates 10.5% + 6% (regulation 2)")
        else:
            # s.47(b)(1): 7% of N, plus up to 4% more only for deposits above 12% of N.
            d2cap = 0.07 * N + min(max(0.0, rem_total - 0.12 * N), 0.04 * N)
    if S_ins > 0 or W > 0:
        notes.append("salary and self-employed income together: the 47/45A caps are approximated, check with the accountant")
    cap_total = max(p["min_credit_amount"], cap_credit)
    c_max = max(0.0, min(rem_total, cap_total - emp_dep))
    extra_cap = 0.005 * min(B, max(0.0, 2 * q1 - S_ins)) if B > 0 else 0.0    # s.45A(f)
    c_ext = min(rem_total, c_max + extra_cap) if extra_ok else c_max
    return {"mutav": mutav, "d1": d1, "N": N, "d2cap": d2cap, "strict": strict,
            "cap_total": cap_total, "rem_total": rem_total, "notes": notes,
            "c_max": c_max, "extra_cap": extra_cap, "c_ext": c_ext}


def pension_split(fr, c, emp_dep, B, S_ins, p, disability_deducted, strict_reading=True):
    """c: self-employed deposits put on the credit line. Up to c_max they use the s.45A(a)-(e)
    cap; any part above it (only when fr allows) is neither deducted nor credited under (b),
    so it feeds the s.45A(f) extra base together with deposits no deduction could take."""
    c = max(0.0, min(c, fr["c_ext"]))
    cc = min(c, fr["c_max"])
    over = c - cc
    d2 = min(fr["d2cap"], fr["rem_total"] - c)
    if strict_reading and fr["strict"] is not None:
        d2 = min(d2, fr["strict"])
    d2 = max(0.0, d2)
    base = min(emp_dep + cc, fr["cap_total"])
    left = max(0.0, fr["rem_total"] - c - d2)
    extra = 0.0
    if not disability_deducted and B > 0:                                  # s.45A(f)
        extra = min(left + over, fr["extra_cap"])
    return {"mutav": fr["mutav"], "d1": fr["d1"], "d2": d2, "deduction": fr["d1"] + d2,
            "credit_base": base, "self_credit": cc, "c_in": c, "extra_credit_base": extra,
            "unused": max(0.0, left + over - extra), "notes": list(fr["notes"]), "cap_total": fr["cap_total"]}


def c_candidates(fr):
    cm = fr["c_ext"]
    pts = {0.0, cm, fr["c_max"]}
    for x in (fr["rem_total"] - fr["d2cap"], fr["rem_total"] - (fr["strict"] or 0.0)):
        if 0 < x < cm:
            pts.add(x)
    n = 60
    for i in range(n + 1):
        pts.add(cm * i / n)
    return sorted(pts), (cm / n if cm else 0.0)


# ---------------------------------------------------------------------------
# Rental tracks: ceiling applied per month on the household's total residential rent.
# ---------------------------------------------------------------------------
def monthly_series(a):
    if a.get("monthly"):
        vals = [float(x) for x in a["monthly"]]
        return (vals + [0.0] * 12)[:12]
    start = int(a.get("start_month", 1))
    months = int(a.get("months", 12))
    rent = float(a["monthly_rent"])
    return [rent if start <= m < start + months else 0.0 for m in range(1, 13)]


def rental_options(apts, p, depreciation_on_partial=False):
    """Enumerate track assignments. Returns list of dicts."""
    if not apts:
        return [{"label": "no rental", "exempt": 0.0, "ten": 0.0, "reg_gross": 0.0, "reg_net": 0.0,
                 "reg_net_alt_dep": 0.0, "partial": []}]
    c = p["rent_exempt_ceiling_month"]
    series = [monthly_series(a) for a in apts]
    totals = [sum(s[m] for s in series) for m in range(12)]
    exempt_month = [t if t <= c else max(0.0, 2 * c - t) for t in totals]
    opts = []
    for combo in itertools.product(("exempt", "10%", "regular"), repeat=len(apts)):
        exempt = ten = reg_gross = reg_net = reg_alt = 0.0
        partial = []
        ex_idx = [i for i, t in enumerate(combo) if t == "exempt"]
        ex_used = [0.0] * len(apts)
        for m in range(12):
            pool_rent = sum(series[i][m] for i in ex_idx)
            if pool_rent <= 0:
                continue
            share = min(1.0, exempt_month[m] / pool_rent)
            for i in ex_idx:
                ex_used[i] += series[i][m] * share     # pool shared in proportion to rent
        for i, a in enumerate(apts):
            gross = sum(series[i])
            exp_ = float(a.get("expenses_annual", 0))
            dep = float(a.get("depreciation_annual", 0))
            t = combo[i]
            if t == "exempt":
                taxed = max(0.0, gross - ex_used[i])
                exempt += ex_used[i]
                frac = taxed / gross if gross else 0.0
                net = max(0.0, taxed - frac * exp_)                 # proportional expenses
                net_dep = max(0.0, net - frac * dep)
                reg_gross += taxed
                reg_net += net
                reg_alt += net_dep
                if taxed > 0.5:
                    partial.append((a.get("name", f"apt{i + 1}"), r(taxed), r(frac * exp_), r(frac * dep)))
            elif t == "10%":
                ten += gross
            else:
                net = max(0.0, gross - exp_ - dep)
                reg_gross += gross
                reg_net += net
                reg_alt += net
        label = ", ".join(f"{apts[i].get('name', 'apt' + str(i + 1))}={combo[i]}" for i in range(len(apts)))
        opts.append({"label": label, "exempt": exempt, "ten": ten, "reg_gross": reg_gross,
                     "reg_net": reg_alt if depreciation_on_partial else reg_net,
                     "reg_net_alt_dep": reg_alt, "partial": partial})
    return opts


# ---------------------------------------------------------------------------
# Per-person computation
# ---------------------------------------------------------------------------
def person_base(inp, p, year, micro=False):
    notes = []
    B = float(inp.get("business_income", 0))
    turnover = float(inp.get("business_turnover", 0))
    war = float(inp.get("war_compensation", 0))
    if war and not inp.get("war_compensation_in_pnl", False):
        B += war
        turnover += war
        notes.append(f"Swords of Iron compensation {r(war):,} added to business income (line 1) and turnover.")
    btl_paid = float(inp.get("btl_paid_on_business", 0))
    btl_refund = float(inp.get("btl_refund_received", 0))
    btl_income = 0.0
    if micro:
        B = turnover * (1 - p["micro_expense_rate"])                          # s.87D(a)
        btl_ded = 0.0                                                          # s.47A does not apply
    else:
        if btl_refund > btl_paid:                                              # s.47A(b1)
            btl_income = p["btl_deduction_rate"] * (btl_refund - btl_paid)
            btl_ded = 0.0
            notes.append(f"Bituach Leumi refund exceeds dues paid: 52% of the excess, {r(btl_income):,}, is business income (s.47A(b1)).")
        else:
            btl_ded = p["btl_deduction_rate"] * (btl_paid - btl_refund)
    B += btl_income
    W = float(inp.get("salary", 0))
    btl_self = float(inp.get("btl_benefits_self", 0))
    btl_sal = float(inp.get("btl_benefits_salaried", 0))
    S_ins = float(inp.get("insured_salary", W if inp.get("employer_pension", True) else 0))
    P = float(inp.get("pension_self_deposits", 0))
    emp_dep = float(inp.get("employee_pension_deposits", 0))
    employer_dep = float(inp.get("employer_pension_deposits", 0))
    K = float(inp.get("keren_hishtalmut_deposits", 0))
    dis_in = 0.0 if micro else float(inp.get("disability_insurance_deduction", 0))
    dis_cap = p["disability_ins_rate"] * max(0.0, B)
    dis_ins = min(dis_in, dis_cap)                                             # s.32(14)(b)
    if dis_in > dis_cap + 0.5:
        notes.append(f"Disability insurance {r(dis_in):,} is above 3.5% of business income ({r(dis_cap):,}); only {r(dis_ins):,} deducted.")
    E = B + btl_self + W + btl_sal
    keren_ded = min(K, p["keren_rate"] * min(max(0.0, B), p["keren_ceiling"]))  # s.17(5a)
    xfer = float(inp.get("_loss_from_spouse", 0))                            # what-if only, see compute()
    T = max(0.0, E - keren_ded - dis_ins - xfer)
    # s.28(a): a business loss first reduces salary and other exertion income (E already
    # nets it); what is left can be offset against regular-track rent in person_tax.
    loss = max(0.0, -(E - keren_ded - dis_ins - xfer))
    return {"inp": inp, "B": B, "loss": loss, "business_loss": max(0.0, -B), "turnover": turnover, "W": W, "E": E, "S_ins": S_ins, "P": P,
            "emp_dep": emp_dep, "mutav_total": P + emp_dep + employer_dep, "keren_ded": keren_ded,
            "dis_ins": dis_ins, "btl_ded": btl_ded, "btl_income": btl_income, "T": T,
            "donations": float(inp.get("donations", 0)), "life": float(inp.get("life_insurance_premiums", 0)),
            "notes": notes, "micro": micro}


def rent_after_loss(pb, rent_reg_net):
    """s.28(a): a business loss is offset against other taxable income of the same year.
    Only regular-track rent can absorb it: the 10% track allows no offset (s.122(c)) and
    exempt rent is not taxable. Returns (rent left to tax, loss used, loss carried, s.28(b))."""
    used = min(rent_reg_net, pb["loss"])
    return rent_reg_net - used, used, pb["loss"] - used


def age50_at_start(inp, year):
    """Regulation 2: 50 or over at the start of the tax year (birth_date YYYY-MM-DD)."""
    bd = inp.get("birth_date")
    if not bd:
        return bool(inp.get("age_60_or_over", False))
    y, m, d = (int(x) for x in str(bd)[:10].split("-"))
    return (y, m, d) <= (year - 50, 1, 1)


def person_frame(pb, p, year, rent_reg_net, route=None, extra_trade=True):
    return pension_frame(pb["P"], pb["emp_dep"], pb["mutav_total"], pb["T"], pb["T"] + rent_reg_net,
                         pb["W"], pb["B"], pb["S_ins"], p, age50=age50_at_start(pb["inp"], year),
                         extra_ok=extra_trade and pb["dis_ins"] <= 0, force_nonmutav=(route == "nonmutav"))


def person_tax(pb, p, year, rent_reg_net, c, strict_reading=True, age60=False, route=None, extra_trade=True):
    inp = pb["inp"]
    rent_gross = rent_reg_net
    rent_reg_net, loss_used_rent, loss_carry = rent_after_loss(pb, rent_gross)
    fr = person_frame(pb, p, year, rent_reg_net, route, extra_trade)
    pen = pension_split(fr, c, pb["emp_dep"], pb["B"], pb["S_ins"], p, pb["dis_ins"] > 0, strict_reading)
    exertion_taxable = max(0.0, pb["T"] - pen["deduction"] - pb["btl_ded"])
    tax_exertion, rows = bracket_tax(exertion_taxable, p["brackets"])
    floor = 0.0 if age60 else p["rent_floor_rate_under_60"]
    tax_rent_reg = stacked_tax(exertion_taxable, rent_reg_net, p["brackets"], floor)
    fixed = inp.get("fixed_rate_income", [])
    tax_fixed = sum(float(f["amount"]) * float(f["rate"]) for f in fixed)
    fixed_income = sum(float(f["amount"]) for f in fixed)
    taxable_total = exertion_taxable + rent_reg_net + fixed_income
    surtax_base = taxable_total
    gross_tax = tax_exertion + tax_rent_reg

    pts_rows = credit_points(inp, year, p)
    cp = p["credit_point"]
    child_val = sum(v for _, v, k in pts_rows if k == "child") * cp
    gen_val = sum(v for _, v, k in pts_rows if k == "general") * cp
    child_used = min(child_val, tax_exertion)
    gen_used = min(gen_val, tax_exertion - child_used + tax_rent_reg)
    pts_used = child_used + gen_used
    pension_credit = 0.35 * (pen["credit_base"] + pen["extra_credit_base"])
    life_base = min(pb["life"], max(0.0, pen["cap_total"] - pen["credit_base"]))  # shares the 45A cap
    life_credit = p["life_ins_rate"] * life_base
    don_credit = 0.0
    donations = pb["donations"]
    if donations > p["donation_min"]:
        don_base = min(donations, p["donation_income_cap"] * taxable_total, p["donation_max"])
        don_credit = p["donation_rate"] * don_base
    y = inp.get("yishuv_mezakeh")
    yishuv_credit = 0.0
    if y:
        months = float(y.get("months", 12))
        yishuv_credit = float(y["rate"]) * min(pb["B"] + pb["W"], float(y["ceiling"]) * months / 12)
    other_credits = pension_credit + life_credit + don_credit + yishuv_credit
    tax_after = max(0.0, gross_tax - pts_used - other_credits)
    total = tax_after + tax_fixed
    paid = {
        "withholding_106": float(inp.get("tax_withheld_106", 0)),
        "withholding_867_interest": sum(float(f.get("withheld", 0)) for f in fixed),
        "withholding_857_clients": float(inp.get("tax_withheld_857", inp.get("tax_withheld_other", 0))),
        "advances_mikdamot": float(inp.get("advances_paid", 0)),
    }
    return {"pension": pen, "exertion_taxable": exertion_taxable, "bracket_rows": rows,
            "rent_before_loss": rent_gross, "loss_used_rent": loss_used_rent, "loss_carry": loss_carry,
            "tax_exertion": tax_exertion, "rent_reg_net": rent_reg_net, "tax_rent_regular": tax_rent_reg,
            "gross_tax": gross_tax, "points_rows": pts_rows, "points_value": child_val + gen_val,
            "points_used": pts_used, "child_points_value": child_val, "pension_credit": pension_credit,
            "life_base": life_base, "life_credit": life_credit, "donation_credit": don_credit,
            "yishuv_credit": yishuv_credit, "tax_after_credits": tax_after, "tax_fixed": tax_fixed,
            "fixed_income": fixed_income, "surtax_base": surtax_base, "total": total, "paid": paid,
            "taxable_total": taxable_total}


def person_best(pb, p, year, rent_reg_net, strict_reading=True, extra_trade=True):
    age60 = bool(pb["inp"].get("age_60_or_over", False))
    rent_net = rent_after_loss(pb, rent_reg_net)[0]
    best = None
    # A mutav may also file on the non-mutav route; the better route is kept.
    routes = [None, "nonmutav"] if pb["mutav_total"] >= p["mutav_threshold"] else [None]
    for route in routes:
        fr = person_frame(pb, p, year, rent_net, route, extra_trade)
        cands, step = c_candidates(fr)
        rb = None
        for c in cands:
            res = person_tax(pb, p, year, rent_reg_net, c, strict_reading, age60, route, extra_trade)
            if rb is None or res["total"] < rb["total"] - 0.01 or (abs(res["total"] - rb["total"]) <= 0.01 and c > rb["pension"]["c_in"]):
                rb = res
        if step > 1:
            c0 = rb["pension"]["c_in"]
            lo, hi = max(0, int(c0 - step)), int(min(fr["c_ext"], c0 + step))
            for c in range(lo, hi + 1):
                res = person_tax(pb, p, year, rent_reg_net, float(c), strict_reading, age60, route, extra_trade)
                if res["total"] < rb["total"] - 0.01:
                    rb = res
        if best is None or rb["total"] < best["total"] - 0.5:
            best = rb
    return best


# ---------------------------------------------------------------------------
# Household
# ---------------------------------------------------------------------------
def people(inp):
    you_reg = bool(inp.get("you_are_registered_spouse", True))
    out = [{"name": "you", "inp": inp, "registered": you_reg}]
    if inp.get("spouse"):
        sp = dict(inp["spouse"])
        sp.setdefault("tax_year", inp.get("tax_year", 2025))
        # s.45(a): the points are given "in his tax computation or his spouse's", once per child.
        if int(inp.get("disabled_children", 0)) and int(sp.get("disabled_children", 0)):
            sp["disabled_children_dropped"] = int(sp["disabled_children"])
            sp["disabled_children"] = 0
        out.append({"name": "spouse", "inp": sp, "registered": not you_reg})
    return out


def household(inp, p, year, micro_for=None, strict_reading=True, extra_trade=True):
    persons = people(inp)
    bases = [person_base(x["inp"], p, year, micro=(micro_for == x["name"])) for x in persons]
    no_rent = [person_best(b, p, year, 0.0, strict_reading, extra_trade) for b in bases]
    # s.66(a)(2): non-exertion income goes to the spouse with the higher exertion taxable income;
    # with no exertion income at all, to the registered spouse.
    if len(persons) == 1:
        carrier = 0
    else:
        a, b2 = no_rent[0]["exertion_taxable"], no_rent[1]["exertion_taxable"]
        if a == b2:
            carrier = 0 if persons[0]["registered"] else 1
        else:
            carrier = 0 if a > b2 else 1
    apts = inp.get("rentals", [])
    opts = rental_options(apts, p, bool(inp.get("partial_exempt_depreciation", False)))
    best, table = None, []
    for opt in opts:
        res_people = []
        for i, b in enumerate(bases):
            if i == carrier and opt["reg_net"] > 0:
                res_people.append(person_best(b, p, year, opt["reg_net"], strict_reading, extra_trade))
            else:
                res_people.append(no_rent[i])
        ten_tax = p["rent_10pct_rate"] * opt["ten"]
        tot_taxable = sum(x["surtax_base"] for x in res_people) + opt["ten"]
        surtax = 0.0
        # surtax per person on that person's taxable income; 10% rent counted with the carrier
        sur = []
        for i, x in enumerate(res_people):
            base_i = x["surtax_base"] + (opt["ten"] if i == carrier else 0.0)
            s_i = p["surtax_rate"] * max(0.0, base_i - p["surtax_threshold"])
            sur.append(s_i)
            surtax += s_i
        total = sum(x["total"] for x in res_people) + ten_tax + surtax
        table.append((opt["label"], r(opt["exempt"]), r(opt["ten"]), r(opt["reg_net"]), r(total)))
        carry = sum(x.get("loss_carry", 0.0) for x in res_people)
        if best is None or total < best["total"] - 0.5 or (abs(total - best["total"]) <= 0.5 and carry > best["carry"] + 0.5):
            best = {"opt": opt, "people": res_people, "ten_tax": ten_tax, "surtax": surtax, "sur": sur,
                    "total": total, "carrier": carrier, "tot_taxable": tot_taxable, "carry": carry}
    table.sort(key=lambda x: x[4])
    best["rental_table"] = table if apts else []
    best["persons"] = persons
    best["bases"] = bases
    paid = sum(sum(x["paid"].values()) for x in best["people"]) + float(inp.get("rental_10pct_paid", 0))
    best["paid_total"] = paid
    best["balance"] = best["total"] - paid
    return best


def compute(inp):
    year = int(inp.get("tax_year", 2025))
    if year not in PARAMS:
        raise SystemExit(f"tax_year {year} not supported (2025 or 2026)")
    p = PARAMS[year]
    # s.45(a): disabled-child points go in "his or his spouse's" computation. When only one
    # spouse entered them, try them on the other spouse too and keep the cheaper placement.
    dc_moved = 0
    if inp.get("spouse"):
        dc_you, dc_sp = int(inp.get("disabled_children", 0)), int(inp["spouse"].get("disabled_children", 0))
        if bool(dc_you) != bool(dc_sp):
            if dc_you:
                alt_inp = dict(inp, disabled_children=0, spouse=dict(inp["spouse"], disabled_children=dc_you))
            else:
                alt_inp = dict(inp, disabled_children=dc_sp, spouse=dict(inp["spouse"], disabled_children=0))
            if household(alt_inp, p, year)["total"] < household(inp, p, year)["total"] - 0.5:
                inp, dc_moved = alt_inp, dc_you or dc_sp
    res = household(inp, p, year)
    res["year"] = year
    res["dc_moved"] = dc_moved
    # s.28(a) speaks of "the same person". If the accountant holds that one spouse's loss
    # may reach the other spouse's income, price that reading.
    res["cross_loss"] = None
    if len(res["persons"]) == 2:
        for i, x in enumerate(res["people"]):
            carry = x.get("loss_carry", 0.0)
            if carry > 0.5:
                other = 1 - i
                if res["persons"][other]["name"] == "spouse":
                    alt = dict(inp, spouse=dict(inp["spouse"], _loss_from_spouse=carry))
                else:
                    alt = dict(inp, _loss_from_spouse=carry)
                a = household(alt, p, year)
                res["cross_loss"] = (res["persons"][i]["name"], carry, a["total"])
    # Alternative readings and routes
    alt = household(inp, p, year, strict_reading=False)
    res["kolzchut_reading_total"] = alt["total"]
    res["extra_narrow_total"] = household(inp, p, year, extra_trade=False)["total"]
    if inp.get("rentals") and not inp.get("partial_exempt_depreciation") and \
            any(float(a.get("depreciation_annual", 0)) for a in inp["rentals"]):
        dep_inp = dict(inp, partial_exempt_depreciation=True)
        d = household(dep_inp, p, year)
        res["dep_alt"] = (d["opt"]["label"], d["total"])
    res["micro"] = []
    for x in res["persons"]:
        xi = x["inp"]
        t = float(xi.get("business_turnover", 0)) + (0 if xi.get("war_compensation_in_pnl") else float(xi.get("war_compensation", 0)))
        if t > 0 and t <= p["osek_patur_ceiling"] and xi.get("vat_status", "patur") == "patur":
            m = household(inp, p, year, micro_for=x["name"])
            res["micro"].append((x["name"], t, m["total"]))
    res["checks"] = cross_checks(inp, p, year, res)
    res["placement"] = placement(inp, res)
    return res


def cross_checks(inp, p, year, res):
    out = []
    for idx, x in enumerate(res["persons"]):
        xi, who = x["inp"], ("" if x["name"] == "you" else "Spouse: ")
        pb = res["bases"][idx]
        out += [who + n for n in pb["notes"]]
        W = float(xi.get("salary", 0))
        B = float(xi.get("business_income", 0))
        f106 = xi.get("forms_106", [])
        if f106:
            s = sum(float(f.get("gross", 0)) for f in f106)
            t = sum(float(f.get("tax", 0)) for f in f106)
            if abs(s - W) > 1:
                out.append(f"{who}Form 106 totals {r(s):,} do not equal the salary entered {r(W):,}. Use the sum of every 106.")
            if abs(t - float(xi.get("tax_withheld_106", 0))) > 1:
                out.append(f"{who}Tax withheld on the 106 forms sums to {r(t):,}, not {r(float(xi.get('tax_withheld_106', 0))):,}.")
            if len(f106) > 1:
                out.append(f"{who}More than one employer in the year: the combined withholding is often too low, expect a payment.")
        turnover = float(xi.get("business_turnover", 0))
        if turnover and B >= turnover - 0.5:
            out.append(f"{who}Business income equals or exceeds turnover. Line 1 takes PROFIT after recognised expenses (Form 1320), not turnover; see references/expenses-intake.md.")
        if xi.get("vat_status") == "patur" and turnover > p["osek_patur_ceiling"]:
            out.append(f"{who}Turnover {r(turnover):,} is above the osek patur ceiling {p['osek_patur_ceiling']:,} for {year}. Ask the accountant about the VAT status change.")
        vat_t = xi.get("vat_reported_turnover")
        if vat_t is not None and abs(float(vat_t) - turnover) > max(1000, 0.01 * turnover):
            out.append(f"{who}Turnover in the P&L ({r(turnover):,}) differs from the VAT reports ({r(float(vat_t)):,}). Reconcile before filing; the Tax Authority compares them.")
        if xi.get("has_bank_interest_or_securities") and not xi.get("forms_867_received"):
            out.append(f"{who}You hold savings or securities but no Form 867 was provided. Get one from every bank and broker.")
        if xi.get("clients_withheld_tax") and not float(xi.get("tax_withheld_857", xi.get("tax_withheld_other", 0))):
            out.append(f"{who}Clients withheld tax from your invoices but no Form 857 amount was entered. Ask each client for the annual 857 certificate; it goes in line 87 (field 040).")
        fixed_w = sum(float(f.get("withheld", 0)) for f in xi.get("fixed_rate_income", []))
        other_w = float(xi.get("tax_withheld_857", xi.get("tax_withheld_other", 0)))
        if fixed_w and other_w and abs(fixed_w - other_w) < 1:
            out.append(f"{who}The client withholding ({r(other_w):,}) equals the Form 867 withholding. If it is the same money, enter it only once, in the 867 interest row (line 85).")
        if xi.get("salary_included_in_pnl"):
            out.append(f"{who}Salary appears inside the business P&L as well as on Form 106. Remove it from one of them.")
        if xi.get("btl_benefits_in_106") and float(xi.get("btl_benefits_salaried", 0)) > 0:
            out.append(f"{who}Bituach Leumi payments that already appear on a Form 106 must not be entered again in line 2b.")
        if xi.get("btl_includes_health"):
            out.append(f"{who}The Bituach Leumi figure includes health insurance (dmei bituach briut). Only national insurance dues enter the 52% deduction; take the dues line from the annual statement.")
        if float(xi.get("keren_hishtalmut_deposits", 0)) > p["keren_rate"] * min(max(B, 0), p["keren_ceiling"]) + 1:
            out.append(f"{who}Keren hishtalmut deposits exceed the deductible 4.5%. The excess is not deducted here; ask about its tax status.")
        if B > 0 and not float(xi.get("btl_paid_on_business", 0)):
            out.append(f"{who}No Bituach Leumi payments entered for the business. Add the annual statement, the 52% deduction is often missed.")
        if float(xi.get("disability_insurance_deduction", 0)) > 0:
            out.append(f"{who}Disability insurance: s.32(14)(b) also limits the income on which the 3.5% is counted. Ask the accountant to confirm the deductible amount.")
        if xi.get("family_status") in ("single_parent_separated", "single_parent_sole", "non_custodial_parent"):
            out.append(f"{who}Single-parent and separated-parent points: the form asks whether you run a joint household with another adult (line 65), and a custodial parent who remarried loses the point. Attach the documents the Tax Authority asks for (for separated parents, a Tax Office approval, possibly with Form 4440) and confirm with the accountant.")
        if xi.get("family_status") in ("single_parent_separated", "single_parent_sole") and xi.get("joint_household_with_adult") is None:
            out.append(f"{who}Line 65 asks a second question under the 026 tick: do you run a joint household with another individual (2 = yes, 1 = no)? Set joint_household_with_adult and ask the accountant how a yes affects the single-parent points; the script does not change them.")
        if xi.get("joint_household_with_adult"):
            out.append(f"{who}You run a joint household with another individual. The script still counts the single-parent points; whether you keep them is a question for the accountant before filing.")
        if xi.get("disabled_children_dropped"):
            out.append(f"Both spouses entered children with a disability. The 2 points per child are given once, in one spouse's computation (s.45(a)); the script gives them to you and drops the spouse's {xi['disabled_children_dropped']}. Ask the accountant which spouse claims them if your tax is too low to use them.")
        if res.get("dc_moved") and int(xi.get("disabled_children", 0)):
            out.append(f"{who}The disabled-child points ({res['dc_moved']} child(ren), s.45(a)) are placed here because it lowers the household tax; the law lets either spouse claim them. Confirm with the accountant.")
        if pb["business_loss"] > 0:
            pr = res["people"][idx]
            used_rent = pr.get("loss_used_rent", 0.0)
            carry = pr.get("loss_carry", pb["loss"])
            offset = pb["business_loss"] - carry
            out.append(f"{who}Business loss of {r(pb['business_loss']):,}. Under s.28(a) it is offset against your other income this year: {r(offset):,} absorbed (of which {r(used_rent):,} against regular-track rent), and {r(carry):,} carried forward to future business income (s.28(b)). Rent on the 10% track cannot absorb a loss (s.122(c)) and exempt rent is not taxed, so a loss can make the regular track cheaper. Whether the loss also reaches fixed-rate income or your spouse's income, and the loss amounts in fields 279 and 079: confirm with the accountant.")
        if float(xi.get("disability_insurance_deduction", 0)) > 0 and any(m[0] == x["name"] for m in res.get("micro", [])):
            out.append(f"{who}The micro-business comparison deducts no disability insurance: the 30% flat expense replaces the expense rules (s.87D). Whether the s.32(14)(b) deduction survives on that route is a question for the accountant.")
        if int(xi.get("reserve_days_prev_year", 0)) and not p["reservist_points"]:
            out.append(f"{who}Combat-reservist points (s.39B) start in tax year 2026, for days served in 2025. They do not apply to the {year} return.")
        if int(xi.get("reserve_days_prev_year", 0)) and p["reservist_points"]:
            out.append(f"{who}Combat-reservist points: attach the army certificate of reserve days to the return. The field code on the {year} form was not checked here.")
        if float(xi.get("life_insurance_premiums", 0)):
            out.append(f"{who}Life insurance credit (25%) applies only to pure risk cover with an insurance company and shares the s.45A cap with the pension credit. Mortgage life insurance and policies with a savings part: ask the accountant.")
        if xi.get("advances_paid") is not None and float(xi.get("advances_paid", 0)):
            out.append(f"{who}Advances: enter the advances FOR tax year {year} from the advances statement in the personal area, not the payments made in calendar {year}. Whether a payment made in January belongs to the previous year: check the statement or ask the accountant.")
    for a in inp.get("rentals", []):
        if a.get("in_business_pnl"):
            out.append(f"Rental '{a.get('name', '')}' also appears in the business P&L. Report it once.")
    if len(inp.get("rentals", [])) > 5:
        out.append("More than 5 rented apartments: the rental may be treated as a business. Ask the accountant.")
    if res.get("cross_loss"):
        name, carry, alt_total = res["cross_loss"]
        name = "You carry" if name == "you" else "Your spouse carries"
        diff = res["total"] - alt_total
        if diff > 0.5:
            out.append(f"Spouse loss: {name} {r(carry):,} of business loss that this estimate does not set against the other spouse's income (s.28(a) speaks of the same person). If the accountant holds that it may be set off, the total would be about {r(alt_total):,}, lower by about {r(diff):,} (offset first against that spouse's exertion income; the order of offset is also the accountant's call).")
        else:
            out.append(f"Spouse loss: {name} {r(carry):,} of business loss; setting it against the other spouse's income would not lower this year's tax.")
    if inp.get("rentals") and len(res["persons"]) > 1:
        who = res["persons"][res["carrier"]]["name"]
        out.append(f"Household rent: both spouses' residential rent counts toward one exemption ceiling, and regular-track rent is taxed with the spouse whose exertion income is higher ({who}).")
    opt = res["opt"]
    for name, taxed, exp_, dep in opt["partial"]:
        out.append(f"'{name}' is only partly exempt: {taxed:,} is taxed on the regular track, after the proportional expenses ({exp_:,}). Depreciation on the taxed part ({dep:,}) is not deducted here; whether it may be is a question for the accountant.")
    if res.get("dep_alt") and abs(res["dep_alt"][1] - res["total"]) > 0.5:
        lbl, tot = res["dep_alt"]
        flip = "" if lbl == opt["label"] else f" and the cheapest assignment would change to {lbl}"
        out.append(f"If proportional depreciation is allowed on a partly exempt flat, the total would be {r(tot):,}{flip}. Ask the accountant.")
    if opt["ten"]:
        due = p["rent_10pct_rate"] * opt["ten"]
        paid = float(inp.get("rental_10pct_paid", 0))
        if paid + 0.5 < due or inp.get("rental_10pct_paid_late"):
            out.append(f"10% track: tax of {r(due):,} was due by 30 January {year + 1}; you entered {r(paid):,} paid. A late payment carries interest and linkage. Whether the 10% track is still open if it was not paid on time: ask the accountant before choosing it.")
    if abs(res["kolzchut_reading_total"] - res["total"]) > 0.5:
        out.append(f"Pension: under the plain text of s.47(b1)(2) the second deduction is limited to deposits above the mutav threshold. Under the broader reading (Kol-Zchut's model) the total would be {r(res['kolzchut_reading_total']):,}. Ask the accountant which applies.")
    moved = sum(x["pension"]["c_in"] - x["pension"]["self_credit"] for x in res["people"])
    if moved > 0.5 and abs(res["extra_narrow_total"] - res["total"]) > 0.5:
        out.append(f"Pension, s.45A(f) extra credit: {r(moved):,} of deposits a deduction could take are put on the credit line instead, to earn the extra 0.5% credit (the section asks only that they were neither deducted nor credited under 45A(b)). The ITA guide also calls the excess deposits 'not entitled' to a deduction or credit; on that reading the tax for the year would be {r(res['extra_narrow_total']):,} instead of {r(res['total']):,}. Ask the accountant.")
    for x, b in zip(res["people"], res["bases"]):
        pen, who = x["pension"], ("" if b["inp"] is inp else "Spouse: ")
        if pen["mutav"] and b["S_ins"] <= 0 and pen["credit_base"] > 0:
            after = 0.05 * min(max(0.0, x["exertion_taxable"] + x["rent_reg_net"]), 2 * p["q1"])
            if after < pen["credit_base"] - 0.5:
                out.append(f"{who}Pension credit cap: 5% of taxable income is read here as income before the pension and Bituach Leumi deductions (cap {r(pen['cap_total']):,}). If it means income after them, the cap is {r(after):,} and the credit base shrinks to it, the rest moving to the deduction. Ask the accountant.")
        if b["P"] > 0 and not b["inp"].get("birth_date") and not b["inp"].get("age_60_or_over"):
            out.append(f"{who}Date of birth not entered: at age 50 or over on 1.1.{year} the non-mutav pension deduction rates are higher (10.5% + 6%, regulation 2). Enter birth_date to check.")
    for name, t, mt in res["micro"]:
        diff = mt - res["total"]
        out.append(f"Micro-business (osek zair) check for {name}: turnover {r(t):,} is within the {p['osek_patur_ceiling']:,} ceiling. On that route (30% of turnover deducted instead of actual expenses, no Bituach Leumi 52% deduction) the total would be {r(mt):,}, {'more' if diff > 0 else 'less'} by {abs(r(diff)):,}. Eligibility conditions, the summary report and the form checkbox: see references/micro-business.md.")
    if year == 2025:
        out.append(f"Deadlines for 2025: online self-filers {DEADLINES_2025['self_filer_online']}; filers through a representative by the extension stages {DEADLINES_2025['representatives']}; micro-business summary report {DEADLINES_2025['micro_summary_report']}. A late return carries a fine under s.188 for every month of delay, and tax unpaid by the end of the tax year carries linkage and interest from 1.1.{year + 1} to payment (s.187); a refund is paid with linkage and interest too.")
    return out


def placement(inp, res):
    rows = []

    def add(key, amount, reg=True, note="", who=""):
        if amount:
            label, rc, sc = FIELDS[key]
            code = rc if reg else (sc if sc else "by label")
            rows.append(((who + label), code, r(amount) if isinstance(amount, (int, float)) else amount, note))
    for idx, x in enumerate(res["persons"]):
        xi, reg = x["inp"], x["registered"]
        who = "" if len(res["persons"]) == 1 else f"[{x['name']}] "
        pr = res["people"][idx]
        pb = res["bases"][idx]
        add("business_income", pb["B"], reg, "net profit from the P&L (Form 1320)", who)
        add("btl_benefits_self", float(xi.get("btl_benefits_self", 0)), reg, "", who)
        add("btl_benefits_salaried", float(xi.get("btl_benefits_salaried", 0)), reg, "", who)
        add("salary", float(xi.get("salary", 0)), reg, "sum of all Forms 106", who)
        add("turnover", pb["turnover"], reg, "", who)
        add("disability_insurance", float(xi.get("disability_insurance_deduction", 0)), reg, "amount paid", who)
        add("keren_hishtalmut", float(xi.get("keren_hishtalmut_deposits", 0)), reg, "amount paid; the form computes the deduction", who)
        pen = pr["pension"]
        add("pension_deduction", pen["deduction"], reg, "the part of self-employed deposits used as a deduction", who)
        add("pension_credit", pen["self_credit"] + pen["extra_credit_base"], reg, "the self-employed deposits used for the credit", who)
        add("employee_pension", float(xi.get("employee_pension_deposits", 0)), reg, "from Form 106", who)
        add("btl_deduction", float(xi.get("btl_paid_on_business", 0)), reg, "dues paid (not health insurance), the form computes 52%", who)
        if xi.get("family_status") in ("single_parent_separated", "single_parent_sole"):
            add("single_parent", "tick", reg, "tick the box; no number goes in 026", who)
            jh = xi.get("joint_household_with_adult")
            add("joint_household", "ask" if jh is None else ("2" if jh else "1"), reg,
                "separate question under line 65; its effect on the points: ask the accountant", who)
        if xi.get("family_status") == "non_custodial_parent":
            add("non_custodial", "see form", reg, "children whose upkeep you share", who)
        add("disabled_children", int(xi.get("disabled_children", 0)), reg, "", who)
        add("life_insurance", float(xi.get("life_insurance_premiums", 0)), reg, "premiums paid", who)
        add("donations", float(xi.get("donations", 0)), reg, "", who)
        for f in xi.get("fixed_rate_income", []):
            key = INTEREST_FIELD.get(round(float(f["rate"]), 2))
            if key:
                add(key, float(f["amount"]), reg, f.get("source", ""), who)
        add("withholding_salary", float(xi.get("tax_withheld_106", 0)), reg, "", who)
        add("withholding_interest", pr["paid"]["withholding_867_interest"], reg, "Form 867", who)
        add("withholding_other", pr["paid"]["withholding_857_clients"], reg, "annual Form 857 from each client", who)
        if pb["business_loss"] > 0:
            carry = pr.get("loss_carry", pb["loss"])
            add("loss_offset", pb["business_loss"] - carry, reg, "confirm with the accountant", who)
            add("loss_carry", carry, reg, "confirm with the accountant", who)
    opt = res["opt"]
    add("rent_regular", opt["reg_net"], True, "regular track, after expenses")
    add("rent_10pct", opt["ten"], True, "gross rent on the 10% track")
    add("rent_exempt", opt["exempt"], True, "exempt part")
    return rows


def fmt_person(L, res, idx, p):
    pr = res["people"][idx]
    pb = res["bases"][idx]
    pen = pr["pension"]
    y = res["year"]
    L.append(f"- Personal-exertion income: business {r(pb['B']):,} + salary {r(pb['W']):,} (+ Bituach Leumi payments) = {r(pb['E']):,}")
    if pb["dis_ins"]:
        L.append(f"- Disability insurance deduction (up to 3.5%, s.32(14)(b)): {r(pb['dis_ins']):,}")
    L.append(f"- Keren hishtalmut deduction (4.5%, s.17(5a)): {r(pb['keren_ded']):,}")
    L.append(f"- Pension ({'; '.join(pen['notes'])}): deduction {r(pen['d1']):,} + {r(pen['d2']):,} = {r(pen['deduction']):,}; credit base {r(pen['credit_base']):,} (of which self-employed {r(pen['self_credit']):,}); extra 0.5% base {r(pen['extra_credit_base']):,}; not used {r(pen['unused']):,}")
    L.append(f"- Bituach Leumi deduction (52%, s.47A): {r(pb['btl_ded']):,}")
    L.append(f"- Taxable personal-exertion income: {r(pr['exertion_taxable']):,}")
    for lo, hi, rate, t in pr["bracket_rows"]:
        L.append(f"  - {r(lo):,} to {r(hi):,} at {int(rate * 100)}% = {r(t):,}")
    L.append(f"- Tax on exertion income: {r(pr['tax_exertion']):,}")
    if pr.get("loss_used_rent"):
        L.append(f"- Business loss offset against regular-track rent (s.28(a)): {r(pr['rent_before_loss']):,} less {r(pr['loss_used_rent']):,}")
    if pb.get("business_loss"):
        L.append(f"- Business loss carried forward (s.28(b)): {r(pr.get('loss_carry', pb['loss'])):,}")
    if pr["rent_reg_net"]:
        L.append(f"- Rental on the regular track {r(pr['rent_reg_net']):,}, stacked on top: {r(pr['tax_rent_regular']):,}")
    pts = sum(v for _, v, _ in pr["points_rows"])
    L.append(f"- Credit points: {' + '.join(f'{n} {v:g}' for n, v, _ in pr['points_rows'])} = {pts:.2f} x {p['credit_point']:,} = {r(pr['points_value']):,} (used {r(pr['points_used']):,}; points marked as child points act only against exertion tax)")
    L.append(f"- Pension credit 35%: {r(pr['pension_credit']):,}; life insurance 25%: {r(pr['life_credit']):,}; donations: {r(pr['donation_credit']):,}; qualifying locality: {r(pr['yishuv_credit']):,}")
    L.append(f"- Tax after credits: {r(pr['tax_after_credits']):,}")
    if pr["tax_fixed"]:
        L.append(f"- Fixed-rate income (Form 867): {r(pr['tax_fixed']):,}")
    for k, v in pr["paid"].items():
        if v:
            L.append(f"- paid: {k} {r(v):,}")


def fmt(res):
    L = []
    y = res["year"]
    p = PARAMS[y]
    L.append(f"# Annual return estimate, tax year {y}")
    L.append("An arithmetic estimate from the figures you entered. Not a filed return and not a tax opinion.\n")
    L.append("## 1. Placement sheet (Form 1301 for 2025 field codes)")
    L.append("| Line on the form | Field | Amount | Note |")
    L.append("|---|---|---|---|")
    for label, field, amt, note in res["placement"]:
        a = f"{amt:,}" if isinstance(amt, int) else amt
        L.append(f"| {label} | {field} | {a} | {note} |")
    if y != 2025:
        L.append("\nField codes above are from the 2025 form. Check them against the form for the year you file.")
    if res["rental_table"]:
        L.append("\n## 2. Residential rental tracks (household total tax for each assignment)")
        L.append("| Assignment | Exempt | 10% track gross | Regular track net | Total tax |")
        L.append("|---|---|---|---|---|")
        for row in res["rental_table"][:9]:
            L.append(f"| {row[0]} | {row[1]:,} | {row[2]:,} | {row[3]:,} | {row[4]:,} |")
        L.append(f"\nCheapest: {res['opt']['label']}")
    L.append("\n## 3. Computation")
    for idx, x in enumerate(res["persons"]):
        if len(res["persons"]) > 1:
            L.append(f"\n### {x['name']} ({'registered spouse' if x['registered'] else 'spouse'})")
        fmt_person(L, res, idx, p)
    if res["ten_tax"]:
        L.append(f"- Rental tax on the 10% track: {r(res['ten_tax']):,}")
    if res["surtax"]:
        L.append(f"- Surtax 3% above the threshold: {r(res['surtax']):,}")
    L.append(f"- **Total tax for the year: {r(res['total']):,}**")
    if float(res["persons"][0]["inp"].get("rental_10pct_paid", 0)):
        L.append(f"- paid: 10% rental tax {r(float(res['persons'][0]['inp']['rental_10pct_paid'])):,}")
    L.append(f"- Total paid: {r(res['paid_total']):,}")
    b = res["balance"]
    L.append(f"\n**{'Estimated balance DUE' if b > 0 else 'Estimated REFUND'}: {abs(r(b)):,}**")
    L.append("\n## 4. Cross-checks and questions for the accountant")
    for c in res["checks"] or ["No inconsistencies found in the figures entered."]:
        L.append(f"- {c}")
    return "\n".join(L)


EXAMPLE = {
    "tax_year": 2025,
    "sex": "female",
    "child_column": "mother",
    "children": [{"birth_year": 2019}, {"birth_year": 2024}],
    "vat_status": "murshe",
    "business_turnover": 260000,
    "vat_reported_turnover": 260000,
    "business_income": 180000,
    "salary": 0,
    "birth_date": "1985-03-15",
    "pension_self_deposits": 30000,
    "disability_insurance_deduction": 0,
    "keren_hishtalmut_deposits": 8100,
    "btl_paid_on_business": 22000,
    "donations": 1200,
    "advances_paid": 12000,
    "tax_withheld_857": 0,
    "rentals": [{"name": "Haifa flat", "monthly_rent": 4800, "months": 12, "start_month": 1,
                 "expenses_annual": 6000, "depreciation_annual": 9000}],
    "has_bank_interest_or_securities": True,
    "forms_867_received": False,
}


def self_test():
    p = PARAMS[2025]
    t, _ = bracket_tax(84120, p["brackets"])
    assert r(t) == 8412, t
    # Kol-Zchut model on 2025 figures: mutav, income 232,800, deposits 38,412 ->
    # deduction 25,608, credit base 11,640 + 0.5% extra 1,164 = 12,804 (strict 16% reading holds).
    fr = pension_frame(38412, 0, 38412, 232800, 232800, 0, 232800, 0, p)
    pen = pension_split(fr, fr["c_max"], 0, 232800, 0, p, False)
    assert r(pen["deduction"]) == 25608, pen
    assert r(pen["credit_base"] + pen["extra_credit_base"]) == 12804, pen
    # Strict 16% reading: deposits 26,000 -> second deduction at most 26,000 - 24,069 = 1,931.
    fr2 = pension_frame(26000, 0, 26000, 232800, 232800, 0, 232800, 0, p)
    pen2 = pension_split(fr2, 0, 0, 232800, 0, p, True)
    assert r(pen2["d2"]) == 1931, pen2
    assert r(pension_split(fr2, 0, 0, 232800, 0, p, True, strict_reading=False)["d2"]) == 8148
    # Qualifying income includes regular-track rent (non-mutav, no salary).
    fr3 = pension_frame(10000, 0, 10000, 100000, 130000, 0, 100000, 0, p)
    assert r(fr3["N"]) == 130000, fr3
    assert child_points(1, "mother") == 4.5 and child_points(8, "father") == 1.0
    assert abs(oleh_points(2025, 2025, 1) - 1.0) < 1e-9
    # Single flat at 7,000: exempt 4,308 a month.
    opts = rental_options([{"monthly_rent": 7000, "months": 12}], p)
    ex = [o for o in opts if o["label"].endswith("=exempt")][0]
    assert r(ex["exempt"]) == 4308 * 12, ex
    # Monthly ceiling: A 5,000 x 12 exempt, B 3,000 x 6 on the 10% track.
    opts = rental_options([{"name": "A", "monthly_rent": 5000, "months": 12},
                           {"name": "B", "monthly_rent": 3000, "months": 6}], p)
    o = [x for x in opts if x["label"] == "A=exempt, B=10%"][0]
    assert r(o["exempt"]) == 49848 and r(o["reg_gross"]) == 10152, o
    # Proportional expenses on a partly exempt flat: 7,000 x 12, expenses 7,000 -> taxed 32,304,
    # share 2,692/7,000, expenses deducted 2,692 -> net 29,612.
    opts = rental_options([{"monthly_rent": 7000, "months": 12, "expenses_annual": 7000}], p)
    ex = [o for o in opts if o["label"].endswith("=exempt")][0]
    assert r(ex["reg_net"]) == 29612, ex
    # Points: child points do not offset rent tax, general points do.
    inp = {"tax_year": 2025, "sex": "male", "business_income": 30000, "btl_paid_on_business": 0,
           "rentals": [{"monthly_rent": 7000, "months": 12}], "age_60_or_over": False}
    pb = person_base(inp, p, 2025)
    rr = person_tax(pb, p, 2025, 32304, 0)
    assert r(rr["tax_exertion"]) == 3000 and r(rr["points_used"]) == r(min(2.25 * 2904, 3000 + rr["tax_rent_regular"])), rr
    # Bituach Leumi refund above dues: paid 5,000, refund 9,000 -> 2,080 added to income.
    pb = person_base({"business_income": 100000, "btl_paid_on_business": 5000, "btl_refund_received": 9000}, p, 2025)
    assert r(pb["btl_income"]) == 2080 and r(pb["B"]) == 102080 and pb["btl_ded"] == 0, pb
    # Disability insurance capped at 3.5% of business income.
    pb = person_base({"business_income": 100000, "disability_insurance_deduction": 5000}, p, 2025)
    assert r(pb["dis_ins"]) == 3500, pb
    # Reservist points (2026): 45 days -> 0.75, 62 days -> 1.5, 120 days -> 4.
    assert reservist_points(45) == 0.75 and reservist_points(62) == 1.5 and reservist_points(120) == 4.0
    # Micro-business: 70% of turnover, no 47A deduction.
    pb = person_base({"business_income": 50000, "business_turnover": 100000, "btl_paid_on_business": 6000}, p, 2025, micro=True)
    assert r(pb["B"]) == 70000 and pb["btl_ded"] == 0, pb
    # Separated parent: mother column for children plus 1 general point.
    rows = credit_points({"sex": "male", "family_status": "single_parent_separated",
                          "children": [{"birth_year": 2015}]}, 2025, p)
    assert ("child 1 (turns 10 in 2025, mother column)", 2.0, "general") in rows and any(k == "general" and v == 1.0 and "s.40(b)(2)" in n for n, v, k in rows), rows
    # s.40(b)(1b) extra point stays limited to exertion tax; a non-custodial father's (1a) points too.
    rows = credit_points({"sex": "female", "family_status": "single_parent_sole", "children": [{"birth_year": 2015}]}, 2025, p)
    assert any(k == "child" and "s.40(b)(1b)" in n for n, v, k in rows) and ("child 1 (turns 10 in 2025, mother column)", 2.0, "general") in rows, rows
    rows = credit_points({"sex": "male", "family_status": "non_custodial_parent", "children": [{"birth_year": 2015}]}, 2025, p)
    assert ("child 1 (turns 10 in 2025, father column)", 1.0, "child") in rows, rows
    # s.45: disabled-child points carry no exertion limit, and count once per household.
    rows = credit_points({"sex": "male", "disabled_children": 1}, 2025, p)
    assert any(k == "general" and v == 2.0 and "s.45(a)" in n for n, v, k in rows), rows
    res = compute({"tax_year": 2025, "sex": "male", "business_income": 150000, "disabled_children": 1,
                   "spouse": {"sex": "female", "salary": 150000, "disabled_children": 1}})
    assert [sum(v for n, v, k in x["points_rows"] if "s.45(a)" in n) for x in res["people"]] == [2.0, 0], res["people"]
    # N1 probe: divorced mother, children 9 and 11, profit 40,000, flat at 12,000 a month.
    # The s.40(b)(1) points act against rent tax too, so the regular track (12,338) beats 10% (14,400).
    s3 = {"tax_year": 2025, "sex": "female", "family_status": "single_parent_separated", "business_income": 40000,
          "business_turnover": 55000, "btl_paid_on_business": 3000, "children": [{"birth_year": 2014}, {"birth_year": 2016}],
          "rentals": [{"name": "G", "monthly_rent": 12000, "expenses_annual": 20000, "depreciation_annual": 24000}]}
    res = compute(s3)
    assert r(res["total"]) == 12338 and res["opt"]["label"] == "G=regular", (res["total"], res["opt"]["label"])
    # Line 65: 026 is a tick; the joint-household question (2 = yes, 1 = no) is a separate row.
    pl = {row[1]: row[2] for row in compute(dict(s3, joint_household_with_adult=False))["placement"] if "line 65" in row[0]}
    assert pl == {"026": "tick", "by label": "1"}, pl
    # N2 probe: loss 30,000 and a flat at 7,000 a month. The taxed remainder of the
    # exempt-track flat (29,227) absorbs the loss (s.28(a)); 773 is carried forward (s.28(b)).
    res = compute({"tax_year": 2025, "sex": "male", "business_income": -30000, "business_turnover": 40000,
                   "btl_paid_on_business": 2000,
                   "rentals": [{"name": "F", "monthly_rent": 7000, "expenses_annual": 8000, "depreciation_annual": 12000}]})
    assert r(res["total"]) == 0 and res["opt"]["label"] == "F=exempt", (res["total"], res["opt"]["label"])
    assert r(res["people"][0]["loss_carry"]) == 773 and any("s.28(a)" in c for c in res["checks"]), res["checks"]
    codes = {row[1]: row[2] for row in res["placement"]}
    assert codes.get("279") == 29227 and codes.get("079") == 773, codes
    # The 10% track allows no offset (s.122(c)): forced onto it, the loss is carried in full.
    pb = person_base({"business_income": -30000}, p, 2025)
    assert rent_after_loss(pb, 0.0) == (0.0, 0.0, 30000.0) and rent_after_loss(pb, 50000.0) == (20000.0, 30000.0, 0.0)
    # Household: spouse's rent shares one ceiling; rent goes to the higher-exertion spouse.
    hh = {"tax_year": 2025, "sex": "male", "business_income": 60000,
          "spouse": {"sex": "female", "salary": 150000, "tax_withheld_106": 0},
          "rentals": [{"name": "mine", "monthly_rent": 4000}, {"name": "hers", "monthly_rent": 4000}]}
    res = compute(hh)
    assert res["carrier"] == 1, res["carrier"]
    assert all(row[1] <= 5654 * 12 for row in res["rental_table"]), res["rental_table"]
    # Placement: ordinary rent in 059 / 222, 867 interest withholding in 043, client 857 in 040.
    res = compute({"tax_year": 2025, "sex": "female", "business_income": 120000, "tax_withheld_857": 3000,
                   "fixed_rate_income": [{"source": "867", "amount": 1000, "rate": 0.25, "withheld": 250}],
                   "rentals": [{"monthly_rent": 9000}]})
    codes = {row[1] for row in res["placement"]}
    assert {"142", "043", "040"} <= codes and "201" not in codes and "284" not in codes, codes
    assert ("059" in codes) or ("222" in codes), codes
    # N3, s.40(b)(1b) second limb: a sole parent also gets the (1a) points. Widow, 250,000:
    # child born 2015 -> 21,942; child born 2024 -> 4,518.
    w = {"tax_year": 2025, "sex": "female", "family_status": "single_parent_sole", "business_income": 250000,
         "business_turnover": 300000, "btl_paid_on_business": 25000, "children": [{"birth_year": 2015}]}
    assert r(compute(w)["total"]) == 21942, compute(w)["total"]
    assert r(compute(dict(w, children=[{"birth_year": 2024}]))["total"]) == 4518
    # A non-custodial parent gets the (1a) schedule (father column) whatever their sex.
    rows = credit_points({"sex": "female", "family_status": "non_custodial_parent", "children": [{"birth_year": 2015}]}, 2025, p)
    assert ("child 1 (turns 10 in 2025, father column)", 1.0, "child") in rows, rows
    # Divorced mother, daughter born 2012: 2.25 + 0.5 + 2 + 1 = 5.75 points.
    rows = credit_points({"sex": "female", "family_status": "single_parent_separated", "children": [{"birth_year": 2012}]}, 2025, p)
    assert sum(v for _, v, _ in rows) == 5.75, rows
    # Non-mutav: credit base first (5% = 5,340). No disability insurance deducted, so 534 (0.5% of
    # 106,800) goes to the s.45A(f) extra base and 126 is deducted: tax 734. On the narrow reading
    # (extra only for deposits no deduction could take) the 660 is deducted: tax 846.
    c3 = {"tax_year": 2025, "sex": "female", "vat_status": "patur", "business_turnover": 131400,
          "business_income": 106800, "pension_self_deposits": 6000, "btl_paid_on_business": 10900}
    res = compute(c3)
    pen = res["people"][0]["pension"]
    assert r(pen["credit_base"]) == 5340 and r(pen["extra_credit_base"]) == 534 and r(pen["deduction"]) == 126, pen
    assert r(res["total"]) == 734 and r(res["extra_narrow_total"]) == 846, (res["total"], res["extra_narrow_total"])
    # With a disability-insurance deduction there is no extra base at all.
    res = compute(dict(c3, disability_insurance_deduction=1000))
    assert r(res["people"][0]["pension"]["extra_credit_base"]) == 0, res["people"][0]["pension"]
    # Murshe divorced mother (value-add case): mutav, D1 12,804; credit 11,640 + extra 1,164 =
    # 12,804; D2 4,392; refund 10,143. Narrow reading: D2 5,556, refund 10,096.
    m1 = {"tax_year": 2025, "sex": "female", "vat_status": "murshe", "family_status": "single_parent_separated",
          "children": [{"birth_year": 2012}], "business_turnover": 400000, "business_income": 265000,
          "pension_self_deposits": 30000, "keren_hishtalmut_deposits": 11925, "btl_paid_on_business": 33000,
          "donations": 2400, "advances_paid": 24000}
    res = compute(m1)
    pen = res["people"][0]["pension"]
    assert r(pen["deduction"]) == 17196 and r(pen["credit_base"] + pen["extra_credit_base"]) == 12804, pen
    assert r(-res["balance"]) == 10143 and r(res["paid_total"] - res["extra_narrow_total"]) == 10096, res["balance"]
    # Age 50 or over on 1.1 (regulation 2), non-mutav, income 100,000, deposits 20,000:
    # deduction cap 10.5% = 10,500, plus the deposits above 10.5% + 5% (4,500, within 6%) = 15,000;
    # under 50: 7,000 + the deposits above 12% (within 4%) = 11,000.
    fr50 = pension_frame(20000, 0, 20000, 100000, 100000, 0, 100000, 0, p, age50=True)
    assert r(fr50["d2cap"]) == 15000, fr50
    assert r(pension_frame(20000, 0, 20000, 100000, 100000, 0, 100000, 0, p)["d2cap"]) == 11000
    # Ceilings: 10.5% part at most 11,508, total at most 18,084.
    assert r(pension_frame(40000, 0, 40000, 164400, 164400, 0, 164400, 0, p, age50=True, force_nonmutav=True)["d2cap"]) == 18084
    assert r(pension_frame(17000, 0, 17000, 164400, 164400, 0, 164400, 0, p, age50=True)["d2cap"]) == 11508
    assert age50_at_start({"birth_date": "1975-01-01"}, 2025) and not age50_at_start({"birth_date": "1975-01-02"}, 2025)
    # A mutav aged 52 with income 100,000 and deposits 25,000 does better on the non-mutav route.
    b52 = {"tax_year": 2025, "sex": "male", "vat_status": "murshe", "business_turnover": 150000,
           "business_income": 100000, "pension_self_deposits": 25000, "birth_date": "1973-05-01",
           "disability_insurance_deduction": 1000}
    pen = compute(b52)["people"][0]["pension"]
    assert not pen["mutav"] and r(pen["deduction"]) > 11000, pen
    # Disabled child entered for the spouse with no income moves to the earning spouse.
    res = compute({"tax_year": 2025, "sex": "male", "disabled_children": 1, "spouse": {"sex": "female", "salary": 150000}})
    assert r(res["total"]) == 5598 and res["dc_moved"] == 1, res["total"]
    # Cross-spouse loss: priced for the accountant, never applied.
    res = compute({"tax_year": 2025, "sex": "male", "business_income": -40000, "business_turnover": 50000,
                   "spouse": {"sex": "female", "salary": 150000, "tax_withheld_106": 15000},
                   "rentals": [{"name": "F", "monthly_rent": 7000, "expenses_annual": 8000, "depreciation_annual": 12000}]})
    assert r(res["total"]) == 19806 and any(c.startswith("Spouse loss") and "lower by about" in c for c in res["checks"]), res["checks"]
    print("self-test passed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?")
    ap.add_argument("--json")
    ap.add_argument("--example", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    if a.example:
        print(json.dumps(EXAMPLE, indent=2))
        return
    if not a.input:
        ap.error("input JSON required (or --example / --self-test)")
    with (sys.stdin if a.input == "-" else open(a.input, encoding="utf-8")) as fh:
        inp = json.load(fh)
    if inp.get("spouse") is None:
        inp.pop("spouse", None)
    res = compute(inp)
    print(fmt(res))
    summary = {"year": res["year"], "total_tax": r(res["total"]), "balance": r(res["balance"]),
               "rental_option": res["opt"]["label"],
               "pension": [{"deduction": r(x["pension"]["deduction"]), "credit_base": r(x["pension"]["credit_base"])}
                           for x in res["people"]]}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)
    print("\n```json")
    print(json.dumps(summary, ensure_ascii=False))
    print("```")


if __name__ == "__main__":
    main()
