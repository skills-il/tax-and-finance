#!/usr/bin/env python3
"""Works out the month a household is debt-free. Runs offline: no network, nothing is saved.

Usage:
  python scripts/debt_free.py --example
  python scripts/debt_free.py --input debts.json          (or --input - to read standard input)
  python scripts/debt_free.py --input debts.json --extra 1500 --strategy snowball

Input, amounts in shekels and rates in percent a year:
  {"start": "2027-01", "extra": 1000, "strategy": "avalanche", "monthly_income": 18000, "monthly_spending": 17200,
   "debts": [{"name": "Overdraft", "balance": 9000, "rate": 11, "payment": 0}],
   "boosts": [{"month": "2027-04", "amount": 3000}]}
monthly_spending includes the current debt payments. start defaults to this month.
"""
import argparse
import json
import re
import sys
from datetime import date

EXAMPLE = {
    "start": "2027-01", "extra": 1000, "strategy": "avalanche", "monthly_income": 18000, "monthly_spending": 16800,
    "debts": [
        {"name": "Overdraft", "balance": 9000, "rate": 11, "payment": 0},
        {"name": "Bank loan", "balance": 30000, "rate": 8, "payment": 1000},
        {"name": "Family loan", "balance": 6000, "rate": 0, "payment": 300},
    ],
    "boosts": [{"month": "2027-04", "amount": 3000}],
}


def cents(n):
    return int(n * 100 + 0.5) / 100 if n >= 0 else -int(-n * 100 + 0.5) / 100


def after(key, n):
    y, m = map(int, key.split("-"))
    i = y * 12 + m - 1 + n
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def run(debts, start, extra, strategy, boosts, focused, limit=600):
    left = [dict(d) for d in debts if d["balance"] > 0.005]
    extra, boosts = (extra, boosts) if focused else (0, [])
    budget = sum(d["payment"] for d in left) + extra
    last_boost = max((b["month"] for b in boosts), default="")
    interest, order = 0.0, []
    if not left:
        return {"debt_free": start, "months": 0, "total_interest": 0.0, "order": [], "never_clears": []}
    for i in range(limit):
        month = after(start, i)
        before = cents(sum(d["balance"] for d in left))
        for d in left:
            if d["balance"] > 0:
                add = cents(d["balance"] * d["rate"] / 100 / 12)
                d["balance"] = cents(d["balance"] + add)
                interest += add
        pool = budget + sum(b["amount"] for b in boosts if b["month"] == month or (i == 0 and b["month"] < month))
        for d in left:
            pay = min(d["payment"], d["balance"])
            d["balance"] = cents(d["balance"] - pay)
            pool -= pay
        if focused:
            by = (lambda d: (d["balance"], -d["rate"])) if strategy == "snowball" else (lambda d: (-d["rate"], d["balance"]))
            for d in sorted((d for d in left if d["balance"] > 0), key=by):
                if pool <= 0:
                    break
                pay = min(pool, d["balance"])
                d["balance"] = cents(d["balance"] - pay)
                pool -= pay
        for d in left:
            if d["balance"] <= 0 and not d.get("done"):
                d["done"] = True
                order.append({"name": d["name"], "month": month})
        if all(d["balance"] <= 0 for d in left):
            return {"debt_free": month, "months": i + 1, "total_interest": cents(interest), "order": order, "never_clears": []}
        if focused and cents(sum(d["balance"] for d in left)) >= before and month >= last_boost:
            break
    return {"debt_free": None, "months": None, "total_interest": None, "order": order,
            "never_clears": [d["name"] for d in left if d["balance"] > 0]}


def number(value, label, top=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value != value or value == float("inf"):
        raise ValueError(f"{label} must be a number, 0 or more")
    if top is not None and value > top:
        raise ValueError(f"{label} is over {top}. Is it a yearly percentage?")
    return value


def month_key(value, label):
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(value)):
        raise ValueError(f'{label} must look like "2027-04"')
    return value


def plan(data):
    start = month_key(data.get("start") or date.today().strftime("%Y-%m"), "start")
    strategy = data.get("strategy", "avalanche")
    if strategy not in ("avalanche", "snowball"):
        raise ValueError('strategy must be "avalanche" or "snowball"')
    extra = number(data.get("extra", 0), "extra")
    if not data.get("debts"):
        raise ValueError("add at least one debt")
    warnings, debts = [], []
    for i, d in enumerate(data["debts"], 1):
        name = str(d.get("name") or f"Debt {i}")
        if "balance" not in d or "payment" not in d:
            raise ValueError(f"{name}: balance and payment are needed (payment can be 0)")
        if d.get("rate") is None:
            warnings.append(f"{name}: no interest rate was given, so 0% was used and the date is too hopeful")
        debts.append({"name": name, "balance": number(d["balance"], f"{name}: balance"), "rate": number(d.get("rate") or 0, f"{name}: rate", 100), "payment": number(d["payment"], f"{name}: payment")})
        if 0 < debts[-1]["rate"] < 0.5:
            warnings.append(f"{name}: the rate is {debts[-1]['rate']}% a year. If you meant {debts[-1]['rate'] * 100:g}%, write {debts[-1]['rate'] * 100:g}")
    boosts = [{"month": month_key(b.get("month"), "boost month"), "amount": number(b.get("amount"), "boost amount")} for b in data.get("boosts", [])]
    surplus = None
    if data.get("monthly_income") is not None and data.get("monthly_spending") is not None:
        surplus = cents(number(data["monthly_income"], "monthly_income") - number(data["monthly_spending"], "monthly_spending"))
        if surplus < 0:
            warnings.append(f"The household loses {-surplus:g} a month, so new debt is being added. The date cannot be trusted until that stops")
        elif extra > surplus:
            warnings.append(f"The extra ({extra:g}) is more than a usual month leaves ({surplus:g})")
    go = lambda s, f=True: run(debts, start, extra, s, boosts, f)
    chosen, other, same = go(strategy), go("snowball" if strategy == "avalanche" else "avalanche"), go(strategy, False)
    both = chosen["months"] is not None and same["months"] is not None
    return {
        "total_owed": cents(sum(d["balance"] for d in debts)), "monthly_surplus": surplus, "strategy": strategy, "extra": extra,
        "plan": chosen,
        "other_strategy": {k: other[k] for k in ("debt_free", "months", "total_interest")},
        "changing_nothing": {k: same[k] for k in ("debt_free", "months", "total_interest", "never_clears")},
        "months_sooner": same["months"] - chosen["months"] if both else None,
        "interest_saved": cents(same["total_interest"] - chosen["total_interest"]) if both else None,
        "warnings": warnings,
    }


def main():
    p = argparse.ArgumentParser(description="Work out the month a household is debt-free.")
    p.add_argument("--input", help='JSON file, or "-" for standard input')
    p.add_argument("--example", action="store_true", help="run with invented numbers")
    p.add_argument("--extra", type=float, help="extra shekels a month, instead of the one in the file")
    p.add_argument("--strategy", choices=["avalanche", "snowball"])
    a = p.parse_args()
    if not a.example and not a.input:
        p.error("give --input or --example")
    try:
        if a.example:
            data = json.loads(json.dumps(EXAMPLE))
        elif a.input == "-":
            data = json.load(sys.stdin)
        else:
            with open(a.input, encoding="utf-8-sig") as f:
                data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("the input must be a JSON object with a debts list")
        if a.extra is not None:
            data["extra"] = a.extra
        if a.strategy:
            data["strategy"] = a.strategy
        result = plan(data)
    except (ValueError, OSError, AttributeError, TypeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
