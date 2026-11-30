WEIGHT = {"critical": 0.35, "high": 0.20, "medium": 0.10, "low": 0.04}
FACTOR = {"fail": 1.0, "warn": 0.4, "pass": 0.0}
LEVELS = [(65, "Critical"), (40, "High"), (20, "Moderate"), (0, "Low")]
ORDER = ["Low", "Moderate", "High", "Critical"]


def _level(score):
    for threshold, name in LEVELS:
        if score >= threshold:
            return name


def score_findings(findings):
    keep = 1.0
    drivers = []
    for f in findings:
        p = WEIGHT[f["severity"]] * FACTOR[f["status"]]
        if p > 0:
            keep *= 1 - p
            drivers.append({"rule_id": f["rule_id"], "title": f["title"], "severity": f["severity"],
                            "status": f["status"], "points": round(p * 100, 1)})
    score = 100 * (1 - keep)
    level = _level(score)

    # floors: a failed critical check is at least High; a failed high check at least Moderate
    floor = "Low"
    for f in findings:
        if f["status"] == "fail" and f["severity"] == "critical":
            floor = "High"
        elif f["status"] == "fail" and f["severity"] == "high" and floor == "Low":
            floor = "Moderate"
    if ORDER.index(floor) > ORDER.index(level):
        level = floor
        score = max(score, dict((n, t) for t, n in LEVELS)[floor])

    drivers.sort(key=lambda d: -d["points"])
    return {"score": round(score, 1), "level": level,
            "checks_total": len(findings),
            "checks_passed": sum(1 for f in findings if f["status"] == "pass"),
            "top_drivers": drivers[:5]}