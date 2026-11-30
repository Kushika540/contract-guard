import os
from contractguard.classification.labeling import load_cuad
from contractguard.pipeline import Analyzer
from contractguard.store import Store

if os.path.exists("data/test.db"):
    os.remove("data/test.db")

a, s = Analyzer(), Store("data/test.db")
cs = load_cuad()[:12]
ids = [s.save(a.analyze_text(c["text"], c["title"]), c["text"]) for c in cs]

rows = s.list_contracts()
print("contracts stored:", len(rows))
for r in rows[:3]:
    print("  ", r["id"], r["filename"][:35], r["risk_score"], r["risk_level"], "fails", r["fails"], "warns", r["warns"])

d = s.upcoming_deadlines(within_days=100000)
print("dated obligations:", len(d))
if d:
    o = d[0]
    print("first:", o["due_date"], o["band"], o["days_left"], o["filename"][:30])
    s.set_obligation_status(o["id"], "done")
    print("open deadlines after marking one done:", len(s.upcoming_deadlines(within_days=100000)))

again = s.save(a.analyze_text(cs[0]["text"], cs[0]["title"]), cs[0]["text"])
print("re-save gave same id:", again == ids[0], "| still", len(s.list_contracts()), "contracts")
print("history entries:", len(s.history(ids[0])), [h["reason"] for h in s.history(ids[0])])
print("stats:", s.portfolio_stats()["contracts"], "contracts, avg risk", s.portfolio_stats()["avg_risk"])