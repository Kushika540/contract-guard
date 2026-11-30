"""Automatic accuracy checks for ContractGuard. Run from the project folder:  python evaluate.py

  1. Rules vs CUAD expert labels (held-out contracts)
  2. Delete-a-clause test: remove a rule's clause, the rule must stop passing
  3. Quote check: every piece of evidence must really be in the contract
  4. Scan round trip: turn text into a noisy image, OCR it, compare words and findings
"""
import io
import random
import re
import time
from collections import defaultdict

from contractguard.pipeline import Analyzer
from contractguard.parsing.segmenter import segment
from contractguard.classification.labeling import load_cuad, label_clauses

N_CUT = 12      # contracts for check 2 (every contract is re-analysed once per rule)
N_SCAN = 5      # contracts for check 4
EXAMPLES = defaultdict(list)    # (rule, kind) -> a few cases, saved to evaluate_examples.txt


def keep(rule, kind, text):
    if len(EXAMPLES[(rule, kind)]) < 4:
        EXAMPLES[(rule, kind)].append(norm(str(text or '(no evidence text)'))[:500])


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def truth_labels(c):
    """Labels the CUAD experts marked anywhere in this contract, and the first clause text for each."""
    clauses = segment(c["text"])
    labels, _ = label_clauses(clauses, c["spans"])
    first = {}
    for cl, ls in zip(clauses, labels):
        for l in ls:
            first.setdefault(l, cl["text"])
    return set(first), first


# ---------------------------------------------------------------- 1
def check_labels(test, results, rules):
    print("\n=== 1. Rules vs CUAD expert labels (%d held-out contracts) ===" % len(test))
    st = defaultdict(lambda: dict(n=0, agree=0, false_alarm=0, missed=0, warn=0))
    for c, r in zip(test, results):
        truth, marked = truth_labels(c)
        for f in r["findings"]:
            chk = rules[f["rule_id"]]["check"]
            lab = chk.get("label")
            if not lab:
                continue
            s = st[f["rule_id"]]
            s["n"] += 1
            if chk["type"] == "flag_clause":
                found = f["status"] != "pass"
            elif f["status"] == "warn":
                s["warn"] += 1
                continue
            else:
                found = f["status"] == "pass"
            real = lab in truth
            if found == real:
                s["agree"] += 1
            elif real:
                s["false_alarm"] += 1     # system says missing, experts marked it
                keep(f["rule_id"], "FALSE ALARM - the clause the experts marked", marked.get(lab, ""))
            else:
                s["missed"] += 1          # system says present, experts marked nothing
                keep(f["rule_id"], "SAID PRESENT, experts marked nothing", f.get("evidence"))
    if not st:
        print("No rule names a CUAD label, so there is nothing to compare.")
        return
    print(f"{'rule':9s}{'CUAD label':34s}{'n':>4s}{'agree':>7s}{'false alarm':>13s}{'missed':>8s}{'unsure':>8s}")
    tot = dict(n=0, agree=0, false_alarm=0, missed=0)
    for rid, s in sorted(st.items()):
        lab = rules[rid]["check"]["label"]
        decided = s["n"] - s["warn"]
        pct = f"{100 * s['agree'] / decided:.0f}%" if decided else "-"
        print(f"{rid:9s}{lab[:32]:34s}{s['n']:4d}{pct:>7s}{s['false_alarm']:13d}{s['missed']:8d}{s['warn']:8d}")
        for k in tot:
            tot[k] += s[k] if k != "n" else s["n"] - s["warn"]
    if tot["n"]:
        print(f"OVERALL agreement with the experts: {100 * tot['agree'] / tot['n']:.1f}% of {tot['n']} decisions")
    print("false alarm = we flagged a missing clause but experts marked it; "
          "missed = we said it is present but experts marked nothing (CUAD may also have gaps).")


# ---------------------------------------------------------------- 2
def cut_rule_sentences(text, rule):
    pats = []
    for cue in rule["check"].get("cues", []):
        pats += cue if isinstance(cue, list) else [cue]
    rx = re.compile("|".join(f"(?:{p})" for p in pats), re.I)
    parts = re.split(r"((?<=\.)\s+)", text)       # sentence, separator, sentence, ...
    out, removed = [], 0
    for i in range(0, len(parts), 2):
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if rx.search(parts[i]):
            removed += 1
        else:
            out.append(parts[i] + sep)
    return "".join(out), removed

def cut_marked_clause(text, clause):
    """Remove the clause the experts marked (matched even if spacing differs)."""
    rx = r"\s+".join(re.escape(w) for w in clause.split())
    return re.sub(rx, " ", text, count=1)
def check_cut(an, test, results, rules):
    print("\n=== 2. Delete-a-clause test (%d contracts) ===" % N_CUT)
    st = defaultdict(lambda: dict(tried=0, still_pass=0))
    for k, (c, r) in enumerate(list(zip(test, results))[:N_CUT]):
        print(f"  contract {k + 1}/{N_CUT}", end="\r")
        _, marked = truth_labels(c)
        for f in r["findings"]:
            rule = rules[f["rule_id"]]
            if rule["check"]["type"] != "require_clause" or f["status"] != "pass":
                continue
            if not rule["check"].get("cues") or rule["check"].get("min_matches"):
                continue
            text = c["text"]
            clause = marked.get(rule["check"].get("label"))
            if clause:
                text = cut_marked_clause(text, clause)
            cut, removed = cut_rule_sentences(text, rule)
            if text != c["text"]:
                removed += 1
            if not removed:
                continue
            new = an.analyze_text(cut, "cut")
            nf = next((x for x in new["findings"] if x["rule_id"] == f["rule_id"]), None)
            if nf is None:
                continue
            st[f["rule_id"]]["tried"] += 1
            if nf["status"] == "pass":
                st[f["rule_id"]]["still_pass"] += 1
                keep(f["rule_id"], "STILL PASSES after its clause was deleted", nf.get("evidence"))
    print(" " * 40)
    print(f"{'rule':9s}{'tried':>7s}{'still passes':>14s}")
    t = p = 0
    for rid, s in sorted(st.items()):
        print(f"{rid:9s}{s['tried']:7d}{s['still_pass']:14d}")
        t += s["tried"]; p += s["still_pass"]
    if t:
        print(f"After the clause was removed, the rule correctly stopped passing in {100 * (t - p) / t:.0f}% of {t} cases.")
    print("'still passes' = the system claims the clause exists although we deleted it (a real error).")


# ---------------------------------------------------------------- 3
def quote_ok(ev, text_n):
    e = norm(ev.replace("⟦", "").replace("⟧", ""))
    e = re.sub(r"^\.\.\.\s*|\s*\.\.\.$", "", e)
    return e in text_n


def check_quotes(test, results):
    print("\n=== 3. Quote check: is every piece of evidence really in the contract? ===")
    total = bad = 0
    shown = 0
    for c, r in zip(test, results):
        tn = norm(c["text"])
        items = [(f["rule_id"], f.get("evidence")) for f in r["findings"]]
        items += [("fact:" + f["kind"], f.get("evidence")) for f in r.get("facts", [])]
        for name, ev in items:
            if not ev or ev.startswith("Governing law named:"):
                continue
            total += 1
            if not quote_ok(ev, tn):
                bad += 1
                if shown < 5:
                    shown += 1
                    print(f"  not found verbatim [{name}]: {norm(ev)[:110]}")
    if total:
        print(f"{total - bad} of {total} evidence quotes appear word for word ({100 * (total - bad) / total:.1f}%).")


# ---------------------------------------------------------------- 4
def _font(size):
    from PIL import ImageFont
    for name in ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def render_noisy(text):
    """Draw text on a portrait page, then blur, tilt slightly and compress like a phone scan."""
    import textwrap
    from PIL import Image, ImageDraw, ImageFilter
    lines = textwrap.wrap(text, 80)[:50]
    img = Image.new("RGB", (1700, 2200), "white")
    d = ImageDraw.Draw(img)
    f = _font(26)
    for i, ln in enumerate(lines):
        d.text((90, 90 + i * 40), ln, fill=(20, 20, 20), font=f)
    img = img.filter(ImageFilter.GaussianBlur(0.8)).rotate(1.2, expand=True, fillcolor="white")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=55)
    return buf.getvalue(), " ".join(lines)


def wer(ref, hyp):
    r, h = re.findall(r"\w+", ref.lower()), re.findall(r"\w+", hyp.lower())
    prev = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        cur = [i] + [0] * len(h)
        for j in range(1, len(h) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r[i - 1] != h[j - 1]))
        prev = cur
    return prev[-1] / max(1, len(r))


def char_similarity(ref, hyp):
    from difflib import SequenceMatcher
    a, b = re.sub(r"\W+", "", ref.lower()), re.sub(r"\W+", "", hyp.lower())
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def check_scan(an, test):
    print("\n=== 4. Scan round trip (%d contracts) ===" % N_SCAN)
    from contractguard.parsing.loader import _ocr_text
    wers, sims, agree, total = [], [], 0, 0
    for k, c in enumerate(test[:N_SCAN]):
        print(f"  contract {k + 1}/{N_SCAN}", end="\r")
        jpg, drawn = render_noisy(norm(c["text"])[:4200])
        ocr = _ocr_text(jpg)
        wers.append(wer(drawn, ocr))
        sims.append(char_similarity(drawn, ocr))
        a = {f["rule_id"]: f["status"] for f in an.analyze_text(drawn, "clean")["findings"]}
        b = {f["rule_id"]: f["status"] for f in an.analyze_text(ocr, "ocr")["findings"]}
        for rid in a:
            total += 1
            agree += a[rid] == b.get(rid)
    print(" " * 40)
    if wers:
        print(f"OCR letters read correctly (spaces ignored): {100 * sum(sims) / len(sims):.1f}%")
        print(f"OCR word error rate: {100 * sum(wers) / len(wers):.1f}% (lower is better; counts words glued together as errors)")
        print(f"Rule results identical after scanning: {100 * agree / max(1, total):.1f}% of {total} checks")


def main():
    t0 = time.time()
    an = Analyzer()
    contracts = load_cuad()
    idx = list(range(len(contracts)))
    random.Random(42).shuffle(idx)                      # same split as train_baseline.py
    test = [contracts[i] for i in idx[: int(0.85 * len(idx))]]
    rules = {r["id"]: r for r in an.rules}
    print(f"Analysing {len(test)} held-out contracts ...")
    results = [an.analyze_text(c["text"], "cuad") for c in test]
    check_labels(test, results, rules)
    check_quotes(test, results)
    check_cut(an, test, results, rules)
    check_scan(an, test)
    with open("evaluate_examples.txt", "w", encoding="utf-8") as fh:
        for (rid, kind), items in sorted(EXAMPLES.items()):
            fh.write(f"\n## {rid} - {kind}\n")
            for it in items:
                fh.write(f"- {it}\n")
    print("Examples saved in evaluate_examples.txt")
    print(f"\nDone in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()