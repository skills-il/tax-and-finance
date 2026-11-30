#!/usr/bin/env python3
"""Rank Israeli household electricity-supplier plans against a real smart-meter export.

Input: the 15-minute consumption CSV from the IEC personal area (one row per interval).
Output: a Markdown report (and optional JSON) ranking every plan in the bundled, dated
plan table by estimated annual ILS saving, with the hours that drive the result, a monthly
breakdown, data-quality findings and caveats.

Standard library only. No network access.

Privacy: the export opens with header lines holding the customer name, address and
contract number. This script skips every line before the data header and never stores,
prints or echoes them. It also never prints the meter number.

Usage:
  python3 plan_picker.py METER.csv [--eligible hot,amisragas-gas] [--partner-year N]
  python3 plan_picker.py - [options]      (read the CSV from standard input, e.g. pasted rows)
                         [--fee PLAN_ID=ILS_PER_MONTH] [--vat 0.18] [--three-phase]
                         [--json OUT.json] [--top N]
  python3 plan_picker.py --self-test
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.path.dirname(HERE), "references")

SLOTS_PER_DAY = 96
# Python weekday(): Monday=0 ... Sunday=6. Israeli work week Sunday-Thursday.
SUN_THU = {6, 0, 1, 2, 3}

COL_DATE = "תאריך"
COL_TIME = "מועד תחילת הפעימה"
COL_USE = "צריכה"
COL_FEED = "הזרמה"
DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}$")


# ---------------------------------------------------------------- loading

BUNDLED = {"plans.json", "tariff.json", "holidays.json"}


def load_json(name, override=None):
    """Load a bundled reference table, or a user-supplied replacement file."""
    if override:
        with open(override, encoding="utf-8") as f:
            return json.load(f)
    if name not in BUNDLED:
        raise ValueError("unknown reference table: " + name)
    with open(REF + os.sep + name, encoding="utf-8") as f:
        return json.load(f)


def _num(s):
    s = (s or "").strip()
    if s == "":
        return None
    return float(s)


def parse_meter_csv(text):
    """Return (slots, info). slots maps (date, minute_of_day) -> kWh.

    Header lines before the data header are skipped and never retained.
    """
    rows = csv.reader(io.StringIO(text))
    header_idx = None
    cols = {}
    info = {
        "rows": 0, "duplicates": 0, "conflicting_duplicates": 0, "negative": 0, "empty_values": 0,
        "bad_rows": 0, "feed_in_kwh": 0.0, "non_consumption_rows": 0,
    }
    per_meter = defaultdict(dict)  # meter -> {(date, minute): kWh}
    for row in rows:
        cells = [c.strip() for c in row]
        if header_idx is None:
            # The data header is the row naming both the date and interval-start columns.
            if any(c == COL_DATE for c in cells) and any(COL_TIME in c for c in cells):
                header_idx = True
                for i, c in enumerate(cells):
                    if c == COL_DATE:
                        cols["date"] = i
                    elif COL_TIME in c:
                        cols["time"] = i
                    elif COL_USE in c and "kwh" not in cols:
                        cols["kwh"] = i
                    elif COL_FEED in c:
                        cols["feed"] = i
                    elif "סוג" in c and "type" not in cols:
                        cols["type"] = i
                    elif "מונה" in c and "meter" not in cols:
                        cols["meter"] = i
                continue
            # Pasted rows without the data header: accept the export's fixed column order.
            if (len(cells) >= 6 and DATE_RE.match(cells[2]) and TIME_RE.match(cells[3])):
                header_idx = True
                cols = {"meter": 0, "type": 1, "date": 2, "time": 3, "kwh": 4, "feed": 5}
                info["assumed_columns"] = True
            else:
                continue
        if len(cells) <= max(cols.values()) or cells[cols["date"]].count("/") != 2:
            if any(cells):
                info["bad_rows"] += 1
            continue
        try:
            d = dt.datetime.strptime(cells[cols["date"]], "%d/%m/%Y").date()
            hh, mm = cells[cols["time"]].split(":")
            minute = int(hh) * 60 + int(mm)
            kwh = _num(cells[cols["kwh"]])
            feed = _num(cells[cols["feed"]]) if "feed" in cols else 0.0
        except (ValueError, KeyError):
            info["bad_rows"] += 1
            continue
        info["rows"] += 1
        # Only consumption-meter rows count. A production (ייצור) meter's rows are generation.
        if "type" in cols and cells[cols["type"]] and cells[cols["type"]] != COL_USE:
            info["non_consumption_rows"] += 1
            continue
        meter = cells[cols["meter"]] if "meter" in cols else ""
        if kwh is None:
            info["empty_values"] += 1
            continue
        if kwh < 0:
            info["negative"] += 1
        info["feed_in_kwh"] += feed or 0.0
        key = (d, minute)
        store = per_meter[meter]
        if key in store:
            info["duplicates"] += 1  # same meter, same interval: keep the first
            if abs(store[key] - kwh) > 1e-9:
                info["conflicting_duplicates"] += 1
            continue
        store[key] = kwh
    if header_idx is None:
        raise ValueError("No data header found (expected a row with 'תאריך' and 'מועד תחילת הפעימה'). "
                         "Is this the 15-minute export from the IEC personal area?")
    slots = defaultdict(float)
    for store in per_meter.values():
        for key, kwh in store.items():
            slots[key] += kwh  # several consumption meters: summed per interval
    info["meter_count"] = len(per_meter)  # the count only; meter numbers are never kept
    return dict(slots), info


# ---------------------------------------------------------------- calendar

def last_sunday(year, month):
    d = dt.date(year, month + 1, 1) - dt.timedelta(days=1) if month < 12 else dt.date(year, 12, 31)
    while d.weekday() != 6:
        d -= dt.timedelta(days=1)
    return d


def dst_period(year):
    """Israeli summer time per the Time Determination Law: from the Friday before the last
    Sunday of March at 02:00 to the last Sunday of October at 02:00."""
    start = last_sunday(year, 3) - dt.timedelta(days=2)
    end = last_sunday(year, 10)
    return start, end


def in_dst(d, minute):
    s, e = dst_period(d.year)
    if s < d < e:
        return True
    if d == s:
        return minute >= 3 * 60
    if d == e:
        return minute < 2 * 60
    return False


def holiday_set(hol):
    days = {dt.date.fromisoformat(h["date"]) for h in hol.get("holidays", [])}
    days |= {dt.date.fromisoformat(h["date"]) for h in hol.get("eves", [])}
    return days


# ---------------------------------------------------------------- plan logic

def _hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def owning_day(plan, d, minute):
    """Return the calendar day a slot is attributed to under the plan's window, or None
    if the slot is outside the window's hours."""
    start, end = _hm(plan["window"][0]), _hm(plan["window"][1])
    if start < end:
        return d if start <= minute < end else None
    # overnight window: [start, 24:00) belongs to d, [00:00, end) belongs to d - 1
    if minute >= start:
        return d
    if minute < end:
        return d - dt.timedelta(days=1)
    return None


def slot_discounted(plan, d, minute, holidays):
    own = owning_day(plan, d, minute)
    if own is None:
        return False
    if plan["days"] == "sun-thu" and own.weekday() not in SUN_THU:
        return False
    if plan.get("excludes_holidays") and own in holidays:
        return False
    return True


def effective_pct(plan, partner_year):
    step = plan.get("step_up")
    if not step:
        return plan["discount_pct"]
    if partner_year <= 1:
        return step["year_1"]
    if partner_year == 2:
        return step["year_2"]
    return step["year_3"]


# ---------------------------------------------------------------- IEC voluntary TOU

def tou_day_type(d, tou_hol, tou_eve):
    if d in tou_hol or d.weekday() == 5:
        return "saturday"
    if d in tou_eve or d.weekday() == 4:
        return "friday"
    return "weekday"


def tou_season(tou, month):
    for name, months in tou["seasons"].items():
        if month in months:
            return name
    raise ValueError(month)


def simulate_tou(slots, tariff, hol, vat, three_phase=False):
    tou = tariff["voluntary_tou"]
    tou_hol = {dt.date.fromisoformat(h["date"]) for h in hol.get("tou_holidays", [])}
    tou_eve = {dt.date.fromisoformat(h["date"]) for h in hol.get("tou_eves", [])}
    flat = tariff["household_variable_agorot_per_kwh_before_vat"]
    tou_ag = 0.0
    flat_ag = 0.0
    peak_kwh = 0.0
    by_season = defaultdict(lambda: {"kwh": 0.0, "peak_kwh": 0.0, "tou_ag": 0.0, "flat_ag": 0.0})
    for (d, m), k in slots.items():
        season = tou_season(tou, d.month)
        ph = tou["peak_hours"][season]
        ws, we = _hm(ph["window"][0]), _hm(ph["window"][1])
        peak = ws <= m < we and tou_day_type(d, tou_hol, tou_eve) in ph["day_types"]
        rate = tou["rates_agorot_per_kwh_before_vat"][season]["peak" if peak else "off_peak"]
        tou_ag += k * rate
        flat_ag += k * flat
        b = by_season[season]
        b["kwh"] += k
        b["tou_ag"] += k * rate
        b["flat_ag"] += k * flat
        if peak:
            peak_kwh += k
            b["peak_kwh"] += k
    fx = tariff["fixed_charges_before_vat"]
    uni = fx["uniform_three_phase_under_3x100A_ils_per_month" if three_phase else "uniform_single_phase_ils_per_month"]
    t = fx["tou_low_voltage_under_3x100A_ils_per_month"]
    fixed_delta_month = (t["distribution"] + t["supply"]) - (uni["distribution"] + uni["supply"])
    energy_saving_period = (flat_ag - tou_ag) / 100.0 * (1 + vat)
    fixed_delta_annual = fixed_delta_month * 12 * (1 + vat)
    total = sum(slots.values()) or 1
    return {
        "peak_kwh": round(peak_kwh, 1), "peak_share": round(peak_kwh / total, 4),
        "energy_saving_period_ils": round(energy_saving_period, 2),
        "extra_fixed_charges_annual_ils": round(fixed_delta_annual, 0),
        "by_season": {k: {"kwh": round(v["kwh"], 1), "peak_share": round(v["peak_kwh"] / v["kwh"], 4) if v["kwh"] else 0,
                          "energy_saving_ils": round((v["flat_ag"] - v["tou_ag"]) / 100.0 * (1 + vat), 2)}
                      for k, v in by_season.items()},
        "seasons_present": sorted(by_season),
        "minimum_period_years": tou["minimum_period_years"],
        "return_meter_fee_ils": tou["return_meter_fee_ils_incl_vat"],
        "phase": "three-phase" if three_phase else "single-phase",
    }


# ---------------------------------------------------------------- analysis

def analyse(slots, info, plans_doc, tariff, hol, eligible=(), partner_year=1, vat=None,
            fees=None, three_phase=False):
    holidays = holiday_set(hol)
    vat = tariff["vat_rate"] if vat is None else vat
    price = tariff["household_variable_agorot_per_kwh_before_vat"] * (1 + vat) / 100.0
    fees = fees or {}
    days = sorted({d for d, _ in slots})
    per_day = defaultdict(int)
    for d, _ in slots:
        per_day[d] += 1
    total = sum(slots.values())
    coverage_days = len(slots) / SLOTS_PER_DAY
    factor = 365.0 / coverage_days if coverage_days else 0.0

    all_dates = {days[0] + dt.timedelta(i) for i in range((days[-1] - days[0]).days + 1)}
    missing_dates = sorted(all_dates - set(days))
    partial = sorted((d, n) for d, n in per_day.items() if n != SLOTS_PER_DAY)
    years_uncovered = sorted({d.year for d in days} - set(hol.get("covers_years", [])))

    hourly = defaultdict(float)
    weekday = defaultdict(float)
    month = defaultdict(float)
    season = defaultdict(float)
    seasons = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
               6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}
    for (d, m), k in slots.items():
        hourly[m // 60] += k
        weekday[d.weekday()] += k
        month[d.strftime("%Y-%m")] += k
        season[seasons[d.month]] += k

    dst_notes = []
    for y in sorted({d.year for d in days}):
        s, e = dst_period(y)
        if s in per_day:
            gap = [slots.get((s, 120 + q * 15)) for q in range(4)]
            dst_notes.append({"date": s.isoformat(), "kind": "spring-forward",
                              "rows": per_day[s], "slots_02xx_kwh": gap})
        if e in per_day:
            one = sum(slots.get((e, 60 + q * 15), 0) for q in range(4))
            nbr = [sum(slots.get((e, h * 60 + q * 15), 0) for q in range(4)) for h in (0, 2)]
            ratio = one / (sum(nbr) / 2) if sum(nbr) else None
            dst_notes.append({"date": e.isoformat(), "kind": "fall-back", "rows": per_day[e],
                              "hour_01_kwh": round(one, 3), "neighbour_avg_kwh": round(sum(nbr) / 2, 3),
                              "ratio": round(ratio, 2) if ratio else None})

    blocked = set()
    if info.get("feed_in_kwh", 0) > 0:
        blocked.add("solar_meter")
    if info.get("meter_count", 1) > 1:
        blocked.add("multiple_meters")

    results = []
    for p in plans_doc["plans"]:
        pct = effective_pct(p, partner_year)
        elig = 0.0
        elig_std = 0.0
        by_hour = defaultdict(float)
        by_month = defaultdict(float)
        for (d, m), k in slots.items():
            if slot_discounted(p, d, m, holidays):
                elig += k
                by_hour[m // 60] += k
                by_month[d.strftime("%Y-%m")] += k
            # sensitivity: if the stamps were standard time, the wall clock would be one hour later in summer
            if in_dst(d, m):
                mm = m + 60
                dd = d + dt.timedelta(days=1) if mm >= 1440 else d
                mm %= 1440
            else:
                dd, mm = d, m
            if slot_discounted(p, dd, mm, holidays):
                elig_std += k
        saving = elig * price * pct / 100.0
        saving_std = elig_std * price * pct / 100.0
        reported = p.get("reported_fees", [])
        fee_month = fees.get(p["id"], 0.0)
        r = {
            "id": p["id"], "supplier_he": p["supplier_he"], "supplier_en": p["supplier_en"],
            "plan_he": p["plan_he"], "plan_en": p["plan_en"], "pct": pct,
            "window": "-".join(p["window"]), "days": p["days"],
            "eligible_kwh": round(elig, 1), "eligible_share": round(elig / total, 4) if total else 0,
            "saving_period_ils": round(saving, 2),
            "saving_annual_exact": saving * factor - fee_month * 12,
            "saving_annual_ils": round(saving * factor - fee_month * 12, 0),
            "fee_deducted_ils_per_year": round(fee_month * 12, 2),
            "effective_pct_of_energy": round(100 * elig / total * pct / 100, 2) if total else 0,
            "saving_annual_if_standard_time_ils": round(saving_std * factor - fee_month * 12, 0),
            "saving_std_exact": saving_std * factor - fee_month * 12,
            "conditional": p.get("conditional"), "verify": bool(p.get("verify")),
            "smart_meter_required": p.get("smart_meter_required"),
            "excludes_holidays": bool(p.get("excludes_holidays")),
            "blocked_by": sorted(blocked & set(p.get("excludes", []))),
            "reported_fees": reported,
            "note": p.get("note", ""), "source_url": p["source_url"], "fetched_at": p["fetched_at"],
            "by_hour_kwh": {h: round(v, 1) for h, v in sorted(by_hour.items())},
            "by_month_saving_ils": {mo: round(v * price * pct / 100, 2) for mo, v in sorted(by_month.items())},
        }
        if reported and not fee_month:
            f = sum(x["ils_per_month_incl_vat"] for x in reported) * 12
            r["saving_annual_if_reported_fees_apply_ils"] = round(saving * factor - f, 0)
        if p.get("step_up"):
            st = p["step_up"]
            avg3 = (st["year_1"] + st["year_2"] + st["year_3"]) / 3.0
            r["saving_annual_3yr_avg_ils"] = round(elig * price * avg3 / 100.0 * factor - fee_month * 12, 0)
        results.append(r)

    def open_to_user(r):
        return (not r["conditional"] or r["conditional"] in eligible) and not r["blocked_by"]
    ranked = [r for r in results if open_to_user(r)]
    held = [r for r in results if not open_to_user(r)]
    order = lambda r: (-round(r["saving_annual_exact"], 6), r["id"])
    ranked.sort(key=order)
    held.sort(key=order)
    top_std = min(ranked, key=lambda r: (-round(r["saving_std_exact"], 6), r["id"]))["id"] if ranked else None

    as_of = dt.date.fromisoformat(tariff["as_of"])
    next_update = dt.date(as_of.year + 1, 1, 1)
    return {
        "tariff": {"agorot_before_vat": tariff["household_variable_agorot_per_kwh_before_vat"],
                   "vat_rate": vat, "ils_per_kwh_incl_vat": round(price, 6),
                   "effective_from": tariff["effective_from"], "as_of": tariff["as_of"],
                   "possibly_stale": dt.date.today() >= next_update},
        "plans_as_of": plans_doc["as_of"],
        "data": {
            "first_date": days[0].isoformat(), "last_date": days[-1].isoformat(),
            "rows": info["rows"], "slots": len(slots), "coverage_days": round(coverage_days, 2),
            "total_kwh": round(total, 1), "annualised_kwh": round(total * factor, 0),
            "annual_factor": round(factor, 4),
            "energy_cost_period_ils": round(total * price, 2),
            "energy_cost_annual_ils": round(total * price * factor, 0),
            "missing_dates": [d.isoformat() for d in missing_dates],
            "partial_days": [{"date": d.isoformat(), "slots": n} for d, n in partial],
            "duplicates": info["duplicates"], "conflicting_duplicates": info.get("conflicting_duplicates", 0),
            "negative_values": info["negative"],
            "empty_values": info["empty_values"], "bad_rows": info["bad_rows"],
            "non_consumption_rows": info.get("non_consumption_rows", 0),
            "feed_in_kwh": round(info["feed_in_kwh"], 2), "meter_count": info["meter_count"],
            "assumed_columns": bool(info.get("assumed_columns")),
            "holiday_years_not_covered": years_uncovered,
        },
        "profile": {
            "hourly_kwh": {h: round(hourly[h], 1) for h in range(24)},
            "weekday_kwh": {k: round(weekday[k], 1) for k in range(7)},
            "monthly_kwh": {k: round(v, 1) for k, v in sorted(month.items())},
            "season_kwh": {k: round(v, 1) for k, v in season.items()},
        },
        "dst": dst_notes,
        "dst_top_plan_if_standard_time": top_std,
        "ranked": ranked, "held": held,
        "tou": simulate_tou(slots, tariff, hol, vat, three_phase) if "voluntary_tou" in tariff else None,
        "left_out": plans_doc.get("left_out", []),
    }


# ---------------------------------------------------------------- report

T = {
    "title": "Electricity supplier plan ranking (estimate on your past usage)",
    "days": {"sun-thu": "Sun-Thu", "all": "every day"},
}
BLOCK_REASON = {
    "solar_meter": "the file shows feed-in (solar), and this supplier's terms exclude a solar meter",
    "multiple_meters": "the file has several meters, and this supplier's terms exclude several meters under one contract",
}


def render(res, top=None):
    D = res["data"]
    short = D["coverage_days"] < 60
    out = ["# " + T["title"], ""]
    if D["coverage_days"] < 28:
        edge = [p["date"] for p in D["partial_days"] if p["date"] in (D["first_date"], D["last_date"])]
        out.append("> **Short sample: " + f"{D['coverage_days']:g} days of data"
                   + (f" ({', '.join(edge)} only partly covered)" if edge else "")
                   + ". An annual figure projected from a sample this short is a weak basis for choosing a plan. "
                   "A 12-month file from the IEC personal area is recommended.**")
        out.append("")
    tr = res["tariff"]
    out.append("## Summary for the user")
    if res["ranked"]:
        b = res["ranked"][0]
        per = "indicative, scaled from " + str(D["coverage_days"]) + " days" if short else "estimated"
        out.append(f"- Top-ranked: {b['supplier_en']} {b['plan_en']} ({b['plan_he']}), {b['pct']}%: "
                   f"{b['saving_period_ils']:.2f} ILS for this file's period, about {int(b['saving_annual_ils'])} ILS/year ({per}).")
        if len(res["ranked"]) > 1:
            r2 = res["ranked"][1]
            out.append(f"- Runner-up: {r2['supplier_en']} {r2['plan_en']} ({r2['plan_he']}), {r2['pct']}%: "
                       f"{r2['saving_period_ils']:.2f} ILS for the period, about {int(r2['saving_annual_ils'])} ILS/year.")
        wk = res["profile"]["weekday_kwh"]
        fs = 100 * (wk[4] + wk[5]) / (sum(wk.values()) or 1)
        for r in res["ranked"]:
            if r["days"] == "sun-thu" and r["window"] == "00:00-24:00":
                out.append(f"- {r['supplier_en']} {r['plan_en']} ({r['pct']}% 'all hours') covers Sunday-Thursday only; "
                           f"{fs:.1f}% of your use is on Friday and Saturday, so it is worth {r['effective_pct_of_energy']}% "
                           f"of your energy charge ({r['saving_period_ils']:.2f} ILS for the period).")
    for r in res["held"]:
        why = "needs another subscription" if r["conditional"] else "excluded by what the file shows"
        out.append(f"- Not ranked: {r['supplier_en']} {r['plan_en']} ({why}).")
    flags = []
    if D["duplicates"]:
        flags.append(f"{D['duplicates']} duplicated intervals counted once")
    if D["feed_in_kwh"] > 0:
        flags.append(f"feed-in of {D['feed_in_kwh']} kWh (a solar home: confirm with the supplier that a solar meter can join; generation stays with IEC)")
    if D["missing_dates"] or D["partial_days"]:
        flags.append(f"{len(D['missing_dates'])} missing and {len(D['partial_days'])} partial days")
    if D["meter_count"] > 1:
        flags.append(f"{D['meter_count']} consumption meters summed")
    if D["empty_values"]:
        flags.append(f"{D['empty_values']} empty readings treated as missing")
    if flags:
        out.append("- File findings to tell the user: " + "; ".join(flags) + ".")
    out.append("- This is an estimate on past usage at the current regulated rate, not a guaranteed saving"
               + (f"; with only {D['coverage_days']} days of data it is indicative, so ask for a 12-month export." if short else "."))
    out.append("")
    out.append("## Basis")
    out.append(f"- Regulated household rate: {tr['agorot_before_vat']} ag/kWh before VAT, "
               f"VAT {round(tr['vat_rate'] * 100, 2):g}% = {tr['ils_per_kwh_incl_vat']:.4f} ILS/kWh "
               f"(in force from {tr['effective_from']}; table as of {tr['as_of']}).")
    if tr["possibly_stale"]:
        out.append(f"- WARNING: a 1 January has passed since this table ({tr['as_of']}), so the regulated rate may be out of date. Check it.")
    out.append(f"- Plan table as of {res['plans_as_of']}. Discounts apply to the kWh charge only; "
               "fixed charges (capacity, distribution, supply) do not change with any supplier.")
    out.append("- This is an estimate on past usage. It is not a promise of future savings.")
    out.append("")
    out.append("## Your data")
    out.append(f"- Period {D['first_date']} to {D['last_date']}, {D['coverage_days']} days of 15-minute data, "
               f"{D['total_kwh']} kWh.")
    out.append(f"- Energy charge at the regulated rate for the period: {D['energy_cost_period_ils']:.2f} ILS incl. VAT.")
    if short:
        out.append(f"- Only {D['coverage_days']} days: the per-year column is the period scaled by {D['annual_factor']:.1f} "
                   "and is indicative only. Ask for a 12-month export before deciding.")
    else:
        out.append(f"- About {int(D['annualised_kwh'])} kWh and {int(D['energy_cost_annual_ils'])} ILS of energy charge a year.")
    out.append("")
    out.append("## Ranking by estimated saving")
    yr = "ILS / year (indicative)" if short else "ILS / year"
    out.append(f"| # | Supplier | Plan | Discount | Window | Days | kWh in window | Share | Effective % | ILS this period | {yr} |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|")
    rows = res["ranked"][:top] if top else res["ranked"]
    for i, r in enumerate(rows, 1):
        name = f"{r['plan_en']} ({r['plan_he']})"
        flag = " *" if (r["verify"] or r.get("saving_annual_3yr_avg_ils") or r["excludes_holidays"]
                        or r["reported_fees"] or r["note"]) else ""
        out.append(f"| {i} | {r['supplier_en']} | {name}{flag} | {r['pct']}% | {r['window']} | {T['days'][r['days']]} | "
                   f"{r['eligible_kwh']:.1f} | {100 * r['eligible_share']:.1f}% | {r['effective_pct_of_energy']}% | "
                   f"{r['saving_period_ils']:.2f} | {int(r['saving_annual_ils'])} |")
    for r in rows:
        bits = []
        if r["note"]:
            bits.append(r["note"])
        if r["excludes_holidays"]:
            bits.append("Excludes holiday eves and holidays (bundled list of the main festivals and their eves; the supplier's agreement governs).")
        if r.get("saving_annual_3yr_avg_ils") is not None:
            bits.append(f"3-year average saving: {int(r['saving_annual_3yr_avg_ils'])} ILS/year.")
        for f in r["reported_fees"]:
            bits.append(f"Reported fee (TheMarker, not on the supplier's page): {f['ils_per_month_incl_vat']:.2f} ILS/month, {f['what']}.")
        if r.get("saving_annual_if_reported_fees_apply_ils") is not None:
            bits.append(f"If that fee applies: {int(r['saving_annual_if_reported_fees_apply_ils'])} ILS/year.")
        if r["fee_deducted_ils_per_year"]:
            bits.append(f"A confirmed fee of {r['fee_deducted_ils_per_year']:.2f} ILS/year is already deducted.")
        if bits:
            out.append(f"- * {r['supplier_en']} {r['plan_en']}: " + " ".join(bits))
    out.append("")
    if res["ranked"]:
        best = res["ranked"][0]
        out.append("## What drives the result")
        out.append(f"- Top-ranked plan: {best['supplier_en']} {best['plan_en']}: {100 * best['eligible_share']:.1f}% of your kWh "
                   f"falls in its window, so {best['pct']}% on those hours equals {best['effective_pct_of_energy']}% "
                   "of your whole energy charge.")
        hrs = sorted(best["by_hour_kwh"].items(), key=lambda kv: -kv[1])[:4]
        if hrs and best["window"] != "00:00-24:00":
            out.append("- Hours contributing most to that plan's discount: "
                       + ", ".join(f"{int(h):02d}:00 ({v:.1f} kWh)" for h, v in hrs) + ".")
        hp = res["profile"]["hourly_kwh"]
        peak = sorted(hp.items(), key=lambda kv: -kv[1])[:3]
        out.append("- Your heaviest hours overall: " + ", ".join(f"{int(h):02d}:00" for h, _ in peak) + ".")
        wk = res["profile"]["weekday_kwh"]
        tot = sum(wk.values()) or 1
        out.append("- Friday + Saturday share of use: "
                   f"{100 * (wk[4] + wk[5]) / tot:.1f}% (no discount on Sun-Thu plans).")
        ss = res["profile"]["season_kwh"]
        out.append("- Season split (kWh): " + ", ".join(f"{k} {v:.0f}" for k, v in ss.items()) + ".")
        if len(res["ranked"]) > 1:
            second = res["ranked"][1]
            gap = best["saving_annual_exact"] - second["saving_annual_exact"]
            out.append(f"- Runner-up: {second['supplier_en']} {second['plan_en']}, {gap:.0f} ILS/year behind.")
            if best["saving_annual_exact"] > 0 and gap <= 0.05 * best["saving_annual_exact"]:
                out.append("- The top two are within 5% of each other: treat them as a tie and decide on fees, "
                           "contract terms and whether you can keep your use inside a time window.")
        out.append("")
        out.append("## Monthly breakdown (top 3 plans, ILS)")
        top3 = res["ranked"][:3]
        out.append("| Month | kWh | " + " | ".join(f"{r['supplier_en']} {r['plan_en']}" for r in top3) + " |")
        out.append("|---|---|" + "---|" * len(top3))
        for mo, k in res["profile"]["monthly_kwh"].items():
            out.append(f"| {mo} | {k:.0f} | " + " | ".join(f"{r['by_month_saving_ils'].get(mo, 0):.2f}" for r in top3) + " |")
        out.append("")
    t = res.get("tou")
    if t:
        out.append("## IEC voluntary time-of-use tariff (an IEC alternative, not a supplier plan)")
        out.append(f"- Peak-hour share of your use: {100 * t['peak_share']:.1f}% ({t['peak_kwh']} kWh).")
        out.append(f"- Energy charge vs the uniform rate: {t['energy_saving_period_ils']:+.2f} ILS this period "
                   "(positive means TOU is cheaper on energy).")
        out.append("- By season: " + ", ".join(f"{k} peak share {100 * v['peak_share']:.1f}%, energy {v['energy_saving_ils']:+.2f} ILS"
                                         for k, v in t["by_season"].items()) + ".")
        out.append(f"- Higher fixed charges on TOU ({t['phase']}, distribution and supply): about "
                   f"{int(t['extra_fixed_charges_annual_ils'])} ILS/year.")
        out.append("- No annual TOU verdict is computed. TOU pays only if a full year's energy saving exceeds the higher fixed "
                   "charges plus what the best supplier plan would save. Summer weekday evenings (17:00-23:00) are priced far "
                   "above the uniform rate, so judge it on a 12-month export that includes a summer.")
        out.append(f"- Terms: minimum {t['minimum_period_years']} year with IEC; returning to the uniform tariff costs "
                   f"{t['return_meter_fee_ils']} ILS for the meter swap. TOU is billed by IEC: HOT's plans exclude a TOU meter, "
                   "and Bezeq asks TOU customers to request a separate offer, so it is generally an alternative to the plans above.")
        out.append("")
    if res["held"]:
        out.append("## Plans not ranked for you")
        for r in res["held"]:
            why = []
            if r["conditional"]:
                why.append(f"needs another subscription ({r['note']} Re-run with --eligible {r['conditional']} if this applies)")
            for b in r["blocked_by"]:
                why.append(BLOCK_REASON[b])
            out.append(f"- {r['supplier_en']} {r['plan_en']} ({r['plan_he']}), {r['pct']}%: would be about "
                       f"{int(r['saving_annual_ils'])} ILS/year; not ranked because " + "; ".join(why) + ".")
        out.append("")
    if res["left_out"]:
        out.append("## Plans not simulated")
        for x in res["left_out"]:
            out.append(f"- {x['supplier']}: {x['plan']}. {x['reason']}")
        out.append("")
    out.append("## Data checks")
    q = []
    if D["missing_dates"]:
        q.append(f"{len(D['missing_dates'])} missing day(s): {', '.join(D['missing_dates'][:10])}")
    if D["partial_days"]:
        q.append(f"{len(D['partial_days'])} partial day(s): " +
                 ", ".join(f"{p['date']} ({p['slots']}/96)" for p in D["partial_days"][:10]))
    if D["duplicates"]:
        q.append(f"{D['duplicates']} duplicate interval(s) for the same meter, kept once"
                 + (f" ({D['conflicting_duplicates']} with a different value; the first was kept)" if D["conflicting_duplicates"] else ""))
    for k, label in (("negative_values", "negative values"), ("bad_rows", "unreadable rows")):
        if D[k]:
            q.append(f"{D[k]} {label}")
    if D["empty_values"]:
        q.append(f"{D['empty_values']} empty values: treated as missing readings (not zero), so the period is scaled from the readings that exist")
    if D["non_consumption_rows"]:
        q.append(f"{D['non_consumption_rows']} rows from a non-consumption meter (for example a production meter) were left out")
    if D["assumed_columns"]:
        q.append("No data header row was found, so the export's standard column order was assumed "
                 "(meter, type, date, interval start, consumption, feed-in)")
    if D["meter_count"] > 1:
        q.append(f"{D['meter_count']} consumption meters: their intervals were summed. If they are separate contracts, "
                 "each one switches separately; run the file for each meter instead")
    if D["feed_in_kwh"] > 0:
        q.append(f"Feed-in (הזרמה) of {D['feed_in_kwh']} kWh found: this looks like a solar or net-metering home. "
                 "Ranking uses the consumption column only; ask each supplier whether a solar meter can join.")
    if D["holiday_years_not_covered"]:
        q.append("Holiday dates are bundled for 2025-2027 only; for " + ", ".join(map(str, D["holiday_years_not_covered"]))
                 + " no holiday exclusions were applied")
    out.extend("- " + x for x in (q or ["No gaps, duplicates or negative values found."]))
    out.append("")
    out.append("## Clock and daylight saving")
    for n in res["dst"]:
        if n["kind"] == "spring-forward":
            out.append(f"- {n['date']} (clocks forward): {n['rows']} rows; 02:00-02:45 values {n['slots_02xx_kwh']}. "
                       "Zeros mean the non-existent hour was filled, so stamps are local wall-clock time.")
        else:
            out.append(f"- {n['date']} (clocks back): {n['rows']} rows; 01:00 hour {n['hour_01_kwh']} kWh vs "
                       f"{n['neighbour_avg_kwh']} kWh in the neighbouring hours (ratio {n['ratio']}). A ratio near 2 "
                       "means the repeated hour was summed into one set of 01:xx stamps.")
    if res["ranked"]:
        best = res["ranked"][0]
        d = int(best["saving_annual_if_standard_time_ils"] - best["saving_annual_ils"])
        same = res["dst_top_plan_if_standard_time"] == best["id"]
        worst = max(res["ranked"], key=lambda r: (abs(r["saving_annual_if_standard_time_ils"] - r["saving_annual_ils"]), r["id"]))
        wd = int(worst["saving_annual_if_standard_time_ils"] - worst["saving_annual_ils"])
        out.append(f"- Sensitivity: if the stamps were standard time instead, the top plan's estimate would change by "
                   f"{d} ILS/year (largest change on any plan: {wd} ILS/year, {worst['supplier_en']} {worst['plan_en']}) "
                   f"and the top plan would {'stay the same' if same else 'CHANGE to ' + str(res['dst_top_plan_if_standard_time'])}.")
    out.append("")
    out.append("## Caveats")
    out.append("- Plans change often. Re-check each supplier's current terms before choosing; some suppliers reserve the right "
               "to change or stop a discount (Partner and HOT say so).")
    out.append("- Supplier fees (monthly operation fee, standing-order fee, plan-change fee) are not deducted unless confirmed; ask for them in writing.")
    out.append("- A household entitled to the statutory reduced rate keeps it after switching (HOT's terms say it is given in addition to the plan discount); this estimate does not model it.")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- self test

def _synthetic_csv():
    """Two full weeks starting Sunday 2026-01-04, constant 1 kWh per interval at 23:00-07:00
    on every day and 0.5 kWh at other times. No personal header fields."""
    lines = ['"קוד ומספר מונה","סוג מונה","תאריך","מועד תחילת הפעימה","צריכה/ייצור בקוט""ש","הזרמה בקוט""ש"']
    start = dt.date(2026, 1, 4)
    for i in range(14):
        d = start + dt.timedelta(days=i)
        for q in range(96):
            m = q * 15
            k = 1.0 if (m >= 23 * 60 or m < 7 * 60) else 0.5
            lines.append(f'"000-0","צריכה","{d:%d/%m/%Y}","{m // 60:02d}:{m % 60:02d}",{k},0')
    return "\n".join(lines) + "\n"


def self_test():
    slots, info = parse_meter_csv(_synthetic_csv())
    assert info["rows"] == 14 * 96 and info["duplicates"] == 0, info
    plans = load_json("plans.json")
    res = analyse(slots, info, plans, load_json("tariff.json"), {"holidays": [], "eves": []})
    by = {r["id"]: r for r in res["ranked"]}
    # night = 32 slots x 1.0 = 32 kWh/day; day total = 32 + 64 x 0.5 = 64 kWh/day; 14 days = 896 kWh
    assert res["data"]["total_kwh"] == 896.0
    # every-day night: Saturday 3 Jan's tail (28 slots) + 13 full nights + Saturday 17 Jan's 23:00 hour (4 slots)
    assert by["cellcom-night"]["eligible_kwh"] == 448.0, by["cellcom-night"]["eligible_kwh"]
    # Sun-Thu nights: 10 nights owned by Sunday-Thursday, 32 slots each. Sunday 4 Jan 00:00-07:00 belongs to Saturday.
    assert by["partner-night"]["eligible_kwh"] == 10 * 32.0, by["partner-night"]["eligible_kwh"]
    # Cellcom 7.5% all hours but Sun-Thu only: 10 weekdays x 64 kWh
    assert by["cellcom-flat"]["eligible_kwh"] == 640.0
    # holiday exclusion removes the night owned by a listed date
    res2 = analyse(slots, info, plans, load_json("tariff.json"),
                   {"holidays": [{"date": "2026-01-05"}], "eves": []})
    by2 = {r["id"]: r for r in res2["ranked"]}
    assert by2["bezeq-night"]["eligible_kwh"] == 9 * 32.0
    assert by2["bezeq-day"]["eligible_kwh"] == 9 * 40 * 0.5
    # pasted rows without any header lines parse with the export's column order
    body = "\n".join(_synthetic_csv().splitlines()[1:]) + "\n"
    s3, i3 = parse_meter_csv(body)
    assert len(s3) == 14 * 96 and i3.get("assumed_columns"), i3
    # ILS: 640 kWh x 0.5383 x 1.18 x 7.5% = 30.49 for the period
    assert abs(by["cellcom-flat"]["saving_period_ils"] - 30.49) < 0.01, by["cellcom-flat"]["saving_period_ils"]
    # two meters: same-meter duplicates kept once, the second meter summed, production rows left out
    rows = _synthetic_csv().splitlines()
    extra = [r.replace('"000-0"', '"000-1"') for r in rows[1:97]]
    dup = rows[1:3]
    prod = [r.replace('"000-0","צריכה"', '"000-2","ייצור"') for r in rows[1:97]]
    s4, i4 = parse_meter_csv("\n".join(rows + extra + dup + prod) + "\n")
    assert i4["meter_count"] == 2 and i4["duplicates"] == 2 and i4["non_consumption_rows"] == 96, i4
    assert abs(sum(s4.values()) - (896.0 + 64.0)) < 1e-6, sum(s4.values())
    # HOT is not ranked when the file has several meters
    res4 = analyse(s4, i4, plans, load_json("tariff.json"), {"holidays": [], "eves": []})
    assert all(r["supplier_en"] != "HOT energy" for r in res4["ranked"])
    # TOU: January 2026 is winter; peak 17:00-22:00 every day = 20 slots x 0.5 kWh x 14 days = 140 kWh
    assert res["tou"]["peak_kwh"] == 140.0, res["tou"]["peak_kwh"]
    # privacy: the report never contains header field labels
    rep = render(res)
    for word in ("שם לקוח", "כתובת", "מספר חוזה"):
        assert word not in rep
    print("self-test OK")


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("csv", nargs="?", help="the meter CSV path, or - to read it from standard input")
    ap.add_argument("--stdin", action="store_true", help="read the CSV from standard input (same as -)")
    ap.add_argument("--eligible", default="", help="comma list: hot, amisragas-gas")
    ap.add_argument("--partner-year", type=int, default=1)
    ap.add_argument("--vat", type=float, help="VAT rate as a fraction, e.g. 0.18 (default from tariff.json); use the rate on your bill")
    ap.add_argument("--fee", action="append", default=[], help="PLAN_ID=ILS_PER_MONTH, a fee the supplier confirmed; deducted")
    ap.add_argument("--three-phase", action="store_true", help="the home has a three-phase connection under 3x100A")
    ap.add_argument("--plans")
    ap.add_argument("--tariff")
    ap.add_argument("--holidays")
    ap.add_argument("--json")
    ap.add_argument("--top", type=int)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.stdin:
        a.csv = "-"
    if not a.csv:
        ap.error("give the meter CSV path, or --self-test")
    if a.csv == "-":
        text = sys.stdin.buffer.read().decode("utf-8-sig")
    else:
        with open(a.csv, encoding="utf-8-sig", newline="") as f:
            text = f.read()
    slots, info = parse_meter_csv(text)
    if not slots:
        print("No interval rows found.", file=sys.stderr)
        return 2
    plans_doc = load_json("plans.json", a.plans)
    fees = {k: float(v) for k, v in (x.split("=", 1) for x in a.fee)}
    unknown = sorted(set(fees) - {p["id"] for p in plans_doc["plans"]})
    if unknown:
        print("Unknown plan id in --fee: " + ", ".join(unknown), file=sys.stderr)
        return 2
    res = analyse(slots, info, plans_doc, load_json("tariff.json", a.tariff),
                  load_json("holidays.json", a.holidays),
                  eligible=tuple(x.strip() for x in a.eligible.split(",") if x.strip()),
                  partner_year=a.partner_year, vat=a.vat,
                  fees=fees,
                  three_phase=a.three_phase)
    sys.stdout.write(render(res, a.top))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
