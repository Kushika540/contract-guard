import sqlite3
c = sqlite3.connect("file:data/contractguard.db?mode=ro", uri=True)
print("contracts:")
for r in c.execute("select id, filename, contract_type, risk_score, risk_level, analyzed_at from contracts"):
    print(r)
print("\nfinding statuses:", c.execute("select status, count(*) from findings group by status").fetchall())
