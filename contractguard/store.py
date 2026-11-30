import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

DB_PATH = Path("data/contractguard.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    contract_type TEXT,
    risk_score REAL,
    risk_level TEXT,
    analyzed_at TEXT,
    sha256 TEXT,
    text TEXT,
    analysis_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS findings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id INTEGER NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
    rule_id TEXT, title TEXT, severity TEXT, status TEXT, message TEXT
);
CREATE TABLE IF NOT EXISTS obligations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id INTEGER NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
    kind TEXT, description TEXT, due_date TEXT, source_text TEXT,
    status TEXT NOT NULL DEFAULT 'open'
);
CREATE TABLE IF NOT EXISTS risk_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id INTEGER NOT NULL REFERENCES contracts(id) ON DELETE CASCADE,
    analyzed_at TEXT, risk_score REAL, risk_level TEXT, reason TEXT
);
"""

STATUSES = ("open", "done", "dismissed")


def _band(days_left):
    if days_left < 0:
        return "overdue"
    if days_left <= 7:
        return "urgent"
    if days_left <= 30:
        return "soon"
    return "upcoming"


class Store:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ---------------------------------------------------------------- write
    def save(self, r, text, reason="analysis"):
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        ctype = ", ".join(r["types"])
        with self._conn() as c:
            row = c.execute("SELECT id FROM contracts WHERE sha256 = ? AND filename = ?",
                            (sha, r["filename"])).fetchone()
            if row:   # same contract again: update in place, keep obligation statuses
                cid = row["id"]
                kept = {(o["description"], o["due_date"]): o["status"] for o in c.execute(
                    "SELECT description, due_date, status FROM obligations WHERE contract_id = ?", (cid,))}
                c.execute("DELETE FROM findings WHERE contract_id = ?", (cid,))
                c.execute("DELETE FROM obligations WHERE contract_id = ?", (cid,))
                c.execute("UPDATE contracts SET contract_type=?, risk_score=?, risk_level=?, analyzed_at=?, "
                          "analysis_json=? WHERE id=?",
                          (ctype, r["risk"]["score"], r["risk"]["level"], now, json.dumps(r), cid))
                reason = "re-analysed"
            else:
                kept = {}
                cur = c.execute(
                    "INSERT INTO contracts (filename, contract_type, risk_score, risk_level, analyzed_at, "
                    "sha256, text, analysis_json) VALUES (?,?,?,?,?,?,?,?)",
                    (r["filename"], ctype, r["risk"]["score"], r["risk"]["level"], now, sha, text, json.dumps(r)))
                cid = cur.lastrowid
            for f in r["findings"]:
                c.execute("INSERT INTO findings (contract_id, rule_id, title, severity, status, message) "
                          "VALUES (?,?,?,?,?,?)",
                          (cid, f["rule_id"], f["title"], f["severity"], f["status"], f["message"]))
            for o in r["obligations"]:
                status = kept.get((o["description"], o["due_date"]), "open")
                c.execute("INSERT INTO obligations (contract_id, kind, description, due_date, source_text, status) "
                          "VALUES (?,?,?,?,?,?)",
                          (cid, o["kind"], o["description"], o["due_date"], o["source_text"], status))
            c.execute("INSERT INTO risk_history (contract_id, analyzed_at, risk_score, risk_level, reason) "
                      "VALUES (?,?,?,?,?)", (cid, now, r["risk"]["score"], r["risk"]["level"], reason))
        return cid

    def set_obligation_status(self, obligation_id, status):
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        with self._conn() as c:
            return c.execute("UPDATE obligations SET status = ? WHERE id = ?",
                             (status, obligation_id)).rowcount > 0

    def delete(self, cid):
        with self._conn() as c:
            return c.execute("DELETE FROM contracts WHERE id = ?", (cid,)).rowcount > 0

    # ---------------------------------------------------------------- read
    def get(self, cid):
        with self._conn() as c:
            row = c.execute("SELECT * FROM contracts WHERE id = ?", (cid,)).fetchone()
            if not row:
                return None
            data = json.loads(row["analysis_json"])
            data["id"] = cid
            data["obligations_db"] = [dict(o) for o in c.execute(
                "SELECT * FROM obligations WHERE contract_id = ? ORDER BY due_date", (cid,))]
            return data

    def list_contracts(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT c.id, c.filename, c.contract_type, c.risk_score, c.risk_level, c.analyzed_at, "
                "(SELECT COUNT(*) FROM findings f WHERE f.contract_id = c.id AND f.status = 'fail') AS fails, "
                "(SELECT COUNT(*) FROM findings f WHERE f.contract_id = c.id AND f.status = 'warn') AS warns "
                "FROM contracts c ORDER BY c.risk_score DESC, c.id").fetchall()
        return [dict(r) for r in rows]

    def history(self, cid):
        with self._conn() as c:
            return [dict(r) for r in c.execute(
                "SELECT analyzed_at, risk_score, risk_level, reason FROM risk_history "
                "WHERE contract_id = ? ORDER BY id", (cid,))]

    def upcoming_deadlines(self, within_days=90, today=None, include_done=False):
        today = today or date.today()
        q = ("SELECT o.id, o.contract_id, c.filename, o.description, o.due_date, o.status "
             "FROM obligations o JOIN contracts c ON c.id = o.contract_id WHERE o.due_date IS NOT NULL")
        if not include_done:
            q += " AND o.status = 'open'"
        out = []
        with self._conn() as c:
            for r in c.execute(q + " ORDER BY o.due_date"):
                left = (date.fromisoformat(r["due_date"]) - today).days
                if left <= within_days:
                    out.append({**dict(r), "days_left": left, "band": _band(left)})
        return out

    def portfolio_stats(self):
        with self._conn() as c:
            n = c.execute("SELECT COUNT(*) FROM contracts").fetchone()[0]
            avg = c.execute("SELECT AVG(risk_score) FROM contracts").fetchone()[0]
            top = [dict(r) for r in c.execute(
                "SELECT rule_id, title, severity, COUNT(*) AS contracts_affected FROM findings "
                "WHERE status IN ('fail','warn') GROUP BY rule_id ORDER BY contracts_affected DESC LIMIT 8")]
        return {"contracts": n, "avg_risk": round(avg or 0, 1), "top_issues": top}