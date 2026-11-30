import re, sys, random, yaml
from contractguard.classification.labeling import load_cuad

rid = sys.argv[1]
d = yaml.safe_load(open(r"contractguard\rules\packs\general.yaml", encoding="utf-8"))
rule = next(r for r in (d["rules"] if isinstance(d, dict) else d) if r["id"] == rid)
cues = [x for c in rule["check"]["cues"] for x in (c if isinstance(c, list) else [c])]
texts = [c["text"] for c in load_cuad()]
for i, cue in enumerate(cues, 1):
    ms = [(t, m) for t in texts if (m := re.search(cue, t, re.I))]
    print(f"\n##### cue {i}: {cue[:70]}\n      fires in {len(ms)} of {len(texts)} contracts")
    for t, m in random.Random(1).sample(ms, min(3, len(ms))):
        print("  -", t[max(0, m.start() - 60): m.start() + 120].replace("\n", " "))
