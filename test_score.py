from contractguard.scoring.risk import score_findings

def mk(sev, n=1, status="fail"):
    return [{"rule_id": f"X{i}", "title": "t", "severity": sev, "status": status} for i in range(n)]

for name, fs in [("1 high fail", mk("high")),
                 ("2 high fails", mk("high", 2)),
                 ("critical + high", mk("critical") + mk("high")),
                 ("10 low fails", mk("low", 10))]:
    r = score_findings(fs)
    print(name.ljust(18), r["score"], r["level"])