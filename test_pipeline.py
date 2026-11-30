from contractguard.classification.labeling import load_cuad
from contractguard.pipeline import Analyzer

a = Analyzer()
for c in load_cuad()[:3]:
    r = a.analyze_text(c["text"], c["title"])
    print(r["filename"][:60], "| types:", r["types"], "| clauses:", r["clauses"])
    print("   RISK:", r["risk"]["score"], r["risk"]["level"])
    print("   starts with:", repr(c["text"][:300]))
    for f in r["findings"]:
        print("  ", f["status"].upper().ljust(5), f["rule_id"], f["title"])