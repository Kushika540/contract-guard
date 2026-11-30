import calendar
import datetime as dt


def add_months(d, months):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def add_period(d, n, unit):
    if unit == "day":
        return d + dt.timedelta(days=n)
    if unit == "week":
        return d + dt.timedelta(days=7 * n)
    if unit == "month":
        return add_months(d, n)
    return add_months(d, 12 * n)          # year


def build_obligations(facts, eff):
    """facts: list from extract_facts; eff: effective date (datetime.date) or None."""
    obs = []
    term = next((f for f in facts if f["kind"] == "term_length"), None)
    notice = next((f for f in facts if f["kind"] == "renewal_notice"), None)
    auto = any(f["kind"] == "auto_renewal" for f in facts)
    if not (eff and term):
        return obs
    end = add_period(eff, term["n"], term["unit"])
    obs.append({"kind": "deadline", "due_date": end.isoformat(),
                "description": f"Contract term ends ({eff.isoformat()} + {term['text']}).",
                "source_text": term["evidence"], "clause_id": term["clause_id"]})
    if auto and notice:
        due = end - dt.timedelta(days=notice["value"])
        obs.append({"kind": "deadline", "due_date": due.isoformat(),
                    "description": f"Last day to give non-renewal notice ({notice['text']} before the term ends); "
                                   "otherwise the contract renews automatically.",
                    "source_text": notice["evidence"], "clause_id": notice["clause_id"]})
    return obs