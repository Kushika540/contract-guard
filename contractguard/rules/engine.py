import json
import re
from pathlib import Path

import yaml

from contractguard.extraction.facts import find_durations

PACK_DIR = Path(__file__).parent / "packs"
COMMERCIAL = {"services", "saas", "supply", "distribution", "license", "jv", "general",
              "hosting", "alliance", "sponsorship", "franchise", "agency", "maintenance", "development"}
MARK_L, MARK_R = "⟦", "⟧"      # the dashboard turns these into a highlight


def applies(rule, types):
    scope = set(rule.get("applies_to", ["all"]))
    if "all" in scope:
        return True
    have = set(types)
    if have & COMMERCIAL:
        have.add("commercial")
    return bool(scope & have)


def load_rules():
    rules = []
    for f in sorted(PACK_DIR.glob("*.yaml")):
        pack = yaml.safe_load(f.read_text(encoding="utf-8"))
        for r in pack["rules"]:
            r["pack"] = pack["name"]
            rules.append(r)
    return rules


def reliable_labels(path="data/model/metrics.json"):
    m = json.loads(Path(path).read_text(encoding="utf-8"))["labels"]
    return {lab for lab, v in m.items() if v["val_f1"] >= 0.65 and v["val_support"] >= 5}


# ---------- evidence helpers ----------
def _clip(text, n=300):
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n].rstrip() + " ..."


def _snippet(text, start, end, before=140, after=200):
    """An excerpt around the match, cut on word boundaries, with the match marked."""
    while start > 0 and text[start - 1].isalnum():      # grow the highlight to whole words
        start -= 1
    while end < len(text) and text[end].isalnum():
        end += 1
    lo, hi = max(0, start - before), min(len(text), end + after)
    if lo > 0:
        sp = text.find(" ", lo)
        if 0 <= sp < start:
            lo = sp + 1
    if hi < len(text):
        sp = text.rfind(" ", end, hi)
        if sp > end:
            hi = sp
    body = text[lo:start] + MARK_L + text[start:end] + MARK_R + text[end:hi]
    body = " ".join(body.split())
    return ("... " if lo > 0 else "") + body + (" ..." if hi < len(text) else "")


# ---------- cue matching ----------
def _cue_hit(cues, clauses):
    """First clause where some cue matches. A cue may be a list: all parts must match in the same clause.
    Returns (clause, match of the cue's first part)."""
    for c in clauses:
        for cue in cues:
            parts = cue if isinstance(cue, list) else [cue]
            ms = [re.search(p, c["text"], re.I) for p in parts]
            if all(ms):
                return c, ms[0]
    return None, None


def _cue_groups(cues, clauses):
    """How many cue entries match somewhere in the contract, plus evidence from the first one."""
    count, evidence = 0, None
    for cue in cues:
        parts = cue if isinstance(cue, list) else [cue]
        for c in clauses:
            ms = [re.search(p, c["text"], re.I) for p in parts]
            if all(ms):
                count += 1
                if evidence is None:
                    evidence = _snippet(c["text"], ms[0].start(), ms[0].end())
                break
    return count, evidence


def _fact_hit(kinds, facts):
    for f in facts:
        if f["kind"] in kinds:
            return f
    return None


# ---------- check types ----------
def _require(chk, ctx):
    need = int(chk.get("min_matches", 1))
    if need > 1:
        n, ev = _cue_groups(chk.get("cues", []), ctx.clauses)
        if n >= need:
            return "pass", ev
        return ("warn", ev) if n > 0 else ("fail", None)
    c, m = _cue_hit(chk.get("cues", []), ctx.clauses)
    if c:
        return "pass", _snippet(c["text"], m.start(), m.end())
    f = _fact_hit(chk.get("fact_kinds", []), ctx.facts)
    if f:
        return "pass", f["evidence"]
    label = chk.get("label")
    if label:
        confirm = re.compile(chk["label_confirm"], re.I) if chk.get("label_confirm") else None
        for c, preds in zip(ctx.clauses, ctx.preds):
            if (label in preds and len(c["text"]) >= 80 and (not confirm or confirm.search(c["text"]))
                    and re.search(r"\b(shall|may|will|must|agrees?|cannot|is|are)\b", c["text"], re.I)):
                return "pass", _clip(c["text"])
        if label not in ctx.reliable:
            return "warn", None          # model unreliable on this label: ask a human
    return "fail", None


def _flag(chk, ctx):
    c, m = _cue_hit(chk.get("cues", []), ctx.clauses)
    if c:
        return chk.get("status_if_found", "warn"), _snippet(c["text"], m.start(), m.end())
    f = _fact_hit(chk.get("fact_kinds", []), ctx.facts)
    if f:
        return chk.get("status_if_found", "warn"), f["evidence"]
    return "pass", None


def _pattern_absent(chk, ctx):
    excl = [re.compile(e, re.I) for e in chk.get("exclude", [])]
    for c in ctx.clauses:
        for cue in chk.get("cues", []):
            for m in re.finditer(cue, c["text"], re.I):
                window = c["text"][max(0, m.start() - 40): m.end() + 40]
                if any(e.search(window) for e in excl):
                    continue
                return chk.get("status_if_found", "warn"), _snippet(c["text"], m.start(), m.end(), 100, 140)
    return "pass", None


def _duration_limit(chk, ctx):
    """Find a duration near any cue phrase and compare the longest one with max_days."""
    limit = chk["max_days"]
    pats = [re.compile(p, re.I) for p in chk.get("cues", [])]
    worst = None
    for c in ctx.clauses:
        for rx in pats:
            for m in rx.finditer(c["text"]):
                lo = max(0, m.start() - 100)
                window = c["text"][lo: m.end() + 250]
                ds = find_durations(window)
                if not ds:
                    continue
                d = min(ds, key=lambda d: abs(d["start"] - (m.start() - lo)))
                if worst is None or d["days"] > worst[0]:
                    marked = window[:d["start"]] + MARK_L + window[d["start"]:d["end"]] + MARK_R + window[d["end"]:]
                    worst = (d["days"], " ".join(marked.split()))
    if worst and worst[0] > limit:
        return chk.get("status_if_exceeded", "warn"), worst[1]
    return "pass", None


def _custom(name, ctx):
    if name == "auto_renewal_notice":
        auto = next((f for f in ctx.facts if f["kind"] == "auto_renewal"), None)
        has_notice = any(f["kind"] == "renewal_notice" for f in ctx.facts)
        if auto and not has_notice:
            return "warn", auto["evidence"]
        return "pass", None
    if name == "conflicting_governing_law":
        laws = {f["value"].lower(): f["value"] for f in ctx.facts if f["kind"] == "governing_law"}
        if len(laws) > 1:
            return "warn", "Governing law named: " + ", ".join(laws.values())
        return "pass", None
    return "pass", None


def run_rules(rules, ctx):
    findings = []
    for r in rules:
        if not applies(r, ctx.types):
            continue
        t = r["check"]["type"]
        if t == "require_clause":
            status, ev = _require(r["check"], ctx)
        elif t == "flag_clause":
            status, ev = _flag(r["check"], ctx)
        elif t == "pattern_absent":
            status, ev = _pattern_absent(r["check"], ctx)
        elif t == "duration_limit":
            status, ev = _duration_limit(r["check"], ctx)
        elif t == "custom":
            status, ev = _custom(r["check"]["name"], ctx)
        else:
            continue                      # unknown check types are skipped
        findings.append({"rule_id": r["id"], "title": r["title"], "severity": r["severity"],
                         "status": status, "message": r["message"], "evidence": ev,
                         "remediation": r.get("remediation"), "pack": r["pack"]})
    return findings