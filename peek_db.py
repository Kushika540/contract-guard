import sqlite3
c = sqlite3.connect("file:data/contractguard.db?mode=ro", uri=True)
for (t,) in c.execute("select name from sqlite_master where type='table'"):
    cols = [r[1] for r in c.execute(f"pragma table_info({t})")]
    n = c.execute(f"select count(*) from {t}").fetchone()[0]
    print(f"{t}: {n} rows | columns: {', '.join(cols)}")
